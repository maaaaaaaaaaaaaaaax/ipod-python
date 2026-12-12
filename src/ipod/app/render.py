from collections.abc import Mapping, Sequence
from functools import lru_cache
from io import BytesIO

from PIL import Image

from ipod.app.pages import Page
from ipod.app.reducer import rows
from ipod.app.state import VOLUME_STEPS, AlbumLike, LibraryLike, State
from ipod.ui import screens
from ipod.ui.canvas import upscale
from ipod.ui.covers import cover, placeholder
from ipod.ui.screens import Row
from ipod.ui.theme import COVER_SIDE_COUNT, NOW_PLAYING_TITLE

ABOUT_LINES = ("iPod Classic OS", "by maaaaaaaaaaaaaaaax", "", "Font: ChiKareGo2", "by Giles Booth")

TITLES = {
    "songs": "Songs",
    "playlists": "Playlists",
    "artists": "Artists",
    "settings": "Settings",
}
MENUS = ("home", "playlists", "artists", "settings")


@lru_cache(maxsize=32)
def decode_cover(art: bytes) -> Image.Image | None:
    try:
        with Image.open(BytesIO(art)) as image:
            return cover(image)
    except Exception:
        return None


def album_cover(album: AlbumLike) -> Image.Image:
    decoded = decode_cover(album.art) if album.art else None
    return decoded or placeholder(f"{album.artist}/{album.name}")


def draw_cover_flow(albums: Sequence[AlbumLike], selected: int) -> Image.Image:
    if not albums:
        return screens.cover_flow((), None, ())
    before = albums[max(selected - COVER_SIDE_COUNT, 0) : selected]
    after = albums[selected + 1 : selected + 1 + COVER_SIDE_COUNT]
    return screens.cover_flow(
        [album_cover(album) for album in reversed(before)],
        album_cover(albums[selected]),
        [album_cover(album) for album in after],
    )


def draw(
    state: State,
    library: LibraryLike,
    about: Sequence[str] = ABOUT_LINES,
    pages: Mapping[str, Page] | None = None,
) -> Image.Image:
    """Return the current screen at its native 160x128."""
    screen = state.stack[-1]
    playing = state.playing if state.queue else None
    labels = [Row(label, chevron=screen.name in MENUS) for label in rows(state, library)]
    match screen.name:
        case "home":
            return screens.home(labels, screen.selected, playing, screen.top)
        case "page":
            return (pages or {})[screen.key].draw(playing)
        case "cover_flow":
            return draw_cover_flow(library.albums, screen.selected)
        case "about":
            return screens.about(playing, about)
        case "now_playing":
            track = state.now_playing
            if track is None:
                return screens.list_screen(NOW_PLAYING_TITLE, None, [], 0, 0)
            count = len(state.queue)
            volume = state.volume / VOLUME_STEPS if state.volume_shown else None
            return screens.now_playing(
                track, state.index + 1, count, state.position_s, state.playing, volume=volume
            )
    if screen.name == "album":
        title = library.albums[int(screen.key)].name
    else:
        title = screen.key or TITLES[screen.name]
    return screens.list_screen(title, playing, labels, screen.selected, screen.top)


def render(
    state: State,
    library: LibraryLike,
    about: Sequence[str] = ABOUT_LINES,
    pages: Mapping[str, Page] | None = None,
) -> Image.Image:
    """Return the current screen upscaled 3x to 480x384."""
    return upscale(draw(state, library, about, pages))
