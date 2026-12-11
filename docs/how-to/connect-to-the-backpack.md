# Connect to the backpack

This guide shows how to power the backpack, join its Wi-Fi network from your computer, check the connection, and keep internet access on another network interface.

## Before you begin

- You need the backpack, a USB power bank, and a Mac or a Linux computer with Python 3.9 or later.
- Install the driver as described in the repository README. Without installing, run `python3 ledpack.py <command>` from the repository folder instead of `ledpack <command>`.
- The backpack creates its own 2.4 GHz Wi-Fi network. Your computer must have a 2.4 GHz capable Wi-Fi adapter.

## Join the backpack network

1. Plug the backpack cable into a USB power bank and switch the power bank on.
2. Wait until the panel shows a picture. The backpack then also runs its Wi-Fi network.
3. Find the network on your computer. The name (SSID) is `YS` followed by the device ID, for example `YS0123456789`.
4. Join the network. The default password is `12345678`, unless you changed it in the official app.

   On macOS you can join from the menu bar, or from the terminal:

   ```bash
   networksetup -setairportnetwork en0 YS0123456789 PASSWORD
   ```

   Replace `en0` with your Wi-Fi interface if it differs. Find it with `networksetup -listallhardwareports`.

   On Linux (not tested with the backpack):

   ```bash
   nmcli device wifi connect YS0123456789 password PASSWORD
   ```

5. Check the connection:

   ```bash
   ledpack info
   ```

   The command prints the device ID, firmware version, model, clock, brightness, and screen state. If it prints a timeout error, see [Troubleshooting](troubleshooting.md).

The backpack has the IP address `192.168.43.1`, and it gives your computer an address in the same network, for example `192.168.43.102`. The driver uses `192.168.43.1` by default. Use `--host` to change it.

## Keep internet access on another interface

The backpack network has no internet. When your computer joins it, your computer can lose internet access unless another interface carries it. A wired connection or a phone shared over USB works well.

### macOS

macOS uses the service at the top of the service order for internet traffic.

1. List the current order and write it down, so you can restore it later:

   ```bash
   networksetup -listnetworkserviceorder
   ```

2. Put your wired or USB-tethered service first. Name every service, in the order you want. This example uses the generic names "iPhone USB" and "Wi-Fi":

   ```bash
   networksetup -ordernetworkservices "iPhone USB" "Wi-Fi"
   ```

   Add your other services (for example "Ethernet") to the command in the order from step 1. The command needs the full list. If macOS refuses the change, run the command with `sudo`.

3. Join the backpack network (see above).
4. Check that internet traffic uses the other service, for example by opening a web page.

To restore the old order, run the same command with the services in the order you wrote down.

### Linux

These steps are not tested with the backpack.

1. Join the backpack network:

   ```bash
   nmcli device wifi connect YS0123456789 password PASSWORD
   ```

2. Tell NetworkManager that this connection must not become the default route. NetworkManager names the connection after the SSID:

   ```bash
   nmcli connection modify YS0123456789 ipv4.never-default yes
   ```

3. Reconnect so that the setting applies:

   ```bash
   nmcli connection up YS0123456789
   ```

The default route now stays on your other interface, and traffic to `192.168.43.1` goes over Wi-Fi.

## After a power cut

When the backpack loses power, your computer loses the Wi-Fi network. When the backpack starts again (a few seconds after power returns), your computer may or may not rejoin it. It can also join another known network in range.

On macOS, the driver handles the common case. If the backpack does not answer and the Wi-Fi interface has no IPv4 address at all, the driver switches Wi-Fi off and on once, so macOS rejoins a known network, and then retries. If the Mac is on another network, the driver prints a message and does not touch Wi-Fi.

On Linux, the driver does not rejoin. Do it by hand.

To rejoin by hand:

1. Join the backpack network again with the command from the steps above, or from the Wi-Fi menu.
2. Run `ledpack info` to check the connection.

After a power cut, also set the clock (any command that sets it does this). See [Show text and a clock](show-text-and-clock.md).

## Related pages

- [Command line reference](../reference/command-line.md)
- [Troubleshooting](troubleshooting.md)
