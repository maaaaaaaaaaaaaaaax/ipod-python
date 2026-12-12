from collections.abc import Sequence

from ipod.player.library import Track


class FakePlayer:
    def __init__(self) -> None:
        self._tracks: tuple[Track, ...] = ()
        self._index = 0
        self._position = 0.0
        self._playing = False
        self._ended = False
        self.volume = 1.0

    def play(self, tracks: Sequence[Track], index: int = 0) -> None:
        self._tracks = tuple(tracks)
        self._start(index)

    def pause(self) -> None:
        self._playing = False

    def resume(self) -> None:
        track = self.current()
        self._playing = track is not None and self._position < track.length_s

    def set_volume(self, volume: float) -> None:
        self.volume = volume

    def next(self) -> None:
        self._start(self._index + 1)

    def previous(self) -> None:
        self._start(max(self._index - 1, 0))

    def position(self) -> float:
        return self._position

    def current(self) -> Track | None:
        if 0 <= self._index < len(self._tracks):
            return self._tracks[self._index]
        return None

    def poll_track_ended(self) -> bool:
        ended, self._ended = self._ended, False
        return ended

    def advance(self, seconds: float) -> None:
        track = self.current()
        if not self._playing or track is None:
            return
        self._position = min(self._position + seconds, track.length_s)
        if self._position >= track.length_s:
            self._playing = False
            self._ended = True

    def _start(self, index: int) -> None:
        self._index = index
        self._position = 0.0
        self._ended = False
        self._playing = self.current() is not None
