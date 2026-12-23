# Takes

A take is a script that Reelterm performs in a real terminal. The programs are real and so is everything they print. Only the typist isn't. Use one when a demo has to be recorded again every time the product changes.

```
# hello.take
size 80x20
run ls
wait 1
type git st
key tab
key enter
mark status
wait 1
```

```sh
reelterm record hello.mp4 --take hello.take
```

That keeps the recording in `hello.cast` and films it. To set the look, add `--cut hello.toml` with a [cut](cuts.md).

The typing has a human rhythm, and the same take always has the same one.

| Line | What it does |
|---|---|
| `size 90x26` | The terminal. Comes before anything runs. |
| `shell bash --norc` | What to run in it. The default is `bash` without your settings, or PowerShell on Windows. |
| `env NAME=value` | Adds a variable. |
| `run cargo test` | Types a line and presses enter. |
| `type git st` | Types without pressing enter. |
| `key tab` | Presses a key: `enter`, `tab`, `esc`, `up`, `pagedown`, `ctrl-c`, `alt-b`, or any character. `key down 3` repeats it. |
| `key down until > api` | Presses a key until this pattern is in a line on screen, for a list whose order you don't know. It doesn't press if the pattern is already there, and fails if pressing changes nothing. |
| `wait 1.5` | Waits, in seconds. |
| `until 12 passed` | Waits until this pattern, a regular expression, is in a line of the screen that changed since the last key. If it doesn't come within 60 seconds, the take fails and prints the screen. |
| `patience 300` | Lets each `until` from here on wait this many seconds. |
| `mark fixed` | Names this moment, for [cuts](cuts.md) and `--from`. |
| `pace 1.4` | Types this much faster from here on. |

A take can end with the program quitting. The film then closes on the last thing the program showed, not on the empty screen it leaves or on a shell being told `exit`.

Use `until` after anything that takes time, and `wait` for how long the viewer needs to read it. A take that waits for output doesn't break on a slower machine.

A take starts with only `PATH`, `HOME`, `LANG` and terminal variables from your environment (on Windows, also the ones programs need to find the system), so your prompt, aliases and tokens stay out of it. Commands still run as you, on your machine, so read a take before you perform someone else's.

[`demo/demo.take`](../demo/demo.take) is the one behind the README's video.

## One call at a time

A take is written before its session runs. To see the screen first and then decide what to press, perform the session in calls. Each one takes any number of lines from the table, waits for the program to finish drawing, and prints the screen:

```sh
reelterm live demo.cast 'size 100x24' 'shell lazygit'
reelterm live demo.cast 'key enter' 'key down'
reelterm live demo.cast 'key space' 'mark staged'
reelterm live demo.cast --end
```

The first call opens the session, and only it can have `size`, `shell` and `env`. With no lines, a call prints the screen as it is now. The time between calls becomes one long pause, which filming shortens like any other.

A pattern that doesn't come fails the call, not the session. The session ends when its program exits, with `--end`, or after half an hour without a call. Then `demo.cast` is an ordinary recording. It already is while the session is open, so `reelterm still demo.cast` shows you the screen in color.

`--json` answers `recording`, `open`, `status` (how the program exited, once it has) and `screen`, which holds what [`reelterm screen --json`](../README.md#commands) prints.

## In CI

A take needs no terminal, so a workflow can film your demo on every release:

```yaml
- run: sudo apt-get update && sudo apt-get install --yes ffmpeg
- run: curl -fsSL https://raw.githubusercontent.com/AksharP5/reelterm/main/install.sh | sh
- run: ~/.local/bin/reelterm record demo.mp4 --take demo.take --force
```
