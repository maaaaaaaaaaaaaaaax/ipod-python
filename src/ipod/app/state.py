from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

type ScreenName = Literal[
    "home",
    "songs",
    "playlists",
    "playlist",
    "artists",
    "artist",
    "cover_flow",
    "album",
    "settings",
    "about",
    "now_playing",
    "page",
]

VOLUME_STEPS = 16


class TrackLike(Protocol):
    @property
    def title(self) -> str: ...
    @property
    def artist(self) -> str: ...
    @property
    def album(self) -> str: ...
    @property
    def length_s(self) -> float: ...


class PlaylistLike(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def tracks(self) -> Sequence[TrackLike]: ...


class AlbumLike(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def artist(self) -> str: ...
    @property
    def art(self) -> bytes | None: ...
    @property
    def tracks(self) -> Sequence[TrackLike]: ...


class LibraryLike(Protocol):
    @property
    def songs(self) -> Sequence[TrackLike]: ...
    @property
    def artists(self) -> Mapping[str, Sequence[TrackLike]]: ...
    @property
    def playlists(self) -> Sequence[PlaylistLike]: ...
    @property
    def albums(self) -> Sequence[AlbumLike]: ...


@dataclass(frozen=True)
class Screen:
    name: ScreenName
    key: str = ""
    selected: int = 0
    top: int = 0


@dataclass(frozen=True)
class State:
    stack: tuple[Screen, ...] = (Screen("home"),)
    queue: tuple[TrackLike, ...] = ()
    index: int = 0
    playing: bool = False
    position_s: float = 0.0
    volume: int = VOLUME_STEPS
    volume_shown: bool = False
    pages: tuple[str, ...] = ()

    @property
    def selected(self) -> int:
        return self.stack[-1].selected

    @property
    def top(self) -> int:
        return self.stack[-1].top

    @property
    def now_playing(self) -> TrackLike | None:
        return self.queue[self.index] if self.queue else None
