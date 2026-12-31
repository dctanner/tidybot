# Set up a physical TidyBot

The goal is **two tabs on the Roam computer**: a private **TidyBot Robot** session for prompts and **TidyBot Studio → Physical robot** for cameras and diagnostics. Start on Ethernet. Only remove the cable after checking SSH over Wi-Fi. You don't need a monitor on the Pi, MuJoCo, or an API key on the robot.

**Keep the motors physically isolated from power throughout owner setup.** The UPS 5 V output feeds the Pi USB-C power input. The two driver boards use separate USB data cables. Neither GPIO header is mated. Do not add a second supply. Do not backfeed the robot or energise an unverified power assembly. The chat setup needs no motor command, serial connection or wheel permit. First use ends with required powered verification and qualification by a technician at an approved stand. A remote shell has the SSH account's permissions, potentially including `sudo`. Studio is a monitor, not an electrical interlock. Keep a physical power disconnect within reach.

| Where | What you need |
|---|---|
| **Desktop** (the computer running Pi Roam, not a phone viewing it) | Linux with systemd user services, Git, OpenSSH, Python 3, mDNS, Node ≥26.15.1 and npm. Use the same OS account for SSH, the tunnel and Roam. Tested with Roam 1.12.0. |
| **Pi** | Raspberry Pi 5, microSD, Raspberry Pi OS Lite 64-bit (Trixie), Ethernet to the same trusted LAN. Optional: USB 3 Orbbec Gemini 335 and a UVC wrist camera supporting MJPG at 640 × 480. |
| **Roam** | Owner access to install the plugin and use the desktop's SSH setup. OpenAI access to `gpt-6.3-astra` for prompts. The camera console works without OpenAI. |

Use two terminals, one local and one SSH. The commands assume a clone at `~/tidybot` on **each** computer, Pi account `robot` and hostname `tidybot-01`. `robot` is also the account in the Wi-Fi socket unit and camera rule. Use a unique `tidybot-…` hostname for each additional robot. Connect only one robot to Studio at a time.

[1. Flash and SSH](#1-prepare-the-sd-card-and-ssh) → [2. Monitor](#2-install-the-monitor) → [3. Cameras](#3-enable-camera-previews) → [4. Wi-Fi helper](#4-install-the-wi-fi-helper) → [5. Studio](#5-connect-studio) → [6. Wireless handoff](#6-switch-to-wi-fi) → [7. Roam session](#7-create-the-remote-operator-session) → [8. First-use calibration](#8-first-use-calibration) · [Troubleshooting](#troubleshooting)

## 1. Prepare the SD card and SSH

**Desktop.** Clone the [repository](https://github.com/dctanner/tidybot) if needed. Create a dedicated key **only if it does not exist**. Never overwrite an existing key. The tunnel starts unattended: use a key available to the desktop user service without a prompt. A passphrase needs an unlocked SSH agent available to that service; protect any unencrypted key as an account credential.

```sh
git clone https://github.com/dctanner/tidybot.git ~/tidybot
mkdir -p ~/.ssh
chmod 700 ~/.ssh
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_tidybot -C robot@tidybot-01
cat ~/.ssh/id_ed25519_tidybot.pub
```

Add this block near the top of `~/.ssh/config` (create the file if absent; **don't replace other hosts**). Use `chmod 600 ~/.ssh/config`. Only the `.pub` line goes to the Pi.

```sshconfig
Host tidybot-01.local tidybot-01
    HostName tidybot-01.local
    User robot
    IdentityFile ~/.ssh/id_ed25519_tidybot
    IdentitiesOnly yes
```

1. In [Raspberry Pi Imager](https://www.raspberrypi.com/software/) choose **Raspberry Pi 5 → Raspberry Pi OS Lite (64-bit)**. Verify the SD card's device and capacity. **Writing erases the selected card.**
2. Customise hostname `tidybot-01` (no `.local`), user `robot`, a unique local password, locale and time zone. Enable SSH with **public-key authentication only** and paste the full `ssh-ed25519 …` public line. Skip Wi-Fi for now.
3. Write, verify and safely eject. With the Pi off, insert the card and plug in Ethernet. Only boot a standalone Pi or a technician-qualified setup with the motors physically isolated. Allow several minutes for first boot. Confirm the Pi's wired address in the router's DHCP list if discovery is slow.
4. Run `ssh robot@tidybot-01.local`. Verify the host fingerprint before accepting it. For an independent check run `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` at a trusted Pi console if available. Otherwise make first contact on an isolated trusted network and verify the device identity. Stop if the key unexpectedly changes. **Do not disable host-key checks.**

**Pi, in the SSH terminal.** Check that `hostname` is `tidybot-01`, `whoami` is `robot` and `uname -m` is `aarch64`. Check the server settings with `sudo sshd -T | grep -E '^(pubkeyauthentication|passwordauthentication|kbdinteractiveauthentication|permitrootlogin) '`. Expect `pubkeyauthentication yes`, password and keyboard-interactive authentication both `no`, and no root password login. Keep this terminal open. On the **desktop**, check a second connection without an interactive password:

```sh
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes robot@tidybot-01.local 'hostname; uname -m'
```

If password login is still enabled, first confirm the key works in the second terminal. On the Pi, use `sudoedit /etc/ssh/sshd_config.d/00-tidybot.conf` to set these lines:

```text
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
```

Run `sudo sshd -t && sudo systemctl reload ssh` and repeat both checks before closing the original connection. Enter any `sudo` password only at a trusted terminal prompt.

## 2. Install the monitor

**Pi.** Install the OS dependencies and enable the user service manager at boot. On an image already containing `~/tidybot`, skip the clone. Check that both clones have the same reviewed revision (`git -C ~/tidybot rev-parse HEAD`). Keep the **whole** checkout: the service imports Python modules from `software/models/astra_amp`, but it doesn't install the simulator.

```sh
sudo apt update
sudo apt install -y git ca-certificates curl xz-utils python3 python3-serial python3-venv \
  python3-dbus usbutils libusb-1.0-0 libgomp1 v4l-utils iw network-manager raspi-config avahi-daemon tzdata
sudo loginctl enable-linger robot
git clone https://github.com/dctanner/tidybot.git ~/tidybot
cd ~/tidybot/software/robot
./node-arm64.sh
export PATH="$HOME/.local/opt/tidybot-node/bin:$PATH"
./install.sh
python3 -I robotctl.py status
```

If you reconnect later, repeat the `export PATH` line before using `node`, `npm` or `./install.sh`. Run both scripts **without sudo**. `node-arm64.sh` verifies the official Node 24 ARM64 download against Node's checksum list. `install.sh` installs locked dependencies, runs offline tests, enables `tidybot.service` and checks its private socket. It does not install any motor service. Leave `PI_MODEL` unset and do not create `robot.env` for this setup.

**Checkpoint:** `systemctl --user is-active tidybot.service` prints `active`. Expect `model: not configured`, `no wheel permit`, and an `idle` sensor feed until a producer starts. This is correct: the OpenAI session is configured in step 7, not in this service.

## 3. Enable camera previews

**Pi — optional.** Skip this step for inventory only. Plug the Gemini into a USB 3 port. Use `lsusb -t` to check its link (`5000M` on our Pi). The wrist camera may use USB 2. Identify the cameras before granting access:

```sh
cd ~/tidybot/software/robot
lsusb -d 2bc5:0800
grep -H 'Gemini 335' /sys/bus/usb/devices/*/product
ls -l /dev/v4l/by-id/
id -nG
```

If `grep` shows `/sys/bus/usb/devices/2-1/product`, read `cat /sys/bus/usb/devices/2-1/serial` (substitute the actual device directory). For the wrist, choose the **other** camera's `…-video-index0` symlink, not one of the Gemini's nodes or a changing `/dev/videoN` number. The `robot` user needs the `video` group; if missing, run `sudo usermod -aG video robot` and reboot before continuing.

Install the preview dependencies in a dedicated Pi virtual environment, not in the OS Python or the desktop simulator environment. The versions below were used with Python 3.13 on Trixie:

```sh
python3 -m venv ~/.local/cameras
~/.local/cameras/bin/pip install --only-binary=:all: \
  pyorbbecsdk2==2.1.4 numpy==2.6.0 opencv-python-headless==5.1.0.95 pillow==13.0.0
```

Check the imports with `~/.local/cameras/bin/python -I -c 'import cv2, numpy, pyorbbecsdk'`. If a wheel is unavailable check `uname -m` and `python3 --version`; do not install the desktop x86 SDK.

**Bind only your camera.** For a Gemini 335 with USB ID `2bc5:0800`, use `sudoedit /etc/udev/rules.d/91-tidybot-camera.rules`. Put the following on **one line**, replacing `SERIAL` with the value above. Do not grant access to every USB device.

```text
SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", ATTR{idVendor}=="2bc5", ATTR{idProduct}=="0800", ATTR{serial}=="SERIAL", OWNER="robot", MODE="0600"
```

Run `sudo udevadm control --reload-rules`, then unplug and reconnect **only the Gemini**. Edit `~/.config/tidybot/cameras.env` as `robot`. Replace `SERIAL` again and use the exact wrist path from `ls`:

```text
GEMINI_SERIAL=SERIAL
WRIST_CAMERA=/dev/v4l/by-id/REPLACE_WITH_WRIST_ALIAS-video-index0
```

Start the two independent services. With only one camera, install the same template but enable just the corresponding instance.

```sh
cd ~/tidybot/software/robot
chmod 600 ~/.config/tidybot/cameras.env
install -m 600 tidybot-camera@.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now tidybot-camera@front.service tidybot-camera@wrist.service
# Allow a few seconds for warm-up, then check:
python3 -I robotctl.py status
```

**Checkpoint:** `state` is `live`, `previews` includes `front`, `wrist` and, when available, `depth`. `measured_joints_rad` and `ticks` can be `null`. The service does not read the servo bus. A live `~/.local/state/tidybot/robot.json` from a separate producer takes priority; it is never combined with asynchronous camera previews.

These are **640 × 480 previews**. Step 8 can fit the lenses for this preview mode only, not for control or a bench camera profile. The Gemini uses passive stereo with its projector off. Active depth caused USB disconnects on our setup; do not raise USB current limits to compensate. Black depth pixels are unknown, not clear space. Capture continues with Studio closed, including after reboot. Only the latest previews are kept in private runtime files. See [stopping services](#maintenance) before using any other camera tool.

## 4. Install the Wi-Fi helper

**Pi — optional.** Skip steps 4 and 6 to stay wired. Requires NetworkManager with `eth0` and `wlan0`. `nmcli device` should show Ethernet connected. Wi-Fi may be unavailable until a country is selected. The helper runs as root on demand; review [wifi.py](wifi.py) and both unit files before installing. The monitor remains unprivileged. Only the `robot` account and root can access `/run/tidybot-wifi.sock`.

```sh
cd ~/tidybot/software/robot
sudo install -d -m 755 /usr/local/lib/tidybot
sudo install -o root -g root -m 644 wifi.py /usr/local/lib/tidybot/
sudo install -m 644 tidybot-wifi.socket tidybot-wifi@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tidybot-wifi.socket
systemctl is-active tidybot-wifi.socket
```

Expect `active` for the **socket**. There is no permanently running Wi-Fi process. Keep Ethernet connected.

## 5. Connect Studio

**Desktop.** [Install Pi Roam and the Studio plugin](../roam/tidybot-studio/README.md#install-on-the-roam-computer) as the same user who passed the SSH check. Confirm `pi-roam status` works. Install the reconnecting tunnel below. Stop any foreground `connect.sh` first. Use only one tunnel. The `printf` command sets the current target; check the file first if this computer already controls another Pi.

```sh
cd ~/tidybot/software/robot
umask 077
mkdir -p ~/.config/tidybot ~/.local/bin ~/.config/systemd/user
printf '%s\n' robot@tidybot-01.local > ~/.config/tidybot/tunnel-target
install -m 700 connect.sh ~/.local/bin/tidybot-connect
install -m 600 tidybot-tunnel.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now tidybot-tunnel.service
systemctl --user status tidybot-tunnel.service --no-pager
```

The user service reconnects while the desktop user manager runs. For a headless desktop that must keep forwarding after logout, enable lingering on the **desktop** too (`sudo loginctl enable-linger "$USER"`). It forwards `~/.local/state/tidybot/roam.sock` to the Pi's `~/.local/state/tidybot/server.sock`, not a TCP port. A process running as either user can access its socket. For one-off wired testing **instead**, run `./connect.sh robot@tidybot-01.local` in the foreground and leave it open. The Wi-Fi address check needs the `tunnel-target` file above.

**Checkpoint:** As an owner, open **Home → TidyBot Studio → Physical robot**. Look for **MONITOR** and check the hostname, temperature and serial adapter count. With both cameras enabled, look for **2 / 2 camera feeds**, advancing images, and **Show depth**. Multiple video nodes do not mean multiple cameras. No model request is needed. To add the 3D view, start the optional [Studio workspace](../roam/tidybot-studio/README.md#open-the-full-workspace) on the desktop and select **Raspberry Pi**. Without measured joints the pose is a reference only.

## 6. Switch to Wi-Fi

**Roam browser.** Use HTTPS or localhost. Keep the robot on Ethernet, with no wheel permit or active test. Have the Ethernet cable handy for recovery.

1. Under **Physical robot → Network → Set up Wi-Fi**, select the country where the robot is operating. For the UK choose **United Kingdom (GB)**. Click **Apply country & scan**. This sets the Pi's regulatory country and enables its radio.
2. Pick a visible network, choose **WPA2 Personal** or **WPA3 Personal**, enter the password (8–63 bytes) and click **Connect Wi-Fi**. Use the password field, never agent chat. Studio encrypts the password for the Pi; NetworkManager saves the profile after association and DHCP succeed.
3. Note the new wireless IPv4 address. Wait for **SSH verified at the Wi-Fi address**. Use **Check connection** to retry. The desktop checks the enrolled SSH host key at the wireless address while Ethernet is still available. It needs a reachable private IPv4 address and the hostname pattern `robot@tidybot-….local`.
4. Unplug Ethernet. The old SSH terminal may drop. Allow the tunnel to reconnect and `.local` to update. In a **new desktop terminal**, verify the actual wireless path:

```sh
ssh robot@tidybot-01.local 'ip -4 -o addr show scope global; cd ~/tidybot/software/robot && python3 -I robotctl.py status'
```

**Checkpoint:** `wlan0` has the lease, Ethernet is disconnected, and Studio is receiving fresh images again. The pre-unplug check alone cannot prove this. If it fails, reconnect Ethernet and see [troubleshooting](#troubleshooting). Setup deliberately requires Ethernet for subsequent network changes too.

## 7. Create the remote operator session

**Pi Roam on the desktop.** Use this session for all robot commands. Studio shows telemetry and handles Wi-Fi setup, but cannot issue robot commands. The session uses a separate SSH connection, not the Studio tunnel. A working camera view does not prove that Roam has an SSH host or a model provider.

1. Create or open a **TidyBot** project restricted to trusted operators. In the project's **Settings → New → Machines → SSH host**, use these settings:

   | Field | Value |
   |---|---|
   | Host | `tidybot-01.local` (not the changing DHCP address) |
   | Port / User | `22` / `robot` |
   | How Pi signs in | **This machine's SSH setup** (owner only), not **Pi's key** |
   | Identity file | Leave blank to use step 1's SSH config, or enter the absolute private key **path on the desktop**, not its contents. |

2. Click **Test connection**. Compare the fingerprint with the host key verified in step 1, then **Trust this key** only if it matches. Wait for sign-in **and** the Pi-on-host step to pass, then save. Roam automatically deploys its small `pi-env` helper. Do not install a second Roam server on the Pi. For `linux-arm64` errors see the [matching daemon fix](../roam/tidybot-studio/README.md#missing-linux-arm64-daemon).
3. In project Settings, use an existing authorised **OpenAI** provider or **New → Model provider → OpenAI** and sign in. Confirm the account offers `gpt-6.3-astra`. If unavailable, resolve access rather than substituting another model. Do not put credentials on the Pi, in chat, in the repo or on the SD card.
4. Start a **private** session (sharing off) in that project. In the folder picker select **robot@tidybot-01.local**, not **This device**, then `/home/robot/tidybot/software/robot`. Choose OpenAI **`gpt-6.3-astra`**, thinking **High**, and name the session **TidyBot Robot**. Check the header before sending. No simulation `turn` tool, local model or second inference service is required.
5. Open **TidyBot Studio** in a second tab alongside the session. Try this first prompt (uses OpenAI quota):

   > Run `python3 -I robotctl.py status` and report the hostname, fresh camera previews and missing measurements. Do not open any device ports, change settings or move anything.

Compare the reply with Studio. The [operator command](robotctl.py) reports status without images or approval tokens. On explicit request it can restart an individual preview (`python3 -I robotctl.py preview wrist restart`). Neither [the operator instructions](AGENTS.md) nor this command restricts the SSH account's shell privileges. The Roam session uses OpenAI for prompts; the monitor and cameras can keep working without inference. The optional onboard SDK path is separate and rejects models other than `openai/gpt-6.3-astra`.

## 8. First-use calibration

**Talk to TidyBot Robot. Watch Studio → Physical robot.** The chat checks what this Pi has saved when you first speak. You don't need a terminal, the Studio workspace, or a model on the Pi. Say **“Guide me through calibration”**. If prompted for setup before you're ready, say “later”. If using an older chat, make sure it's in the Pi folder from step 7 and has working-folder AGENTS.md instructions enabled.

### First: identify the arm and wheel cables

The first-use guide includes this step automatically, unless the same pair is already identified. Follow the drawing in **Studio → Physical robot**. **Both driver boards may stay powered throughout cable identification, arm measurements and camera calibration.** The USB-only check requires no Pi reboot. The Pi USB-C lead is the **5 V supply from the UPS**. It is not a controller cable. Both driver boards connect by USB, not GPIO. The USB drawing shows **data cables**, not power isolation.

**Before starting:** The [UPS and driver power paths](../../hardware/POWER.md) are not qualified. A technician must first qualify the board and Pi supply under load and establish physical isolation of the arm motor chain and both wheel motors from their driver outputs. This is separate from the later powered motor tests. Motor leads and supply wiring must only be changed with all power isolated. The one USB-only exception below requires independent checks for hot-plug support, USB VBUS backfeed, reset behaviour and unexpected motion on this exact fixture. Keep wheels blocked and the empty arm supported. No chat command or torque setting is a substitute for physical isolation. If this setup isn't available, stop here.

**Power warning or unexpected restart?** Stop setup. Do not retry by adding a Pi supply or cycling the boards. Have a technician investigate the UPS 5 V output, USB-C voltage under load, USB devices and possible backfeed. Resume only after the problem has been resolved and the motor isolation and stable board power have been verified again. The drawing shows the boards in their stacked order, not the exact connector locations. If you're unsure about the wiring or can't safely shut down and isolate power, stop here.

1. Start with both USB data cables in place. The chat remembers the pair of adapters, without sending anything through them. Both may have the same product name. Never infer the board from the order or a `/dev/ttyACM` number.
2. After the safety check, the guide asks whether a technician has approved USB removal and reconnection with both boards powered. If not, stop. After approval, **wait for the USB-only prompt**. Trace the lower arm board’s cable and unplug just its USB-A end at the Pi. Do not touch either board’s supply, the UPS USB-C lead, the upper board’s USB or any motor lead. Tell chat which cable you removed. Leave it out until asked.
3. When Studio asks, reconnect the same arm USB lead at the same Pi socket. Confirm in chat. The Pi checks for the original pair, a new USB connection for the arm and an unchanged one for the wheels. If anything does not match, stop. The next step checks motor isolation again before the arm measurements.

**Checks and recovery:** The USB-only method reads system USB information, not motor ports. It requires the same Pi boot and a clear `vcgencmd get_throttled` reading before and during the check. Missing readings, throttling or undervoltage flags block progress. This is a veto, not evidence of safe power. A pause or 15-minute timeout requires renewed confirmation. Never switch to a different method to clear a fault. A separate, fully powered-off fixture procedure remains available to a technician and for existing in-progress shutdown checks; it requires a new Pi boot after each cable change and is not the method for a build that cannot cycle board power.

`paired` identifies USB cables, not motor IDs. This step uses the two distinct 1a86:55d3 adapters with stable by-ID names and `dialout` access, and checks the current USB identities even after port renumbering. A missing, ambiguous or replacement adapter blocks feedback. Starting pairing over discards the previous motor checks. Saved data lives in `~/.local/state/tidybot/motors.json`, outside the repository. Once the cables match, the same chat continues to the next missing part. You can still request a single arm or camera check without repeating completed steps.

### Next: arm and cameras

1. Bring a ruler, a book with a straight edge and [page 1 of the pattern](../models/astra_amp/calibration/TidyBot-grid-A4.pdf). Print **FLOOR** at actual size on A4. Check the line at the bottom is 100 mm; turn off “fit to page” and reprint if not. Fix the page flat to stiff card. Ignore the two-sheet assembly instructions on the print for this check.
2. After identifying the cables, confirm the safety checks again. Match the side drawing only if the arm moves freely. Never push through resistance. Tell the chat your actual measurements as it asks, one at a time. Keep fingers and tools out of the hand.
3. When prompted, show the print to the named camera. Watch its live picture. Move the **paper**, not the camera, toward each dotted outline. Keep the squares visible. When asked, tip one edge toward you. Hold still until the count advances. Studio will tell you if a view is too similar or hard to read. Each camera uses 12 views plus one check. Say “done” when the step changes.
4. Say **“pause”** or **“continue”** in chat as needed. For a missing part or a problem try **“Redo just the arm”**, **“Check the hand camera”**, **“Redo the front camera”** or **“Start over with everything”**. A check compares one new picture with an existing lens fit. A redo replaces the current draft; other saved parts remain. If one camera isn't available you can still do a single part. Recheck after changing the arm, optics or mount, even if the camera name hasn't changed.

**What gets saved:** The Pi keeps a private `~/.local/state/tidybot/first-use.json` with ruler readings, in-progress pattern points and fitted preview lenses. The scan uses the existing camera services, not a new device connection. No image history or model vision calls. If time runs out after three minutes, resume with the same camera. A different camera binding needs new pictures. A bad fit asks for a repeat rather than accepting an inaccurate result. Try indirect light, avoid glare, and vary the tilt both up/down and left/right. If this keeps failing, leave the part unfinished.

**Limits:** Cable pairing identifies the two controller boards, not individual motors. The motor-isolated part checks the arm's physical reference and fits the two 640 × 480 camera lenses. It does not read the motor positions, determine camera placement, calibrate depth, or authorise movement. The separate [USB bench process](../models/astra_amp/BENCH.md) is still needed for a measured motor and camera-to-arm profile. A saved reference isn't a live pose.

### Last: powered motor verification and qualification

**Owners:** The guide continues automatically when the cables match, the arm is measured and both fitted cameras are present. Stop here. Leave motor power disconnected and arrange a qualified technician at the robot. You can pause in chat and return later. Studio shows **Powered checks** and **Qualification** as pending until the Pi has evidence for each. You never have to run a command, supply a report or switch on a motor in chat. Keep clear of the test area. A pause does not disconnect power.

**Qualified stand technician only — never in the remote chat.** No calibration, heartbeat test or drive permit is granted by this check. Review [electrical limits](../../hardware/docs/ELECTRONICS.md) and [assembly](../../hardware/docs/ASSEMBLY.md) first. The design is not power-qualified. Do not energise an unverified build, backfeed a Pi supply, or connect/disconnect motor leads under power. Require independent electrical qualification, a current-limited fixture, physical cutoff in reach, no competing controllers, and an operator at the stand. Opening USB can reset a controller. Verify the actual board, switch, firmware and cable against the pairing. If any condition is unknown, stop. No service opens a motor port automatically.

Leave the guide open at the technician stage, unpaused. Finish all tests and permits. In a **local, unprivileged interactive terminal** at the Pi in `~/tidybot/software/robot`, run `python3 -I motor_feedback.py` once per stage. It selects only the current step. An explicit stage name as below also checks for a match. Root, noninteractive and SSH-indicated sessions are refused; these guards cannot authenticate physical presence. The script and experimental wheel stand share a lock.

1. **Electrical review, motor power isolated.** Record the reviewer ID and approved report references for this build's supply, wiring, current limits, stand restraints, independent cutoff and recovery. No passing reports → leave the stage pending. Record references only (3–80 characters, no secrets). A report is not a command to energise anything.
2. **Stationary verification.** Follow your independently approved procedure, **one fixture at a time**. Verify the physical configuration for each check. A separate typed acknowledgement is required before sampling and again after physically isolating motor power. Do not change any connections under power. The code never sets a motor ID, EEPROM, torque, target or speed. Factory duplicates or unknown configurations must be addressed individually with the manufacturer's isolated setup process before joining a bus.

| Isolated fixture | One-shot command | What is checked |
|---|---|---|
| Supported arm, wheels electrically isolated, lower board Type_C1 / SW1 USB, each motor independently verified with torque off | `python3 -I motor_feedback.py arm` | Direct 1 Mbaud STS3215, model 777, baud index 0, position mode, ID 1 shoulder lift, 2 elbow, 3 wrist bend, 4 wrist turn, 5 gripper. Two stationary readings across all five; store the second set of raw ticks only on success. Not encoder zeros. |
| Arm isolated, **only left wheel** connected to upper board, raised and secured, speed mode independently verified | `python3 -I motor_feedback.py left` | ESP32-USB 115200, volatile DDSM210 selection, single-hub query, ID 1, no reported fault, zero speed, temperature below 50 °C. |
| After full power isolation, **only right wheel** connected, same stand conditions | `python3 -I motor_feedback.py right` | As above, ID 2. Never issue the identity query with both wheels connected. |

Left/right are from the robot's perspective facing forward. Studio shows the last check, not live motor telemetry. After a change repeat the affected check. For the arm register definitions see the [STS table](https://github.com/huggingface/lerobot/blob/v0.4.3/src/lerobot/motors/feetech/tables.py). An unsupported variant, missing reply, torque-on reading, wrong mode, motion or fault means **stop**, not a reason to bypass a check. Direction, joint limits, true zeroes, gripper mapping, wheel scale, stopping and watchdog validation remain separate work.

3. **Qualification review, motor power isolated.** The guide now requires a reviewer ID and approved physical test report references for **all** of these scopes for this exact build:
   - Arm: five motor identities, directions, zero references, travel limits and gripper opening mapping.
   - Wheels: left and right directions, distance scale, braking and stability.
   - Stops: independent physical cutoff, watchdog and host-loss stopping.

These tests need separate qualified procedures and measured results. If not yet qualified, **leave review pending**. The guide records the reviewer’s assessment; it cannot authenticate a reviewer, verify external documents or run those motion tests. `reviewed` is historical evidence only, never authority to move. Neither the guide nor the stand script grants a permit or installs a controller profile.

The private motor record binds the reviews to this robot, paired controllers, arm measurement and samples. It stores report references, not report files; Studio and chat get progress only. Unfinished batches have a 24-hour window from electrical review; this conservative workflow limit is not a hardware safety rating. Resume at the next outstanding step within the window. A failed or interrupted reading, missing isolation confirmation or expired batch puts verification on hold. Isolate power, investigate and resolve the issue. After a fault, repair, motor swap, firmware, wiring, supply or stand change, the local technician must invalidate the batch with `python3 -I motor_feedback.py reset` and repeat the review and checks. This preserves the cable, arm and lens records. Re-pair if wiring roles or adapters changed. Repeating the arm measurement also requires a new batch. The Pi cannot detect all physical changes automatically.

## Troubleshooting

| Symptom | Check |
|---|---|
| `.local` won't resolve | Confirm the lease in the router, `avahi-daemon` on the Pi and mDNS on the desktop. On Debian/Ubuntu check `libnss-mdns` and `getent hosts tidybot-01.local`. Avoid isolated guest networks. After reflashing, independently verify the new host key before replacing the old trust entry. |
| `Permission denied (publickey)` but the host key matches | Host identity and login are separate. Repeat the desktop `BatchMode` check. If it passes, edit the Roam SSH host → **How Pi signs in → Replace key → This machine's SSH setup**, then test and save. **Pi's key** generates a different login key. Never paste the private key into chat. |
| `Pi can't run on this host's system (linux-arm64)` | SSH succeeded. The Roam **desktop installation** lacks a matching ARM64 helper. [Repair that installation](../roam/tidybot-studio/README.md#missing-linux-arm64-daemon), then retest. |
| Studio offline | Desktop: `journalctl --user -u tidybot-tunnel.service -n 30 --no-pager`. Pi: `systemctl --user status tidybot.service` and `~/.local/bin/tidybot-node check.mjs` from `~/tidybot/software/robot`. Check user lingering, key availability and clocks. A socket file or a briefly active tunnel unit alone does not prove the Pi is online. Don't expose the socket on the LAN. |
| Cameras listed but blank | On the Pi check `systemctl --user status tidybot-camera@front.service tidybot-camera@wrist.service`. After a cold boot, allow time for USB enumeration and clock sync (`timedatectl status`). For logs use `sudo journalctl -b _SYSTEMD_USER_UNIT=tidybot-camera@wrist.service -n 20` (or `front`). Check the serial, UVC alias, udev rule and group membership; close competing watchers. USB inventory alone does not start capture. Check cabling and power if `journalctl -k` shows USB disconnects. |
| Wi-Fi unavailable or unverified | Keep Ethernet connected. Check `nmcli device`, `/usr/sbin/iw reg get`, `systemctl status tidybot-wifi.socket`, the desktop `tunnel-target` and that the browser uses HTTPS or localhost. Check network isolation and the Wi-Fi lease. Don't force a route or disconnect Ethernet remotely. |
| Python fails importing `operator` or `collections` | Early development copies had `software/robot/operator.py`, shadowing Python's standard library. Review and move any leftover copy outside this directory before installing. The command is now `robotctl.py`. |

## Maintenance

Reboot the Pi once with actuator power isolated and repeat the status and Studio checks. Confirm `loginctl show-user robot -p Linger` reports `Linger=yes`. After a restart the desktop tunnel needs the desktop user manager; the optional full workspace needs its own process.

To update, review local changes and align both checkouts at the same revision. On the Pi repeat step 2's `export PATH` and `./install.sh`. Reinstall any changed camera, Wi-Fi or tunnel unit/helper **on its own machine**; `git pull` alone does not update installed copies. Restart the affected service. For the guide, restart both enabled camera services to publish the current camera bindings. Apply plugin changes on the Roam computer with `pi-roam apply`.

To stop capture and disable its automatic startup on the **Pi**, run `systemctl --user disable --now tidybot-camera@front.service tidybot-camera@wrist.service`. To disable network setup use `sudo systemctl disable --now tidybot-wifi.socket` (does not forget saved networks). To disable the monitor use `systemctl --user disable --now tidybot.service`. On the **desktop**, `systemctl --user disable --now tidybot-tunnel.service` stops forwarding. None of these is an emergency motor cutoff.

## Control limits

The Roam operator can check status, manage individual previews on request and request a best-effort software stop. It cannot authorise motion. In an emergency use the physical power disconnect immediately, not a prompt or the network. The experimental [single-hub stand supervisor](commission.py) is separate lab code, not part of this setup. Neither Studio nor the remote operator provides a wheel-test approval workflow.
