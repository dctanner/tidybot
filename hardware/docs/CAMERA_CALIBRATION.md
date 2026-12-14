# Camera calibration

**No calibration has been done.** Camera positions in the CAD are nominal.

- **Gemini 335:** nominal pose is 10.3° down, face centre at Z 64, 0.8 mm behind the front panel. `cad_gemini.camera_frame()` gives the body envelope; it does not locate the lenses. The 96 × 29 mm window has not been checked for vignetting.
- **IMX335-B:** fixed focus, listed 175° field of view. Confirm sharpness at pick distances and image rotation with the connector at the free end. Calibrate intrinsics and wide-angle distortion at the capture resolution, then wrist extrinsics. Check the edges and how much of the view the gripper blocks.

After the mechanical and electrical checks, measure the Gemini's colour-to-depth registration and both cameras' positions on the robot.
