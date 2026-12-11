# Device memory

This page explains what the backpack keeps after the power is cut, what it forgets, how it starts up, and the rules by which it plays programs. Statuses refer to the reference unit (firmware `EXYW-A#GGMJXZ_V2.7.4#V08`). The tests cut the power by unplugging the USB plug for at least 10 s.

## What survives a power cut

| Item | After power-off | Status |
|---|---|---|
| Programs written with the save flag (the driver's `image`, `text` and `clock` commands) | kept | Verified |
| Brightness (`ledpack light`) | kept | Verified |
| Schedule from `ledpack order` | kept; the cycle continues after start | Verified |
| Text replaced with `ledpack text --update` | kept (the new text is written to flash) | Verified |
| Daily timers (screen-on period, brightness by hour) | kept | Verified |
| `delay_start` value | kept (a stored value of 5 was still 5) | Verified |
| `play N` (show only program N) | lost; the device plays all programs again | Verified |
| Live window (`ledpack live`) | lost; program 1 stays complete | Verified |
| Clock | lost; restarts at 2000-01-01 00:00 | Verified |
| RAM-only programs (written without the save flag) | lost; they also erase the saved content of their slot | Verified (one try) |

A RAM-only program is not kept after a restart. Writing one into a slot also removes the previously saved program in that slot, so keep live content and RAM-only programs in a separate slot, not in a slot that must survive.

The backpack has no way to report which programs, schedule or timers it holds (see [Limitations](limitations.md)). Keep your own list of what you uploaded.

## Flash wear

The flash chip has a limited number of write cycles. Which actions write to flash:

| Action | Writes to flash |
|---|---|
| Uploading a program (`image`, `text`, `clock`) | yes |
| `text --update` | yes |
| `light N` | probably, for every change (Inferred from the fact that it persists) |
| `play N` | no (RAM only; Verified) |
| `play all`, `play next` | probably not (Inferred; not tested) |
| Live window | no |
| `power on` / `power off` | not tested |

`play N` can be used as often as you like, also as an animation between stored programs. Do not change the brightness every few seconds. The driver reads the current brightness first and does not send a value that is already set.

## Startup behavior

- After power-up the screen stays dark until the first program is shown. In the test the picture appeared about 0.6 s after the device started.
- With no programs stored, the backpack shows its default screen, the words "Amusing LED" in red and cyan.
- The clock restarts at 2000-01-01 00:00. It has no battery. It also runs about 0.1 % slow (about 3.6 s per hour), so set it again from time to time. Every driver command except `info`, `get`, `live` and `play` sets it to the computer's time first.
- Daily timers are stored, but after a restart they run on the wrong clock until the clock is set. A screen-on period that excludes midnight (for example 08:00–22:00 set in the official app) leaves the screen dark after every power-up. To fix it, set the clock or send `ledpack power on`, which also clears the timers. The same applies to brightness by hour: after a restart the entry for 00:00 applies (in the test level 6 was used instead of 15).
- `ledpack info` shows the clock, the brightness and the daily timers. `ledpack light N` replaces a brightness schedule with a fixed level, and `ledpack power on` removes a screen-on period.
- A schedule keeps running after a restart. The cycle is counted from 00:00 of the backpack clock, so it runs on the wrong time of day until the clock is set, but it does not stop.

## How programs are played

The backpack plays programs in number order (1 to 125) and repeats. Each program plays for its own time (`--stay`, `--loops` or `--seconds`).

| Command | Behavior | Status |
|---|---|---|
| `play N` | Shows only program N (the driver sets about 9 h), until another command. Also works for an empty number; the reply is OK, so empty numbers can not be detected this way. | Verified |
| `play N --seconds S` (or `--loops K`) | Shows program N for S seconds (or K loops), then continues with the next program | Verified |
| `play next` | Goes to the next program at once (in under 0.4 s), then the normal cycle continues. Also ends `play N`. | Verified |
| `play all` | Returns to the normal cycle, starting from the program numbered one below the current one. When the current program is 1, it starts from the last program. Missing numbers are skipped. | Verified (11 cases) |

Examples of `play all` with programs 1 to 4: from program 3 it starts at 2; from program 1 it starts at 4 (the last). Without program 2, from program 3 it starts at 1. Which program was playing earlier does not matter.

### Schedule rules

`ledpack order 3 1 2:20` sets a schedule for the whole day. The device repeats it from 00:00 of its own clock. The driver starts the first entry when it sends the command, with a tolerance of about 1 s. The official app does not send schedules.

| Situation | Behavior | Status |
|---|---|---|
| Schedule active | It decides both the order and the time of each program; the program's own time is ignored | Verified |
| Gap in the schedule, missing program, end of the schedule | Normal cycle, starting from program 1 | Verified |
| `play N` | Wins over the schedule and shows N until changed | Verified |
| `play all`, `play next`, uploading a program | Do not end the schedule. One program plays, then the screen returns to the schedule. | Verified |
| `delete N` for a program in the schedule | The device plays the normal cycle without it, with no black screen | Verified |
| Power cut | The schedule stays | Verified |
| `ledpack order off` | The only command that ends the schedule. The current program finishes its time, then the normal cycle continues. | Verified |

Segments longer than 255 s and segments of exactly 255 s work; the boundaries were exact to about 0.5 s. The limit is 18,000 entries per day. A reading with `get` does not show the schedule.

## See also

- [Limitations](limitations.md)
- [Manage programs](../how-to/manage-programs.md)
- [Command-line reference](../reference/command-line.md)
