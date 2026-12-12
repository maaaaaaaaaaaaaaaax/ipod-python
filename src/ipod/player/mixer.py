from collections.abc import Sequence

from pygame import mixer

from ipod.player.library import Track


class MixerPlayer:
    def __init__(self) -> None:
        mixer.init()
        self._tracks: tuple[Track, ...] = ()
        self._index = 0
        self._active = False
        self._paused = False
        self._volume = 1.0

    def play(self, tracks: Sequence[Track], index: int = 0) -> None:
        self._tracks = tuple(tracks)
        self._start(index)

    def pause(self) -> None:
        if self._active and not self._paused:
            mixer.music.pause()
            self._paused = True

    def resume(self) -> None:
        if self._active and self._paused:
            mixer.music.unpause()
            self._paused = False

    def set_volume(self, volume: float) -> None:
        self._volume = volume
        mixer.music.set_volume(volume)

    def next(self) -> None:
        self._start(self._index + 1)

    def previous(self) -> None:
        self._start(max(self._index - 1, 0))

    def position(self) -> float:
        track = self.current()
        if track is None:
            return 0.0
        if self._finished():
            return track.length_s
        return max(mixer.music.get_pos(), 0) / 1000

    def current(self) -> Track | None:
        if 0 <= self._index < len(self._tracks):
            return self._tracks[self._index]
        return None

    def poll_track_ended(self) -> bool:
        if self._active and self._finished():
            self._active = False
            return True
        return False

    def _finished(self) -> bool:
        return not self._active or (not self._paused and not mixer.music.get_busy())

    def _start(self, index: int) -> None:
        self._index = index
        self._paused = False
        track = self.current()
        if track is None:
            mixer.music.stop()
            self._active = False
            return
        mixer.music.load(track.path)
        mixer.music.play()
        mixer.music.set_volume(self._volume)
        self._active = True
