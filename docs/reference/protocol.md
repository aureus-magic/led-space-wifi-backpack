# Wi-Fi protocol reference

This page describes the UDP protocol of the backpack: the network setup, the frame layout, requests and replies, flow control, every `get` parameter that answers, and every `set` command of the official app library. The encoding of programs (images, text, animations) is on [Program format](program-format.md).

Status labels used on this page:

| Label | Meaning |
|---|---|
| Verified | Tested on the reference unit (usually observed with a camera). |
| From the app | Decoded from the official Android app 1.3.5.0. Not tested on the device. |
| Inferred | A conclusion from measurements or documents. Not tested directly. |
| Not supported | The firmware rejects it with error code 3. |

Reference unit: controller board EX-YW-V01S02, firmware `EXYW-A#GGMJXZ_V2.7.4#V08`, tested in December 2026. Other units or firmware versions may behave differently.

## Network

| Item | Value | Status |
|---|---|---|
| Wi-Fi mode of the backpack | Soft access point (AP). The SSID is `YS` followed by the device ID, for example `YS0123456789`. | Verified |
| Radio band | 2.4 GHz only (the Wi-Fi module has no 5 GHz radio). | Inferred |
| Backpack IP address | `192.168.43.1` | Verified |
| DHCP | Hands out `192.168.43.100` and up, netmask `255.255.255.0`, lease 7200 s. | Verified (address range), Inferred (netmask and lease) |
| Default AP password | `12345678`. The owner can change it with the official app. | Verified |
| Protocol | UDP, one frame per datagram. | Verified |
| Sizes | Requests: up to 1164 bytes (1152 bytes of merged nodes plus 12 bytes of header and checksum). Replies: up to 1024 bytes. | From the app |
| Backpack port | `9090` | Verified |
| Client source port | `9001`. The backpack answers only to datagrams that come from source port 9001 and sends the reply to port 9001 of the sender. A test from another source port got no reply (one attempt). | Verified |
| Broadcast | Sending to `255.255.255.255:9090` works. The iOS app always does this. The Android app broadcasts first and then sends to the IP address of the first replier. | From the app |

The backpack never initiates a conversation. Every frame you send is a request, and the backpack answers each accepted request with one reply datagram.

## Frame layout

All multi-byte integers are little-endian (LE16).

| Offset | Size | Field | Value |
|---|---|---|---|
| 0 | 2 | Magic | `aa 55` |
| 2 | 2 | Serial number, high word (`sno` high) | LE16, `ff ff` in all captured traffic |
| 4 | 2 | Length | LE16, `4 + len(data) + 2`. Equals the datagram size minus 6. |
| 6 | 2 | Serial number, low word (`sno` low) | LE16 |
| 8 | 1 | Type | `c1` in requests, `81` in replies. Bit 7 set means the frame ends with a checksum. |
| 9 | 1 | Sub | Request: `02` set, `03` get, `04` upgrade. Reply: request sub OR `80`. |
| 10 | n | Data | Zero or more TLV groups (see [TLV encoding](#tlv-encoding)) |
| 10 + n | 2 | Checksum | LE16, sum of all bytes before it (including the magic), modulo 65536 |

The complete datagram is `10 + n + 2` bytes. It is `12` bytes for a frame without data.

Rules:

- The sno is a 32-bit number: `high word << 16 | low word`. The backpack copies the sno of the request into the reply.
- The iOS app (2.5.30) numbers the frames of one operation `0xFFFF0001`, `0xFFFF0002`, and so on. The driver does the same, and uses `0xFFFF0001` for single-frame commands.
- The Android app (1.3.5.0) starts at `0xFFFF0002` (example in the next section). Later requests use the sno of the `dev_info` reply plus 1 (From the app).
- Replies carry type `81` (Verified from the iOS capture).
- The app does not verify the checksum of replies. Whether the backpack verifies the checksum of requests is unknown. Always send a correct checksum.
- Check a reply by comparing the length field with `datagram size - 6`.

### Worked examples

Request `get dev_info`, sent by the iOS app 2.5.30 (sno `0xFFFF0001`):

```text
aa 55 ff ff 08 00 01 00 c1 03 0a 00 d4 03
```

| Bytes | Field | Meaning |
|---|---|---|
| `aa 55` | magic | |
| `ff ff` | sno high | `0xFFFF` |
| `08 00` | length | 8 = 4 + 2 (data) + 2 (checksum) |
| `01 00` | sno low | 1 |
| `c1` | type | request, with checksum |
| `03` | sub | get |
| `0a 00` | data | TLV: tag `0a` (`dev_info`), length 0 |
| `d4 03` | checksum | `0x03d4` = 980 = `aa+55+ff+ff+08+01+c1+03+0a` |

The same request from the Android app (sno `0xFFFF0002`): `aa 55 ff ff 08 00 02 00 c1 03 0a 00 d5 03`.

Acknowledgement of a successful set (for example `light`), error-free:

```text
aa 55 ff ff 07 00 01 00 81 82 00 08 04
```

Fields: length `07` = 4 + 1 + 2, type `81`, sub `82` (set reply), data `00` (error code 0 = OK), checksum `08 04`.

Acknowledgement with error code 3 (command not supported):

```text
aa 55 ff ff 07 00 01 00 81 82 03 0b 04
```

Reply to `get light` (brightness 4): data is the TLV `06 02 00 04`.

```text
aa 55 ff ff 0a 00 01 00 81 83 06 02 00 04 18 04
```

Reply to `get` of a tag that does not answer: no data, length `06`, only the checksum after the header.

```text
aa 55 ff ff 06 00 01 00 81 83 08 04
```

Further frame examples (program upload, live window, `play`) are on [Program format](program-format.md#worked-examples) and in [the command table](#set-commands).

## Requests and replies

### Sub codes

| Sub (request) | Sub (reply) | Meaning | Reply data |
|---|---|---|---|
| `02` | `82` | set: change a setting, send content, run a command | Acknowledgement: one error-code byte |
| `03` | `83` | get: read a parameter | One TLV with a 1-byte length, or no data |
| `04` | `84` | upgrade: firmware update frames | Acknowledgement |

The app accepts `82` and `84` as acknowledgements. Replies to sub `03` always use sub `83`.

### Acknowledgement

The data of a reply to a set is one byte, the error code. `00` means OK. The driver treats a reply without data as code 255.

| Code | Meaning | Trigger | Status |
|---|---|---|---|
| 0 | OK | Command accepted. | Verified |
| 3 | Command not supported by this firmware | A `set` with one of the tags listed in [Commands the firmware rejects](#commands-the-firmware-rejects), and an unknown tag (tag `36`). | Verified |
| 6 | Chunk too large | A resource chunk (tag `12`/`13`) with more than 1024 data bytes. Tested with 1100, 1152 and 1400 bytes. | Verified |
| 7 | Nothing to resume | Seen for dispatch mode 0 (`play all`, `18 03 00 00 ff`) when there was nothing to resume. A second `play all` in a row returned 0, so the exact condition is unsettled. The driver accepts 0 and 7 for `play all`. | Verified (occurrence) |
| 9 | Unknown data format | A palette image with the `YSTP01` header, sent as live content or as a program. | Verified |
| 255 | Rejected without a code | The app and the driver report this code when a reply has no data. | From the app |

A frame that the backpack does not accept for other reasons (for example a lost frame, see [Flow control](#flow-control-and-timing)) gets no reply at all.

### Get reply

A `get` request carries an empty TLV: `[tag] 00`. The reply carries one TLV `[tag] [length] [value]`.

- The length is always one byte. The app rejects replies with `81`/`82` lengths.
- The tag in the reply equals the requested tag.
- `get` returns settings only. No command reads back programs, images or the list of used program numbers.
- An unsupported tag gets a reply without data (the header-only frame shown above). The app ignores it and the driver reports an error.

## TLV encoding

Data consists of TLV groups: tag (1 byte), length, value.

| Value length | Length field | Example |
|---|---|---|
| 0 to 127 | 1 byte | `13 12` (18 bytes follow) |
| 128 to 255 | `81` + 1 byte | `81 80` (128 bytes) |
| 256 to 65535 | `82` + LE16 | `82 00 04` (1024 bytes), `82 00 02` (512 bytes) |

Long lengths occur only for the data tag `13` of resource chunks. Most other builders of the app write a 1-byte length. Several TLVs can follow each other in one frame. The tags of programs, regions and items are on [Program format](program-format.md).

## Flow control and timing

| Item | Value | Status |
|---|---|---|
| Official app | Stop-and-wait: send one frame, wait for its reply, send the next. After 8 s without a reply it sends the frame again, up to 10 times. | From the app |
| Frames in flight | 2 frames without waiting for replies work reliably (no loss in about 65 transfers). With 3 frames, frames were lost in 2 of 3 runs. With 4 and with 10 frames in flight, the backpack lost 2 and 7 of 10 frames. | Verified |
| Loss behavior | A lost frame gets no reply and no error. The backpack seems to buffer one waiting frame next to the one in processing. | Verified / Inferred |
| Driver | Sends the first frame (headers) alone, then 2 at a time. Sends a frame again after 2 s without a reply. | Verified |
| Cost per frame (stop-and-wait) | About 55 ms fixed plus about 59 µs per byte | Verified |
| Reply time | 30-460 ms. Small commands take 30-80 ms, a 1 KB chunk 75-190 ms, `light` and `power` 140-250 ms. | Verified |
| Chunk size | At most 1024 data bytes per chunk. More gives error code 6. | Verified |
| Merged nodes | Several nodes in one frame work. The Android app merges small programs this way up to 1152 bytes of node data (datagram up to 1164 bytes). The largest merged frame tested on the device had 1116 bytes of node data (program header, item node and first chunk). | Verified (1116 bytes), From the app (1152-byte limit) |
| Throughput with 2 frames in flight | About 16 KB/s, so a 64 × 64 image (7680 B) takes 0.5-0.75 s | Verified |

Details and measurements: [Transfer speed](../explanation/transfer-speed.md).

## Get parameters

All tags from 0 to 255 were read. These 18 tags answer on the reference unit. Names are the app's names. The `ledpack get NAME` command knows every named tag.

| Tag | Name | Value format and meaning | Status |
|---|---|---|---|
| `01` | `param_net` | Text `MAC,port_udp_svr,port_udp_dev,open,IP,mask,gateway[,DNS]`. Reference unit: ports `9001` and `9090`, mode `open` (probably a DHCP client; `close` means a static IP, From the app), address fields `0.0.0.0` while no station network is joined. | Verified (value), Inferred (meaning of `open`) |
| `02` | `param_gprs` | Text, mobile APN (`CMIOT`). The backpack has no modem. | Verified |
| `03` | `param_svr` | Text `auto,server-IP,port,heartbeat-s`. Address of the manufacturer's cloud server with a 30 s heartbeat. Matters only when the backpack has Internet access. | Verified |
| `04` | `power` | `00 01` = screen on, `00 00` = screen off. With a daily timer: `n 7f h1 m1 h2 m2` (see [Power and brightness](#power-brightness-and-daily-timers)). | Verified |
| `05` | clock | 9 bytes: year LE16, month, day, hour, minute, second, `00`, `00`. Example `d0 07 01 01 02 2d 35 00 00` = 2000-01-01 02:45:53. Not in the app. | Verified |
| `06` | `light` | `00 NN` = constant brightness NN (1-15). With hourly entries: `n (value h m)*n`. | Verified |
| `07` | unknown | `ff ff`. Does not change with `play N`, `play all` or schedules. | Verified (value) |
| `0a` | `dev_info` | Text `device-ID,EXYW-A#GGMJXZ,V2.7.4#V08,server,gy`: ID, firmware family, firmware version, model, `expend`. The app joins the second and third field to `EXYW-A#GGMJXZ_V2.7.4#V08`. A sixth field (`cid`, a license token) is absent on the reference unit. | Verified |
| `0b` | legacy `param_dev` | `40 00 40 00 03 01 00 00 00 00 ff 00`: height LE16, width LE16, color mode 3, polar_data 1, further fields. Read only. | Verified (value) |
| `1a` | `config_res` | `80 08 08`: at most 128 programs, 8 regions per program, 8 items per region. The driver uses program numbers 1-125. | Verified |
| `1b` | `param_dev` | `00 40 00 40 00 07 00 03 05 25 00 00 01 00 ff 01` followed by `00 01 02 ... 0b`: format byte `00` (full), width LE16 (64), height LE16 (64), polar_data `07`, polar_oe `00`, color mode `03` (R, G, B), planes `05`, scan code `25`, further fields, then 12 data-out line numbers `00` to `0b`. Panel geometry and scan setup. | Verified (value), From the app (field names) |
| `1e` | `baudrate` | LE32, `115200`. Role unclear (an UART setting). | Verified (value) |
| `20` | `param_wifi` | Text `mode,user,password,user_coe,password_coe`. Reference unit: `coe,ledled,12345678,YS<device ID>,<AP password>`. `coe` is a combined mode: the backpack runs its own AP (the last two fields) and looks for a station network named `ledled` with password `12345678` (the factory defaults). The reply contains the AP password in plain text. | Verified (value), Inferred (roles) |
| `21` | `param_timing` | `10 0e 20`: interval LE16 = 3600 s, time zone byte `20` = +8 h in 15-minute units. Time-sync settings of the cloud mode. | Verified (value), Inferred (meaning) |
| `25` | `sync` | `00`. One flag byte. Not a clock. | Verified (value) |
| `28` | `delay_start` | LE32, `0`. Unit unclear (see [Set commands](#set-commands)). | Verified |
| `2a` | unknown | LE32, `30000` (`30 75 00 00`). Does not change with playback. Could be 30 s in ms. | Verified (value) |
| `2d` | `pgm_flicker` | `00 00 00 00 00 00`: type 0, every N programs (0 = off), black time LE32 in ms | Verified |

Tags that do not answer: all other tags, among them `17` `param_io`, `24` `expend`, `29` `show_dev`, `2b` `param_inspect`, `2c` `imsi`, `2e` `ts_pgm_upload`, `2f` `rotate`, `34` `bluetooth`. The schedule (`play_list`) cannot be read back: a scan of tags `00` to `3f` before and after setting a schedule showed no change except the clock.

## Set commands

The official app library builds 35 commands. The table lists all of them plus the clock tag `05`, which the app does not use. `L` is the length byte. Numbers in payloads are hexadecimal bytes unless a tag is given in text.

| Command | Payload (tag and value) | Status | Effect |
|---|---|---|---|
| clock (not in the app) | `05 09` year LE16, month, day, hour, minute, second, `00 00` | Verified | Sets the backpack clock. See [Clock](#clock). |
| `power` | `04 02 00 v`, v = `01` on, `00` off. Timer: `04 06 01 7f h1 m1 h2 m2` | Verified | Screen on or off, takes 150-240 ms. The controller keeps running. |
| `light` | `06 02 00 N`, N = 1-15. Hourly: `06 L n (value h m)*n`. Type 2 (`06 02 02 N`) unknown. | Verified | Brightness. See [Power, brightness and daily timers](#power-brightness-and-daily-timers). |
| `dispatch` | `18 L MODE ...` | Verified | Selects what plays. See [Dispatch](#dispatch). |
| `delete` | `08 L 00 ids...` and others | Verified | Deletes programs. See [Delete](#delete). |
| `rt_show` | Node with selector `19 04 02 P R I`, save flag `09 01 00`, item tags | Verified | Sends content without a program header. Used for the live window. See [Program format](program-format.md#live-window). |
| `text_part_update` | `19 04 02 P R I` plus the nodes of a text item | Verified | Replaces an item in place. See [Program format](program-format.md#text_part_update). |
| `play_list` | Resource chunks `12 07 n k 00 04 03`, `13 ...`, no program selector | Verified | Daily schedule. See [Program format](program-format.md#play_list-schedule). |
| `cancel` | `27 00` (schedule), `26 02 00 01` (alarm) | Verified | `27 00` ends the schedule and returns to the normal rotation. `26 02 00 01` is accepted (effect unknown). |
| `pgm_flicker` | `2d 06 00 N ms` (N = 1 byte, ms = LE32) | Verified | Black screen for `ms` after every N programs. `2d 06 00 00 00 00 00 00` switches it off. The app limits N to 60 and the time to 3,600,000 ms. Tested with N = 1 and 2000 ms. |
| `show_dev` | `29 01 v` | Verified | `01` shows the firmware version on the screen (`固件#0:EXYW-A#GGMJXZ_V2.7.4#V08`), `00` returns to the programs. The driver command is `idscreen`. `get` of this tag does not answer. |
| `delay_start` | `28 04` LE32 | Verified (write) | The value is stored and survives a power cut (`get` returns it). With the value 5 no start delay of 5 s was visible (the picture appeared about 0.6 s after power-up). The unit is unknown. |
| `sync` | `25 01 v` | Verified (write) | A flag. Writing the current value is accepted. Effect unknown. |
| `param_timing` | `21 03` interval LE16, time zone | Verified (write) | Writing the current value is accepted. The app limits the interval to 30-43200 s. Effect unknown. |
| `param_gprs` | `02 L "apn,user,password"` | From the app | Mobile network APN. The backpack has no modem. Not tested. |
| `param_net` | `01 L "MAC,port,port,open\|close,IP,mask,gateway[,DNS]"` | From the app | Network settings. Risky, not tested. |
| `param_wifi` | `20 L "ap,ssid,password"`, `"sta,..."` or `"coe,user,password,user_coe,password_coe"` | From the app | Wi-Fi mode and passwords. The official app uses it to change the AP password. Risky, not tested. |
| `param_svr` | `03 L "auto,IP,port,heartbeat"` or `"close"` | From the app | Cloud server settings. Risky, not tested. |
| `baudrate` | `1e 04` LE32 | From the app | UART speed. Risky, not tested. |
| `config_pgm` | `1a 03 programs regions items` | From the app | Resource limits. Probably changes the flash layout. Risky, not tested. |
| `param_dev` | `1b L 00 ...` (full) or `1b 05 01 w h` (size only) | From the app | Panel geometry, scan and polarity. Risky, not tested. |
| `tab_scan` | Resource chunks with type 2: `w h` and `x y` pairs | From the app | Custom pixel-mapping table. Risky, not tested. |
| `gamma` | Resource chunk with type 4: `12 07 01 00 00 00 00 04 04 13 82 00 03` and 768 bytes (3 × 256 table) | From the app | Gamma tables. Risky, not tested. |
| `set_id` | `0a 0a` and 10 ASCII bytes | From the app | Rewrites the device ID. Risky, not tested. |
| `expend` | `24 L ...` | From the app | Options for expansion hardware (camera, car sensor). Not tested. |
| `param_io` | `17 L ...` | From the app | I/O line control. Not tested. `get` of tag `17` does not answer. |
| `upgrade` | Sub `04` | From the app | Firmware update. The official app uses it. Not tested. |
| `ani_num` | `33 02 type fmt` | Not supported | Error code 3. |
| `game` | `30 01 code` | Not supported | Error code 3. |
| `RTDraw` | `32 L ...` | Not supported | Error code 3 for the rectangle and bitmap forms. Nothing appeared on the screen. |
| `rotate` | `2f 01 v` | Not supported | Error code 3. |
| `bluetooth` | `34 02 type val` | Not supported | Error code 3. |
| `ts_pgm_upload` | `2e 01 v` | Not supported | Error code 3. |
| `param_inspect` | `2b 01 00` | Not supported | Error code 3. |
| `get` | Sub `03`, TLV `[tag] 00` | Verified | Reads a parameter. See [Get parameters](#get-parameters). |
| `test` | None | From the app | A debug helper of the app library that sends arbitrary TLV bytes. It has no tag of its own. |

Tag `36` (a 62-byte frame sent by the iOS app) also returns error code 3.

### Clock

Payload `05 09` + year LE16, month, day, hour, minute, second, `00`, `00`. Example for 2026-12-09 23:13:20: `05 09 ea 07 0c 09 17 0d 14 00 00`.

- The backpack has no clock battery. After power-up the clock starts at 2000-01-01 00:00 and runs. It runs about 0.1 % slow (about 3.6 s per hour).
- The clock drives clock items, the daily timers and the schedule (`play_list`). Set it after every power-up. The driver sets it before every command except `info`, `get`, `live` and `play`.
- `get` tag `05` returns the same 9 bytes.

### Power, brightness and daily timers

| Command | Bytes | Effect | Status |
|---|---|---|---|
| Screen on / off | `04 02 00 01` / `04 02 00 00` | Screen on or off at once. Also clears a screen timer. | Verified |
| Screen timer | `04 06 01 7f h1 m1 h2 m2` | The screen is on only from h1:m1 to h2:m2 and off outside. Takes effect at once and after every clock change, not only at full minutes. `7f` is the day mask (bit 0 = day 1; `7f` = every day). The library writes length 6 and one period only. | Verified (every day), From the app (other day masks) |
| Fixed brightness | `06 02 00 N` | Brightness N = 1-15. Clears hourly entries. | Verified |
| Hourly brightness | `06 L n (value h m)*n`, L = 3n + 1 | Brightness `value` from h:m until the next entry, repeated daily. | Verified |

How the timers behave:

- `get power` and `get light` return the timer forms: `power` returns `01 7f h1 m1 h2 m2`, `light` returns `n (value h m)*n`.
- `power on` (`04 02 00 01`) and a fixed `light` (`06 02 00 N`) cancel the timers. `get` then returns `00 01` and `00 NN`.
- Both timers survive a power cut. After power-up the clock reads 00:00, so a timer whose period does not include 00:00 leaves the screen dark until the clock is set or `power on` is sent. The hourly brightness uses the entry that covers 00:00.
- The brightness steps are roughly geometric. In percent of the maximum light output (15 = 100 %): 14 = 83, 12 = 55, 10 = 37, 8 = 25, 6 = 16, 4 = 11.5, 2 = 7.6, 1 = 6.6.
- Brightness survives a power cut. Each change is probably a flash write, so do not change it every few seconds.

### Delete

| Form | Bytes | Effect | Status |
|---|---|---|---|
| One program | `08 02 00 P`, P = number - 1 | Deletes the program. If it is on the screen, the next program appears at once (no black screen). | Verified |
| Several programs | `08 L 00 P1 P2 ...`, L = count + 1 | Example `08 03 00 01 02` deletes programs 2 and 3 in one frame. | Verified |
| All programs | `08 02 00 ff` | Deletes everything. Takes about 0.9 s. | Verified |
| Whole storage | `08 01 03` | Wipes the storage. Risky, not tested. | From the app |
| Regions of a program | `08 L 01 P R1 R2 ...` | Not tested. | From the app |
| Items of a region | `08 L 02 P R I1 I2 ...` | Not tested. | From the app |

A program header node (`08 02 00 P` followed by `09`, `0c`, ...) also replaces the program in that slot. See [Program format](program-format.md#program-structure).

### Dispatch

Tag `18` selects what plays. Layout: `18 L MODE [params] IGN PT [N LE16]`.

| Mode | Bytes | Effect | Status |
|---|---|---|---|
| 0, play all | `18 03 00 00 ff` | Returns to the normal rotation. See the start rule below. | Verified |
| 1, next | `18 03 01 00 ff` | Jumps to the next program within 0.4 s, then the normal rotation continues. It also ends a fixed `play N`. The same with `IGN` = 1 (`18 03 01 01 ff`). No shuffle, no "previous". | Verified |
| 2, program | `18 06 02 P 00 PT N` | Plays program P (number - 1). `PT` = `01`: N seconds. `PT` = `00`: N loops of the content. After that the normal rotation continues with the next program. | Verified |
| 2, program, own time | `18 04 02 P 00 ff` | Jumps to program P and plays it for its own duration, then the rotation continues. | Verified |
| 3 | `18 05 03 P R 00 ff` | Resumes the current item of region R of program P. | Inferred |
| 4 | `18 05 04 P R 00 ff` | Next item of region R of program P (wraps around). | Inferred |
| 5 | `18 06 05 P R I 00 ff` | Jumps to item I of region R of program P, then the rotation continues. | Verified |
| 6 | `18 .. 06` + 20 bytes | Dispatch by resource ID. | From the app |

Notes:

- `IGN` (ignore program command) did not change the behavior in mode 1.
- Without a time, the driver and the official app send `18 06 02 P 00 01 ff 7f` (32767 s, about 9 h), which means "play program P until something else is sent". The driver command is `play N`. This state is not saved: after a power cut the backpack plays all programs.
- `play N` returns code 0 even if the program does not exist. You cannot detect used program numbers this way.
- Play for 5 s, program 2: `18 06 02 01 00 01 05 00`. Frame: `aa 55 ff ff 0e 00 01 00 c1 02 18 06 02 01 00 01 05 00 f6 03`.
- Play program 2 for one loop: `18 06 02 01 00 00 01 00`.

Start rule of `play all` (11 observations, 3 to 4 programs): the rotation starts with the program that has the number one lower than the program on the screen. When program 1 is on the screen, it starts with the last program. Missing numbers are skipped. The start program plays its full time again. The program that played earlier does not matter.

`play all` and `next` count by program numbers, not by the schedule.

### Schedule (`play_list`) and `cancel`

The schedule is a table of (seconds, program) pairs for one day. The data format, the chunking and an example are on [Program format](program-format.md#play_list-schedule).

- `27 00` (`cancel` of `play_list`) ends it. The current program finishes its time, then the normal rotation follows.
- The schedule survives a power cut. After power-up the clock starts at 00:00 and the cycle continues.
- While a schedule is active: `play N` wins and plays N permanently. `play all`, `next` and a program upload do not end the schedule. After one program the screen returns to the schedule. A gap, a missing program and the end of the table give the normal rotation from program 1.
- Deleting a program that is in the schedule gives the normal rotation without it.

## Commands the firmware rejects

These sets return error code 3 on the reference unit. Do not send them.

| Tag | Command |
|---|---|
| `2f` | `rotate` |
| `34` | `bluetooth` |
| `2e` | `ts_pgm_upload` |
| `2b` | `param_inspect` |
| `32` | `RTDraw` |
| `30` | `game` |
| `33` | `ani_num` |
| `36` | tag sent by the iOS app (62 bytes), not in the Android library |

These commands are risky and were not tested: `upgrade`, `param_wifi`, `param_net`, `param_svr`, `set_id`, `baudrate`, `param_dev`, `tab_scan`, `config_pgm`, `delete` with `08 01 03`, `gamma`, `param_io`, `expend`.

`upgrade` exists in the library (sub code `04`). The official app uses it for firmware updates. It was not tested, and this page does not describe it further.

## Behavior notes

- The backpack has no read-back for programs. Keep a list of what you stored on the computer.
- Programs are stored in flash. `play N` and the live window are RAM only. See [Device memory](../explanation/device-memory.md).
- A program upload blanks region 0 from the first frame (the program header). The live window (region 1) does not blank.
- A program written with the save flag 0 is RAM only and also removes the saved content of that slot (one test).
- `text_part_update` writes to flash. The new text survives a power cut.
- After a power cut the clock restarts at 2000-01-01 00:00. The screen stays dark while the backpack starts.
- Brightness and the daily timers are saved. `power on` and a fixed `light` remove the timers.
- The schedule is saved and ends only with `27 00`.
- Replies come within about 0.5 s. A missing reply after 2 s means a lost frame: send it again.
- Keep at most 2 frames in flight.
- Do not send chunks larger than 1024 bytes.
