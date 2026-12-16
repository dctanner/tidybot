# Front panel and shell closure

The shell seats on the chassis first. The flat front panel then ties the upper shell lip to the underside of the chassis. The [Gemini](GEMINI_MOUNT.md) stays on the tower. No loose clips, visible screws or camera brackets are needed.

![Closed nose](img/front-panel/closed.svg)

## What takes the load

- **Top slot:** the full-width flared tongue fits behind the roof lip, backed by an 88 mm web. Four curved keys centred at X ±12 and ±36 resist lateral and vertical movement. The retaining faces are nominally in contact. The 0.25 mm visible seam is not internal latch play.
- **Bottom clips:** two horizontal PETG tabs at X ±40 run underneath the floor. Each is 8 mm wide and 1.6 mm thick. The upward teeth catch in the two floor windows with 0.70 mm engagement. The ends extend past the teeth so they can be depressed from below. There are no pillars behind the panel.
- **Reaction stops:** the shell’s two corner ramps land on the 3 mm floor, immediately ahead of two rigid stops at Y55, X ±61–68. The rear faces of the ramps bear against these stops. The tabs close the front against them instead of using the camera as a stop.
- **Side retention:** the two side hooks remain independent. The floor tongues move 0.725 mm to clear the hooks. The front panel must be removed before lifting the shell.

## Fit and remove

![Panel swung out](img/front-panel/swing.svg)

1. With power disconnected, check the bare shell is down on both corner seats, the side hooks have returned and the camera is not touching it. Never pull a raised corner down with the panel.
2. Hold the panel bottom about 25° out. Hook the upper tongue into its slot. Engage the four arc keys as you swing the bottom in, keeping the glass clear.
3. Press the ends of the two tabs down slightly as the teeth approach the windows. Release them as the panel closes. Check both teeth are seated from underneath. Push alternately on the corners. Reject rattle, diagonal rocking, a bowed panel, white stress marks or any contact with the camera.
4. For removal, support the panel, depress both tabs just clear of the floor and swing the bottom out. Unhook the tongue along the inclined plane. Only then release the shell side tongues toward the centreline and lift the shell. **Never lift the shell with the panel on:** the bottom window edge can strike the fixed camera.

## Printing and validation

![Panel from inside](img/front-panel/panel_inside.svg)

Print `body_front_panel` exterior down and `body_shell` roof down. Inspect the first layers and all flare, key, rib, tooth and spring surfaces. Keep the snap joints free of strings. Test [the nose samples](../fit-check/README.md) first. The front assembly targets zero nominal free play at its seated faces, not a press fit. A rigid line-to-line fit by itself does not ensure preload: even a precise printer can leave burrs, seams, shrinkage or warp. Do not force a binding joint.

[Front-panel checks](../cad/generated/validation/front_panel.json) sample the 25° swing, released tabs, hooked and keyless negative controls, reaction stops, shell descent, camera clearance and field of view. These are rigid geometry and ideal travel gauges, not proof of extraction force, vibration resistance, fatigue life or an absence of rattle. The full-size USB plug remains unresolved; see [status](STATUS.md).
