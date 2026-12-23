# Library

The command is a thin layer over functions you can call from another Blood package. This films a recording and hands you each frame, without FFmpeg:

```rust
/// Counts the different pictures in a film.
namespace thumb

fn film(path: str) -> u64 needs { std.sys.Env, std.sys.Fs, std.sys.Process, std.tasks.Tasks } fails { reelterm.Fault } {
    let cut = reelterm.Cut.parse("theme = \"paper\"\nfont = \"plex\"\nidle = 0.5")?
    let film = reelterm.plan(path, reelterm.Settings {}, cut, 30, "720p", .Video)?
    let changed: u64 = 0
    for i in 0..film.frames {
        if film.advance(i) { changed += 1 }
        // Planar YUV 4:2:0, BT.709, limited range. `.Rgb` instead of `.Video` gives planar RGB.
        let picture = film.picture()
        assert picture.data.len() == 1280 * 720 * 3 / 2
    }
    changed
}

pub fn main() -> u8 {
    provide { std.sys.Host, std.tasks.PoolTasks } {
        try {
            std.sys.Stdio.eprintln("${film(std.os.args()[0])?} pictures")
            0
        } catch { reelterm.Fault { msg } => { std.sys.Stdio.eprintln(msg); 1 } }
    }
}
```

Its `package.blood` has to grant what Reelterm and its dependencies use:

```rust
Package {
    name: "thumb"
    src: "src"
    entry: "thumb.main"
    deps: [Dep {
        name: "reelterm"
        source: .Git { url: "https://github.com/AksharP5/reelterm", branch: "main" }
        caps: [.Fs, .Env, .Process, .Scheduler]
        allow_ffi: true
    }]
    grants: [
        Grant { via: ["reelterm", "audio"], caps: [.Fs] }
        Grant { via: ["reelterm", "audio.sfx"], caps: [.Fs] }
        Grant { via: ["reelterm", "vt"], caps: [.Env] }
        Grant { via: ["reelterm", "pty"], allow_ffi: true }
    ]
}
```

Run `blood pkg lock` once before the first build.

The parts, from the recording up:

| Name | What it is |
|---|---|
| `load`, `Reel` | A recording. `trim`, `tighten` (pauses and speed), `mark`, `encode`. |
| `Veil` | Redaction. `learn` finds the secrets, `masks` says which cells to hide, `rewrite` makes a clean recording. |
| `load_theme`, `load_face`, `Look` | A theme and a font. |
| `plan` | Settings and a cut, checked and made into a `Film`. |
| `Film` | `advance` moves to a frame and says whether it changed, `picture` is that frame. `encode` runs FFmpeg, `y4m` writes frames to a callback. |

Reelterm is 0.1, and these can change in any version.
