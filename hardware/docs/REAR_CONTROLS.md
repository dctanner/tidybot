# Pi 5 V1 rear battery hatch and controls

The **top hinge pushes together once**. The flap stays attached when you lift it. Print `battery_hatch` and `battery_deck` as a pair. Two short pivots are part of the shelf, so there is no loose pin or other hinge hardware. The solid face has no finger holes or release button.

## Assembly

- Wrap a **20 mm soft keeper** around the shelf between the two pairs of pillars. Join it loosely in place, with a flat seam away from the pack and caster. Keep the separate retrieval ribbon. The 100 × 46 × 21 mm pack must slide under the loop without pressure on the pouch. Check the wrap, seam, wire slack and retention with an inert dummy, including braking and tip-over. Do not rely on the leads to restrain it.
- Fit the push-fit hinge **before fitting the shell**, with the pack out. Support the shelf. Hold the flap with the large hinge bosses at the top and its bottom tilted about 25° towards you. Align the holes in the bosses with the inward-facing pivots. Press both top corners evenly towards the shelf until the two ears spring back and the pivots seat. Stop if either ear binds, cracks or stays bent. Check the flap swings freely and both pivots remain seated.
- Seat the shelf on the four short chassis stands with the wide ends of its slots over the keys, 5 mm aft of the locked position. Slide it forward; both front fingers must return behind the key stems. Before fitting the upper deck, lower `battery_stop` into a matched pair of grooves with its two top returns pointing aft. From nose to rear these positions allow nominal depths of 46, 39.5 or 33 mm plus 0.7 mm clearance from the rear pack datum. Use the most restrictive position that leaves the **inert gauge**, pouch and leads unstressed. The deck traps both flags; never rely on the stop alone to restrain a narrow pack. Check the keeper is positioned over the actual pack. If it slides, do not operate.
- Fit the electronics deck the same way. Tug-test both decks separately. **Disconnect every source and remove the pack before service.** Spread the two front fingers of the upper deck slightly, slide aft 5 mm and lift to access the stop. Release the shelf separately if needed.
- Snap the **round ON/OFF rocker** into the right rear wall, key at six o’clock. Check retention in the 2.4 mm PETG wall, then fit the four [insulated spades](../POWER.md) directly from inside. Keep the single XT60 input accessible through the hatch. Leave the left wall solid.
- Lift the flap **from below**. Pull the lower edge out gently to release the two hidden catches, then swing it up just past horizontal (about 94°). Hold it up; do not pry the top hinge apart. The shell sides limit outward movement of the hinge ears. Lower the flap and press the bottom corners until both catches seat. Test unpowered with the shell fitted and an inert pack.

## Buying the round rocker

Specify **Bulgin / Arcolectric R13244AAAA**, a black non-illuminated DPST rocker. [RS UK](https://uk.rs-online.com/web/p/rocker-switches/5332986) and [DigiKey](https://www.digikey.com/en/products/detail/bulgin/R13244AAAA/9598467) list 6.3 mm (¼″) quick connects. The [Bulgin drawing](https://www.bulgin.com/products/pub/media/bulgin/data/A_Rocker%20R13.pdf) shows a Ø23.5 mm bezel and, for 2–3 mm panels, a Ø20.2 mm hole with a 2.2 mm wide × 0.9 mm deep key. It lists 10 A at 28 V DC for the double-contact family. Verify the actual DC load and inrush. White is a special-order enquiry, not a confirmed stock equivalent.

**Before buying:** confirm the tab dimensions with the supplier. The double-contact drawing gives 5.0 and 7.8 mm pitches, not an explicit blade cross-section. Both [input](https://www.ebay.co.uk/itm/227027243743) and [output](https://www.ebay.co.uk/itm/276887731167) leads are sold as F2 ¼″ (0.5 × 6.35 mm). Check accepted blade thickness, boot widths and current rating. Allow about 39.5 mm behind the inner wall including bends. Reject a mismatch rather than adapting or forcing it. The guide model shows nominal tabs, not proof of fit.

## Battery exchange

1. Park, support the arm, shut down the Pi and switch OFF. For a supply change follow [bench operation](OPERATION.md).
2. Pull the bottom edge out and lift the flap. Hold it up throughout the exchange; nominal clearance to the wrapped pack path is only 0.45 mm. Bring the XT60 out by its housings and disconnect. Hold the free harness-side housing and service loop clear. The insulated balance plug travels with the pack. Use the ribbon to start the pack moving, then grasp it and pull straight back.
3. Charge the removed pack only with an appropriate commercial **3S LiPo balance charger**. Refit without compressing the pouch. Keep wires clear of the hinge and catches. Lower the flap and press both bottom corners closed.

[Power and battery limits](../POWER.md) · [Hatch and panel geometry checks](../cad/generated/validation/hatch.json) · [Print findings](PRINT_CHECK_FINDINGS.md).
