# Cuts

A cut file holds how a recording should look as a film, so you can keep it beside the recording and render the same film again.

```toml
# demo.cut.toml
title = "tide"
theme = "ember"
font = "jetbrains"
size = "1080p"
fps = 60
zoom = 1.6        # how close the camera gets; 1 keeps it still
idle = 1          # longest pause, in seconds
speed = 1
sound = true
from = "start"    # leave out what comes before this
to = 42
ligatures = true  # draw => and != as one sign, if the font can
redact = ['\S+\.internal']

[[look]]          # change the look partway through
at = "fixed"
theme = "paper"
font = "plex"
```

```sh
reelterm render demo.cast --cut demo.cut.toml
```

Every setting is optional, and a flag on the command line wins over the file. A misspelled setting is an error.

## Moments

`at` is a marker's name, or a number of seconds into the film. "Into the film" means after long pauses are cut and `speed` is applied. `reelterm info demo.cast --cut demo.cut.toml` lists the markers and when each is in the film. Markers come from a [take](takes.md), or from asciinema's marker key.

`from` and `to` are different: they count seconds in the recording, before anything is cut.

## Looks

A `[[look]]` changes the `theme`, the `font`, or both. The new look wipes across over one second.

## Shots

Without any `[[shot]]`, the camera directs itself. With one or more, it goes only where you say:

```toml
zoom = 2.5

[[shot]]          # no area: the whole scene
at = 0

[[shot]]
at = 2
area = [0, 0, 40, 12]     # left, top, right, bottom, in columns and rows

[[shot]]
at = "fixed"
```

The camera eases between shots. It gets as close as `zoom` allows, but always shows the whole area. A shot can have its own `zoom`, up to the film's.

## Themes

`theme` is a built-in name or a path to a file like this:

```toml
background = "#1e1a2b"
foreground = "#e4def5"
cursor = "#ffb86b"
backdrop = ["#4b3b78", "#120e1d"]     # behind the window, top left to bottom right
palette = [                           # ANSI colors 0 to 15
  "#2a2540", "#ff6e8a", "#8be0a4", "#ffd479", "#86a8ff", "#d49bff", "#7fdbe6", "#d6cfe8",
  "#6d6690", "#ff93a8", "#aeeec0", "#ffe3a3", "#aac2ff", "#e3bdff", "#a6eaf2", "#ffffff",
]
```

In a light theme, make color 0 a shade just darker than the background. Programs use "black" to tint a line, and a real black there looks like a bar across the page. Text that would be hard to read on its background is drawn darker or lighter, whatever the theme says.
