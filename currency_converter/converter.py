"""Pure conversion logic. No network access and no UI code lives here."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from currency_converter.errors import InvalidAmountError
from currency_converter.models import Currency, ExchangeRates

_MONEY_PRECISION = Decimal("0.01")


def parse_amount(raw_text: str) -> Decimal:
    """Parse user input such as '1.250,50' or '100.5' into a Decimal.

    Both comma and dot are accepted as the decimal separator.
    """
    normalized = raw_text.strip().replace(" ", "").replace(",", ".")
    try:
        amount = Decimal(normalized)
    except InvalidOperation:
        raise InvalidAmountError(f"'{raw_text}' is not a valid amount") from None

    if not amount.is_finite() or amount < 0:
        raise InvalidAmountError("Amount must be a non-negative number")
    return amount


class CurrencyConverter:
    """Converts amounts between currencies using a snapshot of exchange rates."""

    def __init__(self, exchange_rates: ExchangeRates) -> None:
        self._exchange_rates = exchange_rates

    @property
    def exchange_rates(self) -> ExchangeRates:
        return self._exchange_rates

    def get_rate(self, source: Currency, target: Currency) -> Decimal:
        """Return how many units of `target` one unit of `source` is worth."""
        source_rate = self._exchange_rates.rate_for(source)
        target_rate = self._exchange_rates.rate_for(target)
        return target_rate / source_rate

    def convert(self, amount: Decimal, source: Currency, target: Currency) -> Decimal:
        """Convert `amount` from `source` to `target`, rounded to two decimals."""
        if amount < 0:
            raise InvalidAmountError("Amount must be a non-negative number")
        converted = amount * self.get_rate(source, target)
        return converted.quantize(_MONEY_PRECISION, rounding=ROUND_HALF_UP)
