# Camera calibration

**No calibration has been done.** Camera positions in the CAD are nominal.

- **Gemini 335:** nominal pitch 0°, looking along −Y, face centre (0, −79.5, 99.7) mm. `cad_gemini.camera_frame()` describes the housing, not the optical centres. Measure installed extrinsics and the nearest visible floor point; do not assume the full approach is in view. Check all image corners for vignetting through the shell.
- **IMX335-B:** fixed focus, listed 175° field of view. Confirm sharpness at pick distances and image rotation with the connector at the free end. Calibrate intrinsics and wide-angle distortion at the capture resolution, then wrist extrinsics. Check the edges and how much of the view the gripper blocks.

After the mechanical and electrical checks, measure the Gemini's colour-to-depth registration and both cameras' positions on the robot.
