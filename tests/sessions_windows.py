#!/usr/bin/env python3
"""What tests/sessions.py checks, on Windows: real sessions through a real pseudoconsole.
Needs `pip install pywinpty`.

    python tests/sessions_windows.py path/to/reelterm.exe
"""
import ctypes, json, os, subprocess, sys, tempfile, threading, time

# Started again inside the console under test: runs a program and compares the console's settings.
if sys.argv[1] == "inside":
    kernel = ctypes.WinDLL("kernel32")
    kernel.CreateFileW.restype = ctypes.c_void_p

    def settings():
        found = [kernel.GetConsoleOutputCP()]
        for name in ("CONIN$", "CONOUT$"):
            handle, mode = ctypes.c_void_p(kernel.CreateFileW(name, 0xC0000000, 3, None, 3, 0, None)), ctypes.c_uint32()
            assert kernel.GetConsoleMode(handle, ctypes.byref(mode))
            found.append(mode.value)
        return found

    before = settings()
    code = subprocess.run(sys.argv[2:]).returncode
    print(f"\r\nEND {code} {'same' if settings() == before else 'changed'}", flush=True)
    time.sleep(0.5)
    sys.exit()

from winpty import PtyProcess

REELTERM = os.path.abspath(sys.argv[1])
work = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.chdir(work.name)
os.environ["REELTERM_RECORDING"] = ""
del os.environ["REELTERM_RECORDING"]


class Terminal:
    def __init__(self, *argv, rows=24, cols=80, env={}):
        self.seen = ""
        self.pty = PtyProcess.spawn([sys.executable, os.path.abspath(__file__), "inside", REELTERM, *argv], dimensions=(rows, cols), env={**os.environ, **env})
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        try:
            while True:
                self.seen += self.pty.read(65536)
        except EOFError:
            pass

    def wait_for(self, text, timeout=20, start=0):
        end = time.time() + timeout
        while text not in self.seen[start:]:
            assert time.time() < end, f"never saw {text!r} in {self.seen[-800:]!r}"
            time.sleep(0.02)

    def send(self, text):
        self.pty.write(text)

    def finish(self):
        """Waits for Reelterm to exit and answers its status."""
        self.wait_for("END ")
        time.sleep(0.2)
        code, settings = self.seen.split("END ")[-1].split()[:2]
        assert settings.startswith("same"), "console settings changed"
        return int(code)


def events(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    return json.loads(lines[0]), [json.loads(line) for line in lines[1:]]


def output(path):
    return "".join(data for _, kind, data in events(path)[1] if kind == "o")


def test_shell_session():
    t = Terminal("record", "shell.cast")
    t.wait_for("PS ")
    t.send("'caf\u00e9 ' + (6 * 7) + ' \U0001f680'\r")
    t.wait_for("café 42 \U0001f680")
    t.pty.setwinsize(40, 100)
    time.sleep(0.6)
    t.send("'size ' + [Console]::WindowWidth + 'x' + [Console]::WindowHeight\r")
    t.wait_for("size 100x40")
    t.send("exit\r")
    assert t.finish() == 0
    head, rows = events("shell.cast")
    assert (head["version"], head["width"], head["height"]) == (2, 80, 24)
    assert "café 42 \U0001f680" in output("shell.cast")
    assert ["r", "100x40"] in [row[1:] for row in rows]


def test_hidden_password():
    t = Terminal("record", "password.cast")
    t.wait_for("PS ")
    t.send("$p = Read-Host -AsSecureString Password; 'got ' + $p.Length\r")
    t.wait_for("Password: ")
    time.sleep(0.3)
    t.send("correct-horse\r")
    t.wait_for("got 13")
    t.send("exit\r")
    assert t.finish() == 0
    recording = open("password.cast", encoding="utf-8").read()
    assert "correct" not in recording and "horse" not in recording


def test_command_status():
    t = Terminal("record", "status.cast", "-c", 'echo "a b" & exit 7')
    assert t.finish() == 7
    assert '"a b"' in output("status.cast")


def test_keys_reach_programs():
    """Arrows are escape sequences on the way in and must be keys again on the way out."""
    t = Terminal("record", "keys.cast")
    t.wait_for("PS ")
    t.send("'on' + 'ce'\r")
    t.wait_for("once")
    here = len(t.seen)
    t.send("\x1b[A")
    time.sleep(0.5)
    t.send("\r")
    t.wait_for("once", start=here)
    t.send("exit\r")
    assert t.finish() == 0


def test_large_output():
    t = Terminal("record", "large.cast", "-c", "for /L %i in (1,1,3000) do @echo line %i of many")
    assert t.finish() == 0
    assert "line 3000 of many" in output("large.cast")


def test_recorded_and_filmed():
    t = Terminal("record", "film.y4m", "-c", "echo hi")
    assert t.finish() == 0
    assert "hi" in output("film.cast") and open("film.y4m", "rb").read(9) == b"YUV4MPEG2"


def test_refusals():
    assert Terminal("record", "shell.cast").finish() == 1
    assert Terminal("record", "inner.cast", env={"REELTERM_RECORDING": "1"}).finish() == 1
    assert not os.path.exists("inner.cast")


def test_play_keys():
    with open("ask.cast", "w") as f:
        f.write('{"version":2,"width":80,"height":24}\n[0,"o","asks"]\n[0.3,"o"," more"]\n[2,"o"," last"]\n[900,"o","."]\n')
    t = Terminal("play", "ask.cast", "--idle", "900")
    t.wait_for("more")
    t.send(" ")
    time.sleep(2.5)
    assert "last" not in t.seen, "space did not pause"
    t.send(" ")
    t.wait_for("last")
    t.send("q")
    assert t.finish() == 0


def test_take():
    with open("a.take", "w", newline="\r\n") as f:
        f.write("size 70x12\nrun 'six times seven is ' + 6 * 7\nuntil is 42\nmark answered\n")
    done = subprocess.run([REELTERM, "record", "--take", "a.take", "take.cast"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "is 42" in output("take.cast") and "answered" in [row[2] for row in events("take.cast")[1]]


def test_without_a_terminal():
    argv = [REELTERM, "record", "alone.cast", "-c", "mode con & exit 7", "--json"]
    done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, creationflags=subprocess.DETACHED_PROCESS)
    assert done.returncode == 7 and json.loads(done.stdout)["status"] == 7, done.stderr
    assert "90" in output("alone.cast")


def test_live():
    def live(*argv):
        done = subprocess.run([REELTERM, "live", "live.cast", *argv, "--json"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=60)
        return done.returncode, json.loads(done.stdout)
    code, told = live("size 70x12", "run 'six times seven is ' + 6 * 7", "until is 42")
    assert code == 0 and told["open"], told
    code, told = live("type 'and ' + (6 +", "patience 1", "until never")
    assert code == 1 and "'and '" in told["error"], told
    gone = subprocess.Popen([REELTERM, "live", "live.cast", "patience 60", "until never"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    gone.kill()
    gone.wait()
    code, told = live("run  1)", "until and 7")
    assert code == 0 and "and 7" in told["screen"]["lines"], told
    code, told = live("run exit 3")
    while told.get("open"):  # A busy machine can take longer over it.
        code, told = live()
    assert (code, told["open"], told["status"]) == (0, False, 3) and not os.path.exists("live.cast.live"), told
    assert "and 7" in output("live.cast")
    assert live("--force")[1]["open"] and not live("--end")[1]["open"]


tests = [value for name, value in list(globals().items()) if name.startswith("test_")]
for test in tests:
    if len(sys.argv) > 2 and sys.argv[2] not in test.__name__:
        continue
    test()
    print(f"ok {test.__name__[5:].replace('_', ' ')}", flush=True)
os.chdir(os.path.dirname(REELTERM))  # Windows keeps a folder that a program is in.
