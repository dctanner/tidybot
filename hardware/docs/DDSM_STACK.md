# Clip-mounted Pi and driver HAT stack

All three boards use the same four vertical axes. The Bus Servo Driver HAT (A) sits face up on the Pi. The DDSM Driver HAT (A) sits **component-side down** in the top slots. Its 40-pin socket faces the roof and stays empty. No screws, nuts or separate spacers.

![Printed supports with upper catches and deck shoes](../guide/ddsm-mount.png)

## What to use

Print four identical `pcb_clip_*` parts in insulating PETG. The filenames denote installed positions, not different shapes. Each clip grips the deck below and has two nominal 1.60 mm slots for the 1.6 mm HATs. A tapered round bump on each face of each slot enters the Ø3 board hole by 0.10 mm nominally. Check inert samples first. Reject clips with missing bumps or any that need force. The base diameter is 2.4 mm. Use the supplied 2×20 header only between the Pi and servo board.

## Assembly, all power disconnected

1. Use the current [electronics deck](../cad/step/electronics_deck.step). Its 3 mm seats carry the Pi. Hole centres are X = −51, +7 and Y = −72.9, −23.9 mm in the robot frame. There is **no offset between boards**.
2. Fit the [Pi Active Cooler](https://datasheets.raspberrypi.com/cooling/raspberry-pi-active-cooler-product-brief.pdf). On the bench, lower the Pi onto the four round registers. Do not push against the cooler. Check the board is level and no pin binds.
3. Seat the lower HAT on its supplied 2×20 coupler. Allow 20 mm from Pi top to lower PCB underside. The unconnected vendor models leave 6.23 mm between the Pi pins and lower socket. Check the received coupler, fan pins and wire. Stop if the fully seated header disagrees with the ledges; never pull it partly out or bend the boards.
4. Dress H2 and P3/P4 first. Support the DDSM board above the servo board with the connectors down, 20 mm between facing PCB surfaces, holes aligned. Use a helper or a temporary insulating support on clear lands, not on components.
5. Slide each clip inward from the front or rear edge. Feed both HATs horizontally into the slots at the same time. Check the bumps on **both** faces settle into the holes, not onto neighbouring solder joints. Each long foot goes under the deck and its raised tooth returns into the window. Remove temporary supports. Test for rocking, edge rubbing or header movement. Never snap the DDSM board down from above.
6. With the roof off, check plugs, cable bends and access. Close the roof gently with power disconnected. Check for contact or pressure at the front clips, upper solder tails, rear switch terminals and USB plug. Do not force closure. Inspect for vibration loosening, hot spots and wire chafing during subsequent tests.

For removal disconnect power, remove the pack and take the deck to the bench. Support both HATs. Press each foot tooth down through its deck window, gently ease the slot faces apart and slide the clip straight out. Lift the DDSM only after all four clips are off. Support the servo HAT and withdraw it straight up from GPIO. Replace clips that crack, whiten or take a permanent set.

## Nominal fit, not a tolerance guarantee

**Open clearance issue:** the assumed ESP32 USB-C plug overlaps the rear switch allowance by 2.824 mm vertically and also intersects the simplified round switch body. The first cable bend overlaps the terminal allowance. Check the actual plug with the insulated terminals installed and power disconnected. Do not force the cable or use the board spacing alone as proof of clearance.

The two 20 mm tiers set the HAT component faces at Z92.876 and Z112.876 mm. Inverting the DDSM keeps its wheel plugs below the board. Face up at the same height, the P3 plug allocation intersects the roof by 94.93 mm³. The model retains all vendor connectors, including the unused DC jack.

| Pair | Nominal clearance lower bound |
|---|---:|
| Populated HATs | 3.348 mm |
| Upper HAT to rocker reservation | 2.049 mm |
| Upper HAT to shell | 1.293 mm |
| Clips to shell | 1.408 mm |
| Clips to Pi components | 0.300 mm |
| Lower XT60 turn to lower USB-C / upper DC jack | 0.250 / 0.253 mm |
| Upper USB-C plug to rocker reservation | **Overlap** |
| Plugs and first bends to shell | 0.781 mm |

The sub-millimetre bounds leave little room for manufacturing variation. Measure the actual parts before relying on fit. Bounds come from enclosing boxes refined with exact solids for ambiguous contacts. They are not measured gaps. The vendor boards, seated header, cooler, full loom and switch insulation have not been qualified together.

## Power, ports and loom

- **One Pi supply only:** the lower HAT regulator through its seated GPIO coupler. No GPIO jumper, 5 V tie or regulator output from the DDSM board to either lower board. No parallel Pi USB-C charger. Feed each HAT through its own protected XT60 input branch from the switched parallel Y. No other inlet or charging path. Check the [DDSM schematic](https://files.waveshare.com/wiki/DDSM-Driver-HAT-(A)/DDSM_Driver_HAT_(A)_Sch.pdf) and measure USB VBUS backfeed in every power order including one branch off. Qualify any isolation or protection without losing enumeration. USB data normally shares a ground reference.
- The [driver wiki](https://www.waveshare.com/wiki/DDSM_Driver_HAT_(A)) specifies **11–22 V with DDSM210**, narrower than the board's 9–28 V. A nominal 3S pack can sag below 11 V well before conventional cutoff. Check loaded voltage against both HATs and the arm, fuse coordination, connector heating, braking transients, switch ratings and motion inhibition on power return. See [power](../POWER.md).
- Use separate Pi USB ports. Lower: **Bus Servo Type_C1**, switch **USB**, H2 to arm. Upper: **ESP32-USB Type_C2**, switch **ESP32** for the vendor JSON controller. Select DDSM210 mode on power-up. Do not substitute the adjacent raw DDSM port or RS485. Verify labels on the received boards. Both cameras use the remaining USB-A ports; test power, resets and throughput together.
- Connect the wheels to **P3 and P4 four-pin TTL**, not RS485. The [DDSM210 pinout](https://www.waveshare.com/wiki/DDSM210) includes power on the 4P harness (Tx/Rx/GND/VCC). Check polarity and orientation end to end; do not rely on wire colours or add a parallel motor feed. Restrain wheels and assign unique IDs with only one connected at a time.
- Lower XT60: ≤17.5 mm external projection and side exit forward. Keep its first turn low, 4.35–9.35 mm above the lower component face. Upper XT60 exits right, forward of the rocker. The modelled upper USB-C boot projects 12.35 mm outward and 4.2 mm below the component face. These are dimensions of the conflicting example, **not** a buying specification. Both wheel leads exit left in separate lanes within 16 mm below the upper face. H2 has 16 mm above the lower face. Gauge the real boots and bends; “right angle” alone does not specify fit.

## Reproduce

From `hardware/`, run `PYTHONPATH=tools .venv-cad/bin/python tools/validate_pi5.py`. The [deck result](../cad/generated/validation/pi5.json) and [stack report](../cad/generated/validation/ddsm_hat.json) bind the released STEP files and [vendor models](../cad/sources/waveshare-ddsm-driver-hat-a/provenance.json). `cad_hat_mount.clips()` builds the four clips; `cad_ddsm_hat.lead_allocations()` models plug bodies and first bends. The fit checks use the installed STEP geometry, not a flex simulation. Test seating, pull-out, thermal creep and vibration with inert boards before use. Physical fit, cooling and powered operation remain open.
