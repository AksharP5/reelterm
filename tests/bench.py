#!/usr/bin/env python3
"""The numbers in docs/performance.md: what recording costs, how fast films are made, and how much
memory that takes. Needs ffmpeg. Close other programs first; every figure is the median of several runs.

    tests/bench.py path/to/reelterm
"""
import json, os, pty, select, statistics, subprocess, sys, tempfile, time, tty

REELTERM = os.path.abspath(sys.argv[1])
DEMO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo", "demo.cast")
RUNS = 5
work = tempfile.TemporaryDirectory()
os.chdir(work.name)


def spawn(argv):
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp(argv[0], argv)
    return pid, fd


def drain(argv):
    """Runs a program on a terminal that reads as fast as it can. Answers seconds and bytes."""
    began, total = time.perf_counter(), 0
    pid, fd = spawn(argv)
    try:
        while chunk := os.read(fd, 1 << 16):
            total += len(chunk)
    except OSError:
        pass
    os.waitpid(pid, 0)
    os.close(fd)
    return time.perf_counter() - began, total


def echo_times(argv, keys=2000):
    """How long each typed character takes to come back, in microseconds."""
    pid, fd = spawn(argv)
    tty.setraw(fd)
    time.sleep(0.5)
    while select.select([fd], [], [], 0)[0]:
        os.read(fd, 65536)
    took = []
    for _ in range(keys):
        began = time.perf_counter()
        os.write(fd, b"x")
        os.read(fd, 1)
        took.append((time.perf_counter() - began) * 1e6)
        time.sleep(0.0005)
    os.kill(pid, 15)
    os.close(fd)
    os.waitpid(pid, 0)
    took.sort()
    return took[len(took) // 2], took[len(took) * 99 // 100]


def film(*args):
    """Renders, and answers seconds and the peak memory in MB of the largest process, which is FFmpeg
    when there is a video to compress and Reelterm when there is not."""
    began = time.perf_counter()
    child = subprocess.Popen([REELTERM, "render", *args], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    child.stderr.read()
    _, status, usage = os.wait4(child.pid, 0)
    assert status == 0, args
    return time.perf_counter() - began, usage.ru_maxrss / 1024


def median(samples):
    return statistics.median(samples)


print("Recording")
line = b"\x1b[32m2026-01-01 12:00:00\x1b[0m \x1b[1minfo\x1b[0m  request served path=/api/items status=200 took=12ms\r\n"
with open("flood", "wb") as f:
    f.write(line * (64_000_000 // len(line)))
plain, taped = [], []
for _ in range(RUNS):
    seconds, size = drain(["cat", "flood"])
    plain.append(size / seconds / 1e6)
    seconds, size = drain([REELTERM, "record", "--force", "flood.cast", "-c", "cat flood"])
    taped.append(size / seconds / 1e6)
print(f"  64 MB of output, bare      {median(plain):7.0f} MB/s")
print(f"  64 MB of output, recorded  {median(taped):7.0f} MB/s")
echo = "stty raw -echo; exec cat"
for name, argv in [("bare", ["sh", "-c", echo]), ("recorded", [REELTERM, "record", "--force", "echo.cast", "-c", echo])]:
    typical, slow = echo_times(argv)
    print(f"  keystroke echo, {name:<9}  {typical:7.0f} us typical, {slow:.0f} us at worst (p99)")

# Every cell changes on every frame: nothing on a real screen is harder to film.
with open("storm.cast", "w") as f:
    f.write(json.dumps({"version": 2, "width": 120, "height": 40}) + "\n")
    for frame in range(600):
        rows = "\r\n".join("".join(f"\x1b[38;5;{16 + (x // 8 + y + frame) % 216}m" * (x % 8 == 0) + chr(33 + (x * 7 + y * 13 + frame) % 94)
                                   for x in range(120)) for y in range(40))
        f.write(json.dumps([frame / 60, "o", "\x1b[H" + rows]) + "\n")

for title, cast in [("Demo, 16 s of real work", DEMO), ("Storm, 12 s with every cell changing every frame", "storm.cast")]:
    print(title)
    info = subprocess.run([REELTERM, "render", cast, "-o", "x.mp4", "--size", "720p"], capture_output=True, text=True).stderr
    length = float(info.split(": ")[1].split(" s")[0])
    for size in ["1080p", "4k"]:
        for kind, out in [("frames only", "-"), ("mp4", "x.mp4")]:
            runs = [film(cast, "--size", size, "-o", out) for _ in range(RUNS)]
            seconds, memory = median(r[0] for r in runs), max(r[1] for r in runs)
            print(f"  {size:<6} {kind:<12} {seconds:6.2f} s  {length * 60 / seconds:6.0f} fps  {length / seconds:5.1f}x real time  {memory:4.0f} MB")
