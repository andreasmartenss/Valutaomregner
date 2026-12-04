"""Exchange rate providers: where the rates come from."""

from datetime import date
from decimal import Decimal
from typing import Optional, Protocol

import requests

from currency_converter.errors import RateFetchError
from currency_converter.models import Currency, ExchangeRates


class ExchangeRateProvider(Protocol):
    """Anything that can supply the latest exchange rates."""

    def fetch_latest_rates(self) -> ExchangeRates:
        ...


class FrankfurterRateProvider:
    """Fetches rates from the free Frankfurter API (European Central Bank data)."""

    BASE_URL = "https://api.frankfurter.dev/v1/latest"
    BASE_CURRENCY = Currency.EUR

    def __init__(
            self,
            session: Optional[requests.Session] = None,
            timeout_seconds: float = 10.0,
    ) -> None:
        self._session = session or requests.Session()
        self._timeout_seconds = timeout_seconds

    def fetch_latest_rates(self) -> ExchangeRates:
        payload = self._request_payload()
        return self._parse_payload(payload)

    def _request_payload(self) -> dict:
        quote_currencies = [c.value for c in Currency if c != self.BASE_CURRENCY]
        params = {
            "base": self.BASE_CURRENCY.value,
            "symbols": ",".join(quote_currencies),
        }
        try:
            response = self._session.get(
                self.BASE_URL, params=params, timeout=self._timeout_seconds
            )
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as error:
            raise RateFetchError(f"Could not fetch exchange rates: {error}") from error

    def _parse_payload(self, payload: dict) -> ExchangeRates:
        try:
            rates = {self.BASE_CURRENCY: Decimal(1)}
            for code, value in payload["rates"].items():
                rates[Currency(code)] = Decimal(str(value))
            published_on = date.fromisoformat(payload["date"])
        except (KeyError, ValueError, TypeError) as error:
            raise RateFetchError(f"Unexpected response format: {error}") from error

        return ExchangeRates(
            base=self.BASE_CURRENCY, rates=rates, published_on=published_on
        )
