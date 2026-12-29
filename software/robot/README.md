# Install TidyBot on a Raspberry Pi 5

**First boot: leave actuator power isolated.** This is a commissioning build, not a qualified driver for driving on the floor, moving an arm or cleaning a room. Installing, restarting, connecting and inspecting do not open a serial port. There is no Roam installation on the robot.

This package also contains the [shared Pi agent harness and simulator adapter](../docs/PI_HARNESS.md). `server.mjs` starts only the hardware-facing service, not the simulator. Installing the npm package for simulation does **not** require `install.sh`.

## 1. Flash the microSD

On your computer open [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Select **Raspberry Pi 5 → Raspberry Pi OS Lite (64-bit)**. Check the target card's capacity and device carefully; writing erases it. Customize:

- Hostname `tidybot-01`, user `robot`, unique password. Set locale and time zone. Configure Wi-Fi and country or use Ethernet.
- Enable SSH with your public key. Keep your private key on the desktop.
- Write, verify, eject, insert with the Pi off. Power the Pi from an appropriate independent supply for setup, with motor electronics disconnected. Avoid backfeeding the assembled board stack.

Verify the SSH host key on first connection. Use the Pi's address if mDNS isn't available. On the Pi:

```sh
ssh robot@tidybot-01.local
uname -m                 # aarch64
sudo apt update
sudo apt install -y git ca-certificates curl xz-utils python3 python3-serial rsync
sudo loginctl enable-linger "$USER"   # start the user service at boot without a login
git clone https://github.com/dctanner/tidybot.git ~/tidybot
cd ~/tidybot
git rev-parse HEAD
```

Use the reviewed revision containing `software/robot`. **Optional local development only:** a GitHub clone does not include unpushed changes. After cloning, from the desktop checkout root run the following to overlay this server and its read-only dependency (review any existing Pi edits first):

```sh
rsync -avR --exclude=node_modules --exclude=__pycache__ --exclude=.env \
  software/robot/ software/models/astra_amp/astra_amp/telemetry.py \
  robot@tidybot-01.local:tidybot/
```

## 2. Install the robot service

On the Pi as `robot`, **not root**:

```sh
cd ~/tidybot/software/robot
./node-arm64.sh   # optional if Node >=22.19 and npm are already available
export PATH="$HOME/.local/opt/tidybot-node/bin:$PATH"
./install.sh
systemctl --user is-active tidybot.service
journalctl --user -u tidybot.service -n 20 --no-pager
```

`node-arm64.sh` downloads Node 24 for Linux ARM64 and verifies the archive against Node's HTTPS checksum list. The install script uses the lockfile, runs offline tests, installs a user unit, checks the local socket with `node check.mjs` after startup and runs `server.mjs` in `~/tidybot/software/robot`. It neither installs desktop simulation dependencies nor adds a motor service. Expect a `monitor only` log and a private `~/.local/state/tidybot/server.sock`, not a TCP port. Reboot with actuators disconnected and check `is-active` again. To stop and disable: `systemctl --user disable --now tidybot.service`. To update, review changes, check out the intended revision on the Pi and rerun `./install.sh` with Node on PATH.

## 3. Connect Studio

On the **computer running Roam**, install the folder `software/roam/tidybot-studio` via Plugins if it isn't installed. Then, from the checkout root:

```sh
software/robot/connect.sh robot@tidybot-01.local
```

Leave this SSH process running. It forwards one private Unix socket, not a LAN port. Requires OpenSSH stream-local forwarding. Only use a trusted dedicated account on both ends: any process running as either account can access its socket. One robot at a time. Close the tunnel with Ctrl-C before switching. Open **Home → TidyBot Studio → Physical robot** as a Roam owner. Confirm the expected host, inventory and **Motion locked**. An offline console means check the tunnel, socket and service; don't change permissions to make the socket public.

The server reads host inventory and `~/.local/state/tidybot/robot.json` through Studio's `telemetry.py`. This works without a sensor producer; frames and joint values require a separate validated producer, not started by this installer. Keep clocks synchronized. Treat a missing image as unavailable, not evidence of a clear area. Camera SDK installation and the desktop USB watcher on ARM64 are **not validated** by this procedure.

## 4. Enable the standalone Pi agent (optional; paid inference)

On the Pi, put credentials only in the service account's private file. Do not put them in Git, Roam chat, shell history or the SD image.

```sh
umask 077
touch ~/.config/tidybot/robot.env
chmod 600 ~/.config/tidybot/robot.env
nano ~/.config/tidybot/robot.env
# Example contents, with a real provider key and model supported by your account:
# PI_MODEL=openai/gpt-4.1-mini
# OPENAI_API_KEY=...
systemctl --user restart tidybot.service
```

Use actual `KEY=value` lines without `#`. **Inspect robot** starts an in-memory `@earendil-works/pi-coding-agent` SDK session on the Pi using the explicit provider/model. The provider receives the fixed request and compact numeric observations (including joint values when present), not images. No shell, arbitrary code, file tools, Pi extensions, Roam agent or model credentials in the browser. There is no automatic model request, provider fallback or motion on model failure. Test with motor power disconnected first. Monitor-only mode needs no keys.

## 5. Separate experimental test stand only

`commission.py` is opt-in hardware bring-up, **not for an assembled robot on the floor**. It is not installed as a service. It implements one short positive command to one isolated DDSM210 via the separate Waveshare DDSM Driver HAT (A). No torque commands to the arm, ID writes, changes of motor mode, simultaneous wheels, auto-repeat or autonomous drive. See `hardware/docs/ASSEMBLY.md`, `hardware/docs/ELECTRONICS.md` and the [Waveshare command documentation](https://www.waveshare.com/wiki/DDSM_Driver_HAT_(A)).

**Do not proceed without independent physical checks.** Confirm the actual controller and firmware, 115200 ESP32-USB setting, unique serial alias, previously verified speed mode (not position/current), hub ID, independent current limit, safe support, tested power cutoff and verified board heartbeat stopping on host loss. The protocol does not prove speed mode or physical isolation. Disable competing interfaces/control clients. Power down before any wiring changes. Keep the arm isolated and physically disconnect the second hub; ID queries are for one connected motor only. Secure the chassis with the wheel free of the ground and keep everyone clear. Have a local operator at the physical disconnect. Software stop, short commands and zero feedback are not a safety system. If any property is unknown, stay in monitor mode.

Only after review, an unprivileged operator with appropriate serial permissions may run in a foreground Pi terminal:

```sh
cd ~/tidybot/software/robot
python3 commission.py --wheel 1 --port /dev/serial/by-id/REPLACE_WITH_VERIFIED_DDSM_ALIAS
```

The terminal asks for consent before opening the port, selecting DDSM210, checking identity and exercising the 300 ms heartbeat with a zero command. A matching `Heartbeat Stop` message is necessary, not proof of a physical stop. If firmware responses differ, abort and review; do not bypass checks. The permit lasts at most 60 s. In Studio choose **Ask Pi to plan test**. Only a matching Pi tool proposal creates a 15 s operator approval; **Confirm one wheel pulse** requests +3 rpm for 150 ms, followed by a zero command and a stationary feedback check. Timing is nominal, not hard real time. One permit, one attempt. Ctrl-C revokes the stand. On fault, loss of contact or unexpected behavior, use the physical cutoff immediately. Never infer stop from loss of the UI. Test code against a mock first; no physical performance or controller compatibility is certified.
