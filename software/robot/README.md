# Set up a physical TidyBot

The goal is **two tabs on the Roam computer**: a private **TidyBot Robot** session for prompts and **TidyBot Studio → Physical robot** for cameras and diagnostics. Start on Ethernet. Only remove the cable after checking SSH over Wi-Fi. You don't need a monitor on the Pi, MuJoCo, or an API key on the robot.

**Stay outside the robot’s reach for visual checks. Any hands-on setup requires physical motor isolation.** The UPS 5 V output feeds the Pi USB-C power input. The two driver boards use separate USB data cables. Neither GPIO header is mated. Do not add a second supply. Do not backfeed the robot or energise an unverified power assembly. The chat setup needs no motor command, serial connection or wheel permit. Powered verification and qualification at an approved stand come before camera alignment. Automatic hand-camera calibration is required and still simulation only. A remote shell has the SSH account's permissions, potentially including `sudo`. Studio is a monitor, not an electrical interlock. Keep a physical power disconnect within reach.

| Where | What you need |
|---|---|
| **Desktop** (the computer running Pi Roam, not a phone viewing it) | Linux with systemd user services, Git, OpenSSH, Python 3, mDNS, Node ≥26.15.1 and npm. Use the same OS account for SSH, the tunnel and Roam. Tested with Roam 1.12.0. |
| **Pi** | Raspberry Pi 5, microSD, Raspberry Pi OS Lite 64-bit (Trixie), Ethernet to the same trusted LAN. For calibration: USB 3 Orbbec Gemini 335 and a UVC wrist camera supporting MJPG at 640 × 480. |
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

**Already plugged in after following the Build Guide?** Leave the robot, cables and books as they are. Look at the two previews in Studio and compare the existing arm position when prompted. Don’t move the robot or adjust the books. The guide saves progress automatically. If it can’t tell the two USB connections apart, don’t unplug one to identify it.

### Board power and motor power

**Leave both driver boards powered** during the normal USB check, visual arm comparison and front camera check. Leave their external power leads in place. A board with its supply removed can draw power through the Pi’s USB connection.

**Hands-on work needs a separate physical power cutoff.** Power must not reach the five arm motors or either wheel motor while you handle the robot. The Pi cannot check this, and an idle motor can still be powered. If your motors receive power whenever the boards do, or you aren’t sure, pause here. Don’t move the arm or unplug live leads. Get qualified help with motor isolation before continuing. The later powered stand tests have separate requirements.

### 1 · Robot checks

Studio checks the Pi’s power flags, both camera previews, the two controller identities and your saved progress. If everything matches, you don’t have to confirm these checks. A warning, unreadable power status, missing preview or mismatched controller stops the guide. Restoring a preview doesn’t erase previous work. An absence of warnings never proves electrical safety. If you’re already partway through a cable check, follow that exact prompt rather than starting again.

**Unidentified controllers:** If you only have books and a level surface, stop here. Two USB connections do not prove which board controls the arm.

<details>
<summary>Separate cable procedure for an independently cleared setup only</summary>

**One USB-C cable, no reboot.** Studio highlights the USB-C **data** plug on the top wheel board. The middle arm board stays connected. Leave both board power leads, the Pi ends of the USB cables and the UPS → Pi USB-C power cable alone. If the boards are already paired, the guide skips this step.

**Before you start:** With motor power physically isolated, set the robot on a level surface. The wheels can touch the surface. Block them against rolling and support the empty arm. If you’ve seen a power warning, stop until the cause is resolved. The design alone does not qualify the [power paths](../../hardware/POWER.md). This live USB check requires prior independent clearance on the actual setup for supply stability, USB power feeding back, resets and unintended movement during disconnection and reconnection. If you’re unsure, leave everything connected and ask for qualified help. Never pull a board’s power lead during this check.

1. **Find the cable.** Trace the USB cable from the top wheel board to the Pi without unplugging it. Follow the drawing in Studio and wait for the prompt in TidyBot Robot.
2. **When prompted, unplug just the USB-C end at the top board.** Leave it out. The Pi looks for one remaining adapter. Confirm in chat which plug you removed. If you touched another cable, stop and say so rather than confirming.
3. **Wait for the reconnect prompt.** Put that same plug back in the same socket on the top board. When both boards appear, confirm what you reconnected. The guide then shows a hands-off arm reference.

The guide checks that the middle board stayed connected and the returning adapter is the original one with a fresh USB connection at the same Pi port. It does not open motor ports. A changed adapter, Pi restart, unreadable power status or power/throttling warning blocks confirmation. USB detection cannot tell which physical plug you touched, prove electrical safety or resolve a previous warning.

**Other fixtures:** Older arm-board procedures already in progress retain their original steps. A separate fully powered-off two-lead arm-board check is available on explicit request for a qualified fixture before starting identification. It requires full isolation of all power sources before each change and two planned restarts. Never switch methods to clear a fault.

</details>

`paired` identifies USB cables, not motor IDs. This step uses the two distinct 1a86:55d3 adapters with stable by-ID names and `dialout` access, and checks the current USB identities even after port renumbering. A missing, ambiguous or replacement adapter blocks feedback. Starting pairing over discards the previous motor checks. Saved data lives in `~/.local/state/tidybot/motors.json`, outside the repository. Once the cables match, the same chat continues to the next missing part. You can still request a single arm reference or front camera check without repeating completed steps.

### 2 · Arm and wheels

**Before plugging in only:** Prepare the pictured pose with motor power physically isolated. If you can’t isolate motor power independently, pause. Do not unplug live leads.

1. Place the robot on a firm, level surface. The wheels can rest on it. Block both wheels so the base can’t roll.
2. Use a stable stack of wide, flat books under the forearm to support the L shape shown in Studio. Keep the books clear of the wrist, camera, wires and fingers. Don’t force a joint or try to hold the arm by hand. If the support is unstable, pause.
3. Step back and compare from the side. Look for an upright upper arm, a roughly square elbow and a straight wrist. In this view the SO-101’s hinged upper jaw is open above the fixed lower finger. Tell chat if the shape matches. You don’t need a ruler or a printed stand for this visual check.

**Gripper changes:** a saved arm reference must identify this SO-101 hinged hand. Earlier or unidentified arm references require a fresh comparison and stand review; matching USB controllers alone do not qualify the arm. Recheck ID 4 indexing, ID 5 direction, the nonlinear angle-to-gap mapping and wrist camera pose. The measured encoder span is not a jaw gap or a safe motion limit.

**One recording, five joints.** The picture is for comparison. The actual recording needs five readings from the stationary, supported L position. In the same session the Pi then tracks the lowest and highest readings for the shoulder, elbow, wrist bend, wrist turn and fingers, in any order. The fingers may start fully open, so the starting position and the calculated middle are shown separately. The readings can’t tell whether you reached the real limits or whether it’s safe to move.

**Before you test the motors.** With books and a level surface, stop here. Your progress is saved automatically. Both camera previews are available, but the cameras have not been calibrated by viewing them. For motor tests you need a stand that keeps the robot from rolling or tipping and supports the arm so it can’t drop. During wheel tests the wheels must be off the ground. Don’t use books to lift the robot. You also need a separate emergency switch that cuts motor power even if the Pi stops responding.

In Studio, open **What must be checked first?** The power supply, wiring, stand and emergency switch must have passed independent safety checks for your robot. You also need an approved way to measure the limits of each joint with the arm supported. A Pi reading with no warnings does not qualify the power supply.

No test starts just because this page appears. If you’re trained, authorised and equipped for these checks, use the local procedure below. Record the approvals at the Pi, not in chat. Studio shows your progress for all seven motors. A response or recorded range isn’t a calibrated motor.

#### Local stand procedure

<details>
<summary>Open the procedure if you’re qualified and have the required equipment and approvals</summary>

Recording ranges does not apply a calibration, test the heartbeat or grant a drive permit. Review [electrical limits](../../hardware/docs/ELECTRONICS.md) and [assembly](../../hardware/docs/ASSEMBLY.md) first. The design is not power-qualified. Do not energise an unverified build, backfeed a Pi supply, or connect/disconnect motor leads under power. Require independent electrical qualification, a current-limited fixture, physical cutoff in reach, no competing controllers, and an operator at the stand. Opening USB can reset a controller. Verify the actual board, switch, firmware and cable against the pairing. If any condition is unknown, stop. No service opens a motor port automatically.

Leave the guide open at the stand stage, unpaused. Finish all tests and permits. In a **local, unprivileged interactive terminal** at the Pi in `~/tidybot/software/robot`, run `python3 -I motor_feedback.py` once per stage. It selects only the current step. An explicit stage name as below also checks for a match. Root, noninteractive and SSH-indicated sessions are refused; these guards cannot authenticate physical presence. The script and experimental wheel stand share a lock.

1. **Electrical review, motor power isolated.** Record the reviewer ID and approved report references for this build's supply, wiring, current limits, stand restraints, independent cutoff, recovery and a supported, independently torque-free fixture procedure with measured reference and travel bounds for all five joints. No passing reports → leave the stage pending. Record references only (3–80 characters, no secrets). A report is not a command to energise anything.
2. **Stationary verification and joint ranges.** Follow your independently approved procedure, **one fixture at a time**. Verify the physical configuration for each check. A separate typed acknowledgement is required before sampling and again after physically isolating motor power. Do not change any connections under power. The code never sets a motor ID, EEPROM, torque, target or speed. Factory duplicates or unknown configurations must be addressed individually with the manufacturer's isolated setup process before joining a bus.

| Isolated fixture | Local stage | What is checked |
|---|---|---|
| Supported arm, wheels electrically isolated, lower board Type_C1 / SW1 USB, each motor independently verified with torque off | `python3 -I motor_feedback.py arm` | Direct 1 Mbaud STS3215, model 777, baud index 0, position mode, ID 1 shoulder lift, 2 elbow, 3 wrist bend, 4 wrist turn, 5 gripper. Two stationary readings across all five. For new visual-reference batches the second set starts the **same** range recording below; confirm the independently verified L before capture. No separate middle pose or second arm session. |
| **Earlier two-step batches only:** approved supported range fixture, wheels electrically isolated, same five IDs, independently verified torque off throughout | `python3 -I motor_feedback.py ranges` | Record the fixture’s mid-travel references, then track the lowest and highest encoder readings for **each** joint, including the limited wrist roll and parallel gripper. No assumed full turn. |
| Arm isolated, **only left wheel** connected to upper board, raised and secured, speed mode independently verified | `python3 -I motor_feedback.py left` | ESP32-USB 115200, volatile DDSM210 selection, single-hub query, ID 1, no reported fault, zero speed, temperature below 50 °C. |
| After full power isolation, **only right wheel** connected, same stand conditions | `python3 -I motor_feedback.py right` | As above, ID 2. Never issue the identity query with both wheels connected. |

**Range capture:** This adapts the [LeRobot SO follower calibration](https://github.com/huggingface/lerobot/blob/410c095eacc0011d998a73383eb94abed2715af0/src/lerobot/robots/so_follower/so_follower.py) to five motors. The live local table follows [LeRobot’s range recorder](https://github.com/huggingface/lerobot/blob/410c095eacc0011d998a73383eb94abed2715af0/src/lerobot/motors/motors_bus.py#L879): each joint has **Start / Low / Now / High**. `Now` is the latest reading; the running extremes use a three-sample median so a single spike won’t set a limit. The workstation test compares clean held endpoints with the actual LeRobot loop on the same simulated input. In the single recording, `Start` is the stationary L reading. `Mid` is the midpoint of the observed extremes (rounded down), not a measured mechanical zero. Studio shows which joints have enough change for a reading. The private offline plan reports both extremes relative to `Start`. Existing two-step records retain their independently measured middle. Use only the separately approved fixture procedure, with no hands on powered joints. Never chase a progress mark past the approved bounds or force a stop. The local recorder monitors torque status before each position read, filters isolated spikes and rejects discontinuities, wrap, missing directions or a power warning. Studio shows coverage, not encoder values. The minimum 128-tick span screens noise, **not** full or safe travel. End capture with `DONE` within 120 seconds. After you confirm physical motor isolation, compare the starting readings and all five low/middle/high values against independently approved measurements. The combined recording saves both checks together or neither. Partial or unconfirmed ranges cannot advance to the wheels. No automatic movement, servo reset, offset or limit writes. An unqualified setup must remain pending.

Left/right are from the robot's perspective facing forward. Studio shows the last check, not live motor telemetry. After a change repeat the affected check. For the arm register definitions see the [STS table](https://github.com/huggingface/lerobot/blob/v0.4.3/src/lerobot/motors/feetech/tables.py). An unsupported variant, missing reply, torque-on reading, wrong mode, unexpected motion or fault means **stop**, not a reason to bypass a check. Direction, joint limits, true zeroes, gripper mapping, wheel scale, stopping and watchdog validation remain separate work.

3. **Qualification review, motor power isolated.** The guide now requires a reviewer ID and approved physical test report references for **all** of these scopes for this exact build:
   - Arm: five motor identities, directions, zero references, travel limits and gripper opening mapping.
   - Wheels: left and right directions, distance scale, braking and stability.
   - Stops: independent physical cutoff, watchdog and host-loss stopping.

These tests need separate qualified procedures and measured results. If not yet qualified, **leave review pending**. The guide records the reviewer’s assessment; it cannot authenticate a reviewer, verify external documents or run those motion tests. `reviewed` is historical evidence only, never authority to move. Neither the guide nor the stand script grants a permit or installs a controller profile.

The private motor record binds the reviews to this robot, paired controllers, arm reference and samples. It stores report references, not report files; Studio and chat get progress only. Unfinished batches have a 24-hour window from electrical review; this conservative workflow limit is not a hardware safety rating. Resume at the next outstanding step within the window. A failed or interrupted reading, missing isolation confirmation or expired batch puts verification on hold. Isolate power, investigate and resolve the issue. After a fault, repair, motor swap, firmware, wiring, supply or stand change, invalidate the batch locally with `python3 -I motor_feedback.py reset` and repeat the review and checks. This preserves the cable, arm and lens records. Re-pair if wiring roles or adapters changed. Replacing the arm reference also requires a new batch. The Pi cannot detect all physical changes automatically.

</details>

### 3 · Cameras

The sheet prompt only appears after stand review, with both previews online. If your front check is still valid, it’s skipped. An older lens estimate is kept but does not replace a check against this folded sheet. Do not set up the sheet while the stand is in use.

1. **Print the [fold-once pattern](../models/astra_amp/calibration/TidyBot-book-A4.pdf)** on one landscape A4 sheet, actual size. Measure between the end ticks (99.5–100.5 mm). Check for clipped codes. **No cutting.** Leave both margins intact, fold the middle inward exactly 90° with codes inside and check with a square. If you already printed this layout at 100%, ignore any horizontal guides. Keep both sides flat. Stand the sheet upright like an open book, 1 on the robot’s left and 2 on its right, opening toward the robot.
2. **Place it once.** Follow the [3D view in Studio](../roam/tidybot-studio/book-front.webp) or expand the top view. Centre the fold 600 mm straight ahead of the point below the shoulder pivot, on the same surface. Stay outside the robot’s entire reach, including the closest corner of the paper. If measuring or setting up would bring you close, pause. Don’t reach in with a ruler. When ready, tell chat the sheet is in place once. The Pi checks the front view automatically. Leave the sheet still as Studio tracks the codes. There is no second sheet placement.
3. **Leave the arm alone.** The wrist camera moves with the arm, not independently. The guide requires the hand camera to be online, not aimed at the sheet, during the camera session. Keep clear and pause if there is a power warning. A still wrist image cannot finish this step.
4. Say **“pause”** or **“continue”** as needed. Try **“Redo just the arm”**, **“Check the front camera”**, **“Redo the front camera”** or **“Start over with everything”**. A check tests an existing camera model against a fresh burst. Only the front check can run on this robot; the hand camera remains pending. A front retry does not repeat the motor review. A redo replaces a draft, not successful results until a new one passes. Recheck after changing the arm, optics or mount, even if the camera name hasn't changed.

**What gets saved:** The Pi keeps your progress in private `~/.local/state/tidybot/first-use.json`. Existing ruler and lens results remain until replaced. A partial flat-page scan cannot supply a book observation. The Pi uses the existing preview services, with no image history or model vision calls. Each 20-second attempt needs four fresh steady frames with at least eight distributed codes per side. It stores the camera binding, local geometry, count and check error, not photos. If the scan times out or loses the feed, retry the front scan. Check the fold and avoid glare.

**Limits:** USB pairing does not identify individual motors. A visual match isn't a joint reading. `aligned` estimates focal length and pose relative to the **book** in the 640 × 480 preview, assuming square pixels, centred principal point and negligible distortion there. The last frame and withheld codes test image agreement, not physical scale or placement. It cannot verify a ruler, a fold angle or a mount. This does **not** fit full lens distortion, depth, servo offsets, camera-to-arm or fingertip positions. The [USB bench process](../models/astra_amp/BENCH.md) uses different surveyed geometry, multiple views, measured joints and jaw gauges. No movement is authorised.

**Hand-camera calibration is mandatory and blocked on the Pi.** Leave the folded target in the same measured position. The robot must move its **own** arm to collect several distinct views, with a stationary base and synchronized measured joints. A single image, recorded joint ranges and a safety review do not establish the camera-to-gripper transform. Studio keeps this step pending, including for older saved single-view checks. No automatic movement starts after the stand review. There is no movement control or manual substitute in chat.

The [workstation simulation](../models/astra_amp/BENCH.md#fixed-sheet-automatic-wrist-experiment-simulation-only) tests this sequence. In Studio, open **View details → Preview the simulated camera session** to replay the arm and both cameras for each of the 12 observations. This local replay has no connection to the Pi’s progress. A qualified arm controller with independent safeguards, verified joint mapping, measured feedback, calibrated optics and physical validation are still needed. The design is not power-qualified.

### Optional offline settings review (workstation only)

The qualified reviewer can use `python lerobot_plan.py motors.json first-use.json verified-current.json` in this directory on a **separate workstation** with LeRobot 0.7.0. Use private copies of both corresponding Pi records and an independently verified LeRobot `MotorCalibration` mapping of the **actual settings at observation time**. No stock six-motor profile, guessed offsets, stale cache or example values. The program checks record integrity, robot and arm binding, stand stage, names, IDs, modes, offsets and ranges. It cannot authenticate the hardware origin of the supplied file. Keep all inputs and output private.

It reuses the pinned LeRobot bus definitions, half-turn homing calculation and normalization without connecting to a port. Unlike the stock script it does not reset calibration before measuring: it first undoes the existing Feetech offset and translates the observed extrema into the proposed coordinate system. A discontinuity or range outside the verified settings requires investigation. The JSON output is for review only. Observed extrema **are not safe command limits**. Do not load the proposal or run stock `lerobot-calibrate` against TidyBot. A safe operating envelope, signs, mechanical zeroes, gripper gap and a separate qualified write/readback procedure are still required.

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
