import unittest
from datetime import date
from decimal import Decimal

from currency_converter.converter import CurrencyConverter, parse_amount
from currency_converter.errors import InvalidAmountError, MissingRateError
from currency_converter.models import Currency, ExchangeRates


def build_rates() -> ExchangeRates:
    return ExchangeRates(
        base=Currency.EUR,
        rates={
            Currency.EUR: Decimal("1"),
            Currency.DKK: Decimal("7.5"),
            Currency.USD: Decimal("1.25"),
        },
        published_on=date(2026, 1, 1),
    )


class CurrencyConverterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.converter = CurrencyConverter(build_rates())

    def test_converts_from_base_currency(self) -> None:
        result = self.converter.convert(Decimal("10"), Currency.EUR, Currency.DKK)
        self.assertEqual(result, Decimal("75.00"))

    def test_converts_to_base_currency(self) -> None:
        result = self.converter.convert(Decimal("75"), Currency.DKK, Currency.EUR)
        self.assertEqual(result, Decimal("10.00"))

    def test_converts_between_two_non_base_currencies(self) -> None:
        result = self.converter.convert(Decimal("60"), Currency.DKK, Currency.USD)
        self.assertEqual(result, Decimal("10.00"))

    def test_same_currency_returns_same_amount(self) -> None:
        result = self.converter.convert(Decimal("42.50"), Currency.USD, Currency.USD)
        self.assertEqual(result, Decimal("42.50"))

    def test_negative_amount_is_rejected(self) -> None:
        with self.assertRaises(InvalidAmountError):
            self.converter.convert(Decimal("-1"), Currency.EUR, Currency.DKK)

    def test_missing_rate_raises(self) -> None:
        rates = ExchangeRates(Currency.EUR, {Currency.EUR: Decimal("1")}, date(2026, 1, 1))
        with self.assertRaises(MissingRateError):
            CurrencyConverter(rates).get_rate(Currency.EUR, Currency.DKK)


class ParseAmountTest(unittest.TestCase):
    def test_accepts_comma_and_dot(self) -> None:
        self.assertEqual(parse_amount("12,5"), Decimal("12.5"))
        self.assertEqual(parse_amount("12.5"), Decimal("12.5"))

    def test_rejects_text_and_negative_values(self) -> None:
        for bad_input in ("abc", "", "-5", "NaN"):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(InvalidAmountError):
                    parse_amount(bad_input)


if __name__ == "__main__":
    unittest.main()
