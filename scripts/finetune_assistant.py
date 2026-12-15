"""Monta o dataset de fine-tuning do assistente e gera um modelo Ollama ajustado.

Uso:
    python scripts/finetune_assistant.py              exporta o dataset e gera o Modelfile
    python scripts/finetune_assistant.py --apply      também cria o modelo no Ollama (se o CLI existir)
    python scripts/finetune_assistant.py --lora       tenta fine-tuning LoRA real (requer torch+transformers+peft)

O dataset junta:
  1. exemplos curados em backend/assistant/finetune_seed.py (pt-BR);
  2. conversas reais salvas na tabela chat_messages (pares usuário/assistente).

Saída: data/finetune/assistant_dataset.jsonl (formato Alpaca) e data/finetune/Modelfile.
Depois de --apply, defina LOCAL_LLM_MODEL=currency-assistant no .env para o chat usar o modelo ajustado.
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.assistant.finetune_seed import SEED_EXAMPLES

DATASET_PATH = os.getenv("ASSISTANT_DATASET_PATH", "data/finetune/assistant_dataset.jsonl")
MODELFILE_PATH = os.path.join(os.path.dirname(DATASET_PATH), "Modelfile")
LORA_DIR = "models/llm/assistant-lora"
OLLAMA_MODEL = os.getenv("LOCAL_LLM_FT_MODEL", "currency-assistant")
BASE_MODEL = os.getenv("LOCAL_LLM_MODEL", "qwen2.5:0.5b")

SYSTEM_PROMPT = (
    "Você é o assistente do CurrencyTracker, um aplicativo brasileiro de monitoramento e "
    "previsão de câmbio em relação ao Real (BRL). Responda sempre em português do Brasil, de "
    "forma curta, clara e amigável (no máximo 4 frases). Use a base de conhecimento fornecida "
    "no contexto quando relevante e nunca invente cotações ou números. Nunca diga que não pode "
    "responder: se não souber, diga que seu foco é o CurrencyTracker (cotações, previsões, "
    "simulações, alertas e renda passiva) e sugira um exemplo de pergunta. O usuário pode simular "
    "a compra de um valor em uma moeda (ex.: dólar, euro) e ver se ela tende a valorizar ou "
    "desvalorizar, pedir a previsão de uma moeda para N dias e criar alertas de cotação."
)


def _load_chat_pairs() -> list:
    from backend.storage.repository import RateRepository

    async def run():
        repo = RateRepository()
        await repo.initialize()
        try:
            msgs = await repo.get_chat_messages(limit=5000)
        finally:
            await repo.close()
        pairs = []
        i = 0
        while i < len(msgs) - 1:
            if msgs[i].role == "user" and msgs[i + 1].role == "assistant":
                user = (msgs[i].content or "").strip()
                assistant = (msgs[i + 1].content or "").strip()
                if user and assistant and msgs[i + 1].intent not in ("error",):
                    pairs.append({"instruction": user, "input": "", "output": assistant})
                i += 2
            else:
                i += 1
        return pairs

    try:
        return asyncio.run(run())
    except Exception as e:
        print(f"[aviso] não foi possível ler chat_messages do banco: {e}")
        return []


def build_dataset() -> list:
    rows = []
    seen = set()
    for ex in SEED_EXAMPLES:
        key = ex["instruction"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "instruction": ex["instruction"],
            "input": ex.get("input", ""),
            "output": ex["output"],
        })
    for pair in _load_chat_pairs():
        key = pair["instruction"].strip().lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append(pair)
    return rows


def export_dataset(rows: list) -> str:
    os.makedirs(os.path.dirname(DATASET_PATH), exist_ok=True)
    with open(DATASET_PATH, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return DATASET_PATH


def write_modelfile(rows: list, adapter: str = None) -> str:
    os.makedirs(os.path.dirname(MODELFILE_PATH), exist_ok=True)
    lines = [f"FROM {BASE_MODEL}"]
    if adapter:
        lines.append(f"ADAPTER {adapter}")
    lines += [
        "PARAMETER temperature 0.4",
        "PARAMETER top_p 0.9",
        "PARAMETER num_predict 320",
        f'SYSTEM """{SYSTEM_PROMPT}"""',
    ]
    few_shots = rows[:6]
    for row in few_shots:
        user = row["instruction"]
        if row.get("input"):
            user = f"{user}\n{row['input']}"
        lines.append(f'MESSAGE user """{user}"""')
        lines.append(f'MESSAGE assistant """{row["output"]}"""')
    with open(MODELFILE_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return MODELFILE_PATH


def try_lora(rows: list) -> bool:
    try:
        import torch
        import transformers
        from peft import LoraConfig, get_peft_model
    except Exception:
        print("[info] torch/transformers/peft não instalados: pulando LoRA real (use o caminho do Modelfile).")
        return False

    print("[lora] iniciando fine-tuning LoRA (pode levar minutos)...")
    from datasets import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments, Trainer

    hf_model = os.getenv("HF_BASE_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
    tokenizer = AutoTokenizer.from_pretrained(hf_model)
    model = AutoModelForCausalLM.from_pretrained(hf_model, torch_dtype=torch.float32)

    def format_example(row):
        text = f"<|im_start|>user\n{row['instruction']}<|im_end|>\n<|im_start|>assistant\n{row['output']}<|im_end|>"
        return {"text": text}

    ds = Dataset.from_list([format_example(r) for r in rows])
    ds = ds.map(lambda x: tokenizer(x["text"], truncation=True, max_length=1024), remove_columns=["text"])

    lora = LoraConfig(r=8, lora_alpha=16, lora_dropout=0.05, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM")
    model = get_peft_model(model, lora)
    model.config.use_cache = False

    args = TrainingArguments(
        output_dir=LORA_DIR,
        per_device_train_batch_size=2,
        num_train_epochs=3,
        learning_rate=2e-4,
        logging_steps=10,
        save_strategy="epoch",
        report_to=[],
    )
    trainer = Trainer(model=model, args=args, train_dataset=ds, data_collator=transformers.DataCollatorForLanguageModeling(tokenizer, mlm=False))
    trainer.train()
    model.save_pretrained(LORA_DIR)
    tokenizer.save_pretrained(LORA_DIR)
    print(f"[lora] adapter salvo em {LORA_DIR}")
    return True


def apply_ollama(modelfile: str, adapter: str = None) -> bool:
    try:
        subprocess.run(["ollama", "--version"], capture_output=True, check=True)
    except Exception:
        print("[aviso] CLI do Ollama não encontrado no PATH; gere o modelo manualmente com: "
              f"ollama create {OLLAMA_MODEL} -f {modelfile}")
        return False
    cmd = ["ollama", "create", OLLAMA_MODEL, "-f", modelfile]
    if adapter:
        os.makedirs(os.path.dirname(modelfile), exist_ok=True)
    print("[ollama] criando modelo:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print("[erro] ollama create falhou:", res.stderr[-500:])
        return False
    print(f"[ollama] modelo '{OLLAMA_MODEL}' criado. Defina LOCAL_LLM_MODEL={OLLAMA_MODEL} no .env para usar no chat.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Fine-tuning do assistente (dataset + Modelfile + Ollama)")
    parser.add_argument("--apply", action="store_true", help="cria o modelo no Ollama via CLI")
    parser.add_argument("--lora", action="store_true", help="tenta LoRA real se torch/peft estiverem instalados")
    args = parser.parse_args()

    print(f"[1/3] montando dataset a partir de {len(SEED_EXAMPLES)} exemplos curados + conversas do banco...")
    rows = build_dataset()
    path = export_dataset(rows)
    print(f"[2/3] dataset exportado: {path} ({len(rows)} exemplos, {os.path.getsize(path)} bytes)")

    adapter = None
    if args.lora:
        if try_lora(rows):
            adapter = os.path.abspath(LORA_DIR)

    modelfile = write_modelfile(rows, adapter=adapter)
    print(f"[3/3] Modelfile gerado: {modelfile}")

    if args.apply:
        apply_ollama(modelfile, adapter=adapter)
    else:
        print("Para aplicar no Ollama: python scripts/finetune_assistant.py --apply")
        print(f"Depois defina LOCAL_LLM_MODEL={OLLAMA_MODEL} no .env e reinicie o backend.")

    print(f"OK às {datetime.now().strftime('%H:%M:%S')}")


if __name__ == "__main__":
    main()
