from currency_tracker.assistant.chat import parse_message, parse_number_pt


class TestParseNumberPt:
    def test_milhar_com_decimal(self):
        assert parse_number_pt("1.000,50") == 1000.50

    def test_apenas_inteiro(self):
        assert parse_number_pt("1000") == 1000.0

    def test_decimal_virgula(self):
        assert parse_number_pt("1,5") == 1.5

    def test_milhar_simples(self):
        assert parse_number_pt("2.000") == 2000.0


class TestParseMessage:
    def test_simulacao_valor_em_reais(self):
        p = parse_message("Comprei R$ 1.000 em dólar e vou vender em 7 dias")
        assert p.intent == "simulate"
        assert p.quote == "USD"
        assert p.amount == 1000.0
        assert p.amount_in_quote is False
        assert p.horizon_days == 7

    def test_simulacao_valor_na_moeda_cotada(self):
        p = parse_message("Simule 500 euros e veja se desvaloriza em 30 dias")
        assert p.intent == "simulate"
        assert p.quote == "EUR"
        assert p.amount == 500.0
        assert p.amount_in_quote is True
        assert p.horizon_days == 30

    def test_alias_moeda_e_horizonte_semana(self):
        p = parse_message("previsão do iene para 2 semanas")
        assert p.intent == "predict"
        assert p.quote == "JPY"
        assert p.horizon_days == 14

    def test_horizonte_mes(self):
        p = parse_message("comprei 2000 reais em euro para um mês")
        assert p.horizon_days == 30
        assert p.quote == "EUR"

    def test_mudar_horizonte_com_contexto(self):
        ctx = {"quote": "USD", "amount": 1000.0, "amount_in_quote": False}
        p = parse_message("e em 30 dias?", ctx)
        assert p.intent == "change_horizon"
        assert p.quote == "USD"
        assert p.amount == 1000.0
        assert p.horizon_days == 30

    def test_previsao_simples(self):
        p = parse_message("Qual a previsão do dólar para 14 dias?")
        assert p.intent == "predict"
        assert p.quote == "USD"
        assert p.horizon_days == 14

    def test_saudacao(self):
        assert parse_message("oi").intent == "greeting"
        assert parse_message("boa noite").intent == "greeting"

    def test_ajuda(self):
        assert parse_message("ajuda").intent == "help"

    def test_fallback(self):
        assert parse_message("blablabla aleatorio").intent == "fallback"

    def test_simular_sem_valor(self):
        p = parse_message("quero simular compra em dólar")
        assert p.intent == "simulate"
        assert p.quote == "USD"
        assert p.amount is None
