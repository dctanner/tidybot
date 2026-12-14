# How to choose components for your robot

A little walking duck and a wheeled robot with a gripper might both fit on your desk. That doesn’t mean they should share a shopping list. The duck needs light joints and a sensor that tells it when it’s tipping. The wheeled robot can carry a bigger computer, but its shoulder motor has to hold the weight of the gripper *and* whatever the gripper picks up.

A useful shortcut is to find an open-source robot that has already solved the part of your design you care about. Borrow LeKiwi’s wheels if you need to move sideways, its SO-101 arm if you want to pick things up, or a Microduck replica’s electronics if everything has to fit inside a small walking body. You don’t have to copy the whole robot to benefit from its parts list.

## Four open-source shopping lists worth borrowing from

A *bill of materials* (BOM) is a project’s counted parts list. Here are the core electronic boards for four designs, alongside the motors and batteries they were chosen for. The two ducks are the highest-starred community hardware builds in this [GitHub search for Microduck projects](https://github.com/search?q=microduck+in%3Aname+stars%3A%3E10&type=repositories&s=stars&o=desc); stars indicate interest, not the number of robots built.

| If your robot resembles… | Core electronics to look at | Motors and power |
|---|---|---|
| [AI-FanGe’s Microduck](https://github.com/AI-FanGe/Microduck-build-tutorial#bom), a small biped built around off-the-shelf boards | 1 Raspberry Pi Zero 2 W, 1 ROBOTIS OpenRB-150 servo controller, 1 BNO08x motion sensor, 1 regulated 5 V supply for the Pi | 14 Dynamixel XL330-M288-T servos for the legs and head, an optional 15th for the beak, and 1 ready-made 6 V rechargeable pack |
| [fanhao375’s Microduck replica](https://github.com/fanhao375/microduck-replica/tree/main/BOM), a biped with duck-specific boards | 1 Radxa ZERO 3W, 1 robot HAT, 1 `imu_to_dxl` motion-sensor board, 1 distribution hub, 1 battery-contact board | 15 Feetech HD-1910 servos and 1 removable NP-F550 camera-style battery |
| [LeKiwi with an SO-101 arm](https://github.com/SIGRobotics-UIUC/LeKiwi/blob/main/BOM.md), a mobile robot that can slide sideways | Onboard in the 12 V version: 1 Raspberry Pi 5, 1 USB bus-servo controller, 1 converter for the Pi’s 5 V supply and 2 USB cameras | 6 arm servos and 3 wheel servos share the controller; 3 omni wheels and 1 ready-made 12 V pack. The second controller in the full BOM belongs to the operator’s arm. |
| [TidyBot](../../hardware/BOM.md), a compact wheeled robot with an arm and two camera viewpoints | 1 Raspberry Pi 5 (4 GB), 1 Waveshare Bus Servo Driver HAT (A), 1 DDSM Driver HAT (A), 1 Orbbec Gemini 335 depth camera and 1 [Waveshare IMX335 5MP USB Camera (B)](https://www.waveshare.com/imx335-5mp-usb-camera-b.htm) on the wrist | 5 arm servos ([Feetech STS3215](https://www.robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215) or [Waveshare ST3215](https://www.waveshare.com/st3215-servo.htm?sku=22414), 12 V), 2 DDSM210 motor wheels and a removable 3S drone LiPo with a factory XT60. |

## For a wheeled robot, choose by how it needs to move

**If your robot has to approach a shelf sideways, borrow LeKiwi’s three 4-inch omni wheels and matching wheel servos.** An omni wheel has little rollers around its rim. It can push in one direction while rolling freely across it, so the three wheels together can move the base sideways without turning the arm away from the shelf. An ordinary rubber wheel can’t do that. Another reason to like LeKiwi’s choice: the wheels and arm use the same family of servo electronics.

**If your robot just needs to drive and turn, I’d choose Waveshare DDSM210 hub motors with their matching wheels and a [DDSM Driver HAT (A)](https://www.waveshare.com/ddsm-driver-hat-a.htm).** Waveshare publishes an [open-source four-wheel chassis for the DDSM210](https://www.waveshare.com/wiki/DDSM210). Each hub combines a motor, a rotation sensor and drive electronics, so there’s no separate gearbox or encoder to choose. Two powered wheels and a caster suit a small indoor rover; the four-wheel design is a closer reference for a longer chassis. The important buying detail is voltage: Waveshare’s motor specification says **11–22 V**. A nominal “12 V” battery that drops below 11 V as it empties is not a full-range match.

## For arms and legs, choose by reach and weight

For a desktop arm, the [SO-101](https://huggingface.co/docs/lerobot/en/so101) is a good reason to shortlist [Feetech STS3215](https://www.robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215) or [Waveshare ST3215](https://www.waveshare.com/st3215-servo.htm?sku=22414) bus servos. A bus servo has an address and reports its angle, so one controller can tell six joints where to go and find out where they actually are. TidyBot omits the base joint and uses five.

Read the **rated load**, not just the biggest number in the listing. Waveshare’s 12 V ST3215 advertises 30 kg·cm of *stall torque*—the twisting force when the motor can no longer turn—but lists a rated load of 10 kg·cm. For perspective, a 0.5 kg object held 20 cm from a horizontal shoulder already needs about 10 kg·cm, *before counting the arm or gripper*. That servo is a more plausible choice for a short, light arm than for a long arm carrying half a kilo.

TidyBot’s [Waveshare Bus Servo Driver HAT (A)](https://www.waveshare.com/bus-servo-driver-hat-a.htm) mounts on the Pi and controls the arm. A separate [DDSM Driver HAT (A)](https://www.waveshare.com/ddsm-driver-hat-a.htm) drives the two [DDSM210 wheels](https://www.waveshare.com/ddsm210.htm). A parallel XT60 Y feeds both boards. Buy the **bus-servo** version for the arm, not a conventional PWM board. Check the voltage: Waveshare sells 7.4 V and 12 V ST3215 variants, and the HAT passes its supply voltage through to the servos.

For a duck-sized walker, I’d choose **the smaller servos and matching board set from one Microduck BOM** instead. The AI-FanGe design is attractive if you prefer catalog parts: its OpenRB-150 and Dynamixel XL330s are a documented pair. The fanhao375 design is attractive if space matters more: its Radxa board, duck-specific HAT and Feetech HD-1910s were chosen for the same body. Treat these as two alternatives, not interchangeable shopping lists.

## For the computer and cameras, choose by what the robot needs to see

**A standard Raspberry Pi is my default when there’s room for one.** LeKiwi’s Pi 5 has ports for its servo controller and two USB cameras. On a tiny biped, the **Radxa ZERO 3W** is a better reference when you want the fanhao375 board set; the **Pi Zero 2 W** is the alternative supported by AI-FanGe’s design. The benefit is not just the smaller board. Each project already has software for its particular computer, sensors and servos.

TidyBot v1’s two cameras illustrate a useful buying question: **does your robot need to see the room, the gripper, or both?** The **Waveshare IMX335-B** on the wrist is aimed between the gripper’s fingers. A body-mounted depth camera such as the [Orbbec Gemini 335](https://www.orbbec.com/products/stereo-vision-camera/gemini-335/) can tell how far the robot is from an object. If you just want to steer by video, a regular USB camera from the LeKiwi BOM is the simpler purchase; you don’t need a depth camera merely to see the room.

## For power, choose the battery and charger together

| What matters to you? | What I’d choose | Why |
|---|---|---|
| **Simple 5 V power for a computer and camera** | A finished USB power bank rated for the Pi’s required current **at 5 V** | It includes its own case and charging electronics. The headline wattage may apply only at a higher voltage. It isn’t automatically a motor supply. |
| **A swappable battery for a small robot** | The **NP-F550 camera-style pack and matching charger** from the fanhao375 duck, or the ready-made **6 V pack** from AI-FanGe for that design | A finished pack lets you choose for size and runtime without designing a charger. These two packs serve different motor voltages. |
| **A Pi that stays on when wall power is removed** | [Waveshare UPS HAT (B)](https://www.waveshare.com/wiki/UPS_HAT_(B)) for a listed model such as the Pi 4B | This uninterruptible power supply uses two 18650 cells and spring contacts. Its output is 5 V, up to 5 A; Waveshare recommends 4 A or less for sustained loads. Choose a UPS explicitly matched to your Pi. |
| **A 12 V-class robot that needs onboard charging** | [Waveshare UPS Module 3S](https://www.waveshare.com/ups-module-3s.htm) with its stock 18650 holder, if your motors accept its full output range | Three 18650 cells in series supply **about 9–12.6 V**, alongside a regulated **5 V, up to 5 A** output. That makes it useful for compatible servos and a Pi, but not a steady 12 V source for every wheel motor. |
| **More energy or current in a tight compartment** | A **removable 3S drone LiPo** and a regular hobby LiPo balance charger | Flat packs come in useful shapes and can supply brief, high motor currents. If you don’t need onboard charging, remove the pack and charge it with a hobby charger rated for that pack. |

**What if you want a 12 V-class drone LiPo and onboard charging?** I don’t have an affordable, off-the-shelf UPS to recommend that accepts a 3S drone pack’s main and balance plugs. The stock Waveshare 3S UPS is designed for three 18650 cells in its holder. For a drone pack, I’d choose between two options:

- **If onboard charging matters,** choose a battery and power system explicitly designed to work together.
- **If onboard charging isn’t essential,** use a removable pack and compatible external balance charger. That’s TidyBot’s approach. For [bench power](../../hardware/docs/OPERATION.md), a regulated 12 V supply with an XT60 adapter replaces the battery. Neither the adapter nor the robot charges the pack.

Two battery numbers answer different questions. **Watt-hours tell you about runtime**: a 24 Wh pack powering a robot that averages 12 W gives roughly two hours before losses and reserve. **Peak current tells you whether the robot can move as intended**: a pack with plenty of energy may still cut out when several joints lift at once. For an 18650 UPS, choose new, matched cells specified for that board; “18650” describes a size, not a current rating.

If a charging dock is central to your idea, look for a pack and charger documented as a pair, with cell balancing and explicit support for running the robot while charging if you need that feature. **USB-C, barrel and XT60 describe connectors, not charging capability.** If docking isn’t part of what makes your robot useful, a removable pack like the duck’s is the simpler component choice.

The best parts to borrow are the ones that solve the same problem. A robot that slides up to a shelf has a good reason to borrow LeKiwi’s wheels. A small walker has a good reason to borrow the duck’s entire joint and sensor package. And a rover that only needs to show you where it’s going can leave TidyBot’s depth camera off the shopping list.
