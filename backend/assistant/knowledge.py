
from typing import Any, Dict, List

KRR_BASE_URL = "http://127.0.0.1:9000/api/v1"

KNOWLEDGE_DOCS: List[Dict[str, Any]] = [
    {
        "id": "visao-geral",
        "title": "O que é o CurrencyTracker",
        "text": (
            "O CurrencyTracker é um aplicativo brasileiro para monitorar e prever cotações de moedas "
            "estrangeiras em relação ao Real (BRL). Ele mostra taxas atuais, histórico, comparações, "
            "correlação entre moedas, previsões com modelos de machine learning, alertas de cotação e "
            "opções de renda passiva por moeda. Todos os dados ficam armazenados localmente em um banco "
            "SQLite do próprio projeto, sem depender de serviços externos obrigatórios."
        ),
    },
    {
        "id": "paginas",
        "title": "Páginas do aplicativo",
        "text": (
            "Visão Geral mostra as cotações atuais de todas as moedas rastreadas com variação e último "
            "registro. Comparação permite escolher várias moedas e ver gráficos e estatísticas lado a lado, "
            "com BRL como moeda padrão. Correlação mostra como as moedas se movem entre si. Previsões traz "
            "os modelos de machine learning, o gráfico de previsão com histórico e a tabela dia a dia. "
            "Alertas cria avisos quando uma cotação cruza um valor definido. Renda Passiva (Investimentos) "
            "lista opções de investimento de baixo risco por moeda e simula rendimentos. Configurações "
            "permite trocar o tema claro/escuro e a moeda padrão."
        ),
    },
    {
        "id": "cotacoes",
        "title": "Como as cotações são coletadas",
        "text": (
            "As cotações vêm de fontes configuradas como AwesomeAPI, Banco Central do Brasil (BCB), "
            "ExchangeRate-API, Alpha Vantage e Yahoo Finance. No modo de demonstração local, um ticker "
            "interno atualiza as taxas a cada 30 segundos com um leve retorno à média, usando como "
            "referência valores próximos da Revolut (USD cerca de R$ 5,76, EUR cerca de R$ 6,20 e GBP "
            "cerca de R$ 7,43). Cada coleta é gravada no banco local com data e hora, e o histórico "
            "acumulado alimenta o treinamento dos modelos. Quanto mais dados coletados, melhor tende a "
            "ser a previsão."
        ),
    },
    {
        "id": "previsoes",
        "title": "Como funcionam as previsões",
        "text": (
            "Na página Previsões é possível escolher o par de moedas, o horizonte (1, 3, 7, 14 ou 30 dias), "
            "o modelo (automático, XGBoost, LightGBM, Random Forest, ARIMA ou Prophet) e o nível de "
            "confiança (90%, 95% ou 99%). O gráfico mostra o histórico real das cotações junto com a "
            "linha de previsão e a faixa de confiança: quanto maior o nível de confiança, mais larga é a "
            "faixa, e ela também aumenta com o horizonte de dias. A tabela abaixo do gráfico traz a "
            "previsão dia a dia com limites inferior e superior. Cada previsão gerada é salva no banco."
        ),
    },
    {
        "id": "treinamento",
        "title": "Treinamento dos modelos",
        "text": (
            "Os modelos são treinados com todo o histórico de cotações armazenado no banco local "
            "(agregado por dia, sem vazamento de dados futuros: treino, validação e teste em ordem "
            "temporal). Na aba Treinar da página Previsões é possível escolher a janela de treino, de "
            "6 meses até todo o histórico disponível, e quais modelos treinar. As métricas de erro "
            "(MAE e RMSE) de treino, validação e teste aparecem na aba Modelos. Quanto mais histórico "
            "acumulado, mais dados o treinamento usa e melhor tende a ser a precisão."
        ),
    },
    {
        "id": "simulacao",
        "title": "Como simular uma compra em moeda estrangeira",
        "text": (
            "Basta conversar com o assistente, por exemplo: 'Comprei R$ 1.000 em dólar. Vai valorizar em "
            "7 dias?' ou 'Simule 500 euros para 30 dias'. O assistente converte o valor pela cotação "
            "atual, projeta a cotação futura com o modelo e responde se a tendência é de valorização, "
            "desvalorização ou estabilidade, com o valor final estimado e o intervalo de confiança. "
            "Depois de uma simulação, é possível mudar o horizonte dizendo algo como 'e em 30 dias?'."
        ),
    },
    {
        "id": "alertas",
        "title": "Alertas de cotação",
        "text": (
            "Na página Alertas é possível criar alertas para um par de moedas com condições como ficar "
            "acima ou abaixo de um valor, variação percentual ou volatilidade. O alerta pode ser ativado "
            "e desativado e registra o histórico de disparos. Exemplos: alertar quando o dólar passar de "
            "R$ 6,00 ou quando o euro cair mais de 2% em um dia."
        ),
    },
    {
        "id": "investimentos-brl",
        "title": "Renda passiva em Real (BRL)",
        "text": (
            "Em reais, as opções de risco zero ou garantido pelo FGC (até R$ 250 mil por CPF) incluem "
            "Tesouro Selic (100% do CDI, liquidez em dias úteis), CDB de 100% a 120% do CDI, LCA e LCI "
            "(90% a 98% do CDI e isentas de imposto de renda, com carência mínima) e fundos DI. A "
            "poupança rende menos, cerca de TR mais 0,5% ao mês. Aplique pelo seu banco ou pela sua "
            "plataforma de investimentos, sem precisar de conta no exterior."
        ),
    },
    {
        "id": "investimentos-exterior",
        "title": "Renda passiva em moeda estrangeira",
        "text": (
            "Com dólar (USD) as opções são Treasury Bills do governo americano, contas de alto "
            "rendimento (HYSA) em bancos com seguro FDIC, fundos do mercado monetário e certificados de "
            "depósito. Com euro (EUR): ETF monetário como o XEON, títulos públicos alemães (Bunds), "
            "depósitos a prazo em bancos europeus e contas poupança em euro. Com libra (GBP): Gilts do "
            "Reino Unido, depósitos a prazo e ETFs monetários em libra. Importante: a Revolut não "
            "remunera saldo em moeda estrangeira na maioria dos países, então para render é preciso "
            "transferir para uma corretora internacional ou banco local do país. Em iene (JPY) e franco "
            "suíço (CHF) os juros são muito baixos, e o ganho costuma vir da variação cambial."
        ),
    },
    {
        "id": "investimentos-risco",
        "title": "Risco cambial ao investir no exterior",
        "text": (
            "Ao investir em moeda estrangeira, a variação do câmbio costuma ser maior que o rendimento "
            "do título: se o real desvaloriza, o valor em reais sobe; se o real valoriza, o valor em "
            "reais pode cair mesmo com o rendimento. Por isso só faz sentido manter saldo em outra moeda "
            "se você tem despesas naquela moeda ou pretende usar aquele dinheiro no exterior. "
            "Se você tem dinheiro guardado em euro ou dólar e está em dúvida se deve trazer para o Brasil, "
            "compare o rendimento da renda fixa brasileira (CDI) com o da moeda guardada e a variação do "
            "câmbio projetada pelo modelo: simule a conversão para reais antes de decidir. "
            "A página de Renda Passiva é informativa e não é recomendação de investimento."
        ),
    },
    {
        "id": "moedas",
        "title": "Moedas rastreadas",
        "text": (
            "As moedas rastreadas em relação ao real incluem dólar americano (USD), euro (EUR), libra "
            "esterlina (GBP), iene japonês (JPY), franco suíço (CHF), yuan chinês (CNY), rublo russo "
            "(RUB), peso argentino (ARS), peso chileno (CLP), peso colombiano (COP), peso mexicano "
            "(MXN), rupia indiana (INR), rand sul-africano (ZAR), dólar australiano (AUD), dólar "
            "canadense (CAD) e lira turca (TRY). No chat é possível usar os nomes em português, como "
            "dólar, euro, libra ou iene."
        ),
    },
    {
        "id": "configuracoes",
        "title": "Configurações e tema",
        "text": (
            "Na página Configurações é possível trocar entre tema claro e escuro (o tema fica salvo no "
            "navegador) e definir a moeda de cotação padrão usada nas páginas. O aplicativo roda "
            "localmente: backend na porta 9000 e frontend na porta 4000."
        ),
    },
    {
        "id": "assistente",
        "title": "O que o assistente consegue fazer",
        "text": (
            "O assistente conversa em português e responde perguntas sobre o próprio aplicativo usando "
            "uma base de conhecimento interna (RAG) e um modelo de linguagem local pequeno via Ollama. "
            "Além de perguntas abertas, ele entende comandos como prever a cotação de uma moeda, simular "
            "uma compra em moeda estrangeira e falar sobre opções de renda passiva. As conversas ficam "
            "salvas localmente e podem ser usadas para refinar o modelo (fine-tuning) com o script "
            "scripts/finetune_assistant.py."
        ),
    },
    {
        "id": "aviso-legal",
        "title": "Avisos importantes",
        "text": (
            "O CurrencyTracker é uma ferramenta informativa e educacional. Previsões de modelos de "
            "machine learning não são garantia de resultado futuro, e nada no aplicativo é recomendação "
            "de compra ou venda de moeda ou de qualquer investimento. Sempre confirme taxas, impostos e "
            "condições na sua corretora ou banco antes de investir."
        ),
    },
]
