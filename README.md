# Python iPod Classic OS

The iPod Classic menu system and Cover Flow, rebuilt in Python: 160x128 pixels, 1-bit, running on your desktop or a Raspberry Pi.

It is a **building box**, not a finished product. The core gives you the interface, the library and playback. You plug in your own buttons, your own screen and your own screens.

| Block | What it is | Swap or extend it with |
| --- | --- | --- |
| Input | anything with `poll()` returning actions | GPIO buttons, a rotary encoder, a remote |
| Display | anything with `show(frame)` | an SPI LCD, e-ink, a printer, a web page |
| Page | your own screen with its own Home row | a clock, a game, a weather view |
| Components | plain functions returning images | your own widgets |

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/).

```sh
uv sync
just run
```

```sh
just run --music ~/Music   # your own mp3s, subfolders included
just run --scale 5         # bigger window
just run --fullscreen      # fill the screen
```

## Controls

| Key | Menus | Now Playing |
| --- | --- | --- |
| Up / Down | scroll | volume |
| Enter | select | |
| Right | select | next track |
| Left | back | previous track |
| Esc | back | back to the menu |
| Space | play / pause | play / pause |

## Your music

Point `--music` at a folder of mp3s. Title, artist, album, track number and embedded cover art are read from the tags. There is no database; the library is built in memory at startup.

Playlists are `.m3u` files in a `playlists/` folder inside the music folder, with paths relative to the playlist file.

`music/` holds four short example tracks made for this project.

## Raspberry Pi

Meant to run on a Pi Zero 2 W with an HDMI screen and a keyboard. **It has not been tested on a Pi Zero yet.**

```sh
uv sync
just run --fullscreen
```

- The Pi Zero has no headphone jack: use HDMI, a USB sound card or an I2S DAC. Without any audio device, run with `SDL_AUDIODRIVER=dummy`.
- Without a desktop, if pygame from PyPI cannot open the screen, use the Raspberry Pi OS build instead:

  ```sh
  sudo apt install python3-pygame python3-pil python3-mutagen
  uv venv --system-site-packages --python /usr/bin/python3
  uv pip install --no-deps -e .
  uv run --no-sync python -m ipod --fullscreen
  ```

  This needs Raspberry Pi OS Trixie or newer (Python 3.13).

## How it works

```mermaid
flowchart LR
    input[Input: poll] -- Actions --> app
    library[library] --> app
    app <--> player
    app -- state --> ui[ui: draw 160x128]
    ui --> orch[Orchestrator]
    orch -- show --> display[Display]
```

The main loop runs 20 times a second:

1. It asks every input for Actions.
2. A pure function, `reduce(state, action, library)`, returns the next state.
3. The app tells the player what changed.
4. The orchestrator draws a new frame if the state changed, and hands it to every display.

More in [docs/core.md](docs/core.md) and [docs/architecture.md](docs/architecture.md).

## Build on it

### Buttons

```python
from gpiozero import Button

from ipod import Action


class Buttons:
    def __init__(self, pins: dict[int, Action]) -> None:
        self._pressed: list[Action] = []
        self._buttons = []
        for pin, action in pins.items():
            button = Button(pin)
            button.when_pressed = lambda action=action: self._pressed.append(action)
            self._buttons.append(button)

    def poll(self) -> list[Action]:
        pressed, self._pressed = self._pressed, []
        return pressed
```

The actions are `UP`, `DOWN`, `SELECT`, `NEXT`, `BACK`, `MENU` and `PLAY_PAUSE`. `ipod.input.keyboard.KeyboardInput` reads a terminal, for setups without a window.

### A display

```python
class Png:
    def show(self, frame):  # 160x128, mode "1"
        frame.resize((480, 384), resample=0).save("screen.png")
```

`show()` must return quickly. Slow hardware such as e-ink should hand the frame to its own thread.

### Put it together

```python
from pathlib import Path

from ipod import Action, App, Orchestrator, load_library, run
from ipod.player.mixer import MixerPlayer

app = App(load_library(Path("music")), MixerPlayer(), Orchestrator(Png()))
run(app, Buttons({5: Action.UP, 6: Action.DOWN, 13: Action.SELECT, 19: Action.MENU}))
```

`Orchestrator` takes any number of displays and `run` any number of inputs. The `gpiozero` example needs `uv add gpiozero`.

### Your own pages and components

Subclass `ipod.Page` and pass it as `App(..., pages=[MyPage()])`. It gets a row on the Home screen.

With a coding agent such as Claude Code, ask for the screen you want: the [screen-design skill](.claude/skills/screen-design/SKILL.md) teaches it the pixel rules, the components and the steps. It reads fine as a guide for humans too.

## Development

```sh
just check   # ruff format, ruff lint, ty, import-linter, pytest
just fix     # apply formatting and lint fixes
```

Snapshot tests compare screens pixel by pixel. Regenerate them only for an intended design change: `UPDATE_SNAPSHOTS=1 uv run pytest tests/ui`.

## Credits and license

- Code and example music: [MIT](LICENSE).
- Font: **ChiKareGo2** by Giles Booth, via [BitFontMaker2](https://www.pentacom.jp/pentacom/bitfontmaker2/gallery/?id=3780), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Used unmodified.
- Designs: [UI in Figma](https://www.figma.com/design/AuiJrTFdQvQkiKU37MxMKF/printed-ipod-ui?node-id=0-1), after the [iPod Classic](https://music.apple.com/us/ipod).

This is an independent art project, not affiliated with or endorsed by Apple. iPod is a trademark of Apple Inc.
