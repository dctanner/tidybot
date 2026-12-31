# TidyBot V1

[![TidyBot beside a box of toys on a wooden floor. Watch the video on X.](hardware/docs/img/promo-frame.jpg)](https://x.com/dctanner/status/2132143352288297267?s=46)

**[▶ Watch the TidyBot video on X](https://x.com/dctanner/status/2132143352288297267?s=46)**

TidyBot is a small Raspberry Pi robot designed to pick up toys and put them away. You can try a pickup on your computer before buying a single part.

[Set up a physical robot](#pi-agent-and-roam) · [Run a simulation](#run-tidybot-in-studio) · [Navigate a playroom](#navigate-a-playroom) · [Plan your build](#plan-your-build) · [How the brain works](#how-the-tidybot-brain-works) · [Future TODOs](#future-todos)

**Commissioning status:** Simulated pick-and-place works with the Pi agent. The Raspberry Pi service starts with monitoring only. A separate experimental test is limited to one isolated, raised wheel. Physical driving, arm motion and autonomous cleanup are not qualified.

## Get the files

With [Git](https://git-scm.com/downloads) installed, open a terminal and run:

```sh
git clone https://github.com/dctanner/tidybot.git
cd tidybot
```

For the offline demo, skip to [Run TidyBot in Studio](#run-tidybot-in-studio). For a physical robot, start here.

## Pi agent and Roam

**Physical wiring:** UPS 5 V output → Raspberry Pi 5 USB-C power input. Two separate USB data cables connect the Pi to the arm and wheel driver boards. Neither GPIO header is connected. This describes the build, not power qualification; stop setup on a power warning. [Wiring and limits](hardware/POWER.md).

**[Set up a Raspberry Pi 5 from a blank SD card →](software/robot/README.md)** Start on Ethernet with motor power disconnected. The guide uses a Linux computer running Pi Roam and a headless Pi running Raspberry Pi OS Lite 64-bit. No display on the robot is needed.

When you're done, open these side by side:

| Roam tab | What to do there |
|---|---|
| **TidyBot Robot** | Prompt OpenAI `gpt-6.3-astra` in a private [remote SSH session](software/robot/README.md#7-create-the-remote-operator-session). Its tools run in `/home/robot/tidybot/software/robot`. The model credentials stay on the Roam computer. |
| **TidyBot Studio → Physical robot** | Check live front and wrist images, toggle depth, see host health and [switch to Wi-Fi](software/robot/README.md#6-switch-to-wi-fi). Studio does not issue robot commands. |

The [setup guide](software/robot/README.md) covers [SSH keys and flashing](software/robot/README.md#1-prepare-the-sd-card-and-ssh), [camera binding](software/robot/README.md#3-enable-camera-previews), the [reconnecting Studio tunnel](software/robot/README.md#5-connect-studio) and [troubleshooting](software/robot/README.md#troubleshooting). Neither tab requires running the simulator. For the full 3D debugger, run history and calibration pages, add the optional [Studio workspace](software/roam/tidybot-studio/README.md#open-the-full-workspace).

**Simulation is separate.** To try Astra on a simulated pickup with the stock SO-101 hinged gripper, follow the [Pi SDK harness guide](software/docs/PI_HARNESS.md). Results for other hands or earlier geometries do not validate this build.

## Run TidyBot in Studio

Watch TidyBot pick up the orange cube and carry it to the green tray. In Studio you can pause the replay, rotate the robot, and compare the two camera views. No hardware or API key needed.

![TidyBot Studio replay showing the lifted cube, both camera views, joint positions, and a timeline of events.](docs/img/studio.png)

**What you need:** An x86-64 Linux computer and [uv](https://docs.astral.sh/uv/getting-started/installation/) to install Python 3.12 and the project dependencies. The [tested Linux setup](software/models/astra_amp/README.md#run-from-softwaremodelsastra_amp) uses EGL, Bubblewrap (`bwrap`), `libseccomp.so.2`, and unprivileged user namespaces.

**1. Set up the simulator and check your computer.**

```sh
cd software/models/astra_amp
uv sync --frozen --managed-python
.venv/bin/tidybot preflight --geometry full --profile mobile
```

Look for `"isolated": true`. That means the simulator can run the planning code in a separate, restricted process.

**2. Run your first pickup, then start Studio.** Use the same terminal:

```sh
.venv/bin/tidybot run --geometry full --profile mobile --scenario tray --provider mock
.venv/bin/tidybot-studio
```

The `mock` option uses a built-in script, so the demo works offline after installation. Look for `"success": true` in the result. Studio reads the saved run; it doesn't start movements itself.

**3. Open [Studio](http://127.0.0.1:8740/) and press Play.** Pause halfway through and look for the cube between the fingers in the wrist camera. Choose **Event log → View all → Grasp and lift** to see the Python behind the move.

**Using Pi Roam instead?** Add `--roam` to the `tidybot-studio` command above and open **Home → TidyBot Studio → Studio workspace**. The replay and playroom steps are the same. The terminal runs a private read-only service on the Roam machine.

## Navigate a playroom

In Studio, draw a rectangle around the part of a simulated playroom where TidyBot may drive. Pick destinations and watch it find a route around furniture. **Navigation runs offline with the arm stowed and empty.** Carrying toys around the room and driving the physical robot are separate steps still to come.

![Studio playroom map showing the permitted rectangle in gold, TidyBot’s estimated route in green and the wheel-only estimate in dashed pink.](docs/img/playroom-map.png)

**How does it know where it is?** TidyBot starts at a marked spot and turns 360°. The simulated Orbbec Gemini 335 front camera measures distances to the floor, walls and furniture. TidyBot uses those measurements to build a grid of 25 mm squares, marking each as free, occupied or unseen.

The starter map is a **fixed 7 × 7 m grid** centred on the starting spot. That’s a software choice, not the camera’s range. The simulator uses depth readings out to 3 m, so some areas may be unseen after the first scan.

As it drives, wheel encoders estimate how far it moved and turned. Wheels can slip, so TidyBot matches fresh depth scans to the map to correct its position and heading. In the screenshot, the dashed pink line shows where the wheels alone suggested it went. The green line shows the corrected estimate.

**How does it stay inside the box?** The solid gold line is your boundary. The dashed line keeps the wheel axle at least 33 cm inside it: 28 cm for the robot and stowed arm, plus 5 cm of margin. TidyBot avoids unseen space, moves forward at most 10 cm at a time and checks the route again. It replans if an obstacle appears and stops if it loses track of its position.

**Try it.** Leave Studio running. In a second terminal, start from the `tidybot` folder after completing the [simulator setup](#run-tidybot-in-studio):

```sh
cd software/models/astra_amp
.venv/bin/tidybot-nav survey --layout studio --out ../../runs/astra_amp/my-map
```

1. Open [Playroom map](http://127.0.0.1:8740/#sim/map), click **Refresh** and select **my-map**.
2. Choose **Draw box**, drag a rectangle that includes the starting point **S** and its turning circle, then **Add goals** in free space. Choose **Return to start** for a round trip.
3. Select **Export mission** and run the command Studio displays in your second terminal. Refresh the map and select the run under **Navigation trace**. Turn on **Compare wheel odometry** to see the difference the camera makes.

[Navigation guide and results from 20 simulation checks](software/models/astra_amp/PLAYROOM.md)

## Plan your build

This branch’s Build Guide shows the [sloped-shell mechanical study](hardware/design/explorations/ups-cowl/README.md). Inspect the horizontal Gemini tower anchor in step 11, the guarded UPS carrier in step 13 and the clip-on camera surround in step 15.

![The Gemini holder uses one horizontal K30 screw beside the PCB fixing.](hardware/design/explorations/ups-cowl/07-Tower-anchor.jpg)

You only need **Python 3** and a browser. From the `tidybot` folder, run:

```sh
python3 hardware/guide/serve.py
```

Open the **[Build Guide](http://127.0.0.1:8770/)**. [Step 16](http://127.0.0.1:8770/#/step/G-16) shows the SO-101 arm and hinged jaw. Your browser saves your progress.

![SO-101 follower with the fixed finger and pivoting jaw highlighted in the Build Guide.](docs/img/build-guide.png)

- **Print** — Preview 14 definitions: 8 PETG parts and 6 official SO-101 prints, including the [fixed follower and hinged jaw](hardware/docs/ASSEMBLY.md#arm). Use the [branch inventory](hardware/design/explorations/ups-cowl/guide/Printing.md).
- **Buy** — Check the study quantities, included parts and unpriced items in the guide before ordering.
- **Assemble** — Follow 18 steps and use **Explode** to review the [mechanical assembly](hardware/design/explorations/ups-cowl/guide/Assembly.md). Animations do not prove fit.

> **Do not energise the study.** The UPS insulation and electrical design are unresolved. See the [power hold](hardware/design/explorations/ups-cowl/guide/Power.md).

Open [Power & operation](http://127.0.0.1:8770/#/power) in the Build Guide for the harness shopping list, wiring diagram and [bench procedure](http://127.0.0.1:8770/#/power/operation). A regulated 12 V supply with an XT60 adapter plugs in **instead of the pack**.

### What's inside

![Planned hardware: front and wrist cameras feed a Raspberry Pi 5. Separate driver boards connect it to the arm and gripper and to two wheel motors.](docs/img/hardware.svg)

The front camera measures distance. In simulation the wrist camera gives a close-up as the single moving jaw pivots toward the fixed finger. The [physical saddle](hardware/docs/WRIST_CAMERA.md) is on hold for screw clearance. The [SO-101 arm](hardware/README.md) mounts directly to the body without a rotating base, so TidyBot turns on its wheels to face a target.

## How the TidyBot brain works

**A planner proposes a move. A separate controller on your computer decides whether to run it.** The demo uses a script. In an optional live **simulation** session, a cloud AI model called Astra receives camera images and measurements and writes a short Python program for the next move. That program runs in isolation and can only propose movements, not control motors.

![Observe the cube and tray, propose a short move, check its path and joint limits, then move in simulation and observe again. A failed check blocks the move.](docs/img/brain.svg)

For example, how does TidyBot know it grabbed the cube? The cube is **30 mm wide**. If the fingers close all the way, they probably missed it. After lifting, the demo script checks the gap. If it's close to 30 mm, the script proposes holding steady. Otherwise it stops.

Before each move, the controller takes a fresh look, checks that the scene hasn't changed, and tests the path for collisions and joint limits. Only then does **MuJoCo**, the physics simulator, move the robot. New images and measurements feed the next decision.

The planner doesn't grade its own work. A separate check uses the simulated physics to verify that the robot lifted the cube, held it for at least two seconds, and left it resting entirely inside the tray.

## Future TODOs

- Verify macOS compatibility. Test the full desktop workflow on a Mac, including installation, simulation, navigation, Studio, the Build Guide, Astra’s isolated Python runner and USB calibration. Document any gaps and Mac-specific setup steps.
- Find a lower-cost alternative to the Orbbec Gemini 335. E.g. LD06 / LD19 / Waveshare sells it as D500 - they're basically the same lidar, pretty cheap, around 20-30 dollars on AliExpress. Plus basic forward looking usb camera.
- Add an Explore Room mode for mapping larger rooms. 
- Make a version of TidyBot with SO-ARM 102 support.
- Reduce built cost by replacing screws and bolts with 3d printed fixings and push fit parts where possible

[More simulations and optional Astra setup](software/models/astra_amp/README.md) · [Pi simulation results](software/docs/PI_HARNESS.md#live-verification-record) · [Historical campaigns](software/models/astra_amp/DESKTOP_RESULTS.md) · [Read-only USB setup](software/models/astra_amp/BENCH.md) · [Hardware credits and licenses](hardware/NOTICE.md)

## Licenses

Original TidyBot software is [MIT](LICENSE), hardware designs are [CERN-OHL-P-2.0](LICENSES/CERN-OHL-P-2.0.txt), and documentation and illustrations are [CC BY 4.0](LICENSES/CC-BY-4.0.txt). See [attribution and exceptions](hardware/NOTICE.md) for third-party material.
