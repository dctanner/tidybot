import frontPlacement from "./book-front.webp?url";
import raisedPlacement from "./book-raised.webp?url";
import { ArmLeads, Boards, type PowerStep, TopUSB } from "./motors.tsx";
import css from "./studio.module.css";

const names = {
	cables: "USB cables",
	arm: "Arm",
	front: "Front camera",
	wrist: "Hand camera",
	powered: "Powered checks",
	qualification: "Qualification",
};
type Part = keyof typeof names;
export type Calibration = {
	top_detached?: boolean;
	step:
		| PowerStep
		| "top_check"
		| "top_remove"
		| "top_unplugged"
		| "top_restore"
		| "top_reconnected"
		| "cold_check"
		| "confirm_out"
		| "confirm_back"
		| "usb_check"
		| "usb_remove"
		| "usb_restore"
		| "stand"
		| "remove"
		| "restore"
		| "idle"
		| "safety"
		| "pose"
		| "paused"
		| "paper"
		| "scanning"
		| "error";
	parts: Record<
		Part,
		| "verified"
		| "reviewed"
		| "paired"
		| "missing"
		| "changed"
		| "recheck"
		| "offline"
		| "pending"
		| "measured"
		| "visual"
		| "aligned"
		| "fitted"
	>;
	part: Part | null;
	stand?: {
		stage: "electrical" | "ranges" | "arm" | "left" | "right" | "hold" | "sampling" | "review" | "reviewed";
		ranges?: string[];
		verified: ("ranges" | "arm" | "left" | "right")[];
		prompt: string;
	} | null;
	needs: Part[];
	book_retry?: boolean;
	seen?: number[];
	dots?: number[][];
	count: number;
	total: number;
	hint: string;
	prompt: string;
	paused: boolean;
};

export function order(guide?: Calibration) {
	return guide?.part === "wrist" ? (["wrist", "front"] as const) : (["front", "wrist"] as const);
}

export function Aim({ dots = [] }: { dots?: number[][] }) {
	return (
		<svg className={css.aim} viewBox="0 0 640 480" role="img" aria-label="Codes seen on the left and right pages">
			{dots.map(([side, x, y]) => (
				<circle
					key={`${side}-${x}-${y}`}
					cx={x}
					cy={y}
					r="3.4"
					fill={side === 0 ? "#7cdec7" : "#ffce79"}
					stroke="#12212a"
				/>
			))}
		</svg>
	);
}

// Projected points on the two fixed Blender views in tools/render_book.py.
function Placement({ retry }: { retry: boolean }) {
	return (
		<div className={css.placement}>
			<img
				width="1360"
				height="1080"
				src={retry ? raisedPlacement : frontPlacement}
				alt={
					retry
						? "3D view: folded target 150 mm higher and 150 mm to the robot’s left, turned toward the hand camera."
						: "3D view: TidyBot facing the inside of the uncut A4 sheet. The upright 90° fold is 600 mm ahead of the shoulder."
				}
			/>
			<svg viewBox="0 0 730 580" aria-hidden="true" fill="none" strokeLinecap="round" strokeLinejoin="round">
				{retry ? (
					<>
						<path
							d="M495 252L490 355 M482 263L495 252L507 266 M478 340L490 355L503 342"
							stroke="#ffda89"
							strokeWidth="5"
						/>
						<rect x="314" y="292" width="161" height="53" rx="13" fill="#101e2c" />
						<text x="395" y="329" textAnchor="middle" fontSize="31" fontWeight="700" fill="#ffda89">
							150 mm
						</text>
					</>
				) : (
					<>
						<path
							d="M187 353 L199 459 L296 527 M529 239L620 278"
							stroke="#182c3a"
							strokeWidth="5"
							strokeDasharray="8 10"
						/>
						<path
							d="M296 527L620 278 M320 526L296 527L304 505 M597 279L620 278L613 300"
							stroke="#ffda89"
							strokeWidth="5"
						/>
						<path d="M543 99L543 74 M187 353L108 300" stroke="#10202e" strokeWidth="5" />
						<circle cx="187" cy="353" r="10" fill="#ffda89" stroke="#10202e" strokeWidth="5" />
						<circle cx="543" cy="99" r="8" fill="#7cdec7" stroke="#10202e" strokeWidth="4" />
						<g fill="#10202e">
							<rect x="15" y="254" width="164" height="52" rx="13" />
							<rect x="468" y="25" width="150" height="52" rx="13" />
							<rect x="378" y="375" width="170" height="56" rx="13" />
						</g>
						<g fontSize="29" textAnchor="middle" fontWeight="600" fill="#fff">
							<text x="97" y="290">
								Shoulder
							</text>
							<text x="543" y="61" fill="#7cdec7">
								90° fold
							</text>
							<text x="463" y="415" fontSize="34" fontWeight="700" fill="#ffda89">
								600 mm
							</text>
						</g>
					</>
				)}
			</svg>
		</div>
	);
}

function Book({ retry }: { retry: boolean }) {
	return (
		<>
			<Placement retry={retry} />
			<details>
				<summary>See measurements from above</summary>
				<svg
					className={css.arm}
					viewBox="0 0 360 224"
					role="img"
					aria-label="Top view: book open toward the robot at 90 degrees. Measure 600 mm from the shoulder pivot line to the spine."
				>
					<g stroke="#577281" fill="none" strokeWidth="1.5" strokeDasharray="4 4">
						<path d="M157 33H326 M157 179H326 M157 33V179" />
					</g>
					<g stroke="#bdd5de" fill="none" strokeWidth="1.5">
						<path d="M314 33V179 M308 41L314 33L320 41 M308 171L314 179L320 171" />
					</g>
					<g transform={retry ? "translate(-44,0)" : ""}>
						<g transform={retry ? "rotate(-30 157 33)" : undefined}>
							<path stroke="#7cdec7" strokeWidth="7" d="M102 88L157 33" />
							<path stroke="#ffce79" strokeWidth="7" d="M157 33L212 88" />
							<path stroke="white" strokeWidth="1.5" d="M145 45L157 57L169 45" fill="none" />
							<circle cx="157" cy="33" r="4" fill="white" />
						</g>
						<g fontSize="13" textAnchor="middle" fontWeight="600">
							<text x="157" y="20" fill="#dceaf0">
								Spine
							</text>
							<text x={retry ? 179 : 157} y="80" fill="white">
								90°
							</text>
							<text x={retry ? 95 : 82} y="63" fill="#7cdec7">
								1 · Left
							</text>
							<text x={retry ? 248 : 229} y="63" fill="#ffce79">
								2 · Right
							</text>
						</g>
					</g>
					<rect x="110" y="152" width="94" height="57" rx="12" fill="#263e4b" stroke="#688697" />
					<path d="M157 146V115M148 124L157 115L166 124" stroke="#b0d2e6" strokeWidth="2" fill="none" />
					<circle cx="157" cy="179" r="7" fill="#ffce79" />
					<path stroke="#ffce79" d="M91 179H157" />
					<rect x="266" y="94" width="88" height="24" fill="#101820" />
					<g fill="#eff5f7" fontSize="14" fontWeight="600">
						<text x="15" y="184">
							Shoulder
						</text>
						<text x="278" y="111">
							600 mm
						</text>
						<text x="157" y="201" textAnchor="middle">
							Robot
						</text>
						<text x="15" y="135" fontSize="12" fill="#8ca9b9">
							TOP VIEW
						</text>
					</g>
				</svg>
			</details>
			{retry ? (
				<p>
					Keep the fold 600 mm ahead of the shoulder. Move the sheet 150 mm to the robot’s left and stand it on a
					stable 150 mm riser. Turn the opening toward the hand camera.
				</p>
			) : (
				<ol className={css.leadSteps}>
					<li>
						Print one landscape A4 sheet at 100%. The bar should measure 99.5–100.5 mm.{" "}
						<strong>No cutting.</strong>
					</li>
					<li>Fold once along the centre line. Open it to 90° with the codes on the inside.</li>
					<li>
						Stand it on the same surface, opening toward the robot. Centre the fold 600 mm straight ahead of the
						shoulder, not the bumper.
					</li>
				</ol>
			)}
			<p>Keep the robot and sheet still. If you can’t stay outside the arm’s reach, pause.</p>
		</>
	);
}

function ArmReference() {
	return (
		<>
			<svg
				viewBox="0 0 400 245"
				className={css.arm}
				role="img"
				aria-label="Side view: upper arm nearly upright, elbow at a right angle, wrist straight and open fingers one above the other. Reference only."
			>
				<path d="M16 222H384" stroke="#40535d" strokeWidth="2" />
				<g stroke="#db9c45" strokeWidth="2" fill="#f1bd68">
					<rect x="34" y="171" width="130" height="44" rx="10" />
					<rect x="58" y="153" width="50" height="35" rx="5" />
				</g>
				<g fill="#223542" stroke="#8197a4" strokeWidth="2">
					<circle cx="60" cy="195" r="27" />
					<circle cx="60" cy="195" r="12" />
					<rect x="122" y="147" width="42" height="23" rx="5" />
					<path d="M154 152 H165 V164 H154Z" fill="#7cdec7" />
				</g>
				<g transform="rotate(10 82 160)">
					<path
						d="M82 160 V43 H285"
						fill="none"
						stroke="#a1b3bd"
						strokeWidth="32"
						strokeLinejoin="round"
						strokeLinecap="round"
					/>
					<path
						d="M82 160 V43 H285"
						fill="none"
						stroke="#e1e7e8"
						strokeWidth="25"
						strokeLinejoin="round"
						strokeLinecap="round"
					/>
					<g fill="#ced9dc" stroke="#859daa" strokeWidth="2">
						<rect x="191" y="23" width="26" height="40" rx="4" />
						<rect x="275" y="20" width="32" height="48" rx="7" />
						<path d="M301 19 H330 L366 34 H351 L324 31 H301Z M301 67 H330 L366 52 H351 L324 55 H301Z" />
					</g>
					{[
						[82, 160],
						[82, 43],
						[231, 43],
						[305, 25],
					].map(([x, y]) => (
						<g key={`${x}-${y}`} fill="#293e49" stroke="#92a9b6" strokeWidth="2">
							<circle cx={x} cy={y} r="11" />
							<circle cx={x} cy={y} r="4" fill="#bcd0d8" />
						</g>
					))}
					<path d="M100 82 H121 V61" fill="none" stroke="#ffce79" strokeWidth="3" />
					<path d="M138 43 H261" stroke="#2f766b" strokeWidth="2" strokeDasharray="5 4" />
				</g>
				<g fontSize="15" fontWeight="600" fill="#b8d0dc">
					<text x="17" y="27">
						Elbow
					</text>
					<path d="M65 25 L81 32" stroke="#b8d0dc" />
					<text x="172" y="25">
						Straight wrist
					</text>
					<text x="143" y="109" fill="#ffce79" fontSize="22">
						≈ 90°
					</text>
					<text x="278" y="145">
						Open fingers
					</text>
					<text x="202" y="198" fill="#7cdec7">
						Front of robot →
					</text>
				</g>
			</svg>
			<p>Compare the shape only. The right angle is at the elbow, not a setting for all five motors.</p>
		</>
	);
}

function Stand({ stand, paused }: { stand: NonNullable<Calibration["stand"]>; paused: boolean }) {
	const headings = {
		electrical: "Review the electrical supply and stand",
		arm: "Verify the arm",
		ranges: "Record joint ranges",
		left: "Verify the left wheel",
		right: "Verify the right wheel",
		hold: "Checks on hold",
		sampling: "Stand check in progress",
		review: "Review qualification reports",
		reviewed: "Qualification recorded",
	};
	return (
		<div aria-live="polite">
			<small>TEST STAND · TRAINED OPERATORS ONLY</small>
			<h2>{paused ? "Guide paused" : headings[stand.stage]}</h2>
			<p>{stand.prompt}</p>
			<div className={css.checks}>
				{(
					[
						["arm", "Five arm motors"],
						["ranges", "Joint ranges"],
						["left", "Left wheel"],
						["right", "Right wheel"],
					] as const
				).map(([key, name]) => (
					<div key={key}>
						<span>{name}</span>
						<span>
							{stand.verified.includes(key)
								? key === "ranges"
									? "Recorded"
									: "Verified"
								: stand.stage === key
									? "Next"
									: key === "ranges" && stand.ranges
										? "In progress"
										: "Pending"}
						</span>
					</div>
				))}
			</div>
			{(stand.stage === "ranges" || stand.ranges) && (
				<>
					<p>
						Each joint needs a middle reading and travel in both directions. The stand checks the endpoints
						separately. No motor settings are written.
					</p>
					<div className={css.checks}>
						{Object.entries({
							shoulder_lift: "Shoulder",
							elbow_flex: "Elbow",
							wrist_flex: "Wrist bend",
							wrist_roll: "Wrist roll",
							gripper: "Gripper",
						}).map(([id, name]) => (
							<div key={id}>
								<span>{name}</span>
								<span>{stand.ranges?.includes(id) ? "Both directions" : "Waiting"}</span>
							</div>
						))}
					</div>
				</>
			)}
			{stand.stage === "review" && (
				<ul>
					<li>Arm directions, zero points, safe travel and finger opening</li>
					<li>Wheel directions, distance, braking and stability</li>
					<li>Emergency cutoff and automatic stop if control is lost</li>
				</ul>
			)}
			<p>
				{paused
					? "Pausing the guide does not cut power. Return to chat to resume."
					: "Studio will update as the checks finish. A chat reply cannot pass this step."}
			</p>
			<strong>Keep clear of the robot. Never rely on chat to stop a motor.</strong>
		</div>
	);
}

const titles = {
	top_check: "Find the top board’s USB-C cable",
	top_remove: "Unplug just the top USB-C cable",
	top_unplugged: "One board detected · leave the cable out",
	top_restore: "Reconnect the top USB-C cable",
	top_reconnected: "Both boards detected",

	cold_check: "Find the two arm board leads",
	power_out: "First restart · disconnect both leads",
	power_back: "Second restart · put both leads back",
	confirm_out: "One board detected",
	confirm_back: "Both boards detected",

	usb_check: "Check the USB connection first",
	usb_remove: "Identify the arm USB cable",
	usb_restore: "Reconnect the arm USB cable",
	remove: "Identify the arm cable",
	restore: "Reconnect the arm cable",
	pose: "Check the L-shaped pose",
	paused: "Guide paused",
	safety: "Before we start",
	paper: "Place the folded target",
	scanning: "Checking the codes",
};
const pdf =
	"https://raw.githubusercontent.com/dctanner/tidybot/main/software/models/astra_amp/calibration/TidyBot-book-A4.pdf";

export function Guide({ guide: g, locked }: { guide: Calibration; locked: boolean }) {
	if (g.step === "error" || locked)
		return (
			<section className={css.guide}>
				<small>CALIBRATION UNAVAILABLE</small>
				<p>
					{locked
						? "Finish any robot tests before setup."
						: "The saved record could not be read. Ask in TidyBot Robot before continuing."}
				</p>
			</section>
		);
	const idle = g.step === "idle";
	const scan = g.step === "scanning";
	const changed = g.needs.find(
		(part) => part !== "cables" && (g.parts[part] === "changed" || g.parts[part] === "recheck"),
	);
	const cables = g.part === "cables";

	const wiringIssue = g.parts.cables === "recheck";
	const offline = order(g).find((part) => g.parts[part] === "offline");
	return (
		<section className={css.guide} aria-label="Calibration guide">
			<small>FIRST USE / {g.part ? names[g.part].toUpperCase() : "CALIBRATION"}</small>
			<div className={css.steps}>
				{(["cables", "arm", "front", "wrist", "powered", "qualification"] as const).map((p) => (
					<span key={p} aria-current={g.part === p ? "step" : undefined}>
						{names[p]}
						<b>{g.parts[p]}</b>
					</span>
				))}
			</div>
			{g.step === "stand" ? (
				g.stand && <Stand stand={g.stand} paused={g.paused} />
			) : g.step === "idle" ? (
				<>
					{g.hint && <output className={css.hint}>{g.hint}</output>}
					{wiringIssue ? (
						<>
							<h2>Check the USB cables</h2>
							<p>The saved controllers could not be verified. Ask TidyBot Robot to check the connections.</p>
						</>
					) : changed ? (
						<>
							<h2>{g.parts[changed] === "changed" ? "Camera changed" : "Check this camera"}</h2>
							<p>Ask to redo just the {names[changed].toLowerCase()}.</p>
						</>
					) : offline ? (
						<>
							<h2>Camera offline</h2>
							<p>Check the {names[offline].toLowerCase()} connection before continuing.</p>
						</>
					) : g.stand?.stage === "reviewed" ? (
						<>
							<h2>Qualification review recorded</h2>
							<p>{g.stand.prompt}</p>
						</>
					) : (
						<>
							<h2>Let’s set up TidyBot</h2>
							<p>
								Open TidyBot Robot and say “Guide me through calibration”. We’ll check the cables, arm and
								cameras together. You’ll see the required stand checks and review next.
							</p>
						</>
					)}
				</>
			) : (
				<>
					<h2>
						{g.paused
							? "Guide paused"
							: cables && g.step === "safety"
								? wiringIssue
									? "Check the USB cables"
									: "Let’s get the robot settled"
								: g.step === "top_check" && g.top_detached
									? "USB-C cable still out"
									: titles[g.step]}
					</h2>
					{cables && !wiringIssue && !g.paused && (
						<>
							{g.step === "safety" ? (
								<p>Leave the cables as they are until the guide asks.</p>
							) : g.step.startsWith("top_") ? (
								<>
									<TopUSB
										unplugged={g.top_detached ?? (g.step === "top_unplugged" || g.step === "top_restore")}
									/>
									<output className={css.hint}>
										No reboot. Leave both power leads and the middle board connected.
									</output>
									{g.step === "top_check" && !g.top_detached && (
										<p>
											Trace the cable from the top board to the Pi without unplugging it. The USB-C cable
											that powers the Pi from the UPS is different.
										</p>
									)}
								</>
							) : ["cold_check", "power_out", "power_back", "confirm_out", "confirm_back"].includes(g.step) ? (
								<>
									{g.step === "cold_check" && (
										<p>
											We’ll turn everything off before changing any leads. There are two restarts, and I’ll
											remember your place. If you’re unsure how to cut all power or restart safely, stop here
											and get help.
										</p>
									)}
									{(g.step === "power_out" || g.step === "power_back") && (
										<output className={css.hint}>
											All power off first. A dark screen or lost connection isn’t enough.
										</output>
									)}
									<ArmLeads />
									{(g.step === "confirm_out" || g.step === "confirm_back") && (
										<p>
											The Pi can see USB cables, but it can’t see the separate power lead. Leave everything
											as it is for now.
										</p>
									)}
								</>
							) : (
								<Boards
									stage={
										g.step === "remove" ||
										g.step === "restore" ||
										g.step === "usb_remove" ||
										g.step === "usb_restore"
											? g.step
											: "identify"
									}
								/>
							)}
							{(g.step === "usb_remove" || g.step === "usb_restore") && (
								<output className={css.hint}>
									USB only · No reboot. Leave both board supplies, the UPS cable and all motor leads untouched.
								</output>
							)}
						</>
					)}
					{g.step === "pose" && <ArmReference />}
					{g.step === "paper" && <Book retry={!!g.book_retry} />}
					{scan && (
						<div aria-live="polite">
							<progress value={g.count} max={g.total} />
							<strong>
								{g.count} / {g.total} automatic frames · Left {g.seen?.[0] ?? 0} · Right {g.seen?.[1] ?? 0}
							</strong>
						</div>
					)}
					{g.hint && <output className={css.hint}>{g.hint}</output>}
					{g.step === "power_out" || g.step === "power_back" ? (
						<ol className={css.leadSteps}>
							{g.prompt.split(/(?<=\.) /).map((line) => (
								<li key={line}>{line}</li>
							))}
						</ol>
					) : g.step === "paper" ? null : (
						<p>{g.prompt}</p>
					)}
					{scan ? (
						<p>No need to move the sheet. I’ll check the codes on both sides. Say “pause” in chat anytime.</p>
					) : (
						<strong>
							{g.step === "paper"
								? "Tell TidyBot Robot when you’re ready to scan."
								: "Reply in TidyBot Robot · say “pause” anytime."}
						</strong>
					)}
				</>
			)}
			{(g.step === "paper" || (idle && (g.needs.includes("front") || g.needs.includes("wrist")))) && (
				<a href={pdf} target="_blank" rel="noreferrer">
					Open one-sheet A4 target ↗
				</a>
			)}
			<footer>
				{idle || g.step === "stand" || g.step === "paused"
					? "Setup does not authorise motion."
					: g.step === "pose"
						? "Stay clear. If it doesn’t match, pause rather than moving the arm."
						: cables
							? "Keep the arm supported and motor power physically cut off. Stop if you see a power warning."
							: "Keep yourself and the sheet outside the robot’s reach. Stop if you see a power warning."}
			</footer>
		</section>
	);
}
