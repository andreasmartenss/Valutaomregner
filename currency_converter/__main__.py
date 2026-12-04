"""Application entry point: `python -m currency_converter`."""

from currency_converter.providers import FrankfurterRateProvider
from currency_converter.ui.main_window import ConverterWindow


def main() -> None:
    window = ConverterWindow(rate_provider=FrankfurterRateProvider())
    window.mainloop()


if __name__ == "__main__":
    main()