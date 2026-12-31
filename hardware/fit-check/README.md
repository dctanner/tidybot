# TidyBot • First-print fit checks

**Unpowered prototype.** Test small samples before the chassis or shell. Use the build spool and supplied orientations at 100%. Do not scale the robot. The 3MF contains geometry, not a printer profile. Check the first layers, holes and springs in the slicer. Let the plate cool before lifting and remove strings, not bearing material.

| Choose one file | Contents | PETG | CLI estimate |
|---|---|---:|---:|
| [Gemini-only.stl](Gemini-only.stl) | **Start here:** one screw wing, hole and both bearing faces | 0.3 g | 5 min |
| [Nose-only.stl](Nose-only.stl) | Camera wing, panel strip, roof slot and floor window | 5.9 g | 35 min |
| [Retest.stl](Retest.stl) | Nose set plus both halves of each deck and side lock | 8.5 g | 52 min |
| [Servo-spares.stl](Servo-spares.stl) | Screw card, caster pilot disc, Gemini wing | 2.8 g | 19 min |
| [Mounts-only.stl](Mounts-only.stl) | Bolted wheel foot, floor and wrist saddle | 2.7 g | 21 min |
| [PCB-only.stl](PCB-only.stl) | Open frame + all four production clips | 5.8 g | 42 min |
| [Hardware-only.stl](Hardware-only.stl) | All thirteen mechanical samples | 13.7 g | 87 min |
| [TidyBot-fit.3mf](TidyBot-fit.3mf) | All 18 objects, separately selectable | 19.5 g | 126 min |
| [TidyBot-fit.stl](TidyBot-fit.stl) | Same layout, STL alternative | 19.5 g | 128 min |

A1 mini, 0.4 mm nozzle, 0.20 mm layers, four walls, 25% gyroid, supports off. Use [structural PETG](../cad/bambu/README.md). Estimates use Bambu Studio CLI 02.09.01.70, sliced length, 1.75 mm filament and 1.27 g/cm³. Time, purge and spool density vary. The nose coupons test local profiles, not warp across the full panel. Do not mix different revisions of a joint.

![Numbered plate map](map.png)

## 6 and 11 • Test the new nose first

- **6 · Gemini wing.** The gauge is a small section of the right wing, not the whole mount. Keep the printed angle and check first-layer adhesion. With the camera off, insert each checked M3 × 6 screw through the plain hole. The shank must pass freely and the button head must sit flat on the outside. Measure projection along the screw axis, allowing for measurement error. **Never exceed 3.0 mm.** A 6.2 mm screw through the nominal 3 mm wing is too long. Repeat on both actual wings with a straight 2 mm driver. The sample cannot check the centre lip, hole spacing or tool path; see [Gemini](../docs/GEMINI_MOUNT.md).
- **11 · Top joint.** Find the long strip with the curved window cutout and the short roof section. Tilt the bottom about 25° out. Hook the flare into the slot, align the arc key and swing shut. The joint should bear without play and resist a straight pull. Swing open to release.
- **11 · Bottom joint.** Try the rectangular floor window separately. Put the panel’s flat tab **underneath** it and let the upward tooth enter the window. Check lift and side play. Press the tip down about 0.70 mm to release. Stop if a tab sticks or whitens. The coupon does not reproduce both rigid corner stops. Check rocking on the complete front assembly before use.

## 1–3 • PCB stack

1. Use the matching frame and four interchangeable clips, not mixed revisions. Check four round bumps per clip. Support the frame on its crossbars; leave room below. The deeper notches mark the front.
2. Disconnect every power source and lead. Try inert boards first. Seat the Pi on its pins, GPIO to the front, USB-A to robot right. Support the lower servo HAT face up, GPIO unmated. Neither board uses a GPIO coupler; both use USB. Support the inverted DDSM HAT over it with GPIO empty. Maintain two 20 mm gaps between the facing board surfaces.
3. Slide each clip inward with both boards entering their slots together. The 1.6 mm slot faces touch nominally; the 0.10 mm bumps should enter the mounting holes. Check the shoe catches in its window. Never force a clip or use it to pull a board flat. Stop if anything rubs, bows, rocks or touches a component.
4. Support both boards, depress each foot tooth, ease the slot faces apart and slide the clips out. Remove boards only when all clips are off. Reuse undamaged clips only if they recover fully. This does not test the roof, cables or heat.

## 4–5 • Spare horn screws and PETG pilots

Reserve all arm hardware first. The [SO-101 guide](https://huggingface.co/docs/lerobot/so101) specifies M3 × 6 screws for the links on the rotating horns. Check surplus screws only. Never test an unknown screw in a motor, servo or camera.

- **4 · Card.** Slot bottom right: holes are Ø2.3, 2.8 and 3.4 from left to right. The M3 shank should slip through the largest. With the underside of the head at the slot mouth a 6 mm screw leaves 0.4 mm. Confirm M3 × 0.5 pitch, nominal 6 mm under-head length and button head Ø5.4–5.7 × ≤1.8 mm separately. Reject damaged, pointed, countersunk or self-tapping screws.
- **5 · Caster disc.** With the single hole of the centre pattern pointing down, the ears are Ø2.7 left and Ø2.9 right. Use a fresh centre Ø2.8 hole with the loose flange or a measured 1.6 mm shim. Drive squarely by hand. Check 4.0–4.5 mm engagement in the 4.8 mm disc with no spinning, splitting or projecting tip. The ears are diagnostic only.

Count up to seven spares: three caster, two Gemini and two wrist. Keep the wheel M3 × 12 bolts and pointed KA2.5 × 12 hub screws separate. The four M2 × 8 wrist PCB screws come with the camera.

## 7–8 • Zero-play latch samples

- **7 · Deck.** Base flat, handle toward you. Fit the wide opening over the head with the spring on the right. Slide the slotted sample 5 mm away. The tooth should return behind the key. Check for lift, rocking and sideways travel. Ease the finger outwards just clear of the key and slide back to release.
- **8 · Side shell.** Support the slotted strip with room underneath. Press the hook through the window, barb toward the narrow tongue. Look below to check engagement. Ease the tongue away from the barb into its relief to release. The locked contact faces have no intentional play; if it binds or takes force, stop. Try several gentle cycles and inspect the roots.

## 9–10 • Wheel and wrist

![Wheel and wrist sections](joints.png)

- **9 · Bolted wheel foot.** Put the thick foot over the floor coupon, 3 mm land down. An M3 × 12 bolt should pass freely from below. Slide a DIN 985 locknut into the side slot, flats parallel to the walls and nylon up. It must seat without spinning. Expect 2 mm beyond the nylon when seated. Use a fresh locknut on the robot if you tightened a test assembly.
- **10 · Wrist saddle — off-arm only.** Hand-start two checked M3 × 6 screws in the Ø2.8 pilots. Measure from the flat follower side of the 3 mm land. Target 3 mm projection. Back both screws out fully. A 7 mm available depth leaves 4 mm; the model gives 3.905 mm. **Hold wrist installation:** the required clearance exceeds 4 mm. This is unrelated to the Gemini limit.

## Scope and regeneration

No fail-level findings on the 18 individual bed-oriented PETG STEP gauges under all 13 A1 mini print-check rules. Inspect small faces, thin sections, bevels and inside corners; [findings](checks.json) use centred bed coordinates. All nine layouts sliced without supports. Inspect the bed bevel and small edge on the Gemini sample. Nothing here qualifies forces, fatigue, heat, vibration or strength. See [open issues](../docs/STATUS.md).

The optional fixtures have their own [manifest](manifest.json). From `hardware/` with the CAD environment active, `print-check` on PATH and its Python package available, run `python fit-check/make_plate.py`, `python fit-check/check_plate.py`, `python fit-check/draw_plate.py` and `python fit-check/draw_joints.py`. Re-slice the layouts and regenerate the guide after changes.
