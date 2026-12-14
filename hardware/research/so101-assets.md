# Research: SO-ARM101 (SO-101) assets, kinematics and interfaces for TidyBot

Repo: https://github.com/TheRobotStudio/SO-ARM100, `main` @ commit `a758567c3978dfeefe282ede0500085a48fe8f78` (2026-10-06), read via GitHub API tree + raw files on 2026-11-10.
Raw prefix used below: `R = https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/main/` (URL-encode spaces as `%20`).

How values are labelled:
- **[SRC]**: taken directly from the cited file or page.
- **[DERIVED]**: my own calculation from repo files (forward kinematics on the URDF, or slicing the STL meshes with a short Python script). These are measured from CAD. They are not official specs.
- **ESTIMATE**: not verified.

## Summary
- **Files and licence:** the full SO-101 follower CAD (STL and STEP) and a URDF/MJCF with meshes are in the repo under the Apache-2.0 licence.
- **Joints and motors:** the follower has 5+1 joints. All six are STS3215 servos with 1:345 gearing.
- **Link lengths (URDF):** shoulder_lift→elbow 116.0 mm, elbow→wrist_flex 135.0 mm, wrist_flex→gripper frame 160.5 mm. That gives about 411 mm maximum reach from the shoulder_lift axis.
- **Dropping the base and pan servo:** the shoulder_lift servo sits in `Rotation_Pitch_SO101` plus `Motor_holder_SO101_Base`. `Rotation_Pitch` is clamped onto both horns of the pan servo, each with 4×M3 on a 9.9 mm square pattern. Without the pan servo, TidyBot must reproduce that horn interface (or edit `Rotation_Pitch`).

## 1. Files, paths, licence

| Item | Repo path | Notes |
|---|---|---|
| Licence | `LICENSE` | Apache License 2.0 [SRC] (R+`LICENSE`) |
| Follower plate (A1 mini) | `STL/SO101/Follower/BambuLabA1mini_Follower_SO101.stl` | Present in the tree but not linked from README. Same byte size (4,829,284) as `Prusa_Follower_SO101.stl`, so probably the same file (ESTIMATE) |
| Follower plates (other) | `STL/SO101/Follower/Prusa_Follower_SO101.stl` (205×250 bed), `.../Ender_Follower_SO101.stl` (220×220) | [SRC] README "Printing the Parts" |
| Individual STLs (mm) | `STL/SO101/Individual/<Part>.stl` | Common: Base_SO101, Base_motor_holder_SO101, Motor_holder_SO101_Base, Motor_holder_SO101_Wrist, Under_arm_SO101, Upper_arm_SO101, Rotation_Pitch_SO101, Wrist_Roll_Pitch_SO101, WaveShare_Mounting_Plate_SO101. Follower-only: Moving_Jaw_SO101, Wrist_Roll_Follower_SO101 [SRC] README |
| STEP | `STEP/SO101/*.step`, `STEP/SO101/Follower_Specific/{Moving_Jaw_SO101,Wrist_Roll_Follower_SO101}.step`, full assembly `STEP/SO101/SO101 Assembly.step` (20 MB) | [SRC] tree |
| URDF (follower) | `Simulation/SO101/so101_new_calib.urdf` (also `so101_old_calib.urdf`, `so101_new_calib_camera.urdf`, `so101_leader_new_calib.urdf`) | Mesh paths are relative (`assets/...`) [SRC] Simulation/SO101/README.md |
| MJCF | `Simulation/SO101/so101_new_calib.xml`, `scene.xml`, `joints_properties.xml` | `meshdir="assets"` |
| Meshes | `Simulation/SO101/assets/*.stl` (e.g. `sts3215_03a_v1.stl`, `rotation_pitch_so101_v1.stl`, `upper_arm_so101_v1.stl`, `under_arm_so101_v1.stl`, `wrist_roll_pitch_so101_v2.stl`, `wrist_roll_follower_so101_v1.stl`, `moving_jaw_so101_v1.stl`, `motor_holder_so101_{base,wrist}_v1.stl`, `base_so101_v2.stl`, `wrist_camera_mount_so101_v1.stl`, `wrist_camera_so101_v1.stl`) | The Onshape-exported sim meshes are in **metres**. Exception: `wrist_camera_mount_so101_v1.stl` is in mm (the URDF scales it by 0.001). [DERIVED from vertex ranges] |

Example raw URLs:
- R+`Simulation/SO101/so101_new_calib.urdf`
- R+`Simulation/SO101/assets/rotation_pitch_so101_v1.stl`
- R+`STL/SO101/Individual/Rotation_Pitch_SO101.stl`
- R+`STEP/SO101/Rotation_Pitch_SO101.step`

The URDF was generated with onshape-to-robot. Base collision meshes were removed [SRC] (Simulation/SO101/README.md).

## 2. Kinematics (from `so101_new_calib.urdf`, read directly)

### Joint origins as written in the URDF (parent → child, metres/radians, every axis = local `0 0 1`)
| Joint | Parent → child | origin xyz | origin rpy | limits (rad) |
|---|---|---|---|---|
| shoulder_pan | base_link → shoulder_link | 0.0388353, -8.97657e-09, 0.0624 | 3.14159, 4.18253e-17, -3.14159 | ±1.91986 (±110°) |
| shoulder_lift | shoulder_link → upper_arm_link | -0.0303992, -0.0182778, -0.0542 | -1.5708, -1.5708, 0 | ±1.74533 (±100°) |
| elbow_flex | upper_arm_link → lower_arm_link | -0.11257, -0.028, 1.73763e-16 | -3.63608e-16, 8.74301e-16, 1.5708 | ±1.69 (±96.8°; comment: "5-degree calibration offset applied") |
| wrist_flex | lower_arm_link → wrist_link | -0.1349, 0.0052, 3.62355e-17 | 4.02456e-15, 8.67362e-16, -1.5708 | ±1.65806 (±95°) |
| wrist_roll | wrist_link → gripper_link | 5.55112e-17, -0.0611, 0.0181 | 1.5708, 0.0486795, 3.14159 | -2.74385 … 2.84121 |
| gripper | gripper_link → moving_jaw_so101_v1_link | 0.0202, 0.0188, -0.0234 | 1.5708, -5.24284e-08, -1.41553e-15 | -0.174533 … 1.74533 (-10° … 100°) |
| gripper_frame_joint (fixed) | gripper_link → gripper_frame_link | -0.0079, -0.000218121, -0.0981274 | 0, 3.14159, 0 | – |

All revolute joints have `effort="10" velocity="10"`. These are placeholder values, not real servo data. The MJCF actuators use `forcerange ±3.35` (≈34 kg·cm), with `kp=17.8` in `joints_properties.xml` [SRC]. MJCF joint ranges match the URDF [SRC].

"New calib": zero = middle of each joint's range. "Old calib": zero = arm fully extended horizontally [SRC] (Simulation/SO101/README.md).

### Derived link lengths (FK at q = 0, world frame = base_link) [DERIVED]
| Segment | Length | Notes |
|---|---|---|
| pan joint origin → shoulder_lift axis | 64.8 mm | Lift axis is 30.4 mm forward of and 54.2 mm above the pan joint origin. The pan joint origin is 62.4 mm above base_link |
| **shoulder_lift → elbow_flex** | **116.0 mm** | Components 28.0 mm and 112.6 mm (the classic SO-arm dog-leg) |
| **elbow_flex → wrist_flex** | **135.0 mm** | Components 134.9 mm and 5.2 mm |
| wrist_flex → wrist_roll origin | 63.7 mm | |
| **wrist_flex → gripper_frame_link** | **160.5 mm** | The gripper_frame is about 6 mm short of the fixed-jaw tip |
| wrist_flex → fixed-jaw tip (STL extent) | ≈165.6 mm | From mesh vertices |
| Max shoulder_lift axis → gripper_frame within limits | 410.8 mm | Grid search over lift/elbow/wrist limits |

Lift, elbow and wrist_flex are parallel to each other (world ±y). The arm works in the plane y ≈ 0.

### Masses (URDF inertials) [SRC]
| Link | kg |
|---|---|
| base_link (base, pan servo, mount plate) | 0.147 |
| shoulder_link | 0.100 |
| upper_arm_link | 0.103 |
| lower_arm_link | 0.104 |
| wrist_link | 0.079 |
| gripper_link | 0.087 |
| moving_jaw | 0.012 |

- Total = **0.632 kg** [DERIVED sum].
- Without base_link (no base, no pan servo) = **≈0.485 kg** [DERIVED].
- These are CAD estimates. Verify by weighing (ESTIMATE accuracy).

### Servos / gear ratios
| Arm | Joint | Servo | Ratio |
|---|---|---|---|
| Follower | all 6 | STS3215 C001 7.4 V (or 12 V C018/C047) | 1:345 [SRC: [LeRobot SO-101 docs](https://huggingface.co/docs/lerobot/so101) "follower arm uses 6x STS3215 motors with 1/345 gearing"; [Seeed wiki](https://wiki.seeedstudio.com/lerobot_so100m_new/) "F1–F6 1:345"] |
| Leader | pan / lift / elbow / wrist_flex / roll / gripper | C044 / C001 / C044 / C046 / C046 / C046 | 1:191 / 1:345 / 1:191 / 1:147 ×3 [SRC LeRobot docs] |

STS3215 data:
- 7.4 V version: 16.5 kg·cm stall at 6 V. 12 V version: 30 kg·cm [SRC] (repo README).
- Seeed product page for C001: stall 19.5 kg·cm, rated 5 kg·cm, case 45.2×24.7×35 mm [SRC] ([Seeed C001](https://www.seeedstudio.com/STS3215-19kg-cm-7-4V-Serial-Servo-p-6338.html)).

## 3. Omitting the base and shoulder_pan servo

Follower parts **still needed** [SRC part list; role from URDF link→mesh mapping]:

| Part (STL/SO101/Individual) | Role | Bounding box mm [DERIVED] | Solid vol cm³ [DERIVED] |
|---|---|---|---|
| Rotation_Pitch_SO101 | Shoulder bracket. Clamps onto the pan horns and carries the shoulder_lift servo (shoulder_link) | 59.8×84.2×46.0 | 68.8 |
| Motor_holder_SO101_Base | Slide-on holder for the shoulder_lift servo (shoulder_link) | 28.0×38.1×55.1 | 13.3 |
| Upper_arm_SO101 | upper_arm_link (carries the elbow servo) | 142.1×24.5×67.3 | 117.3 |
| Under_arm_SO101 | Forearm (lower_arm_link) | 130.7×24.0×64.4 | 92.9 |
| Motor_holder_SO101_Wrist | Wrist_flex servo holder | 28.0×36.9×56.4 | 13.9 |
| Wrist_Roll_Pitch_SO101 | wrist_link (holds the roll servo) | 62.3×35.7×77.8 | 32.3 |
| Wrist_Roll_Follower_SO101 | Gripper body / fixed jaw (holds the gripper servo) | 65.2×52.0×105.4 | 56.6 |
| Moving_Jaw_SO101 | Moving jaw | 22.3×92.0×48.0 | 20.7 |

- **Drop:** Base_SO101, Base_motor_holder_SO101, WaveShare_Mounting_Plate_SO101, and one servo (5 instead of 6).
- Every part fits within 180 mm [DERIVED].

**Attachment to the pan servo** [SRC LeRobot assembly, Joint 1]:
- Both horns are fitted on the pan servo. The top horn gets an M3×6 screw; the bottom (idler) horn needs none.
- The shoulder part is then fastened with "4 M3x6mm screws on top and 4 M3x6mm screws on the bottom".
- Next, "Add the shoulder motor holder".
- Joint 2: the lift servo slides in from the top and is held with 4×M2×6.

**Horn hole pattern** [DERIVED by slicing the STLs]:

| | Pattern | Holes |
|---|---|---|
| `Rotation_Pitch_SO101` | Two faces, 4 holes each, on a **9.9 × 9.9 mm square** (≈14.0 mm PCD) | Ø3.2 mm clearance, Ø5.4 mm counterbores. The top face also has a Ø3.2 central hole for horn-screw access |
| Horn in `sts3215_03a_v1.stl` | Same 4 holes at ±4.9 mm (9.8 mm square), horn Ø20 mm | Ø2.5 mm (M3 tap-size) |

- The two horn faces of `Rotation_Pitch` are ≈37.5 mm apart (inner faces) [DERIVED]. This is the clearance that straddles the pan servo body plus its horns.
- The horn is concentric with the output shaft, 12.5 mm from the servo body centre along its long axis [DERIVED].

**Researcher inference:** without a pan servo, TidyBot should provide a printed "dummy servo" block. It would be about 37.5 mm thick and carry two Ø20 bosses, each with 4×M3 holes (heat-set inserts or nuts) on a 9.9 mm square. Alternatively, edit `STEP/SO101/Rotation_Pitch_SO101.step` to bolt flat onto the chassis. Check the dimensions against the STEP before printing.

## 4. Gripper and wrist cameras

**Stock gripper** [DERIVED from URDF + sim meshes]:
- Single moving jaw rotating about the gripper servo axis. Range -10°…+100° [SRC limits].
- Jaw-tip gap from the fixed-jaw inner face:

| Gripper angle | -10° | 0° | 20° | 40° | 60° | 70° |
|---|---|---|---|---|---|---|
| Tip gap (mm) | ≈2 (closed) | 15 | 41 | 64 | 80 | ≈82 (max) |

- Beyond about 70° the tip swings back, so the usable parallel-ish opening is about 60–80 mm (ESTIMATE, coarse mesh method).
- Moving jaw length is 92 mm (STL bbox).
- LeRobot maps the gripper to a linear 0 (closed) … 100 (open) scale, which is not reflected in the URDF [SRC] (Simulation/SO101/README.md).

**Compliant gripper option:** `Optional/Compliant_Gripper/stl/Compliant_{Moving_Jaw,Wrist_Roll_Follower}_SO101.stl`. Fingers are printed in TPU 95A, the base in PLA. Needs 2 extra M3 screws [SRC] (repo README).

**Wrist camera mounts** (all in `Optional/`) [SRC READMEs]:

| Folder | Camera | Fixing |
|---|---|---|
| `SO101_Wrist_Cam_Hex-Nut_Mount_32x32_UVC_Module/stl/SO-ARM101_camera_wrist_mount.{stl,step}` | 32×32 mm USB UVC board | Uses the hex-nut recesses in Wrist_Roll_Follower: 2×M3×8 + 2×M3 nuts. Camera held with 4×M2. Modelled in `so101_new_calib_camera.urdf` |
| `Wrist_Cam_Mount_32x32_UVC_Module/stl/Wrist_Cam_Mount_32x32_UVC_Module_SO101.stl` | 32×32 UVC | Replaces Wrist_Roll_Follower (integrated). 4×M2, no extra hardware |
| `Wrist_Cam_Plug_Mount_32x32_UVC_Module/stl/SO-ARM100_Plug_camera.stl` | 32×32 UVC | Written for SO-100. SO-101 fit not verified |
| `Wrist_Cam_Mount_RealSense_D405/Wrist_Roll_D405_Holder.{stl,step}` | RealSense D405 | 2× DIN912 M3×6/8 |
| `Wrist_Cam_Mount_RealSense_D435/stl/...`, `Wrist_Cam_Mount_Vinmooog_Webcam/stl/...` | D435 / Vinmooog webcam | Larger. Not suited to a compact bot (inference) |

Smallest options are the Hex-Nut or Integrated 32×32 UVC mounts. The recommended camera is the innomaker 32×32 module (Amazon B0CNCSFQC1) [SRC].

## 5. Payload and reach

| Quantity | Value | Support |
|---|---|---|
| Payload | 500 g | Vendor spec on the [Seeed SO-ARM101 Pro page](https://www.seeedstudio.com/SO-ARM101-Low-Cost-AI-Arm-Kit-Pro-p-6427.html). This is the 12 V Pro kit; no test conditions are given |
| Reach | ≈411 mm (lift axis → gripper frame), ≈417 mm to jaw tip | [DERIVED] from the URDF. No official reach figure found |

**Researcher inference on payload:** at full horizontal extension, 0.5 kg × 0.41 m ≈ 20.5 kg·cm on shoulder_lift, before counting the arm's own weight. That exceeds the 16.5–19.5 kg·cm stall rating of the 7.4 V C001. The 500 g figure is therefore not realistic at full reach on 7.4 V servos. For tidying, plan on roughly 100–200 g at mid-reach (ESTIMATE). The 12 V 30 kg·cm servos give more margin.

## Contradictions
- STS3215 7.4 V stall torque: the repo README says 16.5 kg·cm @ 6 V; the Seeed C001 page says 19.5 kg·cm. The difference is probably due to supply voltage.
- Seeed's spec table says "12x (12V) 1:345 … for all joints" for the follower, but the follower has 6 servos. Probably a typo.
- The SO-101 "Plug" camera README targets SO-100 and links an old STEP path (`STEP/Follower_specific/Moving_Jaw_08d v1.step`) that is not in the SO101 tree.

## Missing evidence
- Official reach, payload test conditions, and repeatability.
- Measured arm mass (URDF masses are CAD estimates).
- Horn-face spacing and pattern were measured from the STL. Confirm in `Rotation_Pitch_SO101.step` before designing the dummy-servo adapter.
- Whether the A1-mini plate equals the Prusa plate (only byte size compared).
- Jaw opening figures come from a coarse vertex method, not a contact analysis.

## Sources
- Kept:
  - TheRobotStudio/SO-ARM100 repo, README, LICENSE, Simulation/SO101/README.md, URDF/MJCF, Optional/* READMEs (https://github.com/TheRobotStudio/SO-ARM100): primary source for everything.
  - LeRobot SO-101 docs (https://huggingface.co/docs/lerobot/so101; source https://raw.githubusercontent.com/huggingface/lerobot/main/docs/source/so101.mdx): gear ratios and assembly screw counts.
  - Seeed wiki (https://wiki.seeedstudio.com/lerobot_so100m_new/): F1–F6 1:345.
  - Seeed SO-ARM101 Pro product page: 500 g payload (vendor claim).
  - Seeed C001 servo page: torque and dimensions.
- Rejected/deprioritized: WowRobo shop page (shipping weights only); third-party blogs (not needed).

## Next steps
- Open `STEP/SO101/Rotation_Pitch_SO101.step` in CAD and confirm the horn spacing, boss Ø and screw depth.
- Weigh a built follower without base. Bench-test lift torque at 300 mm with 100/200 g.
