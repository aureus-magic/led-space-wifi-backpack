# Wi-Fi LED backpack driver and protocol (LED Space app, 64 × 64 RGB panel)

[![CI](https://github.com/aureus-magic/led-space-wifi-backpack/actions/workflows/ci.yml/badge.svg)](https://github.com/aureus-magic/led-space-wifi-backpack/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![Platforms: macOS | Linux](https://img.shields.io/badge/platform-macOS%20%7C%20Linux-lightgrey.svg)

**ledpack** is an open-source driver and a complete protocol description for **Wi-Fi LED
backpacks** with a square **64 × 64 full-color LED screen** that work with the **LED Space**
app (iOS "LED Space", Android "LED space", `com.yj.led`) by Shenzhen Yanse Technology. The
backpack opens its own Wi-Fi network named `YS…`. The driver talks to it directly from a
computer: it shows pictures, animated GIFs, scrolling text and a clock, stores and switches
programs, updates the screen live and sets the brightness, without the phone app.

The repository also documents what the backpack is made of and how it behaves: the UDP
protocol, the program format, the controller board and LED panel components, timings, color
depth, brightness levels and what survives a power cut. The findings come from tests on a
real unit and from the official app, and the reference pages mark the source of each one.

## Is this your backpack?

The driver works with backpacks that match this table. The brand on the backpack does not
matter; the app, the Wi-Fi network and the boards do.

| Identifier | Value |
|---|---|
| Product | Backpack with a square LED screen of 64 × 64 pixels (about 25 × 25 cm), powered by a USB power bank |
| Official app | iOS **LED Space** (App Store id1431362600); Android **LED space** (`com.yj.led`) |
| Wi-Fi network of the backpack | `YS` followed by the device ID, for example `YS0123456789`; factory default password `12345678` |
| Backpack address | `192.168.43.1`, UDP port 9090 |
| Controller board | `EX-YW-V01S02`: GigaDevice GD32F105RBT6 MCU, 99IOT AFW121T Wi-Fi module (Realtek RTL8710BX), GD25Q127 16 MB flash |
| Firmware | `EXYW-A#GGMJXZ_V2.7.4#V08` (`ledpack info` prints it) |
| LED panel | `P3.75-2121-32S-64X64-V1.2`: 3.75 mm pitch, 2121 LEDs, 1/32 scan, HUB75E, ICN2037BP column drivers |
| Electronics maker | 深圳市研色科技有限公司, Shenzhen Yanse Technology Co., Ltd. (brand BiosLed) |

To check without opening the backpack: switch it on, look for a Wi-Fi network that starts
with `YS`, join it and run `ledpack info`. See [Hardware](docs/reference/hardware.md) for
more identification details.

<p>
  <img src="docs/images/controller-board.jpg" alt="Controller board EX-YW-V01S02 with a GD32F105RBT6 MCU, an AFW121T (RTL8710BX) Wi-Fi module and a 16 MB SPI flash, with numbered parts" width="490">
  <img src="docs/images/panel-back.jpg" alt="Back of the 64 × 64 LED panel P3.75-2121-32S-64X64-V1.2 with labeled parts and the EX-YW-V01S02 controller board" width="300">
</p>

*The controller board and the back of the panel. Details: [Hardware](docs/reference/hardware.md).*

**Not covered:**

- **Bluetooth backpacks.** Many backpacks with Yanse electronics use Bluetooth LE instead of
  Wi-Fi, often with the "LOY SPACE" app. They are sold under brand names such as Nyan Gear,
  LOY Bags, Gelrova, KWQ, Welaso and HypeBrother. Their protocol is different; see
  [Related projects](#related-projects).
- **Other controller boards.** A later panel revision (`V1.5`, 2020) ships with a different
  controller board. The driver may not work with it.
- **The "ledpack" app by Onbon** (BX controllers). It is a different product family with the
  same name.

## Features

- **Pictures.** PNG, JPEG, GIF, WebP and other formats, scaled to fit with the aspect ratio
  kept. Without dependencies, 64 × 64 PPM and BMP files work everywhere, and macOS reads other
  formats through `sips`.
- **Animations.** Animated GIF, PNG and WebP files with their own frame delays, or a sequence
  of files with your own delays.
- **Text and clock.** Text in the backpack's built-in font (ASCII and Chinese, GB2312) with
  28 entry effects (including continuous scrolling) and 16 borders. A clock that the backpack updates by
  itself.
- **Live screen.** A picture appears in about 0.5 s without being saved and without a blank
  frame. A 16 × 16 area updates in about 0.1 s.
- **Programs.** Up to 125 stored programs. Switch between them in 28 to 88 ms, play one for a
  set time, or set a daily schedule without uploading again.
- **Settings.** Brightness (15 levels), screen on and off, clock, firmware version screen.
- **Python API.** One file, standard library only. Import `ledpack` to build your own tools.
- **Documentation.** Protocol, program format, hardware, timings and limits, written so that
  you can write your own driver in any language.

## Requirements

- A computer with 2.4 GHz Wi-Fi.
- Python 3.9 or later.
- macOS or Linux. Windows is not tested.
- Optional: [Pillow](https://python-pillow.org/), for any image format and size and for
  animated files.

## Quick start

1. Get the code:

   ```bash
   git clone https://github.com/aureus-magic/led-space-wifi-backpack.git
   cd led-space-wifi-backpack
   ```

2. Install the `ledpack` command and Pillow in a virtual environment:

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install ".[images]"
   source .venv/bin/activate
   ```

   You can also skip the installation and run `python3 ledpack.py <command>` instead of
   `ledpack <command>`.

3. Switch the backpack on and join its Wi-Fi network (`YS…`, default password `12345678`).

4. Check the connection:

   ```bash
   ledpack info
   ```

5. Show the test pattern, a text and a picture:

   ```bash
   ledpack image examples/test-pattern.ppm
   ledpack text "HELLO" --color ffff00 --anim 0
   ledpack image photo.jpg
   ```

For a step-by-step walkthrough, read [Get started](docs/getting-started.md).

## Documentation

| Type | Pages |
|---|---|
| Tutorial | [Get started](docs/getting-started.md) |
| How-to guides | [Connect to the backpack](docs/how-to/connect-to-the-backpack.md) · [Show images and animations](docs/how-to/show-images-and-animations.md) · [Show text and a clock](docs/how-to/show-text-and-clock.md) · [Update the screen live](docs/how-to/update-the-screen-live.md) · [Manage programs](docs/how-to/manage-programs.md) · [Troubleshooting](docs/how-to/troubleshooting.md) |
| Reference | [Command line](docs/reference/command-line.md) · [Python API](docs/reference/python-api.md) · [Network protocol](docs/reference/protocol.md) · [Program format](docs/reference/program-format.md) · [Hardware](docs/reference/hardware.md) |
| Explanation | [How it works](docs/explanation/how-it-works.md) · [Display and color](docs/explanation/display-and-color.md) · [Transfer speed](docs/explanation/transfer-speed.md) · [Device memory](docs/explanation/device-memory.md) · [Limitations and test status](docs/explanation/limitations.md) |

## How it works

```text
computer (ledpack) ── Wi-Fi, UDP 9001 → 9090 ──► Wi-Fi module AFW121T (RTL8710BX)
                                                        │
                                                        ▼
                         16 MB flash ◄── MCU GD32F105 ──► 64 × 64 LED panel (HUB75E, 1/32 scan)
```

The backpack is a Wi-Fi access point at `192.168.43.1`. Each UDP datagram carries one frame:
`AA 55`, a sequence number, a command, TLV data and a 16-bit checksum. The backpack
acknowledges every frame. A picture travels as 5 bit planes per color in 1024-byte chunks and
is stored in flash as a program, or shown in a live window that is not stored. The panel
shows 32 levels per color with a linear response, so the driver applies a gamma of 1.6, like
the official app. See [How it works](docs/explanation/how-it-works.md) and
[Network protocol](docs/reference/protocol.md).

## Project status

Version 0.9.0, beta. The driver was developed and tested with one backpack (firmware
`EXYW-A#GGMJXZ_V2.7.4#V08`) on macOS 26. Linux is not yet tested with a backpack; the
offline tests run on Linux in CI. Windows is not tested. For details, see
[Limitations and test status](docs/explanation/limitations.md).

Reports from other units, firmware versions and operating systems are welcome. See
[Contributing](CONTRIBUTING.md).

## Related repositories

| Repository | Use it for |
|---|---|
| [ledpack-firmware](https://github.com/aureus-magic/ledpack-firmware) | Open firmware for the same controller board, with its own driver, the tools to install it, and a technical comparison with the factory firmware. You need an SWD programmer |
| [ledpack-factory-firmware](https://github.com/aureus-magic/ledpack-factory-firmware) | Images of the factory firmware `V2.7.4`, for repair and for the way back from the open firmware |

The driver in this repository works only with the factory firmware.

## Related projects

These projects target related backpacks:

- [jxstjoeii/led-backpack-hud](https://github.com/jxstjoeii/led-backpack-hud): a Bluetooth
  64 × 64 backpack with a sister controller (`EXYB-AS`) and the LOY SPACE app.
- [Dujonkev/loy-backpack](https://github.com/Dujonkev/loy-backpack): Home Assistant
  integration for Bluetooth LOY backpacks.
- [jakozaur/nyan-led-skills](https://github.com/jakozaur/nyan-led-skills): the Bluetooth LE
  protocol of the Bluetooth version.
- [SmartMatrix community: "Modify 64x64 matrix"](https://community.pixelmatix.com/t/modify-64x64-matrix/587):
  a backpack with the same construction (GD32F105 controller) and how to drive its HUB75
  panel from your own controller.
- [Arduino forum: "led matrix 64x64 pixels"](https://forum.arduino.cc/t/led-matrix-64x64-pixels/629345):
  a 25 × 25 cm Wi-Fi panel controlled from a phone.

## Other languages

- **Deutsch:** Open-Source-Treiber und Protokollbeschreibung für WLAN-LED-Rucksäcke mit
  64 × 64-RGB-Display und der App „LED Space“ (WLAN-Netz `YS…`): Bilder, GIF-Animationen,
  Laufschrift und Uhr vom Computer aus, unter macOS und Linux, ohne die Hersteller-App.
- **Español:** controlador de código abierto y descripción del protocolo para mochilas LED
  Wi-Fi con pantalla RGB de 64 × 64 y la app «LED Space» (red Wi-Fi `YS…`): imágenes,
  animaciones GIF, texto desplazable y reloj desde el ordenador, en macOS y Linux, sin la app
  del fabricante.
- **Français :** pilote open source et description du protocole pour les sacs à dos LED Wi-Fi
  avec écran RVB 64 × 64 et l'application « LED Space » (réseau Wi-Fi `YS…`) : images,
  animations GIF, texte défilant et horloge depuis l'ordinateur, sous macOS et Linux, sans
  l'application du fabricant.
- **Italiano:** driver open source e descrizione del protocollo per zaini LED Wi-Fi con
  schermo RGB 64 × 64 e l'app "LED Space" (rete Wi-Fi `YS…`): immagini, animazioni GIF, testo
  scorrevole e orologio dal computer, su macOS e Linux, senza l'app del produttore.
- **Português:** driver de código aberto e descrição do protocolo para mochilas LED Wi-Fi com
  tela RGB 64 × 64 e o app "LED Space" (rede Wi-Fi `YS…`): imagens, animações GIF, texto
  rolante e relógio a partir do computador, no macOS e Linux, sem o app do fabricante.
- **中文：** 研色科技 WiFi LED 背包屏（64 × 64 全彩，App「LED Space」，WiFi 热点 `YS…`）的开源驱动和协议文档：
  在 macOS 和 Linux 电脑上发送图片、GIF 动画、滚动文字和时钟，无需官方 App。

### Po polsku

Otwarty sterownik i pełny opis protokołu **plecaka LED z Wi-Fi** z kwadratowym ekranem
**64 × 64 RGB**, obsługiwanego przez aplikację **LED Space** (Android: „LED space”,
`com.yj.led`). Plecak tworzy własną sieć Wi-Fi `YS…` (domyślne hasło `12345678`). Sterownik
wysyła z komputera (macOS, Linux) obrazy, animacje GIF, przewijany tekst i zegar, przełącza
zapisane programy i ustawia jasność, bez aplikacji producenta. Instalacja: zobacz
[Quick start](#quick-start) powyżej. Dokumentacja jest po angielsku.

## Contributing

Bug reports, results from other units and pull requests are welcome. Read
[CONTRIBUTING.md](CONTRIBUTING.md) before you open a pull request. To report a security
problem, follow [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE).

## Disclaimer

This is an independent project. It is not affiliated with, endorsed by or supported by
Shenzhen Yanse Technology Co., Ltd., the app publishers or any seller of these backpacks.
Product names and trademarks belong to their owners and are used here only to identify
compatible hardware.

The protocol was documented by testing the backpack through its Wi-Fi interface, by reading
the markings on its circuit boards and by analysing the official Android app, for the
purpose of interoperability. This repository contains no code, binaries or documents from
the vendor.

The driver does not send firmware updates or Wi-Fi settings. The software is provided "as
is", without warranty of any kind. Use it at your own risk.
