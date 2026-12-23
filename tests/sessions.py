#!/usr/bin/env python3
"""Records real sessions through a real pseudo-terminal and checks what a person would notice:
the terminal comes back as it was, everything they do gets through, and secrets stay out.

    tests/sessions.py path/to/reelterm
"""
import base64, fcntl, hashlib, json, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time, tty, zlib

REELTERM = os.path.abspath(sys.argv[1])
work = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.chdir(work.name)


def resize(fd, rows, cols):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, cols * 9, rows * 18))


# The same prompt everywhere, whatever the machine's own bash setup says.
with open("shell", "w") as f:
    f.write("#!/bin/sh\nPS1='$ ' exec /bin/bash --norc\n")
os.chmod("shell", 0o755)


class Terminal:
    """A terminal with a program in it. A process outside the program leads the session, because
    macOS takes the terminal away once the leader exits, and what it looks like then is the point."""

    def __init__(self, *argv, rows=24, cols=80, env={}):
        self.master, slave = pty.openpty()
        resize(slave, rows, cols)
        told, tell = os.pipe()
        self.seen = b""
        self.leader = os.fork()
        if self.leader == 0:
            os.setsid()
            fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
            before = termios.tcgetattr(slave)
            program = os.fork()
            if program == 0:
                for fd in range(3):
                    os.dup2(slave, fd)
                os.closerange(3, 64)
                os.environ.update({"SHELL": os.path.abspath("shell"), **env})
                os.execvp(argv[0], argv)
            os.write(tell, struct.pack("i", program))
            code = os.waitstatus_to_exitcode(os.waitpid(program, 0)[1])
            if termios.tcgetattr(slave) != before:
                code = 99
            tty.setraw(slave, termios.TCSANOW)
            if select.select([slave], [], [], 0)[0]:
                code = 98
            os._exit(128 - code if code < 0 else code)
        os.close(slave)
        self.pid = struct.unpack("i", os.read(told, 4))[0]

    def read(self):
        try:
            self.seen += os.read(self.master, 65536)
        except OSError:
            pass  # The program has gone, and its terminal with it.

    def read_waiting(self):
        while select.select([self.master], [], [], 0.05)[0]:
            self.read()

    def wait_for(self, text, timeout=10):
        start, end = len(self.seen), time.time() + timeout
        while text.encode() not in self.seen[start:]:
            assert time.time() < end, f"never saw {text!r} in {self.seen[-300:]!r}"
            if select.select([self.master], [], [], 0.05)[0]:
                self.read()

    def send(self, text):
        data = text.encode()
        while data:
            if select.select([self.master], [self.master], [], 1)[0]:
                self.read()
            if select.select([], [self.master], [], 0)[1]:
                data = data[os.write(self.master, data[:512]):]

    def finish(self, timeout=10):
        """Waits for the program to exit and answers its status."""
        end = time.time() + timeout
        while time.time() < end:
            if select.select([self.master], [], [], 0.05)[0]:
                self.read()
            pid, status = os.waitpid(self.leader, os.WNOHANG)
            if pid:
                status = os.waitstatus_to_exitcode(status)
                assert status != 99, "terminal settings changed"
                assert status != 98, "input left for the shell to read"
                return status
        raise AssertionError("still running")


def events(path):
    lines = open(path).read().splitlines()
    return json.loads(lines[0]), [json.loads(line) for line in lines[1:]]


def output(path):
    return "".join(data for _, kind, data in events(path)[1] if kind == "o")


def test_shell_session():
    t = Terminal(REELTERM, "record", "shell.cast")
    t.wait_for("$ ")
    t.send("echo caf\u00e9 $((6 * 7))\r")
    t.wait_for("café 42")
    resize(t.master, 40, 100)
    time.sleep(0.4)
    t.send("stty size\r")
    t.wait_for("40 100")
    t.send("exit\r")
    assert t.finish() == 0
    head, rows = events("shell.cast")
    assert (head["version"], head["width"], head["height"]) == (2, 80, 24)
    assert set(head) == {"version", "width", "height", "cell"}, "the header names more than a size"
    assert "café 42" in output("shell.cast")
    assert ["r", "100x40"] in [row[1:] for row in rows]
    assert [row[0] for row in rows] == sorted(row[0] for row in rows)
    assert os.stat("shell.cast").st_mode & 0o777 == 0o600


def test_hidden_password():
    t = Terminal(REELTERM, "record", "password.cast")
    t.wait_for("$ ")
    t.send("read -rsp 'Password: ' p; echo; echo got ${#p}\r")
    t.wait_for("Password: ")
    time.sleep(0.2)
    t.send("correct-horse\r")
    t.wait_for("got 13")
    t.send("exit\r")
    assert t.finish() == 0
    recording = open("password.cast").read()
    assert "got 13" in recording and "correct" not in recording and "horse" not in recording


def test_large_paste():
    pasted = "0123456789" * 20000
    t = Terminal(REELTERM, "record", "paste.cast", "-c", "stty raw -echo; echo ready; head -c 200000 | sha256sum")
    t.wait_for("ready")
    t.send(pasted)
    assert t.finish() == 0
    assert hashlib.sha256(pasted.encode()).hexdigest() in output("paste.cast")


def test_pixel_size():
    ask = "import fcntl, termios; print(fcntl.ioctl(0, termios.TIOCGWINSZ, bytes(8)).hex())"
    t = Terminal(REELTERM, "record", "pixels.cast", "-c", f"python3 -c '{ask}'")
    assert t.finish() == 0
    assert struct.pack("HHHH", 24, 80, 720, 432).hex() in output("pixels.cast")
    assert json.loads(open("pixels.cast").readline())["cell"] == [9, 18]


def test_command_status():
    t = Terminal(REELTERM, "record", "status.cast", "-c", "echo hi; exit 7")
    assert t.finish() == 7
    # One that lets go of the terminal before it is done.
    t = Terminal(REELTERM, "record", "--force", "status.cast", "-c", "echo hi; exec </dev/null >/dev/null 2>&1; sleep 0.2; exit 7")
    assert t.finish() == 7


def test_recorded_and_filmed():
    t = Terminal(REELTERM, "record", "film.y4m", "-c", "echo hi; exit 7")
    assert t.finish() == 7
    assert "hi" in output("film.cast") and open("film.y4m", "rb").read(9) == b"YUV4MPEG2"


def test_killed_while_recording():
    t = Terminal(REELTERM, "record", "killed.cast")
    t.wait_for("$ ")
    t.send("echo still here\r")
    t.wait_for("still here")
    os.kill(t.pid, signal.SIGTERM)
    t.finish()
    assert "still here" in output("killed.cast")


def test_refusals():
    t = Terminal(REELTERM, "record", "shell.cast")
    assert t.finish() == 1 and b"--force" in t.seen
    t = Terminal(REELTERM, "record", "inner.cast", env={"REELTERM_RECORDING": "1"})
    assert t.finish() == 1 and not os.path.exists("inner.cast")


def test_play_restores():
    t = Terminal(REELTERM, "record", "vim.cast", "-c", r"printf '\033[?1049h\033[?25l\033[31mfull screen'; sleep 0.3; printf x")
    t.finish()
    t = Terminal(REELTERM, "play", "vim.cast")
    t.wait_for("full screen")
    os.kill(t.pid, signal.SIGINT)
    t.finish()
    assert t.seen.rstrip().endswith(b"\x1b[0 q") and b"\x1b[?25h" in t.seen and b"\x1b[?1049l" in t.seen


def test_play_keys():
    with open("ask.cast", "w") as f:
        f.write('{"version":2,"width":80,"height":24}\n[0,"o","asks\\u001b[c"]\n[0.3,"o","more"]\n[0.6,"o","end"]\n[900,"o","."]\n')
    t = Terminal(REELTERM, "play", "ask.cast", "--idle", "900")
    t.wait_for("asks")
    t.send("\x1b[?62;22c")  # What a terminal answers.
    t.wait_for("more")
    t.send(" ")
    time.sleep(0.6)
    t.read_waiting()
    assert b"end" not in t.seen, "space did not pause"
    t.send(" ")
    t.wait_for("end")
    t.send("\x1b[?62;22c")
    time.sleep(0.05)
    t.send("q")
    assert t.finish() == 0


def alone(*argv):
    """Runs with no terminal anywhere, as a coding agent or CI does."""
    done = subprocess.run([REELTERM, *argv, "--json"], stdin=subprocess.DEVNULL, capture_output=True, text=True, start_new_session=True, timeout=30)
    return done.returncode, json.loads(done.stdout)


def test_pictures_by_name():
    """A terminal deletes a picture once it has read it, so the recording has to hold a copy. A name
    that a program was tricked into printing must not bring in anything else."""
    with open("show.py", "w") as f:
        f.write("""
import base64, sys
from multiprocessing import shared_memory
def show(keys, name): print(f"\\x1b_Ga=T,{keys},q=2;{base64.b64encode(name.encode()).decode()}\\x1b\\\\", end="", flush=True)
memory = shared_memory.SharedMemory(create=True, size=1200)
memory.buf[:1200] = b"\\1\\2\\3" * 400
show("f=24,s=20,v=20,t=s,S=1200", "/" + memory.name)
show("f=24,s=20,v=20,t=t", sys.argv[1])
show("f=24,s=4,v=4,S=48,t=f", sys.argv[2])
show("f=100,t=f", sys.argv[2])
input()
memory.close()
memory.unlink()
""")
    picture = os.path.abspath("tty-graphics-protocol-1")
    with open(picture, "wb") as f:
        f.write(b"\4\5\6" * 400)
    with open("private", "w") as f:
        f.write("kept out " * 50)
    t = Terminal(REELTERM, "record", "names.cast", "-c", f"{sys.executable} show.py {picture} {os.path.abspath('private')}")
    t.wait_for("f=100,t=f")
    os.remove(picture)
    t.send("\r")
    assert t.finish() == 0
    shown = re.findall(r"\x1b_G([^;]*);([^\x1b]*)", output("names.cast"))
    assert [zlib.decompress(base64.b64decode(data)) for keys, data in shown if "o=z" in keys] == [b"\1\2\3" * 400, b"\4\5\6" * 400], shown
    assert len(shown) == 4 and all("t=f" in keys for keys, _ in shown[2:]), shown


def test_without_a_terminal():
    code, told = alone("record", "alone.cast", "-c", "stty size; tput colors; exit 7", "--grid", "61x13")
    assert (code, told["status"], told["recording"]) == (7, 7, "alone.cast")
    assert "13 61\r\n256" in output("alone.cast")
    code, told = alone("screen", "alone.cast")
    assert code == 0 and told["lines"][:2] == ["13 61", "256"]
    code, told = alone("record", "boxes.cast", "-c", "printf '\\315\\270'")
    code, told = alone("still", "boxes.cast", "--size", "320x180")
    assert code == 0 and told["missing_characters"] == "\u0378", told
    code, told = alone("record", "nobody.cast")
    assert code == 1 and "--take" in told["error"]


def test_failed_take_shows_the_screen():
    with open("a.take", "w") as f:
        f.write("size 60x8\npatience 1\nrun echo token=ghp_$(printf a%.0s $(seq 36)) $((6 * 7))\nuntil never\n")
    code, told = alone("record", "a.cast", "--take", "a.take")
    assert code == 1 and "line 4" in told["error"] and " 42" in told["error"] and "ghp_aa" not in told["error"], told


def test_key_until():
    with open("menu.py", "w") as f:
        f.write("""
import sys, tty
tty.setraw(0)
print("\\x1b[?1049h", end="")
at, names = 1, ["web", "cron", "api", "mail"]
while True:
    print("\\x1b[H" + "".join(f"{'>' if i == at else ' '} {name}\\r\\n" for i, name in enumerate(names)), end="", flush=True)
    key = sys.stdin.read(1)
    if key == "q": break
    at = min(at + 1, len(names) - 1) if key == "j" else at
print("\\x1b[?1049l", end="")
""")
    lines = ["size 60x8", f"shell {sys.executable} menu.py", "until web", "key j until > cron", "mark first", "key j until > api"]
    with open("menu.take", "w") as f:
        f.write("\n".join(lines))
    code, told = alone("record", "menu.cast", "--take", "menu.take")
    assert code == 0, told
    assert "> cron" in alone("screen", "menu.cast", "--at", "first")[1]["lines"] and "> api" in alone("screen", "menu.cast")[1]["lines"]
    with open("menu.take", "a") as f:
        f.write("\nkey j until > nope\n")
    code, told = alone("record", "--force", "menu.cast", "--take", "menu.take")
    assert code == 1 and "line 7" in told["error"] and "> mail" in told["error"], told
    with open("menu.take", "w") as f:
        f.write("\n".join(lines[:3] + ["key down until > api"]))
    code, told = alone("record", "--force", "menu.cast", "--take", "menu.take")
    assert code == 1 and "pressing down does nothing" in told["error"], told
    # What is left to do once the program has quit does no harm, and the film ends on the program.
    with open("menu.take", "w") as f:
        f.write("\n".join(lines + ["key q", "wait 1", "mark done"]))
    code, told = alone("record", "--force", "menu.cast", "--take", "menu.take")
    assert code == 0, told
    film = alone("info", "menu.cast")[1]["filmed_seconds"]
    for when in ["done", str(film - 0.1)]:
        assert "> api" in alone("screen", "menu.cast", "--at", when)[1]["lines"], when
    assert alone("screen", "menu.cast", "--at", str(film + 1))[0] == 1


def test_live():
    """One session over many calls, by a caller that decides what to do from what it sees."""
    def live(*lines):
        code, told = alone("live", "live.cast", *lines)
        assert code == 0, told
        return told
    told = live("size 60x8", f"shell {sys.executable} menu.py")
    assert told["open"] and told["screen"]["lines"][:4] == ["  web", "> cron", "  api", "  mail"], told
    assert os.stat("live.cast.live").st_mode & 0o777 == 0o700
    assert live("key j")["screen"]["lines"][2] == "> api"
    code, told = alone("live", "live.cast", "patience 0.5", "until never")
    assert code == 1 and "> api" in told["error"]
    code, told = alone("live", "live.cast", "size 90x26")
    assert code == 1 and "already open" in told["error"]
    # A caller that gave up does not keep the next one waiting.
    gone = subprocess.Popen([REELTERM, "live", "live.cast", "patience 60", "until never"], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    code, told = alone("live", "live.cast")
    assert code == 1 and "still working" in told["error"]
    gone.kill()
    gone.wait()
    start = time.time()
    assert live("key j")["screen"]["lines"][3] == "> mail" and time.time() - start < 5
    told = live("mark leaving", "key q")
    assert (told["open"], told["status"]) == (False, 0) and not os.path.exists("live.cast.live")
    assert "> mail" in alone("screen", "live.cast", "--at", "leaving")[1]["lines"]
    code, told = alone("live", "live.cast", "key j")
    assert code == 1 and "--force" in told["error"]
    code, told = alone("live", "live.cast", "--end")
    assert code == 0 and not told["open"], "ending what has ended is fine"
    assert alone("live", "never.cast", "--end")[0] == 1


def test_live_secrets_and_ending():
    code, told = alone("live", "--force", "live.cast", "run echo token=ghp_$(printf a%.0s $(seq 36))")
    assert code == 0 and "ghp_aa" not in str(told) and told["screen"]["secrets_hidden"] > 0, told
    assert told["screen"]["lines"][0].startswith("$ echo token"), told
    code, told = alone("live", "live.cast", "--end")
    assert (code, told["open"], told["status"]) == (0, False, None) and not os.path.exists("live.cast.live")
    code, told = alone("live", "other.cast", "shell no-such-program")
    assert code == 1 and "no-such-program" in told["error"] and not os.path.exists("other.cast.live")


def test_part_that_ends_mid_secret():
    with open("typing.cast", "w") as f:
        print('{"version": 2, "width": 60, "height": 4}', file=f)
        for i, letter in enumerate("$ export DB_PASSWORD=hunter2-blue"):
            print(json.dumps([i / 10, "o", letter]), file=f)
    _, told = alone("screen", "typing.cast", "--to", "2.55")
    assert told["lines"][0] == "$ export DB_PASSWORD=█████", told


def test_files_are_safe():
    t = Terminal(REELTERM, "record", "sizeless.cast", "-c", "stty size", rows=0, cols=0)
    assert t.finish() == 0 and alone("screen", "sizeless.cast")[1]["lines"][0] == "26 90"
    whole = output("sizeless.cast")
    code, told = alone("redact", "sizeless.cast", "-o", "./sizeless.cast")
    assert code == 1 and "another file" in told["error"] and output("sizeless.cast") == whole, told
    with open("precious.mp4", "w") as f:
        f.write("precious")
    code, told = alone("record", "precious.mp4", "-c", "echo hi")
    assert code == 1 and "--force" in told["error"] and not os.path.exists("precious.cast"), told
    with open("torn.cast", "wb") as f:
        f.write('{"version":2,"width":20,"height":2}\n[0.1,"o","caf\u00e9"]\n[0.2,"o"," caf\u00e9'.encode()[:-1])
    assert alone("screen", "torn.cast")[1]["lines"][0] == "caf\u00e9"
    if shutil.which("ffmpeg"):
        code, told = alone("render", "torn.cast", "-o", "at 12:30.gif", "--size", "320x180")
        assert code == 0 and os.path.getsize("at 12:30.gif") > 0, told


tests = [value for name, value in list(globals().items()) if name.startswith("test_")]
for test in tests:
    test()
    print(f"ok {test.__name__[5:].replace('_', ' ')}")
