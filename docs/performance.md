# Performance

Measured on a cloud VM with 16 vCPUs (AMD EPYC) and 32 GB, on Debian 13 with FFmpeg 7.1 and nothing else running. The benchmark ran three times, and each number is the middle one. Such a machine is shared, so the three differed by up to half. Compare versions on the same machine, one run after the other.

The numbers are from version 0.2.0 and the README's demo as it was then. Version 0.3.0, run in turns with 0.2.1 on another such machine, drew as many frames a second.

## Recording

| | Bare terminal | Recorded |
|---|---:|---:|
| 64 MB of colored log lines through `cat` | 95 MB/s | 74 MB/s |
| A keystroke and its echo, typical | 75 µs | 128 µs |
| A keystroke and its echo, 99th percentile | 1.2 ms | 1.8 ms |

One frame on a 60 Hz screen is 16.7 ms.

## Rendering

All at 60 frames per second. "Frames only" is Reelterm drawing every frame into a pipe that throws them away. "MP4" adds FFmpeg compressing them with x264.

| | Time | Frames per second | Peak memory |
|---|---:|---:|---:|
| **The README's demo in 0.2.0, 15.9 s** | | | |
| 1080p, frames only | 0.96 s | 989 | 74 MB |
| 1080p, MP4 | 3.4 s | 282 | 676 MB |
| 4K, frames only | 2.6 s | 367 | 119 MB |
| 4K, MP4 | 10.4 s | 92 | 2.2 GB |
| **Storm, 11.8 s, every cell changes every frame** | | | |
| 1080p, frames only | 1.5 s | 469 | 74 MB |
| 1080p, MP4 | 3.9 s | 181 | 681 MB |
| 4K, frames only | 3.1 s | 227 | 120 MB |
| 4K, MP4 | 9.6 s | 74 | 2.2 GB |

Peak memory is the largest process, so the MP4 rows show FFmpeg's. Drawing is the small part of an MP4. A hardware encoder helps: on a desktop with an NVIDIA card, `--encoder hevc_nvenc` took a 4K render from 7.3 s to 4.2 s.

## Run it yourself

```sh
python3 tests/bench.py ./reelterm
```

It takes about four minutes. Close other programs first, since rendering uses every core.

## Where the time goes

- Reelterm repaints only the cells that changed, on one large picture of the terminal at the closest zoom the film uses.
- Each frame is resampled from that picture with vector instructions, across all cores. At rest and at full zoom it's an exact copy.
- Frames that didn't change aren't drawn again. FFmpeg still gets each one.
- Three frames' worth of buffers pass back and forth between drawing and FFmpeg, so memory doesn't grow with length.
