# TidyBot V1 · Raspberry Pi 5

> **Branch guide:** The [Build Guide](guide/README.md) on this branch uses the [sloped-shell, finned Gemini and UPS study](design/explorations/ups-cowl/README.md). Use the guide's matched downloads and unpowered procedures. The level chassis and wiring described below remain the separate baseline used by the simulator.

**Physical build:** UPS 5 V output → Pi USB-C power input. Both motor drivers connect independently over USB. Neither GPIO header is mated. No electrical qualification is implied.

The level-chassis baseline has a [removable rear battery cover and round ON/OFF rocker](docs/REAR_CONTROLS.md). The pack slides out without removing the Pi. There is no robot-mounted BMS or charger.

A simple, purposeful home appliance for picking up everyday clutter.

Inspired by [MOSS](https://github.com/metrox-eth/moss/) by [metrox-eth](https://github.com/metrox-eth).

**Prototype CAD:** `tidybot-v1-ddsm210`.

![V1 with enclosed wheels, cutaway showing the DDSM HAT above the servo HAT, and battery access](docs/img/pi5-hatch.jpg)

| | |
|---|---|
| Form | Warm chalk shell, level roof at Z122.5, a horizontal camera window and close-fitting shoulder opening |
| Size | Body 168 × 168 mm; roof 124.5 mm above nominal ground. Equipped mass and tipping margin unmeasured |
| Printer | Bambu A1 mini, 180 mm bed. 18 prints: 7 PETG parts, 4 SO-101 links and 7 ElRobot parts |
| Gripper | [NormaCore ElRobot](docs/ASSEMBLY.md#arm), two opposing racks driven by servo 5. Nominal 54 mm opening. Unbuilt. |
| Arm | Official **SO-101 links through wrist pitch** ([TheRobotStudio](https://github.com/TheRobotStudio/SO-ARM100), Apache-2.0) mounted at its shoulder_lift joint in a flush roof insert. No base or pan servo: the wheels give heading. Shoulder limited to −29° to +46° |
| Drive | 2 × [Waveshare **DDSM210** hub motors](docs/WHEEL_LINERS.md), Ø74.5 mm on 135 mm track, a front ball caster and rear anti-tip caster |
| Main camera | **Orbbec Gemini 335** facing forward at 0° pitch on the [low holder](docs/GEMINI_MOUNT.md) |
| Wrist camera | [Waveshare IMX335 5MP USB Camera (B)](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) on the [compact PETG holder](docs/WRIST_CAMERA.md) |
| Compute | **Raspberry Pi 5** with a **Bus Servo Driver HAT (A)** and an [inverted DDSM Driver HAT (A)](docs/DDSM_STACK.md) above it; heavy inference runs on an external GPU computer |
| Servo bus | Lower HAT direct USB, 1 Mbaud to arm IDs 1–5. Upper HAT ESP32-USB, 115200 baud; dedicated DDSM210 wheel ports, IDs 1–2. Neither GPIO header connected |
| Baseline motor harness only | Removable 3S LiPo, external balance charging only. For bench use, [plug a regulated 12 V XT60 adapter in place of the pack](docs/OPERATION.md). See [harness and protection](POWER.md). |

## Build it

- **[Build guide](guide/README.md):** a local web app with every print, the shopping list and assembly steps. From `hardware/`, run `python3 guide/serve.py` and open http://127.0.0.1:8770/.
- [PRINTING.md](PRINTING.md): what to print, in what order, and how.
- [BOM.md](BOM.md): parts to buy and the fastener schedule.
- [docs/ASSEMBLY.md](docs/ASSEMBLY.md): assembly and commissioning steps.

## Documents

Design:

- [DESIGN.md](DESIGN.md): mechanical design and dimensions
- [docs/FRONT_PANEL.md](docs/FRONT_PANEL.md), [docs/REAR_CONTROLS.md](docs/REAR_CONTROLS.md), [docs/SHOULDER_INSERT.md](docs/SHOULDER_INSERT.md), [docs/GEMINI_MOUNT.md](docs/GEMINI_MOUNT.md), [docs/WHEEL_LINERS.md](docs/WHEEL_LINERS.md), [docs/WRIST_CAMERA.md](docs/WRIST_CAMERA.md): part notes
- [docs/preview.html](docs/preview.html): pictures of every custom part
- [INDUSTRIAL_DESIGN.md](INDUSTRIAL_DESIGN.md) and [docs/DESIGN_LOCK.md](docs/DESIGN_LOCK.md): the approved form

Electronics and calibration:

- [docs/ELECTRONICS.md](docs/ELECTRONICS.md), [POWER.md](POWER.md), [SENSING.md](SENSING.md)
- [docs/CAMERA_CALIBRATION.md](docs/CAMERA_CALIBRATION.md)

- [CAD workflow](docs/CAD_WORKFLOW.md) and [CAD files](cad/README.md)
- [Licences](NOTICE.md)

## Related

**TidyBot Duo** is a future model; see the [brief](docs/FUTURE_TIDYBOT_DUO.md).

## Future resources

- **[tscircuit](https://tscircuit.com/)** — A resource to explore if we decide to design a custom circuit board for TidyBot in the future; not part of the current hardware plan.
- **[Seeed Fusion](https://www.seeedstudio.com/fusion_pcb.html?from=x)** — PCB manufacturer to consider for a future custom circuit board; not part of the current hardware plan.

## Further reading: Kamath Robotics

Selected articles by [Aditya Kamath](https://kamathrobotics.com), with practical lessons for TidyBot. These are implementation references. LeKiwi's omni-wheel base and the stock SO-101 differ from our differential drive and shoulder-mounted, pan-less arm.

### Servo bring-up, cameras and manipulation

- **[Hardware Abstraction for STS3215 Servos](https://kamathrobotics.com/hardware-abstraction-for-sts3215-servos)** — One bus owner, per-joint position/velocity modes, batched writes, telemetry and mock hardware: relevant to the five arm servos on their TTL bus. Wheel motors use a different controller and protocol.
- **[Wiring up ROS 2 Control for LeKiwi](https://kamathrobotics.com/wiring-up-ros-2-control-for-lekiwi)** — Explains measured-feedback odometry, coordinated wheel acceleration and why independently clipping wheel speeds can distort motion. Useful for drive commissioning and combined forward/turn commands; recompute limits for our two-wheel geometry rather than copying the omni-wheel equations or tuning values.
- **[SO-101: Kicking off a new series](https://kamathrobotics.com/so-101-kicking-off-a-new-series)** — The useful sections cover wrist-camera collision geometry, optical frames and a threaded OpenCV capture node that keeps blocking camera reads out of the control path. Relevant to the pending USB wrist-camera integration in [SENSING.md](SENSING.md), but its Innomaker camera is not exact-SKU evidence for the IMX335-B.
- **[Calibrating a monocular camera for the LeKiwi robot using ROS 2](https://kamathrobotics.com/calibrating-a-monocular-camera-for-the-lekiwi-robot-using-ros-2)** — Checkerboard coverage, intrinsic/distortion calibration, a headless workflow and rectification checks. Useful for replacing provisional wrist-camera intrinsics; this does not solve camera-to-gripper extrinsics, and calibration must match our capture mode and focus setting.
- **[Using Foxglove as an SO-101 Simulator](https://kamathrobotics.com/using-foxglove-as-an-so-101-simulator)** — Mock-HAL development, IK/manual command arbitration and FCL self-collision checks along the path, not just at the target. Useful patterns for manipulation testing, but its mock mode is not a physics simulator; adapt the kinematics and collision model to our missing pan joint, body, camera and joint limits.
- **[Record-and-Replay with a ROS 2-powered SO-101](https://kamathrobotics.com/record-and-replay-with-a-ros-2-powered-so-101)** — MCAP joint recordings, replay through the same checked command path as teleop, and real-versus-mock trace comparisons. Useful for regression testing. The demonstrated recordings omit camera data; replay can jump to the start pose and self-collision checks do not cover external obstacles, so it is not a ready-made safe pick replay system.

### Future navigation work

- **[Sensor Fusion on LeKiwi](https://kamathrobotics.com/sensor-fusion-on-lekiwi)** — Selective fusion of wheel velocities and IMU measurements, explicit covariance settings, and a single owner for the odometry transform. Useful when implementing odometry; its BNO055 absolute-heading assumptions and tuning must not be copied to a different IMU.
- **[Autonomous Navigation with LeKiwi](https://kamathrobotics.com/autonomous-navigation-with-lekiwi)** — A worked mapping → localization → navigation pipeline, including saved maps, frame ownership and consistent velocity limits. A design reference, not a turnkey configuration: the example uses LiDAR and holonomic motion, whereas TidyBot uses Gemini depth and differential drive.
- **[More Autonomous Navigation with LeKiwi](https://kamathrobotics.com/more-autonomous-navigation-with-lekiwi)** — Places collision monitoring after teleop/autonomy command selection so both modes are checked; also covers waypoint routes, keepout areas and speed zones. Particularly relevant to household navigation and obstacles outside a sensor's view.
