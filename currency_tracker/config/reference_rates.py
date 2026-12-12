# ============================================
# CurrencyTracker - Taxas de referencia (demo)
# ============================================
# Fonte unica usada pelo seed e pelo ticker demo para manter as cotacoes
# proximas de valores reais de mercado (ex.: Revolut). Valores em BRL
# por 1 unidade da moeda.

REFERENCE_RATES: dict[str, float] = {
    "USD": 5.76,   # Dólar Americano
    "EUR": 6.20,   # Euro
    "GBP": 7.43,   # Libra Esterlina
    "JPY": 0.0375, # Iene Japonês
    "RUB": 0.056,  # Rublo Russo
    "ARS": 0.0040, # Peso Argentino
    "CLP": 0.0057, # Peso Chileno
    "COP": 0.0014, # Peso Colombiano
    "MXN": 0.335,  # Peso Mexicano
    "CNY": 0.80,   # Yuan Chinês
    "INR": 0.068,  # Rúpia Indiana
    "ZAR": 0.315,  # Rand Sul-Africano
    "AUD": 3.72,   # Dólar Australiano
    "CAD": 4.15,   # Dólar Canadense
    "CHF": 6.55,   # Franco Suíço
    "TRY": 0.160,  # Lira Turca
}


def get_reference_rate(code: str) -> float | None:
    """Retorna a taxa de referencia de uma moeda (ou None se desconhecida)."""
    return REFERENCE_RATES.get(code.upper())
