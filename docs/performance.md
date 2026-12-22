# Performance

Measured on a cloud VM with 16 vCPUs (AMD EPYC) and 32 GB, in an `ubuntu:24.04` container with FFmpeg 6.1 and nothing else running. Each number is the median of five runs.

## Recording

| | Bare terminal | Recorded |
|---|---:|---:|
| 64 MB of colored log lines through `cat` | 96 MB/s | 93 MB/s |
| A keystroke and its echo, typical | 55 µs | 96 µs |
| A keystroke and its echo, 99th percentile | 0.8 ms | 1.4 ms |

One frame on a 60 Hz screen is 16.7 ms.

## Rendering

All at 60 frames per second. "Frames only" is Reelterm drawing every frame into a pipe that throws them away. "MP4" adds FFmpeg compressing them with x264.

| | Time | Frames per second | Peak memory |
|---|---:|---:|---:|
| **The README's demo, 15.9 s** | | | |
| 1080p, frames only | 0.97 s | 979 | 74 MB |
| 1080p, MP4 | 2.8 s | 335 | 588 MB |
| 4K, frames only | 2.1 s | 458 | 116 MB |
| 4K, MP4 | 9.0 s | 106 | 1.9 GB |
| **Storm, 11.8 s, every cell changes every frame** | | | |
| 1080p, frames only | 0.85 s | 836 | 74 MB |
| 1080p, MP4 | 2.9 s | 241 | 593 MB |
| 4K, frames only | 2.5 s | 280 | 118 MB |
| 4K, MP4 | 11.4 s | 62 | 1.9 GB |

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
