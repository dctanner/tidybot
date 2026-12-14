# Four-post Pi and driver HAT stack

All three boards use the same four vertical axes. The Bus Servo Driver HAT (A) sits face up on the Pi. The DDSM Driver HAT (A) sits **component-side down** on four identical standoffs. Its 40-pin socket faces the roof and stays empty. No printed adapter is needed.

![Four coaxial standoffs and DDSM screw locations](../guide/ddsm-mount.png)

## What to use

Both tiers use **20 mm bodies**, measured between bearing faces. The builder confirmed the board spacing by dry-fit. Do not include the male stud in the 20 mm.

| Location | Qty | M2.5 × 0.45 hardware |
|---|---:|---|
| Pi to Bus Servo HAT | 4 | 20 mm female–female posts supplied in the Waveshare kits (F-PI-POST). No separate order. |
| Bus Servo HAT to DDSM | 4 | 20 mm male–female posts, 6 mm studs down (F-HAT-POST) |
| Pi to deck and DDSM to upper posts | 8 | M2.5 × 10 mm socket caps, Ø4.5 × 2.5 mm heads (F-M25x10); four at each end |

Use the supplied lower header and four female–female posts. Check both screw packs for matching upper posts, deck screws and top screws; buy only missing pieces. A second set of female–female posts cannot replace the studded posts. See [BOM and suppliers](../BOM.md). The upper posts also hold down the lower HAT.

## Assembly, all power disconnected

1. Use the current [electronics deck](../cad/step/electronics_deck.step). Its integral 3 mm seats locate the whole stack 3 mm left of the original deck position to clear the rear switch. Hole centres are X = −51, +7 and Y = −74.5, −25.5 mm in the robot frame. There is **no offset between boards**.
2. Fit the [Pi Active Cooler](https://datasheets.raspberrypi.com/cooling/raspberry-pi-active-cooler-product-brief.pdf). On the bench, run four M2.5 × 10 socket caps up through the deck, seats and Pi into four 20 mm female–female posts. Nominal engagement is 2.724 mm. Fit the deck to the tray before adding either HAT.
3. Seat the lower HAT on its supplied 2×20 coupler. Allow 20 mm from Pi top to lower PCB underside. The unconnected vendor models leave 6.23 mm between the Pi pins and lower socket. Check the received coupler, fan pins and wire. Stop if the fully seated header and the posts disagree; never pull it partly out or bend the boards.
4. Thread the four upper standoffs **stud down**, through the Bus Servo HAT and into the lower posts. Start all four by hand, then snug gently. Each 6 mm stud passes through 1.6 mm of PCB for 4.4 mm nominal engagement. Check ≤5 mm across flats. Lower posts need ≥5 mm usable female thread per end; upper posts need ≥9 mm. Check the hole depth before fitting the longer top screws.
5. Dress the lower H2 and upper P3/P4 leads. Place the DDSM board on the four posts with the wheel connectors facing down. Use the same M2.5 × 10 socket caps as under the Pi, no washers (8.4 mm nominal engagement). Stop if any screw bottoms before clamping. Check pad clearance and unintended electrical continuity through every metal post and screw before powering. Stop if any mounting land needs extra insulation or the fasteners bottom out.
6. With the roof off, check plugs, cable bends and access. Close the roof gently with power disconnected. Check for contact or pressure at the front screws, upper solder tails, rear switch terminals and USB plug. Do not force closure. Inspect for vibration loosening, hot spots and wire chafing during subsequent tests.

## Nominal fit, not a tolerance guarantee

**Open clearance issue:** the assumed ESP32 USB-C plug overlaps the rear switch allowance by 2.824 mm vertically and also intersects the simplified round switch body. The first cable bend overlaps the terminal allowance. Check the actual plug with the insulated terminals installed and power disconnected. Do not force the cable or use the board spacing alone as proof of clearance.

The two 20 mm tiers set the HAT component faces at Z92.876 and Z112.876 mm. Inverting the DDSM keeps its wheel plugs below the board. Face up on the same posts, the P3 plug allocation intersects the roof by 87.40 mm³. The model retains all vendor connectors, including the unused DC jack.

| Pair | Nominal clearance lower bound |
|---|---:|
| Populated HATs | 3.348 mm |
| Upper HAT to rocker reservation | 2.049 mm |
| Upper HAT to shell | 1.201 mm |
| Fasteners to shell | 1.489 mm |
| Lower XT60 turn to lower USB-C / upper DC jack | 0.250 / 0.253 mm |
| Upper USB-C plug to rocker reservation | **Overlap** |
| Plugs and first bends to shell | 2.595 mm |

The sub-millimetre bounds leave little room for manufacturing variation. Measure the actual parts before relying on fit. Bounds come from enclosing boxes refined with exact solids for ambiguous contacts. They are not measured gaps. The vendor boards, seated header, cooler, full loom and switch insulation have not been qualified together.

## Power, ports and loom

- **One Pi supply only:** the lower HAT regulator through its seated GPIO coupler. No GPIO jumper, 5 V tie or regulator output from the DDSM board to either lower board. No parallel Pi USB-C charger. Feed each HAT through its own protected XT60 input branch from the switched parallel Y. No other inlet or charging path. Check the [DDSM schematic](https://files.waveshare.com/wiki/DDSM-Driver-HAT-(A)/DDSM_Driver_HAT_(A)_Sch.pdf) and measure USB VBUS backfeed in every power order including one branch off. Qualify any isolation or protection without losing enumeration. USB data normally shares a ground reference.
- The [driver wiki](https://www.waveshare.com/wiki/DDSM_Driver_HAT_(A)) specifies **11–22 V with DDSM210**, narrower than the board's 9–28 V. A nominal 3S pack can sag below 11 V well before conventional cutoff. Check loaded voltage against both HATs and the arm, fuse coordination, connector heating, braking transients, switch ratings and motion inhibition on power return. See [power](../POWER.md).
- Use separate Pi USB ports. Lower: **Bus Servo Type_C1**, switch **USB**, H2 to arm. Upper: **ESP32-USB Type_C2**, switch **ESP32** for the vendor JSON controller. Select DDSM210 mode on power-up. Do not substitute the adjacent raw DDSM port or RS485. Verify labels on the received boards. Both cameras use the remaining USB-A ports; test power, resets and throughput together.
- Connect the wheels to **P3 and P4 four-pin TTL**, not RS485. The [DDSM210 pinout](https://www.waveshare.com/wiki/DDSM210) includes power on the 4P harness (Tx/Rx/GND/VCC). Check polarity and orientation end to end; do not rely on wire colours or add a parallel motor feed. Restrain wheels and assign unique IDs with only one connected at a time.
- Lower XT60: ≤17.5 mm external projection and side exit forward. Keep its first turn low, 4.35–9.35 mm above the lower component face. Upper XT60 exits right, forward of the rocker. The modelled upper USB-C boot projects 12.35 mm outward and 4.2 mm below the component face. These are dimensions of the conflicting example, **not** a buying specification. Both wheel leads exit left in separate lanes within 16 mm below the upper face. H2 has 16 mm above the lower face. Gauge the real boots and bends; “right angle” alone does not specify fit.

## Reproduce

From `hardware/`, run `PYTHONPATH=tools .venv-cad/bin/python tools/validate_pi5.py`. The [deck result](../cad/generated/validation/pi5.json) and [stack report](../cad/generated/validation/ddsm_hat.json) bind the released STEP files and [vendor models](../cad/sources/waveshare-ddsm-driver-hat-a/provenance.json). `cad_hat_mount.mounting_hardware()` places the fasteners; `cad_ddsm_hat.lead_allocations()` models plug bodies and first bends. Threads, tool paths and full cable routes are not modelled. Physical fit, cooling and powered operation remain open.
