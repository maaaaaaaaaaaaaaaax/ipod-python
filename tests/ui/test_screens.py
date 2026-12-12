from dataclasses import dataclass

from PIL import Image, ImageChops

from ipod.ui.canvas import new_canvas
from ipod.ui.components import header, menu_row, scrollbar, timeline, track_details
from ipod.ui.screens import Row, about, home, list_screen, now_playing
from ipod.ui.theme import HEIGHT, WIDTH


@dataclass(frozen=True)
class FakeTrack:
    title: str
    artist: str
    album: str
    length_s: float


def same(a: Image.Image, b: Image.Image) -> bool:
    return (
        a.size == b.size and ImageChops.difference(a.convert("L"), b.convert("L")).getbbox() is None
    )


def white(image: Image.Image, box: tuple[int, int, int, int]) -> bool:
    return image.crop(box).getextrema() == (255, 255)


ROWS = [Row(f"Row {i}") for i in range(8)]


def test_list_screen_is_logical_size():
    assert list_screen("Songs", None, ROWS, 0, 0).size == (WIDTH, HEIGHT)


def test_long_list_shows_window_rows_and_scrollbar():
    image = list_screen("Songs", True, ROWS, 3, 2)

    expected = new_canvas()
    expected.paste(header("Songs", True), (0, 0))
    for slot, index in enumerate(range(2, 8)):
        expected.paste(menu_row(ROWS[index].text, index == 3, width=153), (0, 20 + slot * 18))
    expected.paste(scrollbar(2, 8, 6), (156, 20))
    assert same(image, expected)


def test_short_list_uses_full_width_without_scrollbar():
    rows = [Row("About", chevron=True)]
    image = list_screen("Settings", None, rows, 0, 0)

    expected = new_canvas()
    expected.paste(header("Settings", None), (0, 0))
    expected.paste(menu_row("About", True, chevron=True), (0, 20))
    assert same(image, expected)
    assert white(image, (0, 38, WIDTH, HEIGHT))


def test_six_rows_have_no_scrollbar():
    image = list_screen("Songs", None, ROWS[:6], 5, 0)

    assert same(image.crop((0, 110, WIDTH, 128)), menu_row("Row 5", True))


def test_empty_list_shows_only_header():
    image = list_screen("Songs", None, [], 0, 0)

    assert white(image, (0, 20, WIDTH, HEIGHT))


def test_home_rows_start_one_pixel_below_header():
    rows = [Row("Playlists", chevron=True), Row("Settings", chevron=True)]
    image = home(rows, 1, None)

    expected = new_canvas()
    expected.paste(header("iPod", None), (0, 0))
    expected.paste(menu_row("Playlists", False, chevron=True), (0, 21))
    expected.paste(menu_row("Settings", True, chevron=True), (0, 39))
    assert same(image, expected)


def test_now_playing_composes_details_and_timeline_at_given_position():
    track = FakeTrack("Song", "Band", "Album", 90.0)
    image = now_playing(track, 3, 99, 12.0, False)

    expected = new_canvas()
    expected.paste(header("Now Playing", False), (0, 0))
    expected.paste(track_details(track, 3, 99), (0, 20))
    expected.paste(timeline(12.0, 90.0), (0, 96))
    assert same(image, expected)
    assert not same(image, now_playing(track, 3, 99, 40.0, False))


def test_about_draws_centered_lines_and_caps_at_six():
    image = about(None, ["iPod Classic"])
    line = image.crop((0, 20, WIDTH, 38))
    box = ImageChops.invert(line.convert("L")).getbbox()
    assert box is not None
    left, _, right, _ = box

    assert abs(left - (WIDTH - right)) <= 2
    assert white(image, (0, 38, WIDTH, HEIGHT))
    assert same(about(None, [*"abcdef", "g"]), about(None, list("abcdef")))
