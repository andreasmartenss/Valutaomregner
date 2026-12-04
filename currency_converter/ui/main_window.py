"""The main application window."""

import queue
import threading
from tkinter import messagebox
from typing import Optional, Union

import customtkinter as ctk

from currency_converter.converter import CurrencyConverter, parse_amount
from currency_converter.errors import CurrencyConverterError
from currency_converter.models import Currency, ExchangeRates
from currency_converter.providers import ExchangeRateProvider
from currency_converter.ui import theme
from currency_converter.ui.widgets import CurrencySelector, GradientButton, StatusIndicator

_WINDOW_WIDTH = 500
_CARD_MARGIN = 20
_CARD_PADDING = 24
_CONTENT_WIDTH = _WINDOW_WIDTH - 2 * _CARD_MARGIN - 2 * _CARD_PADDING
_POLL_INTERVAL_MS = 100

_FetchOutcome = Union[ExchangeRates, CurrencyConverterError]


class ConverterWindow(ctk.CTk):
    def __init__(self, rate_provider: ExchangeRateProvider) -> None:
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=theme.WINDOW_BACKGROUND)
        self.title("Currency Converter")

        self._rate_provider = rate_provider
        self._converter: Optional[CurrencyConverter] = None
        self._is_loading_rates = False
        self._fetch_results: "queue.Queue[_FetchOutcome]" = queue.Queue()

        self._amount_var = ctk.StringVar(value="100")
        self._result_var = ctk.StringVar()

        self._build_layout()
        self._fit_window_to_content()
        self._refresh_rates()

    # ----- layout ---------------------------------------------------------

    def _build_layout(self) -> None:
        card = ctk.CTkFrame(
            self,
            fg_color=theme.CARD_BACKGROUND,
            border_color=theme.CARD_BORDER,
            border_width=1,
            corner_radius=theme.CARD_RADIUS,
        )
        card.pack(fill="both", expand=True, padx=_CARD_MARGIN, pady=_CARD_MARGIN)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=_CARD_PADDING, pady=_CARD_PADDING)

        self._build_header(content)
        self._build_amount_field(content)
        self._build_currency_row(content)
        self._build_convert_button(content)
        self._build_result_label(content)
        self._build_refresh_button(content)

        self._status_indicator = StatusIndicator(content)
        self._status_indicator.pack(pady=(14, 0))

    def _build_header(self, parent) -> None:
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            header, text="⇄", font=ctk.CTkFont(size=44), text_color=theme.ACCENT
        ).pack(side="left", padx=(0, 16))

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left")
        ctk.CTkLabel(
            titles,
            text="Currency Converter",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            titles,
            text="Convert between currencies in real-time",
            font=ctk.CTkFont(size=13),
            text_color=theme.TEXT_MUTED,
            anchor="w",
        ).pack(anchor="w")

    def _build_amount_field(self, parent) -> None:
        ctk.CTkLabel(
            parent, text="Amount", font=ctk.CTkFont(size=14), text_color=theme.TEXT_MUTED
        ).pack(anchor="w", pady=(0, 6))

        amount_entry = ctk.CTkEntry(
            parent,
            textvariable=self._amount_var,
            height=theme.FIELD_HEIGHT,
            corner_radius=theme.FIELD_RADIUS,
            fg_color=theme.FIELD_BACKGROUND,
            border_color=theme.FIELD_BORDER,
            border_width=1,
            text_color=theme.TEXT_PRIMARY,
            font=ctk.CTkFont(size=22),
        )
        amount_entry.pack(fill="x", pady=(0, 14))
        amount_entry.bind("<Return>", lambda _event: self._convert())

    def _build_currency_row(self, parent) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 16))
        row.grid_columnconfigure(0, weight=1, uniform="selector")
        row.grid_columnconfigure(2, weight=1, uniform="selector")

        self._source_selector = CurrencySelector(row, initial_currency=Currency.DKK)
        self._source_selector.grid(row=0, column=0, sticky="ew")

        self._swap_button = ctk.CTkButton(
            row,
            text="⇄",
            width=48,
            height=48,
            corner_radius=24,
            font=ctk.CTkFont(size=20),
            fg_color=theme.FIELD_BACKGROUND,
            hover_color=theme.FIELD_HOVER,
            border_color=theme.FIELD_BORDER,
            border_width=1,
            text_color=theme.TEXT_PRIMARY,
            command=self._swap_currencies,
        )
        self._swap_button.grid(row=0, column=1, padx=6)

        self._target_selector = CurrencySelector(row, initial_currency=Currency.EUR)
        self._target_selector.grid(row=0, column=2, sticky="ew")

    def _build_convert_button(self, parent) -> None:
        GradientButton(
            parent,
            text="⟳  Convert",
            width=_CONTENT_WIDTH,
            height=theme.FIELD_HEIGHT,
            command=self._convert,
            surrounding_color=theme.CARD_BACKGROUND,
        ).pack(pady=(0, 10))

    def _build_result_label(self, parent) -> None:
        ctk.CTkLabel(
            parent,
            textvariable=self._result_var,
            height=40,
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=theme.TEXT_PRIMARY,
        ).pack(pady=(0, 6))

    def _build_refresh_button(self, parent) -> None:
        ctk.CTkButton(
            parent,
            text="↻   Refresh rates",
            height=theme.FIELD_HEIGHT - 4,
            corner_radius=theme.FIELD_RADIUS,
            font=ctk.CTkFont(size=16),
            anchor="w",
            fg_color=theme.FIELD_BACKGROUND,
            hover_color=theme.FIELD_HOVER,
            border_color=theme.FIELD_BORDER,
            border_width=1,
            text_color=theme.TEXT_MUTED,
            command=self._refresh_rates,
        ).pack(fill="x")

    def _fit_window_to_content(self) -> None:
        self.update_idletasks()
        self.geometry(f"{_WINDOW_WIDTH}x{self.winfo_reqheight()}")
        self.resizable(False, False)

    # ----- loading rates (in a background thread, so the UI never freezes) -

    def _refresh_rates(self) -> None:
        if self._is_loading_rates:
            return
        self._is_loading_rates = True
        self._status_indicator.show("Loading rates…", theme.STATUS_PENDING)

        threading.Thread(target=self._fetch_rates_in_background, daemon=True).start()
        self.after(_POLL_INTERVAL_MS, self._poll_fetch_result)

    def _fetch_rates_in_background(self) -> None:
        try:
            outcome: _FetchOutcome = self._rate_provider.fetch_latest_rates()
        except CurrencyConverterError as error:
            outcome = error
        self._fetch_results.put(outcome)

    def _poll_fetch_result(self) -> None:
        try:
            outcome = self._fetch_results.get_nowait()
        except queue.Empty:
            self.after(_POLL_INTERVAL_MS, self._poll_fetch_result)
            return

        self._is_loading_rates = False
        if isinstance(outcome, CurrencyConverterError):
            self._status_indicator.show("Rates unavailable", theme.STATUS_ERROR)
            messagebox.showerror("Could not load rates", str(outcome))
            return

        self._converter = CurrencyConverter(outcome)
        self._status_indicator.show(
            f"Rates published: {outcome.published_on.isoformat()}", theme.STATUS_SUCCESS
        )

    # ----- user actions ---------------------------------------------------

    def _swap_currencies(self) -> None:
        source = self._source_selector.get_currency()
        target = self._target_selector.get_currency()
        self._source_selector.set_currency(target)
        self._target_selector.set_currency(source)

    def _convert(self) -> None:
        if self._converter is None:
            messagebox.showwarning("No rates", "Exchange rates are not loaded yet.")
            return

        try:
            amount = parse_amount(self._amount_var.get())
            target = self._target_selector.get_currency()
            result = self._converter.convert(
                amount, self._source_selector.get_currency(), target
            )
        except CurrencyConverterError as error:
            messagebox.showerror("Invalid input", str(error))
            return

        self._result_var.set(f"{result:,.2f} {target.value}")
