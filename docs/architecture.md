# Python iPod Classic OS: architecture

Reference: [UI designs](https://www.figma.com/design/AuiJrTFdQvQkiKU37MxMKF/printed-ipod-ui?node-id=0-1) | [iPod reference](https://music.apple.com/us/ipod)

## Shape

Inputs, player and UI all feed the app. The app decides what changed and hands frames to the orchestrator, which feeds the displays.

```mermaid
flowchart LR
    input --> app
    player --> app
    ui --> app
    app --> orch[orchestrator]
    orch --> display[displays]
```

## Folders

```
src/ipod/
  input/         Action, the Input protocol, terminal keyboard
  player/        library (scan mp3s) and playback
  ui/            pure rendering: view data in, 160x128 image out
  app/           state, reducer, render, main loop, pages
  display/       the Display protocol and the orchestrator
  sim/           pygame window: a Display and an Input
music/           example mp3s and playlists/*.m3u
```

Dependencies point one way: `app` may import everything except `sim`; `input`, `player`, `ui` and `display` never import each other; `app.state` and `app.reducer` stay pure; only the entry point `ipod/__main__.py` imports `sim`. import-linter enforces this.

## Decisions

**No database.** At startup, scan the music folder and its subfolders and read tags with `mutagen`. Unreadable files are skipped with a warning. Artists are grouped from tags. Albums are grouped by artist and album tag, with tracks in track-number order; cover art is the embedded front-cover picture. Playlists are the `.m3u` files in `playlists/`; comment lines and missing files are skipped. Missing tags fall back to the filename as title, "Unknown Artist" and "Unknown Album".

**Input is just Actions.** Every source produces the same enum, so new hardware never touches the app.

```python
class Input(Protocol):
    def poll(self) -> Iterable[Action]: ...   # since the last call, never blocks
```

**State is one immutable value, changed by one pure function.**

```python
@dataclass(frozen=True)
class State:
    stack: tuple[Screen, ...]   # navigation stack, top is visible
    queue: tuple[TrackLike, ...]
    index: int
    playing: bool
    position_s: float
    volume: int                 # 0 to 16
    volume_shown: bool          # volume bar instead of the timeline
    pages: tuple[str, ...]      # titles of custom pages

def reduce(state: State, action: Action, library: LibraryLike) -> State: ...
```

Each stack entry keeps its own `selected` and `top`, so going back restores the parent row. The reducer sees the library only through Protocols in `app/state.py`.

| Action | Lists | Now Playing | About | Home | Page |
| --- | --- | --- | --- | --- | --- |
| UP / DOWN | move one row, no wrap; six rows visible | volume up / down | nothing | move | the page |
| SELECT | open the row; a track queues that list, plays it and opens Now Playing | nothing | nothing | open | the page |
| NEXT | as SELECT | next track; after the last one, stop and rewind | nothing | as SELECT | the page |
| BACK | pop | previous track, position 0 | pop | nothing | pop |
| MENU | pop | pop | pop | nothing | pop |
| PLAY_PAUSE | toggle if something is queued | same | same | same | same |

**Playback** is a side effect the app runs after the reducer, through the `Player` protocol (`player/playback.py`). `MixerPlayer` uses `pygame.mixer`; `FakePlayer` has time that moves only through `advance(seconds)`, so tests need no audio device. A finished track is polled with `poll_track_ended()` and the app moves to the next one.

## Main loop

`run(app, *inputs)` calls `app.tick(actions)` every 50 ms. Each tick:

1. copies `player.position()` into the state;
2. reduces each Action and runs its playback side effect (on a custom page, UP, DOWN, SELECT and NEXT go to the page instead);
3. moves to the next track if the current one ended;
4. hides the volume bar 2 s after the last change;
5. calls `orchestrator.update(key, draw)`.

## Orchestrator

```python
class Display(Protocol):
    def show(self, frame: Image) -> None: ...   # 160x128, mode "1"; return quickly

class Orchestrator:
    def __init__(self, *displays: Display) -> None: ...
    def update(self, key: Hashable, draw: Callable[[], Image]) -> None: ...
```

The key is the state with the position cut to whole seconds, plus the current page's `key()`. `draw` runs only when the key changes, and displays are called only when the pixels change. There are no threads or timers: a slow display brings its own.

## Window

`sim/window.py` is both a Display and an Input. `show()` stores the newest frame; `poll()` reads key events, scales and draws that frame, and raises `WindowClosed` when the window closes. All pygame display calls happen in `poll()` on the main thread. `--fullscreen` uses the largest whole scale that fits and centers it on black.

## Custom pages

```python
class Page:
    title: str                                    # Home row
    def draw(self, playing: bool | None) -> Image # the whole 160x128 screen
    def handle(self, action: Action) -> None      # UP, DOWN, SELECT, NEXT
    def key(self) -> Hashable                     # change it to be redrawn
```

Pages are passed as `App(..., pages=[...])`. Their titles live in `State.pages`, so the reducer stays pure.

## UI engine

Each screen is a function from view data to an image. Screens are 160x128 and displays upscale with nearest neighbour.

Components are one function each in `ui/components.py`, mirroring the Figma component set:

```
header(title, playing)          # 160x20; playing: True play, False pause, None no icon
menu_row(text, selected, *, width=160, chevron=False, value=None)   # width x 18
scrollbar(position, total, shown)       # 4x108
track_details(track, number, count)     # 160x76
timeline(position_s, length_s)          # 160x32
volume_bar(volume)                      # 160x32, 0 to 1; not in the Figma set
```

Screens in `ui/screens.py`: `home`, `list_screen`, `now_playing`, `about`, `cover_flow`.

Drawing rules:

- Text uses ChiKareGo2 at size 16, where one font pixel is one screen pixel, with antialiasing off.
- Ink and the selected row are black (white text on a selected row). The scrollbar track is a checkerboard so the black thumb stays visible.
- Text too wide for its box ends in "...".
- All sizes and offsets are constants in `ui/theme.py`.

Cover Flow has no header or text. `ui/covers.py` turns art into a 76 px greyscale cover, draws a placeholder pattern when there is none, and slants the side covers. The screen composes them in greyscale and dithers once.

`app/render.py` maps a `State` to a screen: `draw()` returns 160x128 and `render()` the 3x upscale used by the snapshot tests. Snapshot tests compare pixels exactly with `tests/ui/snapshots/*.png`; `tests/ui/test_frames.py` rebuilds each Figma frame from a `State` and a small fake library.
