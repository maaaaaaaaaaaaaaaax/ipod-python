from dataclasses import replace
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from ipod.app.reducer import VISIBLE_ROWS, reduce
from ipod.app.render import ABOUT_LINES, render
from ipod.app.state import Screen, State
from ipod.input.actions import Action
from ipod.player.library import load_library
from ipod.ui.canvas import upscale
from ipod.ui.screens import Row, about, home, list_screen, now_playing
from ipod.ui.theme import LIST_ROWS

LIBRARY = load_library(Path(__file__).parents[2] / "music")


def same(a: Image.Image, b: Image.Image) -> bool:
    return (
        a.size == b.size and ImageChops.difference(a.convert("L"), b.convert("L")).getbbox() is None
    )


def at(*screens, **fields):
    return State(stack=(Screen("home"), *screens), **fields)


def test_visible_rows_agree():
    assert LIST_ROWS == VISIBLE_ROWS


def test_render_is_upscaled_and_one_bit():
    image = render(State(), LIBRARY)

    assert image.size == (480, 384)
    assert image.mode == "1"


def test_home_has_no_icon_without_queue():
    rows = [
        Row(label, chevron=True)
        for label in ("Playlists", "Artists", "Songs", "Cover Flow", "Settings")
    ]

    assert same(render(State(), LIBRARY), upscale(home(rows, 0, None)))


def test_header_icon_follows_playing_when_queued():
    state = State(queue=LIBRARY.songs, playing=False)
    rows = [
        Row(label, chevron=True)
        for label in ("Playlists", "Artists", "Songs", "Cover Flow", "Settings")
    ]

    rows.append(Row("Now Playing", chevron=True))

    assert same(render(state, LIBRARY), upscale(home(rows, 0, False)))


def test_songs_list_uses_real_titles():
    state = at(Screen("songs", selected=7, top=2))
    rows = [Row(song.title) for song in LIBRARY.songs]

    assert same(render(state, LIBRARY), upscale(list_screen("Songs", None, rows, 7, 2)))


def test_artists_and_artist_lists_use_real_tags():
    name = next(iter(LIBRARY.artists))
    artists = [Row(artist, chevron=True) for artist in LIBRARY.artists]
    tracks = [Row(track.title) for track in LIBRARY.artists[name]]

    assert same(
        render(at(Screen("artists")), LIBRARY),
        upscale(list_screen("Artists", None, artists, 0, 0)),
    )
    assert same(
        render(at(Screen("artists"), Screen("artist", name)), LIBRARY),
        upscale(list_screen(name, None, tracks, 0, 0)),
    )


def test_playlist_uses_name_as_title():
    playlist = LIBRARY.playlists[0]
    rows = [Row(track.title) for track in playlist.tracks]
    state = at(Screen("playlists"), Screen("playlist", playlist.name))

    assert same(render(state, LIBRARY), upscale(list_screen(playlist.name, None, rows, 0, 0)))


def test_settings_has_only_about():
    expected = list_screen("Settings", None, [Row("About", chevron=True)], 0, 0)

    assert same(render(at(Screen("settings")), LIBRARY), upscale(expected))


def test_now_playing_after_select_shows_real_track_and_position():
    state = reduce(at(Screen("songs", selected=2)), Action.SELECT, LIBRARY)
    state = replace(state, position_s=17.5)
    track = LIBRARY.songs[2]
    expected = now_playing(track, 3, len(LIBRARY.songs), 17.5, True)

    assert same(render(state, LIBRARY), upscale(expected))


def test_now_playing_without_queue_shows_empty_screen():
    expected = list_screen("Now Playing", None, [], 0, 0)

    assert same(render(at(Screen("now_playing")), LIBRARY), upscale(expected))


@pytest.mark.parametrize("lines", [ABOUT_LINES, ("my ipod",)])
def test_about_shows_configured_lines(lines):
    state = at(Screen("settings"), Screen("about"))

    assert same(render(state, LIBRARY, about=lines), upscale(about(None, lines)))


def test_default_about_credits_the_font():
    text = " ".join(ABOUT_LINES)

    assert "Giles Booth" in text
    assert "ChiKareGo2" in text


def png(colour):
    buffer = BytesIO()
    Image.new("RGB", (300, 200), colour).save(buffer, "PNG")
    return buffer.getvalue()


def with_art(art):
    albums = tuple(
        replace(album, tracks=tuple(replace(track, art=art) for track in album.tracks))
        for album in LIBRARY.albums
    )
    return replace(LIBRARY, albums=albums)


def test_cover_flow_has_no_header():
    state = at(Screen("cover_flow"), queue=LIBRARY.songs, playing=True)

    assert same(render(state, LIBRARY), render(replace(state, playing=False), LIBRARY))


def test_cover_flow_uses_embedded_art():
    state = at(Screen("cover_flow"))

    assert not same(render(state, with_art(png("black"))), render(state, with_art(None)))


def truncated_header_png():
    data = png("black")
    return data[:8] + (5).to_bytes(4) + data[12:]


@pytest.mark.parametrize("art", [b"not an image", truncated_header_png()])
def test_cover_flow_with_broken_art_falls_back_to_placeholders(art):
    state = at(Screen("cover_flow"))

    assert same(render(state, with_art(art)), render(state, with_art(None)))


def test_album_list_is_titled_with_the_album():
    album = LIBRARY.albums[0]
    rows = [Row(track.title) for track in album.tracks]
    state = at(Screen("cover_flow"), Screen("album", "0"))

    assert same(render(state, LIBRARY), upscale(list_screen(album.name, None, rows, 0, 0)))
