# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Labeled photos of the controller board and of the front and back of the panel, in
  the README and on the [Hardware](docs/reference/hardware.md) page.
- Links to the repositories with the open firmware and with the images of the factory
  firmware, in the README.

### Removed

- A link to a datasheet of the Wi-Fi chip that is not a public document.

### Fixed

- Documentation, after the program of the backpack was read and analyzed:
  - the holes of J4 are open, and J4 is the SWD port of the MCU;
  - the functions of the button SW1;
  - the refresh rate, about 83 Hz (computed);
  - the serial link between the Wi-Fi module and the MCU runs at 230400 baud and limits the
    transfer speed; the `baudrate` setting belongs to the port J5;
  - the number on the antenna is 479500001, also in the photo of the panel.
- Two links to GigaDevice documents that no longer answered.

## [0.9.0] - 2026-12-11

First public release.

### Added

- Wi-Fi driver for LED backpacks with a 64 × 64 RGB panel and the LED Space app (controller
  EX-YW-V01S02, firmware `EXYW-A#GGMJXZ_V2.7.4#V08`): UDP framing, acknowledgements, resend
  of lost frames, two frames in flight, merged nodes.
- `ledpack` command with `info`, `get`, `light`, `power`, `image`, `text`, `clock`,
  `settime`, `live`, `play`, `order`, `delete`, `clear`, `idscreen`, `blank` and `selftest`.
- Images in any format and size with Pillow (optional), exact-size PPM and BMP without
  dependencies, and other formats through `sips` on macOS. Pictures are scaled to fit with
  the aspect ratio kept.
- Animations from animated GIF, PNG and WebP files with their own frame delays, or from
  several files with `--delay`.
- Live window (`live`): a picture without saving and without a blank frame, full screen or
  a rectangle, 1 to 5 bits per color.
- Daily schedule (`order`), timed play (`play N --seconds S`), text update in place
  (`text --update`).
- Gamma 1.6, like the official app (`--raw` turns it off).
- On macOS, a single Wi-Fi off and on when the Mac has no network address.
- Documentation: tutorial, how-to guides, reference (command line, Python API, network
  protocol, program format, hardware) and explanation pages.

[Unreleased]: https://github.com/aureus-magic/led-space-wifi-backpack/compare/v0.9.0...HEAD
[0.9.0]: https://github.com/aureus-magic/led-space-wifi-backpack/releases/tag/v0.9.0
