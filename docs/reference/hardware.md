# Hardware

This page describes the backpack's outside features, its two circuit boards, the signal path between them, and the power supply. Use it to identify your unit without opening it and to check what you can expect from the display.

Status labels: **Verified** (tested or read from the board of the reference unit), **Datasheet** (from a public datasheet), **Inferred** (a conclusion, not tested directly). The reference unit has controller board EX-YW-V01S02, firmware `EXYW-A#GGMJXZ_V2.7.4#V08`, and panel PCB `P3.75-2121-32S-64X64-V1.2`. Other units may differ.

## Identify your backpack

| Feature | What to look for | Status |
|---|---|---|
| Panel | About 250 × 250 mm, black frame, 64 × 64 square LED dots | Verified |
| Power cable | A USB-A plug on a 2-wire cable, soldered into the panel | Verified |
| Wi-Fi network | A network named `YS` followed by the device ID (for example `YS0123456789`), protected by a password; factory default password `12345678` | Verified |
| Official app | "LED Space" (iOS) or "LED space" (Android, `com.yj.led`) by Shenzhen Yanse Technology | Verified |
| Controller board label | `EX-YW-V01S02`, dated `2018.07.25` | Verified |
| Panel PCB label | `P3.75-2121-32S-64X64-V1.2`, dated `2018.10.14` | Verified |
| Firmware string | `EXYW-A#GGMJXZ_V2.7.4#V08` (see [Factory firmware](#factory-firmware)) | Verified |

![Front of the 64 × 64 LED panel, switched off: a black grid of square LED windows](../images/panel-front.jpg)

*The front of the panel, switched off.*

You can read the firmware string without opening the backpack. Run `ledpack info`, or run `ledpack idscreen on` to show it on the panel.

The same panel PCB also appears in a later revision, `V1.5` dated `2020.09.24`, in seller photos. That product has a different controller board. The protocol and the driver in this repository may not work with it (Inferred).

## Specifications

| Parameter | Value | Status |
|---|---|---|
| Resolution | 64 × 64 pixels, RGB | Verified |
| Pixel pitch | 3.75 mm | Verified (printed on the panel PCB) |
| LED package | 2121 (2.1 × 2.1 mm), one red, green and blue chip per pixel | Verified (printed on the panel PCB) |
| LED field | 64 × 3.75 mm = 240 mm | Inferred |
| Outer size | 249 mm ± 1 mm square (a ruler measurement) | Verified |
| Visible light spot | About 1 to 1.5 mm per LED, so light leaves about 7 to 16 % of the surface | Verified |
| Scan | 1/32: row address A to E (HUB75E), two halves of 32 rows | Verified (address lines); Inferred (decoding, see below) |
| Color depth | 5 bits per channel, 32 levels, 32,768 colors | Verified |
| Brightness | 15 levels (`ledpack light 1..15`); see [Display and color](../explanation/display-and-color.md) | Verified |
| Luminance, full white at brightness 15 | About 100 to 300 cd/m², uncertain by about a factor of 2 | Inferred (camera measurement through a sheet of paper) |
| Power | 5 V over USB | Verified |
| Current at full white | Upper bound about 3.1 A, computed from the R-EXT resistors; a forum measurement of a similar panel gives 1.58 A | Inferred |
| Wi-Fi | 802.11 b/g/n, 2.4 GHz only | Datasheet |
| Program storage | 16 MB SPI NOR flash | Verified (chip marking) |
| Program slots | The backpack reports 128; the driver uses programs 1 to 125 | Verified |
| USB data lines | None: the cable has 2 wires | Verified |
| Real-time clock | No battery backup: after power-up the clock restarts at 2000-01-01 00:00; it runs about 0.1 % slow | Verified |

## Controller board components

The controller board is the small board on the back of the panel.

![Controller board EX-YW-V01S02 with numbered parts: U4 Wi-Fi module AFW121T (RTL8710BX), U5 MCU GD32F105RBT6, U7 16 MB SPI flash GD25Q127, Y1 12 MHz crystal, J5 and J4 headers, status LEDs, log UART pads of the Wi-Fi module and SW1](../images/controller-board.jpg)

*The controller board EX-YW-V01S02, with the device-ID sticker removed from the Wi-Fi module.*

| Ref. | Part | Key specifications | Status |
|---|---|---|---|
| U5 | GigaDevice GD32F105RBT6 (the MCU) | ARM Cortex-M3 up to 108 MHz, 128 KB flash, 64 KB SRAM, LQFP-64. Marking `GD32F105 RBT6`, date code `AJ1948` | Verified (marking); Datasheet (specs) |
| U7 | GigaDevice GD25Q127CSIG | 128 Mbit (16 MB) SPI NOR flash, SOIC-8 | Verified (marking); Datasheet |
| U4 | 99IOT AFW121T (Wi-Fi module, Realtek RTL8710BX) | 802.11 b/g/n 2.4 GHz, Cortex-M4F 62.5 MHz, 256 KB SRAM, 1 MB flash | Verified (marking); Datasheet |
| Y1 | 12.000 MHz crystal | MCU clock | Verified |
| - | No 32.768 kHz crystal and no pads for one | - | Verified |
| U8 | 5-pin SOT-23 part near the "5V" print | Probably a 5 V to 3.3 V regulator; the marking is unreadable | Inferred |
| D2 | Small diode marked `T4` | Probably a 1N4148WS | Inferred |
| LED2 | Red LED | Power | Verified |
| 3 LEDs | Blue, printed SMART, SOCKET, LINK | Wi-Fi status indicators | Verified (labels); Inferred (function) |
| SW1 | Push button | Connects the MCU pin PA0 to ground. Held for 3 s while you switch the backpack on, it resets the settings, including the Wi-Fi password, to their defaults and removes all stored programs; the device ID stays. Held for 3 to 10 s during operation and then released, it shows information pages and test pictures | Verified (connection); Inferred (functions: read from the program of the backpack, not tried on it) |
| J3 | Two pads | Function unknown | - |
| J4 | Four pads, printed `G`, `JTCK`, `JTMS`, `3.3V` | SWD port of the MCU. The holes are open, not filled with solder | Verified |
| J5 | Four pads, printed `G`, `RX3`, `TX3`, `3.3V` | UART of the MCU | Verified (labels); Inferred (function) |
| LOG_TXD, LOG_RXD, GND | Three pads next to the Wi-Fi module | Log UART of the Wi-Fi module | Verified (labels); Datasheet (function) |

The Wi-Fi module's antenna pin connects to a thin coax cable that leads to the antenna on the panel (see below).

## Panel components

The panel's rear side carries the following parts. The drivers are labeled UR1-8, UG1-8 and UB1-8 (columns) and Q1-Q8 (rows).

![Back of the LED panel P3.75-2121-32S-64X64-V1.2 with labels: 24 ICN2037BP column drivers in 8 groups of 3, 8 TC7258GN row drivers, U1 and U2 buffers (probably SM245T), U3 SM74HC04, the controller board, the 5 V input pads and the antenna](../images/panel-back.jpg)

*The back of the panel, with the controller board at the bottom left. The device-ID sticker is masked.*

| Part | Quantity | Function | Key specifications | Status |
|---|---|---|---|---|
| Chipone ICN2037BP | 24 | Column drivers, 16 channels each | Constant-current outputs with no PWM, so the MCU must do bit-angle modulation. Output range 3 to 45 mA | Verified (marking); Datasheet |
| Fine Made TC7258GN | 8 | Row drivers | 3-to-8 decoder (as in a 74HC138) and 8 power switches, 130 mΩ each, 2.5 A operating, 3 A maximum, overcurrent and short-circuit protection. Input levels at 5 V: high at least 3 V, low at most 2 V | Verified (marking on Q2 to Q8); Datasheet |
| Sunmoon SM245T? | 2 (U1, U2) | Input buffers | TSSOP-20, 74HC245 function. The last letter of the marking is uncertain, and the one datasheet found for this family is SM245TS | Verified (family, package); Inferred (exact type) |
| Sunmoon SM74HC04 | 1 (U3) | Inverter, six per package | SOP-14 | Verified (marking) |
| R-EXT resistors | per driver group | Set the LED current | Codes `21B`, `35B`, `56B` for red, green, blue | Verified (groups 2, 3, 5) |
| Capacitors | CD1 | Supply buffer | 220 µF; CD2 to CD5 are not populated | Verified |
| Antenna | 1 | Wi-Fi | Flexible Molex 479500001 (2.4 and 5 GHz), glued to the panel | Verified |

The marking on Q1 and U1 is not readable. They are assumed to match the other parts of the same kind (Inferred).

### LED current

The R-EXT codes are EIA-96 values. The ICN2037 datasheet gives the output current as:

```text
I_out = 1.232 V / R-EXT × 15
```

| Color | Code | R-EXT | LED current while its row is lit |
|---|---|---|---|
| Red | `21B` | 1.62 kΩ | 11.4 mA |
| Green | `35B` | 2.26 kΩ | 8.2 mA |
| Blue | `56B` | 3.74 kΩ | 4.9 mA |

A white pixel draws 24.5 mA while its row is lit (Inferred, computed). With 1/32 scan, each row is lit at most 1/32 of the time.

### Power pads

The power cable is soldered to the VCC and GND pads in the lower right corner of the panel. A footprint for a power connector (J2) is not populated.

## Board-to-board connection

The controller board connects to the panel through edge pads. There is no HUB75 connector and no ribbon cable. The signals are on the pads only. Read the printed labels along the two edges (Verified):

| Edge | Printed order |
|---|---|
| Color side | `VCC VCC NC NC GND B2 G2 R2 GND B1 G1 R1 GND` |
| Address side | `GND A B C D E GND CLK LAT OE GND ... GND` |

`VCC` is the 5 V supply from the panel to the controller board. R1, G1, B1 drive the upper half (rows 0 to 31) and R2, G2, B2 the lower half (rows 32 to 63) (Inferred from the HUB75E convention).

### How the panel decodes rows (Inferred)

This description follows from the part list and the datasheets. The traces were not followed.

- 8 row drivers with 8 outputs each give 64 rows: 4 drivers per half.
- Address lines A, B and C go to all 8 row drivers. Each driver decodes them to one of its 8 outputs.
- Address lines D and E, together with their inversions from the SM74HC04, drive the two enable inputs of each row driver. Exactly one of the 4 drivers in a half is active.
- The 2 buffers (16 channels) carry the 14 HUB75E signals: R1 G1 B1 R2 G2 B2, A to E, CLK, LAT, OE.
- 6 chains of 4 column drivers receive the color data: one chain for each of R, G and B in each half.

## Signal path

```text
Phone or computer
   |  Wi-Fi softAP "YS...", UDP port 9090
   v
Wi-Fi module (AFW121T, RTL8710BX)
   |  UART
   v
MCU (GD32F105RBT6) <---- SPI ----> flash (GD25Q127C, 16 MB)
   |  HUB75E signals on the edge pads
   v
Buffers (SM245T?) ---> column drivers (24 x ICN2037BP) ---> LEDs
                  \--> row drivers (8 x TC7258GN, with SM74HC04) ---> LEDs
```

The Wi-Fi module and the MCU talk over a UART at 230400 baud (Verified: read from the registers of the MCU). See [How it works](../explanation/how-it-works.md) for what each stage does.

## Power

- The panel runs from 5 V. A USB-A plug on a 2-wire cable supplies it (Verified).
- The cable has no USB data lines. You cannot program or control the backpack over USB, although the MCU has a USB interface (Verified).
- Worst case, with every output on all the time, the computed current is about 3.1 A (about 16 W). This is an upper bound (Inferred).
- A forum measurement of a similar panel (different column drivers) gives 1.58 A at full white, about 8 W (see [Same panel in other products](#same-panel-in-other-products)).
- If you use a power bank, choose one that supplies at least 2 A at 5 V and does not switch off at low load. A dark screen draws little current, and some banks turn off then (Inferred).

## Factory firmware

| Item | Value | Status |
|---|---|---|
| Version fields from `dev_info` | `EXYW-A#GGMJXZ` and `V2.7.4#V08` | Verified |
| Model field | `server` | Verified |
| Expend field | `gy` | Verified |
| Firmware screen (`ledpack idscreen on`) | `固件#0:EXYW-A#GGMJXZ_V2.7.4#V08` (固件 means firmware) | Verified |
| Default screen when no program is stored | The text "Amusing LED" in red and turquoise | Verified |
| Update over Wi-Fi | The official app (iOS 2.5.7 and later, Android 1.3.5.0) can update the firmware | From the app |

The driver in this repository does not update or replace firmware.

## Same panel in other products

Seller listings for model `KS-ISF-P3.75` ("Smart LED Backpack P3.75 64*64pixels", 250 × 250 mm) from KENSUN (Shenzhen Jingcan Opto-Tec) show the same panel PCB in revision V1.5 with a different controller board. The listings do not name the controller, the Wi-Fi module or the app. Much of the specification table is a template for LED cabinets. These seller claims differ from the measurements:

| Parameter | Seller claim | Reference unit | Comment |
|---|---|---|---|
| Scan | 1/16 | 1/32 | The claim is wrong. |
| Color depth | "16 bit", 1024 levels per channel | 5 bits per channel | Depends on the controller; the claim does not apply here. |
| Brightness control | 256 levels | 15 levels | Depends on the controller. |
| Luminance | at least 800, 2500 to 3000 and 4000 nit in three places | About 100 to 300 cd/m² | The listings contradict each other. |
| Power | 5 V (power bank) | 5 V over USB | Consistent. |

Two forum threads describe the same type of backpack:

- [Modify 64x64 matrix](https://community.pixelmatix.com/t/modify-64x64-matrix/587) (SmartMatrix community, January 2020). The same MCU and the same TC7258GN row drivers, but SM16017S column drivers instead of ICN2037BP. Production batches differ in panel chips while the HUB75 interface stays the same.
- [led matrix 64x64 pixels](https://forum.arduino.cc/t/led-matrix-64x64-pixels/629345) (Arduino forum, January 2020). A phone-controlled Wi-Fi panel of about 25 × 25 cm. Measured current: 1.58 A at full white.

## Datasheets

| Part | Document | URL |
|---|---|---|
| GD32F105RBT6 | GD32F105xx datasheet, Rev 2.4 | <https://www.gd32mcu.com/data/documents/datasheet/GD32F105xx%20Datasheet_Rev2.4.pdf> |
| GD32F105RBT6 | GD32F10x user manual, Rev 3.0 | <https://www.gd32mcu.com/data/documents/userManual/GD32F10x_User_Manual_Rev3.0.pdf> |
| GD25Q127CSIG | GD25Q127C datasheet, Rev 2.3 (copy) | <https://cdn.components.ru/media/PDF/8036804.pdf> |
| AFW121T | AFW121T datasheet, V3.0 (99IOT, Chinese) | <https://raw.githubusercontent.com/99iot/Data-book/HEAD/AFW121T%20CN%20V3.0.pdf> |
| RTL8710BX | Realtek Ameba-Z datasheet (copy) | <https://atta.szlcsc.com/upload/public/pdf/source/20190617/C398719_085365C05BBAEC53C288C6F02C0146F8.pdf> |
| ICN2037BP | ICN2037 datasheet, V2.0 (English; copy) | <https://www.eagerled.com/wp-content/uploads/2024/04/ICN2037_datasheet_EN_2017_V2.0.pdf> |
| TC7258GN | TC7258GN datasheet (Fine Made, Chinese) | <https://www.alldatasheet.com/datasheet-pdf/download/1147194/FUMAN/TC7258GN.html> |
| TC7258GN (twin) | TC7258E datasheet, same pinout and truth table | <https://atta.szlcsc.com/upload/public/pdf/source/20170814/C126213_1502678416616885991.pdf> |
| SM245T? | SM245TC datasheet (Sunmoon; the closest public document) | <https://atta.szlcsc.com/upload/public/pdf/source/20251202/57E04FECDA5D4E8390FEAACD08C2DD0C.pdf> |
| SM245T? | TI SN74HC245 (same function) | <https://www.ti.com/lit/ds/symlink/sn74hc245.pdf> |
| SM74HC04 | TI SN74HC04 (same function; no public link to the Sunmoon sheet) | <https://www.ti.com/lit/ds/symlink/sn74hc04.pdf> |
