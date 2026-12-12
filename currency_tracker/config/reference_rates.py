from typing import Optional

REFERENCE_RATES: dict[str, float] = {
    "USD": 5.76,
    "EUR": 6.20,
    "GBP": 7.43,
    "JPY": 0.0375,
    "RUB": 0.056,
    "ARS": 0.0040,
    "CLP": 0.0057,
    "COP": 0.0014,
    "MXN": 0.335,
    "CNY": 0.80,
    "INR": 0.068,
    "ZAR": 0.315,
    "AUD": 3.72,
    "CAD": 4.15,
    "CHF": 6.55,
    "TRY": 0.160,
}


def get_reference_rate(code: str) -> Optional[float]:
    return REFERENCE_RATES.get(code.upper())