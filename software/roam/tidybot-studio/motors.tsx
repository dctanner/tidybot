import css from "./studio.module.css";

const labels: Record<string, string> = {
	shoulder_lift: "Shoulder",
	elbow_flex: "Elbow",
	wrist_flex: "Wrist bend",
	wrist_roll: "Wrist turn",
	gripper: "Fingers",
	left: "Left wheel",
	right: "Right wheel",
};
type Motor = { id: number; name: string; last: "sampling" | "unchecked" | "incomplete" | "checked"; at: number | null };
export type Motors = { step: string; prompt: string; connected?: number; arm?: Motor[]; wheels?: Motor[] };

export function Boards({ stage }: { stage: "remove" | "restore" | "identify" | "usb_remove" | "usb_restore" }) {
	return (
		<svg
			viewBox="0 0 340 197"
			role="img"
			aria-label="Lower board is the arm. Upper board is the wheels. Both use USB, not GPIO. UPS 5 V powers Pi USB-C. Follow the guide before changing any USB connection."
			className={css.arm}
		>
			<g fill="#263c47" stroke="#7396a4" strokeWidth="2">
				<rect x="14" y="14" width="154" height="32" rx="6" />
				<rect x="14" y="63" width="154" height="32" rx="6" stroke="#ffce79" />
				<rect x="14" y="111" width="154" height="28" rx="6" />
				<rect x="14" y="159" width="154" height="28" rx="6" stroke="#91b9ff" />
			</g>
			<g fill="none" strokeWidth="4">
				<path stroke="#7cdec7" d="M168 30 H312 V130 H168" />
				<path stroke="#ffce79" strokeDasharray="6 3" d="M168 79 H218 V119 H168" />
				<path stroke="#91b9ff" d="M92 159 V139 M86 146 L92 140 L98 146" />
			</g>
			<g fill="#eff5f7" fontSize="13" fontWeight="600">
				<text x="25" y="35">
					Wheels · upper
				</text>
				<text x="25" y="84">
					Arm · lower
				</text>
				<text x="25" y="130">
					Pi · USB-C power
				</text>
				<text x="25" y="178" fill="#91b9ff">
					UPS · 5 V out
				</text>
				<text x="180" y="178" fill="#91b9ff">
					Power, not data
				</text>
				<text x="199" y="21" fill="#7cdec7">
					USB · leave in
				</text>
				<text x="189" y="69" fill="#ffce79">
					{stage === "restore" || stage === "usb_restore" ? "Same USB cable" : "Arm USB cable"}
				</text>
			</g>
		</svg>
	);
}
export function MotorCard({
	motors: m,
	locked,
	guided = false,
}: {
	motors: Motors;
	locked: boolean;
	guided?: boolean;
}) {
	const cable = !guided && (m.step === "remove" || m.step === "restore");
	return (
		<section aria-label="Motor setup">
			<small>MOTOR SETUP · NO MOVEMENT CONTROLS</small>
			<h2>{cable ? "Identify the arm cable" : "Arm & wheels"}</h2>
			{cable && !locked && <Boards stage={m.step === "remove" ? "remove" : "restore"} />}
			{!guided && <p>{locked ? "Finish the active test before setup." : m.prompt}</p>}
			{m.arm && m.wheels && (
				<details open={cable}>
					<summary>5 arm motors · 2 wheels · {m.connected} USB adapters</summary>
					{(
						[
							["Arm", m.arm],
							["Wheels", m.wheels],
						] as const
					).map(([name, rows]) => (
						<div key={name} className={css.checks}>
							<small>{name.toUpperCase()} / LAST CHECK</small>
							{rows.map((row) => (
								<div key={row.name}>
									<span>
										{row.id} · {labels[row.name]}
									</span>
									<span>
										{row.last === "sampling"
											? "Checking"
											: row.last === "unchecked"
												? "Not tested"
												: row.last === "incomplete"
													? "Check failed"
													: row.last === "checked"
														? "Checked"
														: "Unknown"}
										{row.at && ` · ${new Date(row.at * 1000).toLocaleDateString()}`}
									</span>
								</div>
							))}
						</div>
					))}
					<p>Expected numbers on two separate boards. Saved checks are not live readings or calibration.</p>
				</details>
			)}
		</section>
	);
}
