from pathlib import Path

import pytest

from ipod.app.render import render
from ipod.app.state import Screen, State
from ipod.player.library import Library, Playlist, Track


def track(title, artist="Various", album="Hits", length_s=90.0):
    return Track(
        path=Path(f"{title}.mp3"), title=title, artist=artist, album=album, length_s=length_s
    )


def filler(prefix, count):
    return tuple(track(f"{prefix} {i}") for i in range(count))


YOUTH = track("Youth of the Nation", "P.O.D.", "Satellite")
SONGS = (
    YOUTH,
    *(track(title) for title in ("Zero", "1 Thing", "3rd Planet", "9 Crimes", "12:51")),
    *filler("Song", 1023),
)
NOW_PLAYING_SONGS = (*SONGS[1:1019], YOUTH, *SONGS[1019:])

LATIN = (
    track("La Negra Tiene Tumbao"),
    track("Oye Mi Canto (feat. Nina Sky)"),
    track("Mariposa Traicionera", "Mana", "Revolucion de Amor"),
    track("Gasolina"),
    track("La Camisa Negra"),
    track("Eres"),
    *filler("Latin", 93),
)
PLAYLISTS = (
    Playlist("Songs From iPod Ads", ()),
    Playlist("Alternative Hits: 2001", ()),
    Playlist("Country Hits: 2001", ()),
    Playlist("Pop Hits: 2001", ()),
    Playlist("Rock Hits: 2001", ()),
    Playlist("Hip-Hop/R&B Hits: 2001", ()),
    Playlist("2000s Latin Essentials", LATIN),
    *(Playlist(f"Mix {i}", ()) for i in range(10)),
)

KRYPTONITE = track("Kryptonite", "3 Doors Down", "The Better Life (Deluxe Edition)")
ARTISTS = {
    "7 Hurtz": (),
    "8Ball & MJG": (),
    "50 Cent": (),
    "112": (),
    "311": (),
    "!!!": (),
    "3 Doors Down": (KRYPTONITE,),
    **{f"Artist {i}": () for i in range(40)},
}

LIBRARY = Library(songs=SONGS, artists=ARTISTS, playlists=PLAYLISTS)
PAUSED = {"queue": SONGS, "playing": False}


def at(*screens, **fields):
    return State(stack=(Screen("home"), *screens), **fields)


FRAMES = {
    "home": State(stack=(Screen("home", selected=3),)),
    "songs_list": at(Screen("songs"), **PAUSED),
    "now_playing_songs": at(
        Screen("songs"),
        Screen("now_playing"),
        queue=NOW_PLAYING_SONGS,
        index=1018,
        playing=True,
        position_s=2.0,
    ),
    "playlists_list": at(Screen("playlists")),
    "playlist_tracks": at(
        Screen("playlists", selected=6, top=1),
        Screen("playlist", "2000s Latin Essentials", selected=2),
    ),
    "now_playing_playlists": at(
        Screen("playlist", "2000s Latin Essentials", selected=2),
        Screen("now_playing"),
        queue=LATIN,
        index=2,
        playing=True,
        position_s=3.0,
    ),
    "artists_list": at(Screen("artists", selected=5), **PAUSED),
    "artist_tracks": at(Screen("artists"), Screen("artist", "3 Doors Down"), **PAUSED),
    "now_playing_artists": at(
        Screen("artist", "3 Doors Down"),
        Screen("now_playing"),
        queue=(KRYPTONITE,),
        playing=True,
        position_s=2.0,
    ),
    "now_playing_paused": at(
        Screen("now_playing"),
        queue=NOW_PLAYING_SONGS,
        index=1018,
        playing=False,
        position_s=4.0,
    ),
    "settings": at(Screen("settings"), **PAUSED),
    "about": at(Screen("settings"), Screen("about"), **PAUSED),
}


@pytest.mark.parametrize(("name", "state"), FRAMES.items(), ids=list(FRAMES))
def test_figma_frames(assert_snapshot, name, state):
    assert_snapshot(render(state, LIBRARY), f"frame_{name}")
