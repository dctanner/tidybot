# Sensing and compute

**Specification. Nothing has been bought or tested.** Power details are in [POWER.md](POWER.md); the electronics architecture is in [docs/ELECTRONICS.md](docs/ELECTRONICS.md).

## Main camera: Orbbec Gemini 335

- **Mounting:** behind the 99 × 32 mm window in the shell, on two level pads above the DDSM HAT. Nominal pitch **0°**, face centre (0, −79.5, 99.7) mm. Check the 1.024 mm gap over P2. See [docs/GEMINI_MOUNT.md](docs/GEMINI_MOUNT.md).
- **Specs** ([datasheet](https://orbbec-debian-repos-aws.s3.amazonaws.com/product/Gemini%20330%20series%20Datasheet-V1.8.pdf)): 90 × 25 × 30 mm, 97 g; depth field of view 90° × 65°, 50 mm baseline; minimum depth 0.10–0.26 m depending on resolution; IMU; average power under 3 W.
- **Pick zone:** level aim limits near-floor coverage. Using the housing centre 101.7 mm above ground and 65° vertical field gives a first floor ray about 160 mm ahead of the glass. This is not a depth guarantee. Measure real optics, occlusion and minimum range before planning a pick.
- **Connection:** Pi USB-A 3 port → Gemini. Orbbec asks for a port that can supply 5 V at 1.5 A, which with the other USB loads exceeds the Pi's 1.6 A total; see [POWER.md](POWER.md). Route the elbow inward. The outward USB envelope fouls the shell.
- **If the link only comes up at USB 2:** depth 640 × 400 at up to 30 fps and colour MJPEG 1280 × 720 at up to 15 fps are available. Combined bandwidth and CPU load with the wrist camera need testing.
- **Screws:** 2 × M3 × 6 button heads into the camera, no washers, entry at most 3 mm.
- **SDK:** OrbbecSDK v2 has Linux ARM64 builds. Verify the OS, SDK, firmware and capture modes together.

## Wrist camera: Waveshare IMX335 5MP USB Camera (B)

[SKU 26719](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) on the [custom PETG holder](docs/WRIST_CAMERA.md).

- **Optics and interface:** 5 MP colour, fixed focus, listed 175° field of view, USB 2.0, 5 V. Current draw needs measurement.
- **Capture:** Waveshare lists 2592 × 1944, 1080p and 720p at 30 fps. Check 1080p MJPG with both cameras running.
- **Fit:** 25 × 24 mm board on 21 × 13.5 mm centres. Check the rear USB lead through wrist travel.
- **Calibration:** check close focus, image orientation and wide-angle distortion at the capture resolution. See [docs/CAMERA_CALIBRATION.md](docs/CAMERA_CALIBRATION.md).

### USB commissioning

1. After the power tests in [POWER.md](POWER.md), enable the Pi's high-current USB mode and bench-test both cameras together, including cold start, reboot and replug. Confirm the Gemini at 5 Gb/s and the wrist camera at 480 Mb/s with `lsusb -t`.
2. Use `v4l2-ctl --list-devices`, inspect the IMX335-B's formats, and identify its stable `/dev/v4l/by-id/...` path. `/dev/video0` may belong to the Gemini.
3. Measure current and voltage peaks, temperatures, focus at pick distances, frame rate, latency, CPU load and dropped frames over at least 30 minutes of both streams with the servos active and Wi-Fi on.
4. Check the mount, the cable and plug route, and any hub placement before closing the robot.

## Compute: Raspberry Pi 5

- **Board:** Raspberry Pi 5, RAM size not chosen. It captures the cameras, talks to the host and drives the servos. Heavy inference runs on an external GPU computer.
- **Mounting:** Pi on four hollow chassis posts, servo HAT on standoffs and inverted DDSM HAT above it. Each uses a separate USB link; both GPIO headers remain unmated. Check both [20 mm standoff tiers](docs/DDSM_STACK.md) and isolation under the camera holder.
- **Power:** UPS 5 V output → Pi USB-C power input. No GPIO supply.
- **Servo interface:** Pi USB-A → the HAT's direct USB port (Type_C1/U1, SW1 set to USB). The servos take power and DATA from the HAT's headers, as on the stock SO-101. Do not use RS485 or the HAT's ESP32 mode.
- **Arm bus:** 1 Mbaud; arm IDs 1–5 in position mode. The DDSM210 drive has a separate controller. Identify each serial device by a stable path, not `/dev/ttyUSB0` by assumption.

## Local authority

Remote inference may propose actions, but limits stay on the robot:

- servo position and current limits
- the shoulder_lift limit of −29° to +46°
- a host-loss policy that stops the wheels, independent of the rear power switch
- the low-voltage cut-off

These are requirements, not verified functions. The arm must be supported whenever servo power is removed.

## Coverage limits

There is no rear or side sensing. Depth faces forward and down only. Reversing and the sides need supervision or added bump sensing before unattended use.
