"""Draws small flag icons with Pillow, so no image files are needed."""

import math
from typing import Callable

import customtkinter as ctk
from PIL import Image, ImageDraw

from currency_converter.models import Currency

# Flags are drawn at a higher resolution and scaled down for smooth edges.
_SUPERSAMPLING = 8
_CORNER_RADIUS = 4

_Painter = Callable[[ImageDraw.ImageDraw, tuple[int, int]], None]


def create_flag_image(currency: Currency, size: tuple[int, int] = (36, 26)) -> ctk.CTkImage:
    """Return a rounded flag icon for `currency`."""
    width, height = size
    canvas_size = (width * _SUPERSAMPLING, height * _SUPERSAMPLING)

    canvas = Image.new("RGBA", canvas_size)
    _FLAG_PAINTERS[currency](ImageDraw.Draw(canvas), canvas_size)
    _apply_rounded_corners(canvas, _CORNER_RADIUS * _SUPERSAMPLING)

    return ctk.CTkImage(light_image=canvas, dark_image=canvas, size=size)


def _apply_rounded_corners(image: Image.Image, radius: int) -> None:
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, image.width - 1, image.height - 1], radius=radius, fill=255
    )
    image.putalpha(mask)


def _paint_denmark(draw: ImageDraw.ImageDraw, size: tuple[int, int]) -> None:
    width, height = size
    unit = width / 37  # The Danish flag has a 37:28 ratio.
    cross_thickness = 4 * unit

    draw.rectangle([0, 0, width, height], fill="#C8102E")
    draw.rectangle([12 * unit, 0, 12 * unit + cross_thickness, height], fill="white")
    cross_top = (height - cross_thickness) / 2
    draw.rectangle([0, cross_top, width, cross_top + cross_thickness], fill="white")


def _paint_european_union(draw: ImageDraw.ImageDraw, size: tuple[int, int]) -> None:
    width, height = size
    center_x, center_y = width / 2, height / 2
    ring_radius = height / 3
    star_radius = height / 11

    draw.rectangle([0, 0, width, height], fill="#003399")
    for star_index in range(12):
        angle = math.radians(star_index * 30 - 90)
        star_center = (
            center_x + ring_radius * math.cos(angle),
            center_y + ring_radius * math.sin(angle),
        )
        draw.polygon(_star_points(star_center, star_radius), fill="#FFCC00")


def _paint_united_states(draw: ImageDraw.ImageDraw, size: tuple[int, int]) -> None:
    width, height = size
    stripe_height = height / 13

    for stripe_index in range(13):
        color = "#B22234" if stripe_index % 2 == 0 else "white"
        draw.rectangle(
            [0, stripe_index * stripe_height, width, (stripe_index + 1) * stripe_height],
            fill=color,
        )

    canton_width = width * 0.4
    canton_height = 7 * stripe_height
    draw.rectangle([0, 0, canton_width, canton_height], fill="#3C3B6E")

    rows, columns = 5, 6
    dot_radius = stripe_height * 0.3
    for row in range(rows):
        for column in range(columns):
            x = canton_width * (column + 0.5) / columns
            y = canton_height * (row + 0.5) / rows
            draw.ellipse(
                [x - dot_radius, y - dot_radius, x + dot_radius, y + dot_radius],
                fill="white",
            )


def _star_points(center: tuple[float, float], outer_radius: float) -> list[tuple[float, float]]:
    inner_radius = outer_radius * 0.4
    points = []
    for point_index in range(10):
        radius = outer_radius if point_index % 2 == 0 else inner_radius
        angle = math.radians(point_index * 36 - 90)
        points.append(
            (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))
        )
    return points


_FLAG_PAINTERS: dict[Currency, _Painter] = {
    Currency.DKK: _paint_denmark,
    Currency.EUR: _paint_european_union,
    Currency.USD: _paint_united_states,
}
