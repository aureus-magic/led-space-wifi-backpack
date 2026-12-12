# How it works

This page explains how a picture travels from your computer to the 64 × 64 panel, and what the backpack keeps in memory. For the byte-level details, see the [protocol reference](../reference/protocol.md) and the [program format](../reference/program-format.md). For the parts involved, see [Hardware](../reference/hardware.md).

## The path of a picture

1. The host (the driver, or the official app) builds a program: the content of one numbered slot.
2. The host splits the program into frames and sends them over UDP to the backpack's Wi-Fi network (port 9090). The backpack creates this network itself, so no router is involved.
3. The Wi-Fi module receives each frame and passes it on to the MCU over a serial link.
4. The MCU parses the frame. It writes the data to the SPI flash (a stored program) or keeps it in RAM (a live window), then sends an acknowledgement back.
5. The MCU refreshes the panel all the time. It scans the 32 row pairs in turn and splits each color channel into 5 bit planes. Each plane is shown for a time proportional to its weight (bit-angle modulation). The column drivers hold a constant current and cannot make gray levels themselves.

The result is 32 levels per channel. Brightness is linear: the backpack applies no gamma curve, so the sender must. The driver applies gamma 1.6, like the official app. See [Display and color](display-and-color.md).

The backpack acknowledges every frame. The official app waits for each acknowledgement before it sends the next frame; the driver keeps two frames in flight, which roughly halves the upload time. Status: Verified for the acknowledgements, the two-frame window and the linear brightness. The refresh details in step 5 are Inferred from the driver chips and the measured brightness.

## Content model

- A **program** is a numbered slot. Users see numbers 1 to 125. On the wire the index is the number minus 1.
- The backpack plays all stored programs in turn, in number order. A daily schedule can change the order and the times.
- A program has one or more **regions**: rectangles of the screen. Region 0 is the main one.
- A region holds **items**: text, images, animations or a clock.
- Each item can have an **effect**, such as scrolling, and each program has a display time.

## The live window

The live window is region 1 written over program 1 with `rt_show` (`ledpack live`). The window keeps its old content until the last chunk arrives and then switches, without blanking the screen and without writing to flash. Because the window belongs to program 1, you see it only while program 1 plays. Use `ledpack play 1` to keep it on screen.

## Flash and RAM

Programs live in flash and survive a power loss. The brightness setting survives too (it is probably stored in flash). The live window, the choice made with `play N`, and the clock live in RAM and are gone after a restart. The daily schedule and the daily timers are kept. [Device memory](device-memory.md) lists what is stored where. Status: Verified with a power-cut test.

## Where the time goes

With the driver, a full 64 × 64 image takes about 0.5 s as a live window and about 1.3 s as a stored program; the official app needs about 2.2 s. The radio is not the bottleneck. Each frame costs about 55 ms in fixed time plus about 59 µs per byte. Of the time per byte, 43 µs are the serial link between the Wi-Fi module and the MCU, which runs at 230400 baud. The backpack can hold only one waiting frame while it processes another. Large chunks of 1024 B are therefore the most efficient. See [Transfer speed](transfer-speed.md) for the measurements (Verified).

## What you cannot read back

The backpack answers queries for settings, such as brightness, firmware version and clock. It has no command to return stored programs or a list of them. The host must keep its own record of what it has sent (Verified, as far as the official app's command set goes).
