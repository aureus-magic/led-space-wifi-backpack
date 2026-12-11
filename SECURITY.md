# Security policy

## Supported versions

Only the latest release receives security fixes.

## Report a vulnerability

Do not open a public issue for a security problem. Use GitHub private vulnerability
reporting instead:

1. Open the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Describe the problem, the affected version and the steps to reproduce it.

You get an answer within 14 days.

## Scope

These parts of the driver handle untrusted input and are in scope:

- The image decoders and the conversion of image files (`load_frames`, `raw_rgb`, and the
  calls to Pillow and `sips`).
- The handling of replies from the network (`unframe`, `request`, `send`).
- The Wi-Fi rejoin on macOS, which runs `networksetup`.

The backpack's firmware and the vendor's apps are not part of this project. The backpack
accepts commands from every device on its Wi-Fi network, without authentication. The only
protection is the Wi-Fi password, and the factory default is `12345678`. Change it with the
official app if other people can be near the backpack. This is a property of the device, not
a vulnerability of the driver.
