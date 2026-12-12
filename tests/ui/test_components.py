from dataclasses import dataclass

import pytest
from PIL import Image

from ipod.ui.canvas import upscale
from ipod.ui.components import (
    format_time,
    header,
    menu_row,
    progress_width,
    scrollbar,
    thumb,
    timeline,
    track_details,
    volume_bar,
)
from ipod.ui.icons import BATTERY, PAUSE


@dataclass(frozen=True)
class FakeTrack:
    title: str
    artist: str
    album: str


def black(image: Image.Image, x: int, y: int) -> bool:
    return image.getpixel((x, y)) == 0


def rects_bitmap(width: int, height: int, filled: list, holes: list) -> list[str]:
    def inside(x: int, y: int, rects: list) -> bool:
        return any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in rects)

    return [
        "".join(
            "#" if inside(x, y, filled) and not inside(x, y, holes) else "." for x in range(width)
        )
        for y in range(height)
    ]


def test_battery_matches_figma_svg():
    frame = [(0, 0, 19, 10), (19, 3, 20, 7)]
    bars = [(2, 2, 5, 8), (6, 2, 9, 8), (10, 2, 13, 8), (14, 2, 17, 8)]
    hole = [(1, 1, 18, 9), (18, 4, 19, 6)]
    expected = rects_bitmap(20, 10, frame, hole)
    expected = [
        "".join("#" if b == "#" else a for a, b in zip(row, bar_row, strict=True))
        for row, bar_row in zip(expected, rects_bitmap(20, 10, bars, []), strict=True)
    ]

    assert list(BATTERY) == expected


def test_pause_matches_figma_svg():
    assert list(PAUSE) == rects_bitmap(9, 10, [(0, 0, 3, 10), (6, 0, 9, 10)], [])


def test_header_has_two_pixel_divider_and_battery():
    image = header("iPod", None)

    assert image.size == (160, 20)
    assert all(black(image, x, y) for x in range(160) for y in (18, 19))
    assert not any(black(image, x, 17) for x in range(160))
    assert black(image, 138, 4)


def test_header_without_playback_has_no_icon():
    image = header("iPod", None)

    assert not any(black(image, x, y) for x in range(6, 16) for y in range(4, 14))


@pytest.mark.parametrize(
    ("name", "title", "playing"),
    [
        ("header_home", "iPod", None),
        ("header_playing", "Now Playing", True),
        ("header_paused", "Songs", False),
        ("header_long_title", "A Very Long Playlist Name", True),
    ],
)
def test_header_snapshots(assert_snapshot, name, title, playing):
    assert_snapshot(header(title, playing), name)


def test_selected_row_is_black_with_white_text():
    image = menu_row("Playlists", True, chevron=True)

    assert image.size == (160, 18)
    assert all(black(image, x, y) for x in (0, 159) for y in range(18))
    assert not all(black(image, x, y) for x in range(7, 60) for y in range(18))


def test_menu_row_width():
    assert menu_row("Zero", False, width=153).size == (153, 18)


@pytest.mark.parametrize(
    ("name", "kwargs"),
    [
        ("menu_row_default", {"text": "Playlists", "selected": False, "chevron": True}),
        ("menu_row_selected", {"text": "Playlists", "selected": True, "chevron": True}),
        (
            "menu_row_list_selected",
            {"text": "Youth of the Nation", "selected": True, "width": 153},
        ),
        ("menu_row_value", {"text": "Songs", "selected": False, "value": "1,029"}),
        (
            "menu_row_long",
            {"text": "An Extremely Long Song Title That Never Ends", "selected": False},
        ),
        (
            "menu_row_long_chevron",
            {"text": "An Extremely Long Artist Name Here", "selected": True, "chevron": True},
        ),
    ],
)
def test_menu_row_snapshots(assert_snapshot, name, kwargs):
    assert_snapshot(menu_row(**kwargs), name)


@pytest.mark.parametrize(
    ("position", "total", "expected"),
    [
        (0, 38, (1, 17)),
        (0, 20, (1, 32)),
        (52, 58, (97, 11)),
        (0, 1000, (1, 4)),
        (994, 1000, (104, 4)),
    ],
)
def test_thumb_matches_figma_variants(position, total, expected):
    assert thumb(position, total, 6) == expected


@pytest.mark.parametrize("total", [0, 3, 6])
def test_thumb_fills_track_when_everything_fits(total):
    assert thumb(0, total, 6) == (1, 107)


@pytest.mark.parametrize(
    ("name", "position", "total"),
    [("scrollbar_top", 0, 38), ("scrollbar_bottom", 52, 58)],
)
def test_scrollbar_snapshots(assert_snapshot, name, position, total):
    image = scrollbar(position, total, 6)

    assert image.size == (4, 108)
    assert_snapshot(image, name)


@pytest.mark.parametrize(
    ("name", "track", "number", "count"),
    [
        (
            "track_details",
            FakeTrack("Youth of the Nation", "P.O.D.", "Satellite"),
            1019,
            1029,
        ),
        ("track_details_unknown", FakeTrack("Track 7", "Unknown Artist", "Unknown Album"), 1, 3),
        (
            "track_details_long",
            FakeTrack("A Song Title Much Too Long For This Screen", "P.O.D.", "Satellite"),
            2,
            3,
        ),
    ],
)
def test_track_details_snapshots(assert_snapshot, name, track, number, count):
    image = track_details(track, number, count)

    assert image.size == (160, 76)
    assert_snapshot(image, name)


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(0, "0:00"), (2.9, "0:02"), (88, "1:28"), (3660, "61:00")],
)
def test_format_time(seconds, text):
    assert format_time(seconds) == text


@pytest.mark.parametrize(
    ("position_s", "length_s", "width"),
    [(0, 90, 0), (45, 90, 74), (90, 90, 148), (120, 90, 148), (-5, 90, 0), (3, 0, 0)],
)
def test_progress_width(position_s, length_s, width):
    assert progress_width(position_s, length_s) == width


@pytest.mark.parametrize(
    ("name", "position_s", "length_s"),
    [
        ("timeline_start", 2, 90),
        ("timeline_early", 4, 90),
        ("timeline_near_end", 87, 90),
        ("timeline_zero", 0, 0),
    ],
)
def test_timeline_snapshots(assert_snapshot, name, position_s, length_s):
    image = timeline(position_s, length_s)

    assert image.size == (160, 32)
    assert_snapshot(image, name)


def test_timeline_shows_remaining_time():
    image = timeline(2, 90)

    assert any(black(image, x, y) for x in range(120, 155) for y in range(14, 30))


@pytest.mark.parametrize(("name", "volume"), [("volume_off", 0.0), ("volume_half", 0.5)])
def test_volume_bar(assert_snapshot, name, volume):
    assert_snapshot(upscale(volume_bar(volume)), name)
