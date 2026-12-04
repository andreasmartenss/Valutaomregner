"""Domain models: supported currencies and exchange rate snapshots."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Mapping

from currency_converter.errors import MissingRateError


class Currency(str, Enum):
    """Currencies supported by the application."""

    DKK = "DKK"
    EUR = "EUR"
    USD = "USD"


@dataclass(frozen=True)
class ExchangeRates:
    """A snapshot of exchange rates expressed relative to a base currency.

    One unit of the base currency is worth `rates[currency]` units of
    `currency`. The base currency itself must have a rate of 1.
    """

    base: Currency
    rates: Mapping[Currency, Decimal]
    published_on: date

    def rate_for(self, currency: Currency) -> Decimal:
        """Return the rate for `currency` relative to the base currency."""
        try:
            return self.rates[currency]
        except KeyError:
            raise MissingRateError(
                f"No exchange rate available for {currency.value}"
            ) from None
