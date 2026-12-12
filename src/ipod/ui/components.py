from typing import Protocol

from PIL import Image, ImageDraw

from ipod.ui import icons
from ipod.ui.canvas import draw_text, drawer, new_canvas, text_width
from ipod.ui.theme import (
    BLACK,
    CHEVRON_Y,
    DIVIDER_HEIGHT,
    HEADER_BATTERY_RIGHT,
    HEADER_HEIGHT,
    HEADER_ICON_X,
    HEADER_ICON_Y,
    HEADER_TEXT_Y,
    HEADER_TITLE_INSET,
    ROW_GAP,
    ROW_HEIGHT,
    ROW_PADDING_LEFT,
    ROW_PADDING_RIGHT,
    ROW_TEXT_Y,
    SCROLLBAR_HEIGHT,
    SCROLLBAR_INSET,
    SCROLLBAR_MIN_THUMB,
    SCROLLBAR_WIDTH,
    TIMELINE_BAR_HEIGHT,
    TIMELINE_BAR_RADIUS,
    TIMELINE_BAR_WIDTH,
    TIMELINE_BAR_Y,
    TIMELINE_HEIGHT,
    TIMELINE_TEXT_Y,
    TIMELINE_X,
    TRACK_DETAILS_FIRST_LINE_Y,
    TRACK_DETAILS_HEIGHT,
    TRACK_DETAILS_LINE_PITCH,
    TRACK_DETAILS_POSITION_Y,
    TRACK_DETAILS_WIDTH,
    TRACK_DETAILS_X,
    VOLUME_BAR_WIDTH,
    VOLUME_BAR_X,
    VOLUME_ICON_Y,
    WHITE,
    WIDTH,
)


class TrackInfo(Protocol):
    @property
    def title(self) -> str: ...
    @property
    def artist(self) -> str: ...
    @property
    def album(self) -> str: ...


def header(title: str, playing: bool | None) -> Image.Image:
    image = new_canvas(WIDTH, HEADER_HEIGHT)
    draw = drawer(image)
    title_width = WIDTH - 2 * HEADER_TITLE_INSET
    draw_text(draw, (HEADER_TITLE_INSET, HEADER_TEXT_Y, title_width), title, BLACK, "center")
    if playing is not None:
        icon = icons.PLAY if playing else icons.PAUSE
        icons.stamp(image, icon, HEADER_ICON_X, HEADER_ICON_Y, BLACK)
    battery_width, _ = icons.size(icons.BATTERY)
    battery_x = WIDTH - HEADER_BATTERY_RIGHT - battery_width
    icons.stamp(image, icons.BATTERY, battery_x, HEADER_ICON_Y, BLACK)
    draw.rectangle((0, HEADER_HEIGHT - DIVIDER_HEIGHT, WIDTH - 1, HEADER_HEIGHT - 1), fill=BLACK)
    return image


def menu_row(
    text: str,
    selected: bool,
    *,
    width: int = WIDTH,
    chevron: bool = False,
    value: str | None = None,
) -> Image.Image:
    background, ink = (BLACK, WHITE) if selected else (WHITE, BLACK)
    image = new_canvas(width, ROW_HEIGHT, background)
    draw = drawer(image)
    right = width - ROW_PADDING_RIGHT
    if chevron:
        chevron_width, _ = icons.size(icons.CHEVRON)
        right -= chevron_width
        icons.stamp(image, icons.CHEVRON, right, CHEVRON_Y, ink)
        right -= ROW_GAP
    if value is not None:
        value_width = text_width(value)
        draw_text(draw, (right - value_width, ROW_TEXT_Y, value_width), value, ink)
        right -= value_width + ROW_GAP
    draw_text(draw, (ROW_PADDING_LEFT, ROW_TEXT_Y, right - ROW_PADDING_LEFT), text, ink)
    return image


def thumb(position: int, total: int, shown: int) -> tuple[int, int]:
    track = SCROLLBAR_HEIGHT - SCROLLBAR_INSET
    hidden = total - shown
    if hidden <= 0:
        return SCROLLBAR_INSET, track
    height = max(SCROLLBAR_MIN_THUMB, round(track * shown / total))
    offset = round((track - height) * position / hidden)
    return SCROLLBAR_INSET + offset, height


def scrollbar(position: int, total: int, shown: int) -> Image.Image:
    image = new_canvas(SCROLLBAR_WIDTH, SCROLLBAR_HEIGHT)
    for y in range(SCROLLBAR_HEIGHT):
        for x in range(SCROLLBAR_WIDTH):
            if (x + y) % 2:
                image.putpixel((x, y), BLACK)
    top, height = thumb(position, total, shown)
    drawer(image).rectangle((0, top, SCROLLBAR_WIDTH - 1, top + height - 1), fill=BLACK)
    return image


def track_details(track: TrackInfo, number: int, count: int) -> Image.Image:
    image = new_canvas(WIDTH, TRACK_DETAILS_HEIGHT)
    draw = drawer(image)
    position = f"{number:,} of {count:,}"
    position_box = (TRACK_DETAILS_X, TRACK_DETAILS_POSITION_Y, TRACK_DETAILS_WIDTH)
    draw_text(draw, position_box, position, BLACK)
    for index, line in enumerate((track.title, track.artist, track.album)):
        y = TRACK_DETAILS_FIRST_LINE_Y + index * TRACK_DETAILS_LINE_PITCH
        draw_text(draw, (TRACK_DETAILS_X, y, TRACK_DETAILS_WIDTH), line, BLACK, "center")
    return image


def format_time(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60}:{whole % 60:02d}"


def progress_width(position_s: float, length_s: float) -> int:
    if length_s <= 0:
        return 0
    fraction = min(max(position_s / length_s, 0.0), 1.0)
    return round(TIMELINE_BAR_WIDTH * fraction)


def progress_bar(image: Image.Image, x: int, width: int, filled: int) -> None:
    bar = (x, TIMELINE_BAR_Y, x + width - 1, TIMELINE_BAR_Y + TIMELINE_BAR_HEIGHT - 1)
    drawer(image).rounded_rectangle(bar, TIMELINE_BAR_RADIUS, fill=WHITE, outline=BLACK)
    if filled:
        mask = new_canvas(image.width, image.height, BLACK)
        ImageDraw.Draw(mask).rounded_rectangle(bar, TIMELINE_BAR_RADIUS, fill=WHITE)
        box = (x, TIMELINE_BAR_Y, x + filled, TIMELINE_BAR_Y + TIMELINE_BAR_HEIGHT)
        image.paste(BLACK, box, mask.crop(box))


def timeline(position_s: float, length_s: float) -> Image.Image:
    image = new_canvas(WIDTH, TIMELINE_HEIGHT)
    draw = drawer(image)
    progress_bar(image, TIMELINE_X, TIMELINE_BAR_WIDTH, progress_width(position_s, length_s))
    elapsed = max(0.0, min(position_s, length_s))
    remaining = "-" + format_time(max(0.0, length_s) - int(elapsed))
    half = TIMELINE_BAR_WIDTH // 2
    draw_text(draw, (TIMELINE_X, TIMELINE_TEXT_Y, half), format_time(elapsed), BLACK)
    draw_text(draw, (TIMELINE_X + half, TIMELINE_TEXT_Y, half), remaining, BLACK, "right")
    return image


def volume_bar(volume: float) -> Image.Image:
    """Speaker icons around a bar, in the timeline's place. volume is 0 to 1."""
    image = new_canvas(WIDTH, TIMELINE_HEIGHT)
    filled = round(VOLUME_BAR_WIDTH * min(max(volume, 0.0), 1.0))
    progress_bar(image, VOLUME_BAR_X, VOLUME_BAR_WIDTH, filled)
    icons.stamp(image, icons.SPEAKER, TIMELINE_X, VOLUME_ICON_Y, BLACK)
    loud_width, _ = icons.size(icons.SPEAKER_LOUD)
    icons.stamp(image, icons.SPEAKER_LOUD, WIDTH - TIMELINE_X - loud_width, VOLUME_ICON_Y, BLACK)
    return image
