from collections.abc import Sequence
from hashlib import sha256

from PIL import Image, ImageDraw, ImageOps

from ipod.ui.theme import (
    BLACK,
    COVER_REFLECTION_GAP,
    COVER_REFLECTION_HEIGHT,
    COVER_REFLECTION_STRENGTH,
    COVER_SIDE_INNER_HEIGHT,
    COVER_SIDE_WIDTH,
    COVER_SIZE,
    COVER_TOP,
    WHITE,
)


def framed(image: Image.Image) -> Image.Image:
    ImageDraw.Draw(image).rectangle((0, 0, image.width - 1, image.height - 1), outline=BLACK)
    return image


def cover(art: Image.Image) -> Image.Image:
    grey = ImageOps.fit(art.convert("L"), (COVER_SIZE, COVER_SIZE), Image.Resampling.LANCZOS)
    return framed(ImageOps.autocontrast(grey, cutoff=1))


def placeholder(seed: str) -> Image.Image:
    digest = sha256(seed.encode()).digest()
    pattern = digest[0] % 4
    step = 8 + digest[1] % 7
    dark, light = digest[2] % 70, 170 + digest[3] % 70
    x, y = 12 + digest[4] % 52, 12 + digest[5] % 52
    image = Image.new("L", (COVER_SIZE, COVER_SIZE), light)
    draw = ImageDraw.Draw(image)
    reach = 2 * COVER_SIZE
    for index in reversed(range(reach // step)):
        offset = index * step
        fill = dark if index % 2 else light
        match pattern:
            case 0:
                draw.ellipse((x - offset, y - offset, x + offset, y + offset), fill=fill)
            case 1:
                corner = offset * 2 - COVER_SIZE
                draw.polygon(
                    ((corner, 0), (corner + step, 0), (corner + step - y, y), (corner - y, y)),
                    fill=fill,
                )
                draw.rectangle((0, y, offset, y + step // 2), fill=dark)
            case 2:
                start = index * 360 / (reach // step)
                box = (x - reach, y - reach, x + reach, y + reach)
                draw.pieslice(box, start, start + 180 / (reach // step), fill=dark)
            case _:
                draw.rectangle((x - offset, y - offset, x + offset, y + offset), fill=fill)
    return framed(image)


def side_cover(image: Image.Image, *, mirrored: bool = False) -> list[Image.Image]:
    squeezed = image.resize((COVER_SIDE_WIDTH, COVER_SIZE), Image.Resampling.BOX)
    columns = []
    for x in range(COVER_SIDE_WIDTH):
        depth = x / (COVER_SIDE_WIDTH - 1)
        if mirrored:
            depth = 1 - depth
        height = round(COVER_SIZE - (COVER_SIZE - COVER_SIDE_INNER_HEIGHT) * depth)
        column = squeezed.crop((x, 0, x + 1, COVER_SIZE))
        column = column.resize((1, height), Image.Resampling.BOX)
        column.putpixel((0, 0), BLACK)
        column.putpixel((0, height - 1), BLACK)
        if x in (0, COVER_SIDE_WIDTH - 1):
            column.paste(BLACK, (0, 0, 1, height))
        columns.append(column)
    return columns


def reflection(column: Image.Image) -> Image.Image:
    height = min(COVER_REFLECTION_HEIGHT, column.height)
    flipped = ImageOps.flip(column).crop((0, 0, column.width, height))
    fade = Image.new("L", (1, height))
    fade.putdata([COVER_REFLECTION_STRENGTH * (height - y) // height for y in range(height)])
    white = Image.new("L", flipped.size, WHITE)
    return Image.composite(flipped, white, fade.resize(flipped.size))


def paste_cover(canvas: Image.Image, columns: Sequence[Image.Image], x: int) -> None:
    middle = COVER_TOP + COVER_SIZE // 2
    for column in columns:
        y = middle - column.height // 2
        canvas.paste(column, (x, y))
        below = y + column.height
        canvas.paste(WHITE, (x, below, x + column.width, canvas.height))
        canvas.paste(reflection(column), (x, below + COVER_REFLECTION_GAP))
        x += column.width
