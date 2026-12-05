"""Third-party API integration: convert an amount using a public exchange-rate API."""
from decimal import Decimal

import requests
from flask import current_app


class CurrencyError(Exception):
    """Raised when the exchange-rate API fails, times out or returns bad data."""


def convert(amount, to_currency, base="USD"):
    to_currency = to_currency.upper()
    if to_currency == base:
        return Decimal(amount)

    try:
        resp = requests.get(
            current_app.config["CURRENCY_API_URL"],
            params={"base": base, "symbols": to_currency},
            timeout=current_app.config["CURRENCY_API_TIMEOUT"],
        )
        resp.raise_for_status()
        rate = resp.json()["rates"][to_currency]
    except requests.RequestException as exc:
        raise CurrencyError(f"currency service unavailable: {exc}") from exc
    except (KeyError, ValueError, TypeError) as exc:
        raise CurrencyError("unexpected response from currency service") from exc

    return (Decimal(amount) * Decimal(str(rate))).quantize(Decimal("0.01"))
