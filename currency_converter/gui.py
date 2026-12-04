"""Tkinter user interface. Delegates all logic to the converter and provider."""

import tkinter as tk
from tkinter import messagebox, ttk

from currency_converter.converter import CurrencyConverter, parse_amount
from currency_converter.errors import CurrencyConverterError
from currency_converter.models import Currency
from currency_converter.providers import ExchangeRateProvider
from typing import Optional


class ConverterWindow(tk.Tk):
    def __init__(self, rate_provider: ExchangeRateProvider) -> None:
        super().__init__()
        self.title("Currency Converter")
        self.resizable(False, False)
        self.minsize(100, 200)

        self._rate_provider = rate_provider
        self._converter: Optional[CurrencyConverter] = None
        self._amount_var = tk.StringVar(value="100")
        self._source_var = tk.StringVar(value=Currency.EUR.value)
        self._target_var = tk.StringVar(value=Currency.DKK.value)
        self._result_var = tk.StringVar()
        self._status_var = tk.StringVar()

        self._build_layout()
        self.after(100, self._refresh_rates)

    def _build_layout(self) -> None:
        frame = ttk.Frame(self, padding="250")
        frame.grid()

        ttk.Label(frame, text="Amount").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Entry(frame, textvariable=self._amount_var, width=24).grid(
            row=1, column=0, columnspan=3, sticky="ew", pady=(0, 10)
        )

        currency_codes = [currency.value for currency in Currency]
        ttk.Combobox(
            frame, textvariable=self._source_var, values=currency_codes,
            state="readonly", width=8,
        ).grid(row=2, column=0)
        ttk.Button(frame, text="⇄", width=3, command=self._swap_currencies).grid(
            row=2, column=1, padx=8
        )
        ttk.Combobox(
            frame, textvariable=self._target_var, values=currency_codes,
            state="readonly", width=8,
        ).grid(row=2, column=2)

        ttk.Button(frame, text="Convert", command=self._convert).grid(
            row=3, column=0, columnspan=3, sticky="ew", pady=10
        )
        ttk.Label(
            frame, textvariable=self._result_var, font=("TkDefaultFont", 16, "bold")
        ).grid(row=4, column=0, columnspan=3)

        ttk.Button(frame, text="Refresh rates", command=self._refresh_rates).grid(
            row=5, column=0, columnspan=3, sticky="ew", pady=(10, 0)
        )
        ttk.Label(frame, textvariable=self._status_var, foreground="gray").grid(
            row=6, column=0, columnspan=3, pady=(6, 0)
        )

    def _refresh_rates(self) -> None:
        try:
            rates = self._rate_provider.fetch_latest_rates()
        except CurrencyConverterError as error:
            self._status_var.set("Rates unavailable")
            messagebox.showerror("Could not load rates", str(error))
            return

        self._converter = CurrencyConverter(rates)
        self._status_var.set(f"Rates published {rates.published_on.isoformat()}")

    def _swap_currencies(self) -> None:
        source, target = self._source_var.get(), self._target_var.get()
        self._source_var.set(target)
        self._target_var.set(source)

    def _convert(self) -> None:
        if self._converter is None:
            messagebox.showwarning("No rates", "Exchange rates are not loaded yet.")
            return

        try:
            amount = parse_amount(self._amount_var.get())
            source = Currency(self._source_var.get())
            target = Currency(self._target_var.get())
            result = self._converter.convert(amount, source, target)
        except CurrencyConverterError as error:
            messagebox.showerror("Invalid input", str(error))
            return

        self._result_var.set(f"{result:,.2f} {target.value}")
