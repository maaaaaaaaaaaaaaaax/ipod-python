---
name: screen-design
description: Use when designing or building a new screen, page or UI component for this iPod interface, or changing how an existing one looks.
---

# Screen and component design

## The screen

- 160x128 pixels, 1-bit: black (`theme.BLACK` = 0) and white (`theme.WHITE` = 255). No grey, no colour, no antialiasing.
- Draw at this size. Displays upscale; never draw on an upscaled image.
- Font: ChiKareGo2 at size 16 only. Draw text with `ui.canvas.draw_text(draw, (x, y, width), text, fill, align)`; it truncates with "...". Get `draw` from `ui.canvas.drawer(image)`.
- Header: top 20 px (title, play state, battery, 2 px rule). Content: the 108 px below.
- Lists: six rows of 18 px. Text starts 7 px from the left. The selected row is white on black.
- Icons are tuples of `#` and `.` strings in `ui/icons.py`, placed with `icons.stamp`.
- Photos or gradients: compose in mode "L" and call `.convert("1")` once, at the end (see `screens.cover_flow`).
- Keep the iPod look: one idea per screen, centered or left-aligned text, generous white space. No borders around content, no tiny text, nothing that needs colour.

## Reuse first

| Need | Use |
| --- | --- |
| title bar | `components.header(title, playing)` |
| menu or list row | `components.menu_row(text, selected, chevron=..., value=...)` |
| whole list | `screens.list_screen(title, playing, rows, selected, top)` |
| scroll position | `components.scrollbar(position, total, shown)` |
| progress | `components.timeline(position_s, length_s)`, `components.volume_bar(volume)` |
| empty canvas | `canvas.new_canvas(width, height)` |

## Rules for code

- A component is a pure function: arguments in, a new image out. No state, no clock, no files, no imports from `app`, `input`, `player` or `display`.
- A screen composes components from prepared data. State and time live in a `Page`.
- Sizes and offsets are named constants: in `ui/theme.py` for core components, at the top of your module for your own.
- Core screen or your own? Your own screen is a `Page` in your own module. Change `ui/` and `app/` only to improve the iPod itself.

## Steps

1. Sketch it: list the elements with x, y, width and height. They must fit 160x128.
2. Write new components as pure functions.
3. Write a `Page`: `title`, `draw(playing)`, and if needed `handle(action)` (UP, DOWN, SELECT, NEXT) and `key()`. BACK and MENU always leave the page. If `draw` depends on anything that changes, `key()` must change with it, or the screen will not update.
4. Register it: `App(library, player, orchestrator, pages=[MyPage()])`.
5. Save a frame and look at it:
   `frame.resize((480, 384), resample=0).save("frame.png")`
6. Add a snapshot test, look at the new PNG, then run `just check`.

## Worked example: a clock

```python
from datetime import datetime
from pathlib import Path

from PIL import Image

from ipod import Action, App, Orchestrator, Page, load_library, run
from ipod.player.mixer import MixerPlayer
from ipod.sim.window import Window, WindowClosed
from ipod.ui.canvas import draw_text, drawer, new_canvas
from ipod.ui.components import header
from ipod.ui.theme import BLACK, WIDTH

BADGE_HEIGHT = 30
BADGE_INSET = 40
BADGE_Y = 56


def badge(text: str, inverted: bool) -> Image.Image:
    """The new component: centered text in a rounded box."""
    image = new_canvas(WIDTH, BADGE_HEIGHT)
    draw = drawer(image)
    box = (BADGE_INSET, 0, WIDTH - BADGE_INSET - 1, BADGE_HEIGHT - 1)
    ink = 255 - BLACK if inverted else BLACK
    draw.rounded_rectangle(box, 6, fill=BLACK if inverted else None, outline=BLACK)
    draw_text(draw, (0, 6, WIDTH), text, ink, "center")
    return image


class Clock(Page):
    title = "Clock"

    def __init__(self) -> None:
        self.inverted = False

    def now(self) -> str:
        return datetime.now().strftime("%H:%M")

    def draw(self, playing: bool | None) -> Image.Image:
        image = new_canvas()
        image.paste(header(self.title, playing), (0, 0))
        image.paste(badge(self.now(), self.inverted), (0, BADGE_Y))
        return image

    def handle(self, action: Action) -> None:
        if action is Action.SELECT:
            self.inverted = not self.inverted

    def key(self) -> tuple[str, bool]:
        return self.now(), self.inverted


if __name__ == "__main__":
    window = Window()
    library = load_library(Path("music"))
    app = App(library, MixerPlayer(), Orchestrator(window), pages=[Clock()])
    try:
        run(app, window)
    except (KeyboardInterrupt, WindowClosed):
        window.close()
```

## Snapshot test

```python
def test_clock(assert_snapshot):
    clock = Clock()
    clock.now = lambda: "12:34"
    assert_snapshot(clock.draw(None), "clock")
```

Put it in `tests/ui/`, where the `assert_snapshot` fixture lives. Create the PNG once with `UPDATE_SNAPSHOTS=1 uv run pytest tests/ui -k clock` and open it before keeping it.

## Done when

- You looked at the frame and it reads well at 160x128.
- Long text, empty data and both ends of any scrolling or progress are handled.
- The screen redraws when its data changes.
- `just check` is green.
