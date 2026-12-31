# TidyBot operation · battery and bench power

**For use only after [power qualification](../POWER.md). The prototype is not cleared for power or motion.**

This page covers the level-chassis motor harness only, not the UPS build. On the physical build the UPS 5 V output feeds Pi USB-C. Both drivers use USB and neither GPIO header is connected. Isolate every source before service. The baseline has one motor-harness power connection behind the rear hatch. Use either the battery or a bench supply, never both. The round rocker is ON/OFF only. It is not an emergency stop or a service disconnect.

## Switch to bench power

1. Park, support the arm, secure the wheels, stop motion and shut down the Pi. Set the rocker to **O (OFF)**. Hold both tabs down, tilt out and unhook the [rear cover](REAR_CONTROLS.md). Lift the XT60 above the pack and disconnect by the housings. Clear the capped balance plug and withdraw the pack by its ribbon.
2. With the bench output disabled, fit a **power-supply-to-XT60 adapter** with the same socket contacts as the battery. For a supply with compatible 4 mm posts, use the [banana-to-XT60-F lead](../BOM.md#optional-purchases). Set regulated **12 V DC** and a current limit within the tested limits of the lead, protection and load. Confirm polarity and voltage with a meter before mating; disable the output again.
3. Plug the adapter into the robot’s **same XT60 instead of the battery**, upstream of the MINI fuse. Strain-relieve the lead and leave the cover off. Keep the robot stationary. Do not connect to a Y branch, another HAT input or Pi USB-C.
4. Enable the supply with the rocker OFF, then select **I (ON)**. Keep torque disabled until the power path, braking energy and motion controls have been qualified. If power fails, switch OFF and disable the supply. Power can return immediately if the rocker is left ON.

## Return to battery power

**The fuse does not prevent LiPo over-discharge.** The harness has no low-voltage cutoff. Confirm the pack’s own protection and loaded voltage limits before use. Do not run an unprotected pack.

Support the arm, shut down the Pi and switch OFF. Disable the supply and disconnect its XT60 before unplugging the supply-end leads. Remove the adapter. Only after retention and power qualification, fit the intact, checked 3S pack with its ribbon on the floor. Stow the capped balance plug, connect and place the main XT60 above it, hook the cover and close both catches without trapping wires. Never swap live sources.

## Charging

Remove the pack and use an external commercial 3S LiPo balance charger with both main and balance leads, following the pack maker’s limits. Check individual cell voltages. Do not use damaged, swollen or imbalanced packs. The bench adapter cannot charge the battery.
