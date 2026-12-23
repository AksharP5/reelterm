<div align="center">

<img src="assets/logo.svg" alt="Reelterm" width="420">

**Record a terminal session once. Film it as often as you like.**

[Quickstart](#quickstart) · [Cuts](docs/cuts.md) · [Takes](docs/takes.md) · [Privacy](docs/privacy.md) · [Performance](docs/performance.md) · [Library](docs/library.md)

<br>

<a href="demo/demo.mp4"><img src="demo/demo.gif" alt="A failing test, a one-character fix in vim, a passing test and a commit. The camera follows the work while the theme and font change twice." width="100%"></a>

</div>

Reelterm records what your terminal prints, with timing, in a small text file. The font, the theme, the camera and the resolution are all decided later, when you render. The video above is [one 10 KB recording](demo/demo.cast) with three looks, and Reelterm drew every frame. The [MP4](demo/demo.mp4) is sharper and has sound.

- **A camera that follows the work.** It moves closer while you type and backs out when a whole screen changes. You don't place keyframes, but [you can](docs/cuts.md#shots).
- **Any look, after the fact.** Six themes, two bundled fonts, any installed font, 720p to 4K, square and vertical.
- **Text as your terminal draws it.** Ligatures, real italics, color emoji and accents, and box drawing without gaps.
- **No dead air.** Pauses longer than a second become a second.
- **Redaction by default.** Common tokens, keys and passwords that show on screen are blocked out of the film from their first letter. Keystrokes are never recorded.
- **Fast.** The 16-second video above renders in [2.8 seconds at 1080p60 and 9 seconds at 4K60](docs/performance.md) on 16 cloud vCPUs. Recording adds about 40 microseconds to a keystroke.

Reelterm is written in [Blood](https://github.com/anomalyco/blood) and runs on Linux.

## Quickstart

You need Linux, [Blood](https://github.com/anomalyco/blood#get-started), Clang and [FFmpeg](https://ffmpeg.org).

```sh
git clone https://github.com/AksharP5/reelterm && cd reelterm
blood pkg fetch
blood build reelterm.main -o reelterm
```

Record something, then type `exit`:

```sh
./reelterm record
```

```
recording to reel.cast; type exit to finish
```

Film it:

```sh
./reelterm render reel.cast
```

```
reel.mp4: 15.9 s at 1920x1080, made in 2.7 s
```

Don't like it? The session is safe in `reel.cast`, so change your mind:

```sh
./reelterm render reel.cast --theme paper --font plex --size 4k --sound
./reelterm render reel.cast -o reel.gif
./reelterm still reel.cast --at 6 -o hero.png
```

## Themes

<table>
<tr>
<td><img src="assets/ember.png" alt=""><br><code>ember</code> (default)</td>
<td><img src="assets/paper.png" alt=""><br><code>paper</code></td>
<td><img src="assets/midnight.png" alt=""><br><code>midnight</code></td>
</tr>
<tr>
<td><img src="assets/moss.png" alt=""><br><code>moss</code></td>
<td><img src="assets/mono.png" alt=""><br><code>mono</code></td>
<td><img src="assets/rose.png" alt=""><br><code>rose</code></td>
</tr>
</table>

All six are the same moment of the same recording. A theme is 21 colors, and [yours can be a file](docs/cuts.md#themes). Programs that print exact RGB colors keep them, so record with 16-color output if you plan to change themes.

## Commands

| Command | What it does |
|---|---|
| `record [FILE]` | Records your shell. `-c 'cargo test'` records one command and passes on its exit status. `--take FILE` performs a [script](docs/takes.md) instead of recording you. |
| `render FILE` | Makes an `.mp4`, `.webm`, `.mov`, `.mkv`, `.gif` or `.y4m`. `-o -` writes raw frames to a pipe. |
| `still FILE` | Saves one moment as a PNG. |
| `play FILE` | Plays the recording in your terminal. |
| `redact FILE` | Writes a copy with the secrets gone from the file itself, [for sharing](docs/privacy.md#sharing-a-recording). |
| `info FILE` | Shows size, length, markers and how many secrets it holds. |
| `themes` | Lists the themes. |

The options you'll reach for, on `render` and `still`:

| Option | What it does |
|---|---|
| `--theme`, `--font`, `--title` | The look. `--font` takes `jetbrains`, `plex`, a font file or an installed family such as `"Fira Code"`. |
| `--size` | `720p`, `1080p`, `1440p`, `4k`, `square`, `vertical` or `WxH`. |
| `--zoom 2` | How close the camera gets. `--zoom 1` keeps it still. |
| `--idle 0.5`, `--speed 1.5` | Shorter pauses, faster playback. |
| `--from`, `--to` | Film a part: seconds into the recording, or a marker. |
| `--redact REGEX` | Hide something of your own, such as a hostname. |
| `--sound` | Typing sounds, matched to the letters that appear. |

`reelterm render --help` lists the rest. When a film needs more than a few flags, keep them in a [cut file](docs/cuts.md).

Recordings are [asciicast](https://docs.asciinema.org/manual/asciicast/v2/) files. Reelterm films anything asciinema recorded, v2 or v3, and asciinema plays anything Reelterm recorded.

## Limitations

- Only tested on Linux x86-64. macOS may work, because Blood and its PTY library support it. Windows won't.
- Emoji come from a color font on your system, such as Noto Color Emoji. Where the only one is in the newer COLR format, they are drawn in one color.
- Scripts that join or reorder letters, such as Arabic and Devanagari, are drawn letter by letter.
- Redaction is pattern matching. It misses secrets that look like ordinary words. [Watch the film before you share it.](docs/privacy.md)
- FFmpeg writes the compressed formats. Without it you get PNG and Y4M.
- Images in the terminal (Sixel, Kitty graphics) are not drawn.
- It doesn't build on Debian 13 yet, because of [a Blood bug](https://github.com/anomalyco/blood/issues/391). Ubuntu 24.04 and Arch Linux work.
- Blood is pre-alpha, so the build is pinned to 0.0.19. A newer `blood` downloads that version by itself.

## How it works

A recording is a list of outputs with times. To film one, Reelterm first plays it through a terminal emulator without drawing, to learn where things change and where you typed. That plans the camera. Then it plays the recording again against a frame clock, paints the cells that changed at the closest zoom the film will need, and resamples each frame from that. The same recording and settings always give the same pixels.

The terminal emulator, PTY, springs, sound and regex engine are Blood's own packages (`vt`, `pty`, `motion`, `audio`, `regex`). Fonts, drawing, camera, redaction and the film itself are in [`src`](src), and [usable as a library](docs/library.md).

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) has the checks to run. The code is [MIT licensed](LICENSE). The bundled fonts, [JetBrains Mono](fonts/JetBrainsMono-OFL.txt) and [IBM Plex Mono](fonts/IBMPlexMono-OFL.txt), are under the SIL Open Font License.
