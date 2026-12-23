---
name: reelterm
description: Film the terminal with Reelterm. Use to make a demo video, GIF or screenshot of a command-line program for a README, pull request or release, to re-record a demo that is out of date, or to restyle or redact an asciinema recording.
---

# Reelterm for agents

`reelterm` records what a terminal prints into a `.cast` file, then films that file as often as you like. The recording is the only slow part to get right. Theme, font, size, camera and pauses are all chosen when you render, so change those by rendering again, not by recording again.

Every command works without a terminal. Add `--json` for one JSON object on standard output; on failure it is `{"error": "..."}` and the exit status is not 0.

## 1. Get a recording

**A command that ends by itself:**

```sh
reelterm record tests.cast -c 'cargo test' --grid 90x26 --force --json
```

`sh` runs the command, or on Windows `cmd`. For PowerShell, name it: `-c 'powershell -Command Get-ChildItem'`. `status` in the answer, and the exit status, are the command's own. Nobody is at the keys, so a command that waits for one never ends. The film shows only what the command prints; to show it being typed, `run` it in a take.

**A program you have to look at first** (a TUI, a prompt, anything whose screen you can't predict): open a session and drive it. Each call does its lines, waits for the screen to come to rest, and prints it.

```sh
reelterm live demo.cast 'size 90x26' 'shell lazygit'   # opens the session
reelterm live demo.cast 'key enter' 'key down'         # goes on in it
reelterm live demo.cast 'key space' 'mark staged'
reelterm live demo.cast --end                          # or the program exits by itself
```

The lines are those of a take: `run`, `type`, `key`, `until`, `wait`, `mark`. A failed `until` leaves the session open, so look at the screen in the error and go on. Text doesn't show a selection made only of color; `reelterm still demo.cast -o now.png` does, during the session too. Your thinking time between calls is one pause, cut to a second in the film. Mistakes do stay in the film, so once you know the way, start over with `--force` and go straight there.

**A session you can write down** (typing in a shell, or anything to film again when the product changes): write a take, the same lines in a file.

```
# demo.take
size 90x26
run cargo test
until test result: ok
mark passed
wait 1.5
```

```sh
reelterm record demo.cast --take demo.take --force --json
```

After every command, put `until` and a pattern from the end of its output, then `wait` for as long as a viewer needs to read it. (Filming cuts every pause to one second, unless you render with a larger `--idle`.) If the pattern doesn't come, the error shows what was on the screen instead. For a list whose order you can't know, `key j until > api` presses until it's there. `reelterm guide takes` has every line.

If the film shows `git status`, keep the recording outside that repository.

Some programs, `git log` among them, open a pager and wait there: turn it off with `env GIT_PAGER=cat` at the top, or leave it with `key q`.

Give the film setup of its own: put it before a `mark start`, end it with `run clear`, and render with `--from start`.

**Done when** `reelterm screen demo.cast --at MARK` prints the text you expect at the end and at every marker.

## 2. Film it

```sh
reelterm render demo.cast -o demo.mp4 --json
```

- For a README on GitHub: `-o demo.gif`, and keep the session under 20 seconds. In a GIF the camera stays still unless you pass `--zoom 1.6`, because every move makes the file many times larger. Shots in a cut do the same.
- For a social post: `--size square` or `--size vertical`, with `--sound`. A tall film of a wide terminal is mostly background. For one that fills the picture, record again at up to `size 46x36`.
- To hide a name or host the built-in rules can't know: `--redact REGEX`.
- `reelterm render --help` lists the rest. For looks that change partway, or a camera you place yourself, keep the settings in a cut file: `reelterm guide cuts`.

## 3. Look at it

```sh
reelterm still demo.cast --sheet 12 -o sheet.png
```

One picture of 12 moments, evenly spaced; `--json` gives the time of each. Pass `still`, `screen` and `info` the same settings and `--cut` as the render: then times and markers mean the same moment in all of them, and the picture is that frame of the film. `reelterm still demo.cast --at 6.5` is one moment at full size.

**Done when** you have looked at the sheet and each of these holds:

- Text is large enough to read at the size it will be shown. If not, record a smaller grid; 80x24 or less reads best.
- No character shows as a box. `missing_characters` in the answer names the ones that no installed font has; on a server, install Noto fonts.
- Nothing private is on screen: usernames, paths, hosts, tokens. Redaction only knows common patterns.
- The first and last pictures say what the demo is about.

Commit the `.take` and the cut beside the film, so that the next person can make it again.
