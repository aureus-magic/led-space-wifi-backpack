# Transfer speed

This page explains why sending a full image takes about one second, which parameters change that, and how long each method takes from command to picture. All numbers were measured on the reference unit with a camera (resolution about 33 ms) and are Verified unless marked otherwise.

## Why an upload takes about 1 s

A 64 × 64 image at 5 bit planes and 3 channels is 7,680 B. It travels in 1024 B chunks, one chunk per UDP frame, and the backpack acknowledges every frame.

The cost of one frame (stop-and-wait) is about **55 ms fixed + about 59 µs per byte**. The fixed part dominates, so large chunks are always faster. The time is spent inside the backpack, not on the Wi-Fi link.

Throughput with two frames in flight is about 16 KB/s: an image of 7,680 B plus about 460 B of headers passes in 0.51 s. The upper limit is the serial link between the Wi-Fi module and the MCU: it runs at 230400 baud, which is 23 KB/s without any overhead.

## Chunk size

Measured with stop-and-wait for a 7,680 B image:

| Chunk | Frames | Total time | Time per chunk |
|---|---|---|---|
| 1024 B | 10 | 1.19 s | 115 ms (73–205) |
| 512 B | 17 | 1.56 s | 99 ms |
| 256 B | 32 | 2.08 s | 63 ms |
| 128 B | 62 | 3.88 s | 62 ms |
| 1100, 1152 or 1400 B | not accepted | error 6 | |

1024 B is the maximum chunk size. Larger chunks return error code 6. The limit applies to the chunk, not to the frame: headers plus one 1024 B chunk (1,122 B of UDP data) are accepted.

## Frames in flight

Sending several frames without waiting for each acknowledgement saves time, but the backpack has room for only one waiting frame next to the one it is processing.

| Frames in flight | Result |
|---|---|
| 1 (stop-and-wait) | 1.19 s for the test image; reliable |
| 2 | 0.51–0.75 s; no loss in about 65 transfers |
| 3 | 1 of 3 runs correct; the backpack lost a frame in 2 runs |
| 4 | lost 2 of 10 frames |
| 10 | lost 7 of 10 frames |

A lost frame produces no error. The frame disappears and no acknowledgement arrives. With 2 frames in flight the display was correct every time.

## Merging nodes

Several nodes can share one frame, as the Android app does for small programs. The limit is 1,152 B of node data per frame. Merging works for:

- the region header plus the item header (9 frames and 0.84 s for the test image);
- the headers plus the first chunk (8 frames and 0.77 s with stop-and-wait);
- a stored program: program header, item and first chunk (1,116 B).

Each merge saves one acknowledgement.

## Fewer bit planes and channels

Less data means less time. The backpack accepts 1 to 8 planes, whatever the panel parameters say.

| Planes × channels | Bytes | Time (stop-and-wait) | Result |
|---|---|---|---|
| 1 × 3 | 1,536 | 0.29–0.33 s | 8 colors |
| 2 × 3 | 3,072 | 0.32–0.42 s | 64 colors |
| 3 × 3 | 4,608 | 0.53–0.58 s | 512 colors |
| 1 × 1 | 512 | 0.18–0.21 s | red only |
| 5 × 1 | 2,560 | 0.41–0.53 s | red only |
| 6 × 3 | 9,216 | 1.11 s | accepted; planes 6 and up are ignored |
| 8 × 3 | 12,288 | 1.38 s | accepted; planes 6 and up are ignored |

Use `ledpack live --bits 1..5` for fewer planes. More than 5 planes only waste time because the panel shows 5 (see [Display and color](display-and-color.md)). A smaller region helps in the same way: a 16 × 16 window at 5 planes is 480 B and fits in one frame.

## Time from command to picture

| Method | Sending | Picture visible after | Screen blanks |
|---|---|---|---|
| `play N` of a program already stored | 28–128 ms | 28–88 ms | no |
| Live window 16 × 16, 5 planes (480 B, 1 frame) | 53–147 ms | about the end of sending | no |
| Live window 64 × 64, 1 plane (2 frames) | 110–224 ms | about the end of sending | no |
| Live window 64 × 64, 5 planes (8 frames, 2 in flight) | 0.52–0.63 s | about the end of sending | no |
| `rt_show` to region 0, 64 × 64, 1 plane, 2 in flight, merged | 202–247 ms | 248 ms | yes |
| `rt_show` to region 0, 64 × 64, 5 planes, 2 in flight, merged | 0.61–0.62 s | 0.62 s | yes |
| `rt_show` to region 0, 64 × 64, 5 planes, stop-and-wait | 0.79–0.93 s | 0.80 s | yes |
| Program upload to flash, 64 × 64, 5 planes, stop-and-wait | 1.55–2.29 s | 2.27 s | yes, from the program header on |
| Program upload to flash with the driver (merged, 2 in flight) | about 1.3 s | after the last frame | yes, from the program header on |

The picture appears 0–60 ms after the acknowledgement of the last frame.

`rt_show` to region 0 blanks the region as soon as the item header arrives. The whole image appears after the last chunk, so the screen is black during the whole transfer. The live window (region 1) does not blank: the old content stays until the last chunk arrives, then the new content replaces it. The measured brightness dip was 1–3 %. The driver's `live` command uses the window. See [Update the screen live](../how-to/update-the-screen-live.md).

Small text updates are fast too. `ledpack text --update` replaces the text of a stored program in about 0.3 s without blanking.

## No compression

The protocol has no compression. The palette format `YSTP01` (1 bit per pixel plus a palette, 533 B) returns error 9, both as `rt_show` and as a program. This firmware does not know it. The only ways to send less data are fewer bit planes, fewer channels and a smaller region.

## What the driver does

- It sends the first frame (headers) alone and then keeps 2 frames in flight.
- It sends again any frame that gets no acknowledgement within 2 s.
- It merges nodes into frames of up to 1,152 B.
- It always uses 1024 B chunks.

## Recommendations

1. Upload programs ahead of time and switch with `ledpack play N` (28–88 ms, no flash wear).
2. For fast updates, use `ledpack live` with `--rect` for a small area and `--bits` for fewer colors. Up to 1024 B of data goes in one frame, for example 16 × 16 at 5 planes or 32 × 32 at 2 planes.
3. Keep animations on the device as GIF programs with per-animation-frame delays instead of streaming frames.
4. Do not send more than 5 bit planes and do not change the chunk size.
5. Do not change the serial baud rate setting (`baudrate`, 115200). It belongs to the port J5, not to the link with the Wi-Fi module (Inferred from the program of the backpack), so it cannot make transfers faster, and a wrong value could leave the device unresponsive.

## See also

- [Display and color](display-and-color.md)
- [Device memory](device-memory.md)
- [Program format](../reference/program-format.md)
