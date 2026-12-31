import { useEffect, useState } from "react";
import frontPlacement from "./book-front.webp?url";
import session from "./camera-session.webp?url";
import { ArmLeads, Boards, MotorHistory, type Motors, type PowerStep, TopUSB } from "./motors.tsx";
import css from "./studio.module.css";

const names = {
	cables: "USB cables",
	arm: "Arm reference",
	front: "Front camera",
	wrist: "Hand camera",
	powered: "Powered checks",
	qualification: "Qualification",
};
type Part = keyof typeof names;
const stages = { robot: "Robot checks", motors: "Arm and wheels", cameras: "Cameras" };
export type Calibration = {
	stage: keyof typeof stages;
	preflight?: { power_clear: boolean; previews: string[] };
	alignment?: { tags: number; withheld: number; check_px: number } | null;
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
		| "wrist_wait"
		| "stand"
		| "remove"
		| "restore"
		| "preflight"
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
		target?: "arm" | "ranges" | "left" | "right" | null;
		verified: ("ranges" | "arm" | "left" | "right")[];
		prompt: string;
	} | null;
	needs: Part[];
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

// Projected points on the fixed Blender view in tools/render_book.py.
function Placement() {
	return (
		<div className={css.placement}>
			<img
				width="1360"
				height="1080"
				src={frontPlacement}
				alt="3D view: TidyBot facing the inside of the uncut A4 sheet. The upright 90° fold is 600 mm ahead of the shoulder."
			/>
			<svg viewBox="0 0 730 580" aria-hidden="true" fill="none" strokeLinecap="round" strokeLinejoin="round">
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
			</svg>
		</div>
	);
}

function Book() {
	return (
		<>
			<Placement />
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
					<g>
						<g>
							<path stroke="#7cdec7" strokeWidth="7" d="M102 88L157 33" />
							<path stroke="#ffce79" strokeWidth="7" d="M157 33L212 88" />
							<path stroke="white" strokeWidth="1.5" d="M145 45L157 57L169 45" fill="none" />
							<circle cx="157" cy="33" r="4" fill="white" />
						</g>
						<g fontSize="13" textAnchor="middle" fontWeight="600">
							<text x="157" y="20" fill="#dceaf0">
								Spine
							</text>
							<text x="157" y="80" fill="white">
								90°
							</text>
							<text x="82" y="63" fill="#7cdec7">
								1 · Left
							</text>
							<text x="229" y="63" fill="#ffce79">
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
			<ol className={css.leadSteps}>
				<li>
					Print one landscape A4 sheet at 100%. The bar should measure 99.5–100.5 mm. <strong>No cutting.</strong>
				</li>
				<li>Fold once along the centre line. Open it to 90° with the codes on the inside.</li>
				<li>
					Stand it on the same surface, opening toward the robot. Centre the fold 600 mm straight ahead of the
					shoulder, not the bumper.
				</li>
			</ol>
			<p>
				Keep the sheet still. Don’t move the arm or aim the hand camera. Only the front check can run on this robot
				today.
			</p>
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

const joints = {
	shoulder_lift: "Shoulder",
	elbow_flex: "Elbow",
	wrist_flex: "Wrist bend",
	wrist_roll: "Wrist roll",
	gripper: "Gripper",
};

function StandPreparation() {
	const [open, setOpen] = useState(false);
	return (
		<>
			<p>
				<strong>No stand, or not sure?</strong> Say “pause” in TidyBot Robot. A table alone won’t hold the robot in
				place. Don’t lift it or try to hold the arm yourself.
			</p>
			<details className={css.guideDetails} onToggle={(e) => setOpen(e.currentTarget.open)}>
				<summary>I have a stand. What do I check next?</summary>
				{open && (
					<>
						<ol className={css.leadSteps}>
							<li>
								Locate the separate emergency cutoff for the motors without touching it. Pausing chat doesn’t
								cut power.
							</li>
							<li>
								Find the approved test reports for this robot’s power supply and stand. They must cover the
								wiring, current limits, restraints and emergency cutoff.
							</li>
							<li>
								Find the approved procedure for measuring joint travel with the arm supported and motor torque
								off. It must include the middle and both limits for each joint.
							</li>
						</ol>
						<p>
							If you’re missing any of these, pause here. Get the setup independently tested before continuing. A
							clear Pi power indicator doesn’t replace those tests.
						</p>
						<p>
							If you’re qualified to review these records, use the local stand procedure on the Pi with motor
							power isolated. Record the report references there, not in chat. Studio will show the arm check
							once they’re saved.
						</p>
						<a
							href="https://github.com/dctanner/tidybot/blob/main/software/robot/README.md#local-stand-procedure"
							target="_blank"
							rel="noreferrer"
						>
							Read the local stand procedure ↗
						</a>
					</>
				)}
			</details>
		</>
	);
}

function Stand({ stand, paused }: { stand: NonNullable<Calibration["stand"]>; paused: boolean }) {
	const headings = {
		electrical: "Check how the robot is supported",
		arm: "Check all five arm motors",
		ranges: "Compare the joint limits",
		left: "Check the left wheel",
		right: "Check the right wheel",
		hold: "Checks on hold",
		sampling: "Stand check in progress",
		review: "Review your test results",
		reviewed: "Review saved",
	};
	const { stage, verified, ranges, target } = stand;
	function reading(key: "arm" | "ranges" | "left" | "right") {
		if (target === key && stage === "hold") return "On hold";
		if (target === key && stage === "sampling") return "Checking";
		return stage === key ? "Next" : "Pending";
	}
	function joint(id: string) {
		if (verified.includes("ranges")) return "Range recorded";
		if (!verified.includes("arm")) return reading("arm");
		if (ranges) return ranges.includes(id) ? "Both directions" : "Waiting";
		return target === "ranges" && stage === "hold" ? "Range on hold" : "Responded";
	}
	return (
		<div aria-live="polite">
			<h2>{paused ? "Guide paused" : headings[stage]}</h2>
			{(!paused || stage === "hold" || stage === "sampling") && <p>{stand.prompt}</p>}
			{!paused && stage === "electrical" && <StandPreparation />}
			{!paused && ["arm", "ranges", "left", "right"].includes(stage) && (
				<p>
					Continue at the Pi only if you’re trained for this test and have the approved setup. Otherwise, say
					“pause” in chat. Keep your hands clear of the arm and wheels.
				</p>
			)}
			<div className={css.checks}>
				{Object.entries(joints).map(([id, name]) => (
					<div key={id}>
						<span>{name}</span>
						<span>{joint(id)}</span>
					</div>
				))}
				{(["left", "right"] as const).map((side) => (
					<div key={side}>
						<span>{side === "left" ? "Left wheel" : "Right wheel"}</span>
						<span>{verified.includes(side) ? "Verified" : reading(side)}</span>
					</div>
				))}
			</div>
			{paused && <p>Pausing the guide does not cut power. Say “continue” in TidyBot Robot to resume.</p>}
			{(stage === "sampling" || stage === "hold") && (
				<strong>Keep clear. Never rely on chat to stop a motor.</strong>
			)}
		</div>
	);
}

// Local playback of settled MuJoCo captures. No Pi status, commands or writes.
function Replay() {
	const [frame, setFrame] = useState(0);
	const [playing, setPlaying] = useState(false);
	useEffect(() => {
		if (!playing) return;
		if (frame === 11) {
			setPlaying(false);
			return;
		}
		const t = window.setTimeout(() => setFrame(frame + 1), 850);
		return () => window.clearTimeout(t);
	}, [playing, frame]);
	return (
		<div className={css.replay}>
			<small>SIMULATION · NOT YOUR ROBOT</small>
			<p>One fixed sheet. The simulated arm collects ten views, then checks the fit with two new views.</p>
			<div className={css.views}>
				{["Arm", "Front camera", "Hand camera"].map((label, column) => (
					<div key={label}>
						<div
							role="img"
							aria-label={`Simulated ${label} · view ${frame + 1}`}
							style={{
								backgroundImage: `url(${session})`,
								backgroundPosition: `${column * 50}% ${(frame / 11) * 100}%`,
							}}
						/>
						{label}
					</div>
				))}
			</div>
			<strong>
				View {frame + 1} of 12 · {frame < 10 ? "Collecting views" : "Checking alignment"}
			</strong>
			<input
				aria-label="Simulation view"
				type="range"
				min="1"
				max="12"
				value={frame + 1}
				onChange={(e) => {
					setPlaying(false);
					setFrame(+e.currentTarget.value - 1);
				}}
			/>
			<button
				type="button"
				onClick={() => {
					if (frame === 11) setFrame(0);
					setPlaying(!playing);
				}}
			>
				{playing ? "Pause replay" : "Play simulation"}
			</button>
			{frame === 11 && (
				<p>Simulated check error (95th percentile): front 0.87 px · hand 1.17 px. No physical results are saved.</p>
			)}
		</div>
	);
}

function Details({ guide: g, motors }: { guide: Calibration; motors?: Motors }) {
	const [showReplay, setReplay] = useState(false);
	return (
		<details
			className={css.guideDetails}
			onToggle={(e) => {
				if (!e.currentTarget.open) setReplay(false);
			}}
		>
			<summary>View details</summary>
			<div className={css.checks}>
				{g.preflight && (
					<>
						<div>
							<span>Pi power flags</span>
							<span>{g.preflight.power_clear ? "No warning" : "Warning or unavailable"}</span>
						</div>
						<div>
							<span>Live previews</span>
							<span>{g.preflight.previews.length} / 2</span>
						</div>
					</>
				)}
				{(["cables", "arm", "powered", "qualification", "front", "wrist"] as const).map((p) => (
					<div key={p}>
						<span>{names[p]}</span>
						<span>{g.parts[p]}</span>
					</div>
				))}
			</div>
			{g.alignment && (
				<p>
					Front alignment: {g.alignment.tags} codes · {g.alignment.withheld} held back for validation ·{" "}
					{g.alignment.check_px.toFixed(2)} px check error.
				</p>
			)}
			<p>
				The visual reference isn’t a motor reading. Each joint needs a middle reading and both travel limits. The
				review covers the arm, wheels and emergency stops. No motor settings are written.
			</p>
			{motors && <MotorHistory motors={motors} />}
			<p>The robot must move its own arm to calibrate the hand camera. That’s only available in simulation.</p>
			<details open={showReplay} onToggle={(e) => setReplay(e.currentTarget.open)}>
				<summary>Preview the simulated camera session</summary>
				{showReplay && <Replay />}
			</details>
		</details>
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
	paper: "Place the folded sheet once",
	wrist_wait: "Hand camera on hold",
	scanning: "Checking the front camera",
};
const pdf =
	"https://raw.githubusercontent.com/dctanner/tidybot/main/software/models/astra_amp/calibration/TidyBot-book-A4.pdf";

export function Guide({ guide: g, locked, motors }: { guide: Calibration; locked: boolean; motors?: Motors }) {
	if (g.step === "error" || !g.stage || locked)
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
	const keys = Object.keys(stages) as (keyof typeof stages)[];
	const index = keys.indexOf(g.stage);
	const cables = g.part === "cables";

	const wiringIssue = g.parts.cables === "recheck";

	return (
		<section className={css.guide} aria-label="Calibration guide">
			<small>CALIBRATION · {index + 1} OF 3</small>
			<ol className={css.steps} aria-label="Calibration stages">
				{keys.map((p, i) => (
					<li key={p} aria-current={p === g.stage ? "step" : undefined} data-done={i < index}>
						{stages[p]}
						<b>
							{i < index
								? "✓ Done"
								: i > index
									? "Pending"
									: g.paused
										? "Paused"
										: g.step === "wrist_wait" || g.step === "preflight" || g.stand?.stage === "hold"
											? "On hold"
											: "Current"}
						</b>
					</li>
				))}
			</ol>
			{g.step === "stand" ? (
				g.stand && <Stand stand={g.stand} paused={g.paused} />
			) : g.step === "preflight" ? (
				<>
					<h2>Robot checks on hold</h2>
					<p role="alert">{g.prompt}</p>
				</>
			) : g.step === "idle" ? (
				<>
					<h2>Let’s set up TidyBot</h2>
					<p>Open TidyBot Robot and say “Guide me through calibration”. I’ll pick up from your saved checks.</p>
					<p>{g.prompt}</p>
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
					{g.step === "paper" && <Book />}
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
					{g.step === "wrist_wait" ? (
						<strong>Do not position the arm by hand. No scan or movement will start.</strong>
					) : scan ? (
						<p>No need to move the sheet. I’ll check the codes on both sides. Say “pause” in chat anytime.</p>
					) : (
						<strong>
							{g.step === "paper"
								? "Tell TidyBot Robot when the sheet is in place."
								: "Reply in TidyBot Robot · say “pause” anytime."}
						</strong>
					)}
				</>
			)}
			{g.step === "paper" && (
				<a href={pdf} target="_blank" rel="noreferrer">
					Open one-sheet A4 target ↗
				</a>
			)}
			<Details guide={g} motors={motors} />
			<footer>
				{idle || g.step === "preflight" || g.step === "stand" || g.step === "wrist_wait" || g.step === "paused"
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
