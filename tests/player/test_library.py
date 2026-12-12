from pathlib import Path
from shutil import copy

import pytest
from mutagen.easyid3 import EasyID3
from mutagen.id3 import APIC, ID3, PictureType

from ipod.player.library import load_library, read_art, read_playlist, read_track

MUSIC = Path(__file__).parents[2] / "music"


def asset(name):
    return MUSIC / f"{name}.mp3"


@pytest.fixture
def tagged(tmp_path):
    def make(name, **tags):
        path = Path(copy(asset("first-light"), tmp_path / f"{name}.mp3"))
        audio = EasyID3()
        audio.update(tags)
        ID3(path).delete()
        audio.save(path)
        return path

    return make


def test_read_track_reads_tags_length_and_art():
    track = read_track(asset("first-light"))

    assert (track.title, track.artist, track.album) == (
        "First Light",
        "Paper Satellites",
        "Morning Orbit",
    )
    assert track.number == 1
    assert track.length_s > 0
    assert track.art


def test_read_track_keeps_long_title(tagged):
    title = "A Very Long Title That Will Never Fit On A Screen This Small"

    assert read_track(tagged("long", title=title)).title == title


def test_read_track_without_album(tagged):
    assert read_track(tagged("a", title="A")).album == "Unknown Album"


def test_read_track_without_tags_falls_back(tagged):
    track = read_track(tagged("bare"))

    assert (track.title, track.artist, track.album) == ("bare", "Unknown Artist", "Unknown Album")
    assert track.art is None


def test_load_library_returns_songs_sorted_by_title():
    titles = [track.title for track in load_library(MUSIC).songs]

    assert titles == ["Dot Matrix", "First Light", "Night Bus", "Slow Orbit"]


def test_load_library_groups_by_artist():
    artists = load_library(MUSIC).artists

    assert list(artists) == ["Paper Satellites", "The Low Batteries"]
    assert len(artists["Paper Satellites"]) == 3


def test_load_library_loads_playlists_in_file_order():
    playlists = {playlist.name: playlist for playlist in load_library(MUSIC).playlists}

    assert sorted(playlists) == ["Commute", "Morning"]
    assert [track.title for track in playlists["Commute"].tracks] == [
        "Night Bus",
        "Dot Matrix",
        "First Light",
    ]


def test_load_library_reads_subfolders_and_skips_broken_files(tmp_path, caplog):
    (tmp_path / "album").mkdir()
    copy(asset("night-bus"), tmp_path / "album" / "NIGHT.MP3")
    (tmp_path / "broken.mp3").write_bytes(b"not an mp3")

    songs = load_library(tmp_path).songs

    assert [track.title for track in songs] == ["Night Bus"]
    assert "broken.mp3" in caplog.text


def test_read_playlist_skips_comments_blanks_and_missing_files(tmp_path):
    tracks = {track.path: track for track in load_library(MUSIC).songs}
    night_bus = asset("night-bus")
    playlist_file = tmp_path / "mix.m3u"
    playlist_file.write_text(
        f"#EXTM3U\n\n#EXTINF:32,Night Bus\n{night_bus}\nmissing.mp3\n",
        encoding="utf-8",
    )

    playlist = read_playlist(playlist_file, tracks)

    assert playlist.name == "mix"
    assert [track.title for track in playlist.tracks] == ["Night Bus"]


def test_load_library_orders_equal_titles_by_path(tmp_path):
    source = asset("first-light").read_bytes()
    for name in ["c.mp3", "a.mp3", "b.mp3"]:
        (tmp_path / name).write_bytes(source)

    library = load_library(tmp_path)

    assert [track.path.name for track in library.songs] == ["a.mp3", "b.mp3", "c.mp3"]
    assert library.playlists == ()


def test_read_art_prefers_the_front_cover(tmp_path):
    path = Path(copy(asset("first-light"), tmp_path))
    tags = ID3(path)
    tags.delall("APIC")
    tags.save(path)
    assert read_art(path) is None
    tags = ID3(path)
    tags.add(APIC(mime="image/png", type=PictureType.OTHER, desc="other", data=b"other"))
    tags.add(APIC(mime="image/png", type=PictureType.COVER_FRONT, desc="front", data=b"front"))
    tags.save(path)

    assert read_art(path) == b"front"
    assert read_track(path).art == b"front"


def test_load_library_keeps_one_copy_of_identical_art(tmp_path):
    source = asset("first-light")
    for name in ["a.mp3", "b.mp3"]:
        path = tmp_path / name
        path.write_bytes(source.read_bytes())
        tags = ID3(path)
        tags.delall("APIC")
        tags.add(APIC(mime="image/png", type=PictureType.COVER_FRONT, desc="", data=b"front"))
        tags.save(path)

    first, second = load_library(tmp_path).songs

    assert first.art == b"front"
    assert first.art is second.art


def test_albums_are_grouped_by_artist_then_name():
    albums = load_library(MUSIC).albums

    keys = [(album.artist.casefold(), album.name.casefold()) for album in albums]
    assert keys == sorted(set(keys))
    assert sum(len(album.tracks) for album in albums) == 4
