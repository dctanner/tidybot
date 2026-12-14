# TidyBot operation · battery and bench power

**For use only after [power qualification](../POWER.md). The prototype is not cleared for power or motion.**

There is one power connection behind the rear hatch. Use either the battery or a bench supply, never both. The round rocker is ON/OFF only. It is not an emergency stop or a service disconnect.

## Switch to bench power

1. Park, support the arm, secure the wheels, stop motion and shut down the Pi. Set the rocker to **O (OFF)**. Reach under the [rear hatch](REAR_CONTROLS.md) and pull the bottom edge out, then lift and hold the flap open. Unplug the battery by its XT60 housings and remove it.
2. With the bench output disabled, fit a **power-supply-to-XT60 adapter** with the same socket contacts as the battery. For a supply with compatible 4 mm posts, use the [banana-to-XT60-F lead](https://www.ebay.co.uk/itm/267005353808). Set regulated **12 V DC** and a current limit within the tested limits of the lead, protection and load. Confirm polarity and voltage with a meter before mating; disable the output again.
3. Plug the adapter into the robot’s **same XT60 instead of the battery**, upstream of the MINI fuse. Strain-relieve the lead and secure the flap open so it cannot pinch the cable. Keep the robot stationary. Do not connect to a Y branch, another HAT input or Pi USB-C.
4. Enable the supply with the rocker OFF, then select **I (ON)**. Keep torque disabled until the power path, braking energy and motion controls have been qualified. If power fails, switch OFF and disable the supply. Power can return immediately if the rocker is left ON.

## Return to battery power

**The fuse does not prevent LiPo over-discharge.** The harness has no low-voltage cutoff. Confirm the pack’s own protection and loaded voltage limits before use. Do not run an unprotected pack.

Support the arm, shut down the Pi and switch OFF. Disable the supply and disconnect its XT60 before unplugging the supply-end leads. Remove the adapter. Fit the intact, checked 3S pack under its keeper, connect its main XT60, stow the capped balance plug and lower the flap without trapping wires. Press both lower corners until the catches seat. Never swap live sources.

## Charging

Remove the pack and use an external commercial 3S LiPo balance charger with both main and balance leads, following the pack maker’s limits. Check individual cell voltages. Do not use damaged, swollen or imbalanced packs. The bench adapter cannot charge the battery.
