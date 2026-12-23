<div align="center">

<img src="assets/logo.svg" alt="Reelterm" width="420">

**Record a terminal session once. Film it as often as you like.**

[Quickstart](#quickstart) · [Cuts](docs/cuts.md) · [Takes](docs/takes.md) · [Privacy](docs/privacy.md) · [Performance](docs/performance.md) · [Library](docs/library.md)

<br>

<a href="demo/demo.mp4"><img src="demo/demo.gif" alt="A failing test, a one-character fix in vim, a passing test and a commit. The camera follows the work while the theme and font change twice." width="100%"></a>

</div>

Reelterm records what your terminal prints, with timing, in a small text file. The font, the theme, the camera and the resolution are all decided later, when you render. The video above is [one 10 KB recording](demo/demo.cast) with three looks, and Reelterm drew every frame. The [MP4](demo/demo.mp4) is sharper and has sound.

- **A camera that follows the work.** It moves closer while you type, backs out when a whole screen changes, and holds still while there is something to read. You don't place keyframes, but [you can](docs/cuts.md#shots).
- **Any look, after the fact.** Six themes, two bundled fonts, any installed font, 720p to 4K, square and vertical.
- **Text as your terminal draws it.** Ligatures, real italics, color emoji and accents, box drawing without gaps, and images and animations sent as Kitty graphics or Sixel. Arabic, Hebrew, Khmer, Burmese, Tibetan and the scripts of India and Sri Lanka come out joined, stacked and in the right order, even if your terminal garbles them.
- **No dead air.** Pauses longer than a second become a second.
- **Redaction by default.** Common tokens, keys and passwords that show on screen are blocked out of the film from their first letter. Keystrokes are never recorded.
- **Fast.** A 16-second film like the one above renders in [3.4 seconds at 1080p60 and 10 seconds at 4K60](docs/performance.md) on 16 cloud vCPUs. Recording adds about 50 microseconds to a keystroke.

Reelterm runs on Linux, macOS and Windows, and is written in [Blood](https://github.com/anomalyco/blood).

## Install

On Linux and macOS:

```sh
curl -fsSL https://raw.githubusercontent.com/AksharP5/reelterm/main/install.sh | sh
```

On Windows, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/AksharP5/reelterm/main/install.ps1 | iex
```

Either one installs a single file, into `~/.local/bin` or `%LOCALAPPDATA%\Programs\reelterm`. You'll also want [FFmpeg](https://ffmpeg.org), which writes the video files: `apt install ffmpeg`, `brew install ffmpeg` or `winget install ffmpeg`.

It needs Windows 10 (1809) or newer, macOS 15 on Apple silicon or Intel, or Linux with glibc 2.34 or newer (Ubuntu 22.04, Debian 12, Fedora 35).

For tab completion in bash, add `eval "$(reelterm --completions bash)"` to your `~/.bashrc`. `zsh` and `fish` work too.

### From source

You need [Blood](https://github.com/anomalyco/blood#get-started) and Clang 18 or newer.

```sh
git clone https://github.com/AksharP5/reelterm && cd reelterm
blood pkg fetch
blood build reelterm.main -o reelterm
```

Blood itself doesn't run on Windows or Intel Macs yet. [`tools/package`](tools/package) explains how to build for them.

## Quickstart

Name the film you want, do something in the shell it gives you, and type `exit`:

```sh
reelterm record demo.mp4
```

```
recording to demo.cast; type exit to finish
saved demo.cast
demo.mp4: 15.9 s at 1920x1080, made in 3.4 s
```

Don't like it? The session is safe in `demo.cast`, so change your mind:

```sh
reelterm render demo.cast --theme paper --font plex --size 4k --sound
reelterm render demo.cast -o demo.gif
reelterm still demo.cast --at 6 -o hero.png
```

For a demo that keeps up with your product, write a [take](docs/takes.md) and let Reelterm type it, on your machine or in CI:

```sh
reelterm record demo.mp4 --take demo.take
```

### With a coding agent

An agent can run any program, watch it, and film what it did. Each call to `reelterm live` presses some keys in the same session and prints the screen, so the next call can depend on what is there:

```console
$ reelterm live demo.cast 'shell lazygit'
$ reelterm live demo.cast 'key down' 'key space' 'mark staged'
$ reelterm live demo.cast --end
$ reelterm render demo.cast -o demo.mp4 --json
```

Every command works without a terminal, and answers in JSON with `--json`. An agent can check the film too: `reelterm screen` prints a moment as text, and `reelterm still --sheet 12` puts the whole film in one picture. Teach yours with the [skill](skills/reelterm/SKILL.md), or tell it to run `reelterm guide`:

```sh
npx skills add AksharP5/reelterm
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

All six are the same moment of the same recording. A theme is 21 colors, and [yours can be a file](docs/cuts.md#themes). Programs that print exact RGB colors keep them, except where the theme would make text hard to read. Record with 16-color output if you want everything to change with the theme.

## Commands

| Command | What it does |
|---|---|
| `record [FILE]` | Records your shell (PowerShell on Windows). With a film's name, films it too. `-c 'cargo test'` records one command, run by `sh` or on Windows by `cmd`, and passes on its exit status, with or without a terminal. `--take FILE` performs a [script](docs/takes.md) instead of recording you. |
| `live FILE [LINE...]` | Performs lines of a [take](docs/takes.md#one-call-at-a-time) in a session that stays open between calls, and prints the screen after each. |
| `render FILE` | Makes an `.mp4`, `.webm`, `.mov`, `.mkv`, `.gif` or `.y4m`. `-o -` writes raw frames to a pipe. |
| `still FILE` | Saves one moment as a PNG, or several in one with `--sheet 12`. |
| `screen FILE` | Prints what one moment shows, as text. |
| `play FILE` | Plays the recording in your terminal. Space pauses, `q` stops. |
| `redact FILE` | Writes a copy with the secrets gone from the file itself, [for sharing](docs/privacy.md#sharing-a-recording). |
| `info FILE` | Shows size, length, markers and how many secrets it holds. |
| `themes` | Lists the themes. |
| `guide [takes\|cuts]` | Explains Reelterm to a script writer or an agent. |

The options you'll reach for, on `render` and `still`:

| Option | What it does |
|---|---|
| `--theme`, `--font`, `--title` | The look. `--font` takes `jetbrains`, `plex`, a font file or an installed family such as `"Fira Code"`. |
| `--size` | `720p`, `1080p`, `1440p`, `4k`, `square`, `vertical` or `WxH`. |
| `--zoom 2` | How close the camera gets. `--zoom 1` keeps it still, as a GIF does unless you say otherwise: moving makes one many times larger. |
| `--idle 0.5`, `--speed 1.5` | Shorter pauses, faster playback. |
| `--from`, `--to` | Film a part: seconds into the recording, or a marker. |
| `--redact REGEX` | Hide something of your own, such as a hostname. |
| `--sound` | Typing sounds, matched to the letters that appear. |

`reelterm render --help` lists the rest. When a film needs more than a few flags, keep them in a [cut file](docs/cuts.md).

Recordings are [asciicast](https://docs.asciinema.org/manual/asciicast/v2/) files. Reelterm films anything asciinema recorded, v2 or v3, and asciinema plays anything Reelterm recorded.

## Limitations

- Emoji, Chinese, Japanese, Korean and other scripts come from your system's fonts. A bare Linux server has none of them, so install `fonts-noto-color-emoji` and `fonts-noto-cjk` there. Reelterm names the characters that no font has.
- Windows removes images from a program's output before Reelterm can record them. Recordings with images made on Linux or macOS film normally there.
- Tibetan needs a font such as Noto Serif Tibetan on a Mac. Those that macOS comes with stack letters by rules Reelterm doesn't read.
- Redaction is pattern matching. It misses secrets that look like ordinary words. [Watch the film before you share it.](docs/privacy.md)
- FFmpeg writes the compressed formats. Without it you get PNG and Y4M. If yours has no H.264 encoder, as on Fedora, an `.mp4` holds AV1.
- Building from source on Debian 13 fails, because of [a Blood bug](https://github.com/anomalyco/blood/issues/391). The installed binary works there.
- Blood is pre-alpha, so the build is pinned to 0.0.19. A newer `blood` downloads that version by itself.

## How it works

A recording is a list of outputs with times. To film one, Reelterm first plays it through a terminal emulator without drawing, to learn where things change and where you typed. That plans the camera. Then it plays the recording again against a frame clock, paints the cells that changed at the closest zoom the film will need, and resamples each frame from that. The same recording and settings always give the same pixels.

The terminal emulator, PTY, springs, sound and regex engine are Blood's own packages (`vt`, `pty`, `motion`, `audio`, `regex`). Fonts, drawing, camera, redaction and the film itself are in [`src`](src), and [usable as a library](docs/library.md).

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) has the checks to run. The code is [MIT licensed](LICENSE). The bundled fonts, [JetBrains Mono](fonts/JetBrainsMono-OFL.txt) and [IBM Plex Mono](fonts/IBMPlexMono-OFL.txt), are under the SIL Open Font License.
