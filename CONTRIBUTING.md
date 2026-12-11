# Contributing

Thank you for your interest in this project. Bug reports, results from other backpacks and
pull requests are welcome.

## Report a bug

Open an issue with the **Bug report** template. Include:

- The operating system and its version, and the Python version.
- The driver version (`ledpack --version`).
- The firmware string and the model that `ledpack info` prints.
- The exact command and the full error message.
- For display problems, a photo of the screen.

Remove personal data before you post output or photos:

- `ledpack info` prints the device ID. The Wi-Fi network name `YS…` contains it too.
- `ledpack get param_net` prints the MAC address, and `ledpack get param_wifi` prints the
  Wi-Fi password of the backpack.
- A sticker on the controller board shows the device ID. Cover it in photos.

## Report results from your backpack

The driver was developed with one backpack. Results from other units, firmware versions and
panel revisions help other people. Open an issue with the **Device report** template and
include the firmware string, the board labels and what works.

## Set up a development environment

```bash
git clone https://github.com/aureus-magic/led-space-wifi-backpack.git
cd led-space-wifi-backpack
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[images]"
```

## Run the tests

The tests do not need a backpack or a network:

```bash
.venv/bin/python -m unittest discover -s tests -v
python3 ledpack.py selftest
```

The tests that need Pillow or `sips` (macOS) are skipped when these are missing.

## Submit a pull request

1. Create a branch from `main`.
2. Keep each pull request to one change. Add or update tests for the change.
3. Run the tests.
4. Update the documentation in `docs/` if the behavior, an option or a default changes.
5. Add an entry under "Unreleased" in [CHANGELOG.md](CHANGELOG.md).

## Code style

- Python 3.9 compatible code, standard library only. Pillow stays optional.
- The driver is one file, `ledpack.py`, so that it works without installation. Keep it that
  way.
- Keep the code short and direct. Comments say why, not what.
- Frame building has no I/O. Keep it that way, so that it stays testable without hardware.

## Safety rules for hardware work

Do not add code that sends firmware updates or changes the network settings, the device ID,
the serial port settings or the scan parameters of the backpack. A wrong value can make the
backpack unreachable or unusable. Probing unknown commands can have the same effect.

Document new findings in [docs/reference/protocol.md](docs/reference/protocol.md) or
[docs/reference/program-format.md](docs/reference/program-format.md), with the evidence:
the frames sent, the reply, and what the screen showed.

## Documentation style

The documentation follows the [Google developer documentation style guide](https://developers.google.com/style)
and the [Diátaxis](https://diataxis.fr/) structure: tutorial, how-to guides, reference and
explanation. Write in the present tense and the second person, and state facts and
measurements, not opinions. Mark each finding as **Verified** (tested on a backpack),
**From the app** (taken from the official app), or **Inferred** (a conclusion).
