# Contributing

You need Blood, Clang 18 or newer, FFmpeg and Python 3.

```sh
blood pkg fetch
blood check
blood test
blood build reelterm.main -o reelterm
python3 tests/sessions.py ./reelterm
```

`blood test` covers parsing, redaction and timing. `tests/sessions.py` records real sessions through a real pseudo-terminal, and checks that the terminal comes back as it was. `tests/sessions_windows.py` does the same on Windows, and needs `pip install pywinpty`.

If you change what a film looks like, run `demo/film.sh ./reelterm` and look at the result at full speed. It renders everything the README shows from `demo/demo.cast`. Say in the pull request what changed, with a before and after still.

If you change recording or rendering speed, include `python3 tests/bench.py ./reelterm` from before and after.

Pushing a `v` tag builds the release archives, tries them on several systems and publishes them. `tools/package` builds the one for your machine. A pull request that touches how Reelterm records, plays or installs does all of that except publish, on Linux, macOS and Windows.

`tools/embed` generates `src/bundled.blood` from `fonts/`, and `src/guides.blood` from `docs/takes.md`, `docs/cuts.md` and the skill. Run it after you change any of them.

A way around redaction is a security bug. Report it privately, through "Report a vulnerability" on the repository's Security tab, with a made-up secret and not a real one.
