from collections.abc import Sequence
from dataclasses import replace

from ipod.app.state import (
    VOLUME_STEPS,
    LibraryLike,
    Screen,
    ScreenName,
    State,
    TrackLike,
)
from ipod.input.actions import Action

VISIBLE_ROWS = 6

HOME: tuple[tuple[str, ScreenName], ...] = (
    ("Playlists", "playlists"),
    ("Artists", "artists"),
    ("Songs", "songs"),
    ("Cover Flow", "cover_flow"),
    ("Settings", "settings"),
)
NOW_PLAYING: tuple[str, ScreenName] = ("Now Playing", "now_playing")
SETTINGS: tuple[tuple[str, ScreenName], ...] = (("About", "about"),)
TRACK_LISTS: tuple[ScreenName, ...] = ("songs", "playlist", "artist", "album")


def tracks(screen: Screen, library: LibraryLike) -> Sequence[TrackLike]:
    match screen.name:
        case "songs":
            return library.songs
        case "album":
            return library.albums[int(screen.key)].tracks
        case "artist":
            return library.artists.get(screen.key, ())
        case "playlist":
            for playlist in library.playlists:
                if playlist.name == screen.key:
                    return playlist.tracks
    return ()


def home_items(state: State) -> tuple[tuple[str, ScreenName], ...]:
    pages: tuple[tuple[str, ScreenName], ...] = tuple((title, "page") for title in state.pages)
    return (*HOME, *pages, NOW_PLAYING) if state.queue else (*HOME, *pages)


def rows(state: State, library: LibraryLike) -> tuple[str, ...]:
    screen = state.stack[-1]
    match screen.name:
        case "home":
            return tuple(label for label, _ in home_items(state))
        case "settings":
            return tuple(label for label, _ in SETTINGS)
        case "playlists":
            return tuple(playlist.name for playlist in library.playlists)
        case "artists":
            return tuple(library.artists)
        case "cover_flow":
            return tuple(album.name for album in library.albums)
        case "page":
            return ()
    return tuple(track.title for track in tracks(screen, library))


def move(state: State, step: int, library: LibraryLike) -> State:
    screen = state.stack[-1]
    count = len(rows(state, library))
    if count == 0:
        return state
    selected = min(max(screen.selected + step, 0), count - 1)
    top = min(max(screen.top, selected - VISIBLE_ROWS + 1), selected)
    return replace(state, stack=(*state.stack[:-1], replace(screen, selected=selected, top=top)))


def push(state: State, screen: Screen) -> State:
    return replace(state, stack=(*state.stack, screen))


def pop(state: State) -> State:
    if len(state.stack) == 1:
        return state
    return replace(state, stack=state.stack[:-1], volume_shown=False)


def opens(state: State, labels: tuple[str, ...]) -> Screen | None:
    screen = state.stack[-1]
    match screen.name:
        case "home":
            label, name = home_items(state)[screen.selected]
            return Screen(name, label if name == "page" else "")
        case "settings":
            return Screen(SETTINGS[screen.selected][1])
        case "playlists":
            return Screen("playlist", labels[screen.selected])
        case "artists":
            return Screen("artist", labels[screen.selected])
        case "cover_flow":
            return Screen("album", str(screen.selected))
    return None


def select(state: State, library: LibraryLike) -> State:
    screen = state.stack[-1]
    labels = rows(state, library)
    if not labels:
        return state
    if screen.name in TRACK_LISTS:
        started = replace(
            state,
            queue=tuple(tracks(screen, library)),
            index=screen.selected,
            playing=True,
            position_s=0.0,
        )
        return push(started, Screen("now_playing"))
    target = opens(state, labels)
    return push(state, target) if target else state


def previous(state: State) -> State:
    return replace(state, index=max(state.index - 1, 0), position_s=0.0)


def next_track(state: State) -> State:
    if state.index + 1 < len(state.queue):
        return replace(state, index=state.index + 1, position_s=0.0)
    return replace(state, playing=False, position_s=0.0)


def change_volume(state: State, step: int) -> State:
    volume = min(max(state.volume + step, 0), VOLUME_STEPS)
    return replace(state, volume=volume, volume_shown=True)


def reduce(state: State, action: Action, library: LibraryLike) -> State:
    on_now_playing = state.stack[-1].name == "now_playing"
    match action:
        case Action.UP:
            return change_volume(state, 1) if on_now_playing else move(state, -1, library)
        case Action.DOWN:
            return change_volume(state, -1) if on_now_playing else move(state, 1, library)
        case Action.SELECT:
            return select(state, library)
        case Action.NEXT:
            return next_track(state) if on_now_playing else select(state, library)
        case Action.BACK:
            return previous(state) if on_now_playing else pop(state)
        case Action.MENU:
            return pop(state)
        case Action.PLAY_PAUSE:
            return replace(state, playing=not state.playing) if state.queue else state
