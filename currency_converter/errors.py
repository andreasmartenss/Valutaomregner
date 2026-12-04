"""Custom exceptions used across the application."""


class CurrencyConverterError(Exception):
    """Base class for all application-specific errors."""


class InvalidAmountError(CurrencyConverterError):
    """Raised when an amount is not a valid, non-negative number."""


class MissingRateError(CurrencyConverterError):
    """Raised when an exchange rate for a currency is not available."""


class RateFetchError(CurrencyConverterError):
    """Raised when exchange rates cannot be retrieved from a provider."""
