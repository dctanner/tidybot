# TidyBot V1

[![TidyBot beside a box of toys on a wooden floor. Watch the video on X.](hardware/docs/img/promo-frame.jpg)](https://x.com/dctanner/status/2132143352288297267?s=46)

**[▶ Watch the TidyBot video on X](https://x.com/dctanner/status/2132143352288297267?s=46)**

TidyBot is a small Raspberry Pi robot designed to pick up toys and put them away. You can try a pickup on your computer before buying a single part.

[Run a simulation](#run-tidybot-in-studio) · [Navigate a playroom](#navigate-a-playroom) · [Plan your build](#plan-your-build) · [How the brain works](#how-the-tidybot-brain-works) · [Future TODOs](#future-todos)

**This is an unbuilt prototype.** The software can read cameras and joint positions over USB, but all movement runs in simulation. The physical design hasn't been printed or tested yet.

## Get the files

With [Git](https://git-scm.com/downloads) installed, open a terminal and run:

```sh
git clone https://github.com/dctanner/tidybot.git
cd tidybot
```

Start either app from the `tidybot` folder. Leave its terminal open while you use the app in your browser. Press **Ctrl+C** to stop it.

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

The Build Guide puts instructions next to a 3D model. Drag the slider in step 15 to see how the front panel hooks into the shell.

![Build Guide paused at step 15, with the front panel and shell highlighted above the chassis and the assembly instructions alongside.](docs/img/build-guide.png)

You only need **Python 3** and a browser. From the `tidybot` folder, run:

```sh
python3 hardware/guide/serve.py
```

Open the **[Build Guide](http://127.0.0.1:8770/)**. Try [step 15](http://127.0.0.1:8770/#/step/G-15) first, then use the tabs to plan your build. Your browser saves your progress.

- **Print** — Preview and download all 18 parts: 12 custom parts in PETG and 6 SO-101 parts in PLA+. The design targets a Bambu A1 mini. Start with [small fit tests](hardware/PRINTING.md) before printing the shell.
- **Buy** — Check quantities, follow supplier links, and enter your own prices. Review the [parts list](hardware/BOM.md) and [open hardware issues](hardware/docs/STATUS.md) before ordering.
- **Assemble** — Follow 18 steps, rotate the model, and use **Explode** to see how parts fit. Start with an unpowered dry fit. The animations illustrate the [assembly instructions](hardware/docs/ASSEMBLY.md); they don't prove the parts fit.

> **Do not power the prototype.** The battery protection, power switch, and fuses still need testing. Read the [power requirements](hardware/POWER.md) before working on the wiring. Never charge the battery through the robot.

Open [Power & operation](http://127.0.0.1:8770/#/power) in the Build Guide for the harness shopping list, wiring diagram and [bench procedure](http://127.0.0.1:8770/#/power/operation). A regulated 12 V supply with an XT60 adapter plugs in **instead of the pack**.

### What's inside

![Planned hardware: front and wrist cameras feed a Raspberry Pi 5. Separate driver boards connect it to the arm and gripper and to two wheel motors.](docs/img/hardware.svg)

The front camera measures distance. The wrist camera gives a close-up as the fingers approach a toy. The [SO-101 arm](hardware/README.md) mounts directly to the body without a rotating base, so TidyBot turns on its wheels to face a target.

## How the TidyBot brain works

**A planner proposes a move. A separate controller on your computer decides whether to run it.** The demo uses a script. In an optional live run, a cloud AI model called Astra receives camera images and measurements and writes a short Python program for the next move. That program runs in isolation and can only propose movements, not control motors.

![Observe the cube and tray, propose a short move, check its path and joint limits, then move in simulation and observe again. A failed check blocks the move.](docs/img/brain.svg)

For example, how does TidyBot know it grabbed the cube? The cube is **30 mm wide**. If the fingers close all the way, they probably missed it. After lifting, the demo script checks the gap. If it's close to 30 mm, the script proposes holding steady. Otherwise it stops.

Before each move, the controller takes a fresh look, checks that the scene hasn't changed, and tests the path for collisions and joint limits. Only then does **MuJoCo**, the physics simulator, move the robot. New images and measurements feed the next decision.

The planner doesn't grade its own work. A separate check uses the simulated physics to verify that the robot lifted the cube, held it for at least two seconds, and left it resting entirely inside the tray.

## Future TODOs

- [ ] **Verify macOS compatibility.** Test the full desktop workflow on a Mac, including installation, simulation, navigation, Studio, the Build Guide, Astra’s isolated Python runner and USB calibration. Document any gaps and Mac-specific setup steps.
- [ ] **Find a lower-cost alternative to the Orbbec Gemini 335.** Compare total installed cost, close-range depth accuracy, field of view and driver support on desktop and Raspberry Pi. Check that cheaper cameras still work for grasping and navigation.
- [ ] **Add an optional Explore Room mode for larger playrooms.** Keep the fixed 7 × 7 m map as the simple default. In Explore Room mode, TidyBot would drive through known free space to viewpoints near unmapped areas, scan again and grow the map as needed. The map could expand, but the user’s driving boundary would stay fixed.
- [ ] **Make a version of TidyBot with SO-ARM 102 support.**
- [ ] **Reduce built cost by replacing screws and bolts with 3d printed fixings and push fit parts where possible**

[More simulations and optional Astra setup](software/models/astra_amp/README.md) · [Simulation results](software/models/astra_amp/DESKTOP_RESULTS.md) · [Read-only USB setup](software/models/astra_amp/BENCH.md) · [Hardware credits and licenses](hardware/NOTICE.md)

## Licenses

Original TidyBot software is [MIT](LICENSE), hardware designs are [CERN-OHL-P-2.0](LICENSES/CERN-OHL-P-2.0.txt), and documentation and illustrations are [CC BY 4.0](LICENSES/CC-BY-4.0.txt). See [attribution and exceptions](hardware/NOTICE.md) for third-party material.
