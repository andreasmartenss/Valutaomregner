"""Reusable UI components."""

from typing import Callable, Optional

import customtkinter as ctk
from PIL import Image, ImageDraw

from currency_converter.models import Currency
from currency_converter.ui import theme
from currency_converter.ui.flags import create_flag_image

_GRADIENT_SUPERSAMPLING = 4
_HOVER_BRIGHTENING = 0.15


class CurrencySelector(ctk.CTkFrame):
    """A rounded dropdown that shows the flag of the selected currency."""

    def __init__(
        self,
        master,
        initial_currency: Currency,
        on_change: Optional[Callable[[Currency], None]] = None,
    ) -> None:
        super().__init__(
            master,
            fg_color=theme.FIELD_BACKGROUND,
            border_color=theme.FIELD_BORDER,
            border_width=1,
            corner_radius=theme.FIELD_RADIUS,
        )
        self._on_change = on_change
        self._flag_images = {currency: create_flag_image(currency) for currency in Currency}

        self._flag_label = ctk.CTkLabel(
            self, text="", image=self._flag_images[initial_currency]
        )
        self._flag_label.pack(side="left", padx=(12, 0))

        self._menu = ctk.CTkOptionMenu(
            self,
            values=[currency.value for currency in Currency],
            command=self._handle_selection,
            width=40,
            height=theme.FIELD_HEIGHT - 16,
            dynamic_resizing=False,
            fg_color=theme.FIELD_BACKGROUND,
            button_color=theme.FIELD_BACKGROUND,
            button_hover_color=theme.FIELD_HOVER,
            dropdown_fg_color=theme.FIELD_BACKGROUND,
            dropdown_hover_color=theme.FIELD_HOVER,
            dropdown_text_color=theme.TEXT_PRIMARY,
            text_color=theme.TEXT_PRIMARY,
            font=ctk.CTkFont(size=18, weight="bold"),
            dropdown_font=ctk.CTkFont(size=16),
            anchor="w",
        )
        self._menu.set(initial_currency.value)
        self._menu.pack(side="left", fill="x", expand=True, padx=(4, 6), pady=8)

    def get_currency(self) -> Currency:
        return Currency(self._menu.get())

    def set_currency(self, currency: Currency) -> None:
        self._menu.set(currency.value)
        self._flag_label.configure(image=self._flag_images[currency])

    def _handle_selection(self, selected_code: str) -> None:
        currency = Currency(selected_code)
        self._flag_label.configure(image=self._flag_images[currency])
        if self._on_change is not None:
            self._on_change(currency)


class GradientButton(ctk.CTkLabel):
    """A pill-shaped button with a horizontal color gradient."""

    def __init__(
        self,
        master,
        text: str,
        width: int,
        height: int,
        command: Callable[[], None],
        surrounding_color: str,
    ) -> None:
        normal_image = _render_gradient_pill(
            width, height, theme.GRADIENT_START, theme.GRADIENT_END, surrounding_color
        )
        hover_image = _render_gradient_pill(
            width,
            height,
            _brighten(theme.GRADIENT_START, _HOVER_BRIGHTENING),
            _brighten(theme.GRADIENT_END, _HOVER_BRIGHTENING),
            surrounding_color,
        )
        super().__init__(
            master,
            text=text,
            image=normal_image,
            compound="center",
            width=width,
            height=height,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white",
            fg_color="transparent",
        )
        self._normal_image = normal_image
        self._hover_image = hover_image
        self._command = command

        self.bind("<Enter>", lambda _event: self.configure(image=self._hover_image))
        self.bind("<Leave>", lambda _event: self.configure(image=self._normal_image))
        self.bind("<Button-1>", lambda _event: self._command())


class StatusIndicator(ctk.CTkFrame):
    """A colored dot followed by a short status message."""

    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")
        self._dot = ctk.CTkLabel(self, text="●", font=ctk.CTkFont(size=12), width=14)
        self._dot.pack(side="left")
        self._message = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13), text_color=theme.TEXT_MUTED
        )
        self._message.pack(side="left", padx=(6, 0))

    def show(self, message: str, dot_color: str) -> None:
        self._dot.configure(text_color=dot_color)
        self._message.configure(text=message)


def _render_gradient_pill(
    width: int, height: int, start_color: str, end_color: str, surrounding_color: str
) -> ctk.CTkImage:
    scale = _GRADIENT_SUPERSAMPLING
    pixel_size = (width * scale, height * scale)
    start_rgb, end_rgb = _hex_to_rgb(start_color), _hex_to_rgb(end_color)

    gradient = Image.new("RGB", pixel_size)
    gradient_draw = ImageDraw.Draw(gradient)
    for x in range(pixel_size[0]):
        progress = x / (pixel_size[0] - 1)
        color = tuple(
            round(start + (end - start) * progress)
            for start, end in zip(start_rgb, end_rgb)
        )
        gradient_draw.line([(x, 0), (x, pixel_size[1])], fill=color)

    pill_mask = Image.new("L", pixel_size, 0)
    ImageDraw.Draw(pill_mask).rounded_rectangle(
        [0, 0, pixel_size[0] - 1, pixel_size[1] - 1], radius=pixel_size[1] // 2, fill=255
    )

    button = Image.new("RGB", pixel_size, surrounding_color)
    button.paste(gradient, (0, 0), pill_mask)
    return ctk.CTkImage(light_image=button, dark_image=button, size=(width, height))


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _brighten(hex_color: str, amount: float) -> str:
    brightened = (round(channel + (255 - channel) * amount) for channel in _hex_to_rgb(hex_color))
    return "#{:02x}{:02x}{:02x}".format(*brightened)
