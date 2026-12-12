import logging
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

from mutagen import MutagenError
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3, ID3NoHeaderError, PictureType
from mutagen.mp3 import EasyMP3

log = logging.getLogger(__name__)

UNKNOWN_ARTIST = "Unknown Artist"
UNKNOWN_ALBUM = "Unknown Album"


@dataclass(frozen=True)
class Track:
    path: Path
    title: str
    artist: str
    album: str
    length_s: float
    number: int = 0
    art: bytes | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Playlist:
    name: str
    tracks: tuple[Track, ...]


@dataclass(frozen=True)
class Album:
    name: str
    artist: str
    tracks: tuple[Track, ...]

    @property
    def art(self) -> bytes | None:
        return next((track.art for track in self.tracks if track.art), None)


@dataclass(frozen=True)
class Library:
    songs: tuple[Track, ...]
    artists: Mapping[str, tuple[Track, ...]]
    playlists: tuple[Playlist, ...]
    albums: tuple[Album, ...] = ()


def _tag(tags: object, key: str) -> str:
    if not isinstance(tags, EasyID3) or key not in tags:
        return ""
    return str(tags[key][0]).strip()


def _number(tags: object) -> int:
    number = _tag(tags, "tracknumber").split("/")[0]
    return int(number) if number.isdecimal() else 0


def read_art(path: Path) -> bytes | None:
    try:
        pictures = ID3(path).getall("APIC")
    except ID3NoHeaderError:
        return None
    front = [picture for picture in pictures if picture.type == PictureType.COVER_FRONT]
    return next((bytes(picture.data) for picture in front or pictures), None)


def read_track(path: Path) -> Track:
    audio = EasyMP3(path)
    tags = audio.tags
    return Track(
        path=path.resolve(),
        title=_tag(tags, "title") or path.stem,
        artist=_tag(tags, "artist") or UNKNOWN_ARTIST,
        album=_tag(tags, "album") or UNKNOWN_ALBUM,
        length_s=float(audio.info.length) if audio.info else 0.0,
        number=_number(tags),
        art=read_art(path),
    )


def read_playlist(path: Path, tracks: Mapping[Path, Track]) -> Playlist:
    entries = []
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        track = tracks.get((path.parent / entry).resolve())
        if track is not None:
            entries.append(track)
    return Playlist(name=path.stem, tracks=tuple(entries))


def group_albums(songs: tuple[Track, ...]) -> tuple[Album, ...]:
    albums: dict[tuple[str, str], list[Track]] = {}
    for track in songs:
        albums.setdefault((track.artist, track.album), []).append(track)
    keys = sorted(albums, key=lambda key: (key[0].casefold(), key[1].casefold()))
    return tuple(
        Album(
            name=name,
            artist=artist,
            tracks=tuple(sorted(albums[artist, name], key=lambda track: track.number)),
        )
        for artist, name in keys
    )


def share_art(track: Track, pool: dict[bytes, bytes]) -> Track:
    if track.art is None:
        return track
    return replace(track, art=pool.setdefault(track.art, track.art))


def read_tracks(audio_dir: Path) -> list[Track]:
    """Read every mp3 below the folder, skipping files that cannot be read."""
    tracks = []
    for path in audio_dir.rglob("*.mp3", case_sensitive=False):
        try:
            tracks.append(read_track(path))
        except (MutagenError, OSError) as error:
            log.warning("skipping %s: %s", path, error)
    return tracks


def load_library(audio_dir: Path) -> Library:
    pool: dict[bytes, bytes] = {}
    songs = sorted(
        (share_art(track, pool) for track in read_tracks(audio_dir)),
        key=lambda track: (track.title.casefold(), track.path),
    )
    artists: dict[str, list[Track]] = {}
    for track in songs:
        artists.setdefault(track.artist, []).append(track)
    by_path = {track.path: track for track in songs}
    playlists = [
        read_playlist(path, by_path) for path in sorted((audio_dir / "playlists").glob("*.m3u"))
    ]
    return Library(
        songs=tuple(songs),
        artists={name: tuple(artists[name]) for name in sorted(artists, key=str.casefold)},
        playlists=tuple(playlists),
        albums=group_albums(tuple(songs)),
    )
