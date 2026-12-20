# Keyed DDSM210 wheel mounts

Print one `wheel_mount_left` and one `wheel_mount_right` in graphite PETG. With the feet down, the two raised ribs form a `^` over the stationary hub. The chassis load passes from the feet through the web to both upper flats. The three screws clamp the hub to the web. The ribs also resist twist and must stay clear of the rotating cover. There is no metal bracket, compression sleeve, insert or shell fastener.

## Order for both wheels

| Qty | Part | Source |
|---|---|---|
| 4 | M3 × 12 mm ISO 7380-1 button head, 2 mm hex (floor) | [Accu SSB-M3-12-A2](../BOM.md#hardware) |
| 4 | M3 DIN 985 nylon insert locknut, 5.5 mm across flats × 4 mm high | [Accu HNN-M3-A2](../BOM.md#hardware) |
| 6 | **KA2.5 × 12 mm** pointed, 90° countersunk self-tapping screws (three per hub) | [F-HUB · check Accu head and point](../BOM.md#hardware) · [Waveshare Suspension B CAD reference](https://www.waveshare.com/wiki/UGV_Suspension_(B)) |

[Waveshare](https://www.waveshare.com/wiki/DDSM210) requires self-tappers in smooth Ø2.3 × 6 mm pilots. Both its [profile chassis](https://files.waveshare.com/wiki/UGV-Suspension-(B)/Profile_Chassis_(B).zip) and [enclosed chassis](https://files.waveshare.com/wiki/UGV-Suspension-(B)/UGV_DDSM_03_(B).zip) STEP assemblies name the screws `KA2.5*12`. This is a CAD reference, not a motor torque specification. The Accu SPK30 candidate has a larger Ø4.7 × 1.75 mm head; its 30° rating refers to the thread, not the countersink. Match the modeled head (Ø3.68 × 1.2 mm, 90°) and 3 mm point; a different head or point changes the fit. Do not drill or tap the motor or use machine screws.

**Measure 12 mm including the countersunk head.** The Ø5.3 mm recess runs 4.8 mm from the inboard face, then tapers at 90° to a Ø2.9 mm bore. The modeled head top sits 5 mm below the surface of the 12 mm web. The tip projects 5 mm beyond the motor seat, leaving 1 mm before the blind bottom. Only 2 mm of straight shank enters the pilot; check actual thread purchase on a test fit. Never substitute a 16 mm screw.

The M3 × 12 button heads are measured **under** the head. The floor joint uses 3 mm chassis + 3 mm land + 4 mm locknut, leaving 2 mm of bolt past the nylon. No washers.

## Print and fit

Print **recessed inboard face down, two stops up**, as exported (25.25 × 40 × 14 mm). Use the A1 mini structural PETG preset, 0.4 mm nozzle, 0.2 mm layers, four walls. Inspect the three countersinks, lead opening, 5.8 × 4.35 mm nut slots and flat foot seats. Clear stringing without cutting the bearing surfaces. Measure one test print before fitting hardware.

| Robot datum | Nominal value (mm) |
|---|---|
| Source | [Pinned 2025 STEP and drawing](../cad/sources/waveshare/ddsm210/provenance.json); confirm the delivered revision |
| Tread | Ø74.5 × 20, X ±67.5, track 135 |
| Axle | Y34, Z35.25; ground Z−2; unbroken shell rim Z17.873 (19.87 above ground) |
| Stationary face | X ±53; three holes on Ø18 circle, one at 12 o’clock |
| Stops | Two 13 × 2 ribs projecting 2; nominal contact on both flats, 0.15 lead-in over the last 0.4 of each tip |
| Rotor clearance | 0.86 to cover and 5.85 to pack with the reserved rotating envelopes |
| Cable | Bottom opening 8.8 wide; modeled bend clears floor by 0.70 and mount by 1.07 |
| Floor screws | X ±46, Y19 and 49 |

## Assembly

- **Check the keys:** Disconnect power. Keep the shell and pack off. Point one pilot straight up and the wire exit straight down. With the feet down, rest the two raised ribs on the upper flats of the fixed hub. Check that both touch, all three pilots line up and the hub sits flush without rocking or forcing. Stop if either rib stands clear, the wheel binds or the hub cannot seat.
- **Load the locknuts:** Slide two M3 DIN 985 nuts into each mount from inboard, metal face down and nylon up. Keep the flats parallel to the slot walls. Check that the nuts sit square and cannot spin. Hold them in place until bolted; the floor screws shown are fitted later.
- **Seat each hub:** Test each KA2.5 × 12 screw in the empty mount first. Measure 5 mm projection including the point from the flat hub seat, not the raised stops. Stop if it differs or the screw binds. Slip the lead into the slot from below. Keep it straight inboard for driver access to the top screw. With both ribs seated, start all three screws by hand. Use a matching slim screwdriver (shaft ≤4 mm for the last 8 mm); a blunt Ø5 mm bit fouls the countersink. Tighten evenly using the motor supplier’s torque guidance. Stop if the thread slips, the head wedges or the print cracks. Never pull a misaligned hub into the keys with screws.
- **Route the lead:** After tightening, bend the lead upward on the inboard side. The model reserves a 6.4 × 4 mm rounded section around an R14 bend and Ø6.4 above it, not a specified bend limit. Check the actual jacket clears the floor and slot before bolting down. Stop if it is pinched, rubs or holds a foot off the floor. Keep slack clear of the rotating wheel, braces and stack. Do not cut or re-terminate the plug.
- **Bolt to the floor:** Slide each unit in from outboard. Confirm both brace lands touch the stationary mount without preload. Do not use the bolts to pull a tilted mount into place. Run two M3 × 12 button heads upward through the floor per side. Alternate sides of the mount; check thread emerges through the nylon and the feet sit flat. Stop if a nut turns, PETG crushes or the slot splits. Leave the motor screws in place for routine service.
- **Check before power:** Turn each tyre by hand before and after fitting the shell. Check cables, brace contact, cover and pack withdrawal. The camera-end caster should contact the ground; rear anti-tip gap is nominally 1.1 mm, no spacers. Check again with the arm loaded. Mark the fasteners and recheck for movement, creep, cracks and rubbing after initial cycling. Replace loose locknuts; do not compensate for deformation by overtightening.

`validate_wheels.py` checks nominal flat contact, clearances, screw and nut seats, insertion and driver space. `validate_liners.py` checks shell descent. These checks do not qualify torque, material strength, wear, cable life or tipping stability. The upright rib seats and bottom lead opening still need a physical fit and load test.
