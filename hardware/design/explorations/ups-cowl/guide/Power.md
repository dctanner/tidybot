# UPS Module 3S · isolation and power hold

## Power hold

- **Insulation:** Use only inert gauges or an empty disconnected board. [Waveshare, Note 5](https://www.waveshare.com/wiki/UPS_Module_3S#Interface_Definition) specifies an acrylic insulating board. Retain the kit's lower shield and two frames. Their modelled envelopes do not demonstrate electrical isolation. Check component clearance, screw reach and insulation on actual hardware.
- **Rear controls:** Both the latching push-button and DC5521 female barrel jack come with the UPS Module 3S. The button controls output, not cell isolation. Leave both unplugged for fit checks. Do not connect a charger.
- **Pi wiring:** UPS 5 V output → Pi USB-C power input. Two USB data cables link the Pi to the arm and wheel drivers. Neither GPIO header is connected. This describes the build, not approval to energise. Stop on any power warning.
- **Power rails:** The output topology, HAT supplies, battery protection, charging, load transients, USB backfeed, fusing, conductor sizing and cooling are not qualified. Do not parallel regulator outputs, connect a bench supply or apply power.

## Before operation

1. Keep all sources disconnected and remove live cells from the work area.
2. Resolve the manufacturer's insulation requirement and check actual board clearances.
3. Obtain a separately reviewed wiring and protection plan before connecting any source. The previous pack harness is not a UPS wiring diagram.
4. Qualify electrical, thermal, camera, servo and stability limits separately. A check mark in this guide is not approval.
