# Python iPod Classic OS: core

An art project: the iPod Classic (1st to 4th gen) menu system and Cover Flow in Python, built as a core package to extend. It draws 160x128 one-bit frames and runs on a desktop or a Raspberry Pi.

## How it works

- MP3 files live on the device. No database: the library is built in memory from the files and their tags.
- Inputs produce Actions. The included ones are a window and a terminal keyboard.
- Displays receive finished frames. The included one is a pygame window.
- A frame is drawn only when something on screen changes. While a track plays that is once a second.

## Controls

| Action | Keys | Menus | Now Playing |
| --- | --- | --- | --- |
| UP / DOWN | Up / Down | scroll list | volume |
| SELECT | Enter | open | nothing |
| NEXT | Right | open | next track |
| BACK | Left | back | previous track |
| MENU | Esc | back | back |
| PLAY_PAUSE | Space | play / pause | play / pause |

## Screens

Home, Songs, Playlists, Artists, Cover Flow, Album, Settings (About), Now Playing, plus your own pages.

## Rules

- Keep it simple. This is an art project and a building box, not a product.
- New hardware is a new Input or Display, not a change to the core.
- Python, `uv`, `ruff`, `ty`, `just`. Everything is checked with `just check`.

## References

- UI designs: https://www.figma.com/design/AuiJrTFdQvQkiKU37MxMKF/printed-ipod-ui?node-id=0-1
- iPod reference: https://music.apple.com/us/ipod
