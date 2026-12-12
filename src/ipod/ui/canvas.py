from functools import cache

from PIL import Image, ImageDraw, ImageFont

from ipod.ui.theme import (
    ELLIPSIS,
    FONT_PATH,
    FONT_SIZE,
    HEIGHT,
    SCALE,
    WHITE,
    WIDTH,
)


def new_canvas(width: int = WIDTH, height: int = HEIGHT, fill: int = WHITE) -> Image.Image:
    return Image.new("1", (width, height), fill)


def upscale(image: Image.Image) -> Image.Image:
    size = (image.width * SCALE, image.height * SCALE)
    return image.resize(size, Image.Resampling.NEAREST)


@cache
def font() -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_PATH), FONT_SIZE)


def text_width(text: str) -> int:
    return round(font().getlength(text))


def fit(text: str, width: int) -> str:
    if text_width(text) <= width:
        return text
    while text and text_width(text.rstrip() + ELLIPSIS) > width:
        text = text[:-1]
    return text.rstrip() + ELLIPSIS


def drawer(image: Image.Image) -> ImageDraw.ImageDraw:
    draw = ImageDraw.Draw(image)
    draw.fontmode = "1"
    return draw


def draw_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int],
    text: str,
    fill: int,
    align: str = "left",
) -> None:
    left, y, width = box
    text = fit(text, width)
    x = left
    if align == "center":
        x = left + (width - text_width(text)) // 2
    elif align == "right":
        x = left + width - text_width(text)
    draw.text((x, y), text, font=font(), fill=fill)
