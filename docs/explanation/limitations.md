# Limitations

This page lists what was tested, what the firmware does not support, which questions are still open, and which commands the driver deliberately never sends.

## Test status

| Item | Status |
|---|---|
| Hardware | One unit: controller board EX-YW-V01S02, firmware `EXYW-A#GGMJXZ_V2.7.4#V08`, panel `P3.75-2121-32S-64X64-V1.2` |
| Test period | December 2026 |
| Driver on macOS | Run against the unit (macOS 26, Python 3.9) |
| Driver on Linux | Not tested on hardware; the self-test runs without a device |
| Driver on Windows | Not tested |

Other units or firmware versions may behave differently. Every "Verified" statement in this documentation refers to the unit above.

## Not supported by this firmware

These commands exist in the official app's protocol library, but this firmware rejects them with error code 3 (Not supported). For `RTDraw`, `game` and `ani_num`, a camera also showed no change on the screen.

| Feature | Notes |
|---|---|
| Screen rotation (`rotate`) | rejected |
| Bluetooth control (`bluetooth`) | rejected |
| Live drawing (`RTDraw`) | rejected |
| Game mode (`game`) | rejected |
| Animated counters (`ani_num`) | rejected |
| `ts_pgm_upload` | rejected |
| `param_inspect` | rejected |
| Palette image format `YSTP01` | error code 9 (unknown data format) |

## Other limits

- **No reading back.** The backpack can not report the stored images, the list of programs, the schedule or which program numbers are in use. `get` returns only device parameters. `play N` on an empty number still returns OK. Keep your own list of what you uploaded.
- **No USB data.** The USB cable of the backpack only carries power.
- **2.4 GHz only.** The Wi-Fi module works only on 2.4 GHz.
- **Programs.** The driver uses program numbers 1 to 125. Numbers 126 to 128 are temporary slots of the official app.
- **Text.** Built-in fonts support GB2312 only (see [Display and color](display-and-color.md)).
- **No compression and at most 5 visible bits per channel** (see [Transfer speed](transfer-speed.md)).
- **Clock.** No battery; see [Device memory](device-memory.md).

## Open questions

| Question | What is known |
|---|---|
| Unit of `delay_start` | A value of 5 did not delay the picture by 5 s after power-up (the picture appeared about 0.6 s after start). The unit may be milliseconds, or the value may mean something else. Not tested with a larger value. |
| Read-only tags 07, 0b and 2a | Tag 07 reads `ff ff` and tag 2a reads 30000. Neither changed with playback. Their meaning is unknown. |
| Entry effects 11, 12 and 26 | Nothing visible within 4 s. They may be very slow. The driver does not accept them. |
| Shortest animation frame time | Not measured. Delays of 50 ms and 100 ms worked. The real frame rate is unknown. |
| Largest animation | Not measured. |
| Refresh rate of the panel | About 83 Hz, computed from the timer settings in the program of the backpack. Not measured with an instrument. |
| Wi-Fi station mode | Not tested. `get param_wifi` reports the mode `coe` (access point plus station) and the factory station settings: network `ledled`, password `12345678`. Whether the backpack joins such a network was not tested. |
| Several screen-on periods in the daily timer | Not tested. The driver sends no timers, and the app library sends only one period. |
| Weekday bits in the daily timer | The value `7f` (every day) works. Other days are not tested. |
| Pipeline when a frame is lost | The driver resends after 2 s. This was tested only against a simulated device. On the real unit with 2 frames in flight, no frame was lost. |
| Live window in a program other than 1 | Not tested. |
| Which action ended `play N` after a timer toggled the screen | Not separated (screen toggle by timer or clock jumps). |
| Whether the `power on` state persists | Not tested after a power cut. |

## Commands the driver deliberately never sends

These commands can change network settings, the device identity or the firmware, and a wrong value could leave the backpack unreachable. They were not tested, and the driver does not send them:

`upgrade`, `param_wifi`, `param_net`, `param_svr`, `set_id`, `baudrate`, `param_dev`, `tab_scan`, `config_pgm`, `delete format`, `gamma`, `param_io`, `expend`.

## Measurement uncertainty

- Brightness, color and timing were measured with a phone camera. Timing has a resolution of about 33 ms.
- The camera sees green as turquoise and white as bluish, so simple color thresholds fail. Yellow looks almost white.
- Absolute luminance (about 100–300 cd/m²) is an estimate with an uncertainty of about a factor of 2.
- Brightness levels were measured through a paper diffuser. The upper levels are less certain because the camera compresses bright values.
- The camera blurs the dots and burns out their centers, so the size of the lit area (about 1–1.5 mm) is an upper estimate.
- Some results come from one or a few tries and are marked as such (for example the loss of the saved content of a slot by a RAM-only program).

## See also

- [How it works](how-it-works.md)
- [Device memory](device-memory.md)
- [Troubleshooting](../how-to/troubleshooting.md)
