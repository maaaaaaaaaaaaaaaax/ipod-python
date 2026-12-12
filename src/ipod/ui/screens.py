from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from PIL import Image

from ipod.ui.canvas import draw_text, drawer, new_canvas
from ipod.ui.components import (
    TrackInfo,
    header,
    menu_row,
    scrollbar,
    timeline,
    track_details,
    volume_bar,
)
from ipod.ui.covers import paste_cover, side_cover
from ipod.ui.theme import (
    ABOUT_TITLE,
    BLACK,
    COVER_SIDE_GAP,
    COVER_SIDE_STEP,
    COVER_SIDE_WIDTH,
    COVER_SIZE,
    HEIGHT,
    HOME_ROWS_Y,
    HOME_TITLE,
    LIST_NARROW_WIDTH,
    LIST_ROWS,
    LIST_Y,
    NOW_PLAYING_TITLE,
    ROW_HEIGHT,
    ROW_TEXT_Y,
    SCROLLBAR_X,
    TIMELINE_Y,
    TRACK_DETAILS_Y,
    WHITE,
    WIDTH,
)


class PlayingTrack(TrackInfo, Protocol):
    @property
    def length_s(self) -> float: ...


@dataclass(frozen=True)
class Row:
    text: str
    chevron: bool = False


def with_header(title: str, playing: bool | None) -> Image.Image:
    image = new_canvas()
    image.paste(header(title, playing), (0, 0))
    return image


def draw_rows(image: Image.Image, rows: Sequence[Row], selected: int, top: int, y: int) -> None:
    scrolls = len(rows) > LIST_ROWS
    width = LIST_NARROW_WIDTH if scrolls else WIDTH
    for slot, row in enumerate(rows[top : top + LIST_ROWS]):
        tile = menu_row(row.text, top + slot == selected, width=width, chevron=row.chevron)
        image.paste(tile, (0, y + slot * ROW_HEIGHT))
    if scrolls:
        image.paste(scrollbar(top, len(rows), LIST_ROWS), (SCROLLBAR_X, y))


def list_screen(
    title: str, playing: bool | None, rows: Sequence[Row], selected: int, top: int
) -> Image.Image:
    image = with_header(title, playing)
    draw_rows(image, rows, selected, top, LIST_Y)
    return image


def home(rows: Sequence[Row], selected: int, playing: bool | None, top: int = 0) -> Image.Image:
    image = with_header(HOME_TITLE, playing)
    y = HOME_ROWS_Y if len(rows) < LIST_ROWS else LIST_Y
    draw_rows(image, rows, selected, top, y)
    return image


def now_playing(
    track: PlayingTrack,
    number: int,
    count: int,
    position_s: float,
    playing: bool,
    *,
    volume: float | None = None,
) -> Image.Image:
    image = with_header(NOW_PLAYING_TITLE, playing)
    image.paste(track_details(track, number, count), (0, TRACK_DETAILS_Y))
    bar = timeline(position_s, track.length_s) if volume is None else volume_bar(volume)
    image.paste(bar, (0, TIMELINE_Y))
    return image


def about(playing: bool | None, lines: Sequence[str]) -> Image.Image:
    image = with_header(ABOUT_TITLE, playing)
    draw = drawer(image)
    for slot, line in enumerate(lines[:LIST_ROWS]):
        y = LIST_Y + slot * ROW_HEIGHT + ROW_TEXT_Y
        draw_text(draw, (0, y, WIDTH), line, BLACK, "center")
    return image


def cover_flow(
    left: Sequence[Image.Image], center: Image.Image | None, right: Sequence[Image.Image]
) -> Image.Image:
    image = Image.new("L", (WIDTH, HEIGHT), WHITE)
    center_x = (WIDTH - COVER_SIZE) // 2
    for distance in reversed(range(len(left))):
        x = center_x - COVER_SIDE_GAP - COVER_SIDE_WIDTH - distance * COVER_SIDE_STEP
        paste_cover(image, side_cover(left[distance]), x)
    for distance in reversed(range(len(right))):
        x = center_x + COVER_SIZE + COVER_SIDE_GAP + distance * COVER_SIDE_STEP
        paste_cover(image, side_cover(right[distance], mirrored=True), x)
    if center is not None:
        paste_cover(image, [center], center_x)
    return image.convert("1")
