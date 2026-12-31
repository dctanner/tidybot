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

export type PowerStep = "power_out" | "power_back";

export function TopUSB({ unplugged }: { unplugged: boolean }) {
	const plugX = unplugged ? 210 : 168;
	return (
		<svg
			viewBox="0 0 340 220"
			role="img"
			aria-label="Top wheel board USB-C data cable to Pi. Leave the middle arm board, both power leads and Pi power connected."
			className={css.arm}
		>
			<g strokeWidth="2" stroke="#607888" fill="#213744">
				<rect x="12" y="15" width="156" height="50" rx="7" stroke="#ffce79" />
				<rect x="12" y="84" width="156" height="42" rx="7" />
				<rect x="12" y="147" width="156" height="32" rx="7" />
			</g>
			<g fill="none" strokeWidth="3">
				<path stroke="#ffce79" d={`M${plugX} 48 H315 V166 H168`} />
				<path stroke="#77949f" d="M168 112 H202 V154 H168" />
				<path stroke="#91b9ff" d="M90 179 V201 H110" />
			</g>
			<circle cx="168" cy="48" r="10" fill="#101820" stroke="#ffce79" strokeWidth="2" />
			<rect x="162" y="45" width="12" height="6" rx="3" fill="#ffce79" />
			<g transform={`translate(${plugX} 48)`}>
				{unplugged && <rect x="-10" y="-4" width="11" height="8" rx="2" fill="#dee7ed" />}
				<rect x="0" y="-8" width="21" height="16" rx="3" fill="#ffce79" />
			</g>
			<g fontSize="13" fontWeight="600" fill="#eff5f7">
				<text x="24" y="36">
					Wheels · top
				</text>
				<text x="24" y="54" fill="#ffce79">
					USB-C socket →
				</text>
				<text x="191" y="31" fill="#ffce79">
					Data cable to Pi
				</text>
				<text x="24" y="110">
					Arm · middle
				</text>
				<text x="181" y="100" fill="#b8d0dc">
					Leave connected
				</text>
				<text x="24" y="168">
					Raspberry Pi
				</text>
				<text x="117" y="206" fill="#91b9ff">
					UPS → Pi power · leave in
				</text>
			</g>
		</svg>
	);
}

export function ArmLeads() {
	return (
		<svg
			viewBox="0 0 340 218"
			role="img"
			aria-label="Lower arm board: 1 USB cable to the Pi, 2 separate power lead. The UPS cable goes to the Pi, not the arm board."
			className={css.arm}
		>
			<g strokeWidth="2" stroke="#607888" fill="#213744">
				<rect x="12" y="10" width="150" height="32" rx="6" />
				<rect x="12" y="65" width="150" height="54" rx="6" stroke="#ffce79" />
				<rect x="12" y="143" width="150" height="28" rx="6" />
				<rect x="12" y="186" width="150" height="24" rx="6" />
			</g>
			<g fill="none" strokeWidth="3.5">
				<path stroke="#ffce79" d="M162 78 H318 V156 H162" />
				<path stroke="#ffce79" strokeDasharray="6 3" d="M162 106 H208" />
				<path stroke="#91b9ff" d="M86 186 V171" />
			</g>
			<g fill="#ffce79">
				<rect x="162" y="149" width="12" height="14" rx="2" />
				<rect x="162" y="99" width="12" height="14" rx="2" />
			</g>
			<g fontSize="13" fontWeight="600" fill="#eff5f7">
				<text x="23" y="31">
					Wheels · upper
				</text>
				<text x="179" y="31" fill="#a7c6d4">
					Leave leads in place
				</text>
				<text x="23" y="87">
					Arm · lower
				</text>
				<text x="23" y="105" fill="#ffce79">
					Find these two →
				</text>
				<text x="188" y="69" fill="#ffce79">
					1 · USB to Pi
				</text>
				<text x="214" y="111" fill="#ffce79">
					2 · Power in
				</text>
				<text x="23" y="162">
					Raspberry Pi
				</text>
				<text x="23" y="203" fill="#91b9ff">
					UPS · 5 V out
				</text>
				<text x="177" y="203" fill="#91b9ff">
					Pi power · not arm
				</text>
			</g>
		</svg>
	);
}

export function OfflineLeads({ step }: { step: PowerStep }) {
	return (
		<>
			<h2>Waiting for the Pi to reconnect</h2>
			<p>Your place is saved. A lost connection doesn’t mean power is off.</p>
			<strong>
				If the Pi stopped unexpectedly or you saw a power warning, leave the cables alone and get help.
			</strong>
			<ArmLeads />
			<p>Only after a normal shutdown and with all power disconnected, including the UPS output and any charger:</p>
			<p>
				{step === "power_out"
					? "Unplug the arm board’s USB cable at the Pi and its power lead at the board. Keep the loose power plug insulated. Leave both wheel board leads in place."
					: "Put the arm board’s power lead and USB cable back in their original sockets. Leave both wheel board leads in place."}
			</p>
			<p>
				Keep power disconnected from the motors. If you’re unsure how to isolate power or restart safely, stop here.
				Come back to chat when the Pi is online.
			</p>
		</>
	);
}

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
export function MotorCard({ motors: m, locked }: { motors: Motors; locked: boolean }) {
	const cable = m.step === "remove" || m.step === "restore";
	return (
		<section aria-label="Motor setup">
			<small>MOTOR SETUP · NO MOVEMENT CONTROLS</small>
			<h2>{cable ? "Identify the arm cable" : "Arm & wheels"}</h2>
			{cable && !locked && <Boards stage={m.step === "remove" ? "remove" : "restore"} />}
			<p>{locked ? "Finish the active test before setup." : m.prompt}</p>
			<MotorHistory motors={m} expanded={cable} />
		</section>
	);
}

export function MotorHistory({ motors: m, expanded = false }: { motors: Motors; expanded?: boolean }) {
	if (!m.arm || !m.wheels) return null;
	return (
		<details open={expanded ? true : undefined}>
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
	);
}
