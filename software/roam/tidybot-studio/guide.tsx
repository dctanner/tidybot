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
		session?: "ready" | "reference" | "recording" | "compare";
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
				viewBox="0 0 400 252"
				className={css.arm}
				role="img"
				aria-label="Side view: blocked wheels on a level surface, forearm resting on a stack of books. Upper arm upright, elbow at a right angle, wrist straight. SO-101 hinged upper jaw open above the fixed lower finger. Motor power isolated."
			>
				<path d="M10 218H390" stroke="#8197a4" strokeWidth="2" />
				<g stroke="#db9c45" strokeWidth="2" fill="#f1bd68">
					<rect x="22" y="170" width="115" height="41" rx="10" />
					<rect x="45" y="153" width="50" height="35" rx="5" />
				</g>
				<g fill="#223542" stroke="#8197a4" strokeWidth="2">
					<circle cx="56" cy="191" r="27" />
					<circle cx="56" cy="191" r="12" />
					<rect x="104" y="146" width="33" height="23" rx="5" />
					<path d="M128 151 H138 V163 H128Z" fill="#7cdec7" />
					<path d="M11 217 L23 202 L36 217 Z M76 217 L89 202 L101 217 Z" fill="#7cdec7" />
				</g>
				<g strokeLinejoin="round" strokeLinecap="round" fill="none">
					<path d="M70 160 V72 H305" stroke="#a1b3bd" strokeWidth="32" />
					<path d="M70 160 V72 H305" stroke="#e1e7e8" strokeWidth="25" />
				</g>
				<g fill="#ced9dc" stroke="#859daa" strokeWidth="2">
					<rect x="275" y="52" width="22" height="40" rx="4" />
					<rect x="301" y="48" width="30" height="48" rx="7" />
					<path d="M308 86 H338 L360 79 H392 V94 L357 98 H308Z" />
					<path d="M319 54 L352 34 L383 26 L387 39 L358 48 L332 64Z" fill="#7cdec7" />
				</g>
				{[
					[70, 160],
					[70, 72],
					[286, 72],
					[326, 54],
				].map(([x, y]) => (
					<g key={`${x}-${y}`} fill="#293e49" stroke="#92a9b6" strokeWidth="2">
						<circle cx={x} cy={y} r="11" />
						<circle cx={x} cy={y} r="4" fill="#bcd0d8" />
					</g>
				))}
				<path d="M88 112 H110 V90" fill="none" stroke="#ffce79" strokeWidth="3" />
				<path d="M118 72 H258" stroke="#2f766b" strokeWidth="2" strokeDasharray="5 4" />
				{["#5984ae", "#3c9584", "#b17657", "#50729d", "#327d74"].map((color, i) => (
					<g key={color} transform={`translate(${154 - i * 2} ${88 + i * 26})`}>
						<rect width={110 + i * 4} height="26" rx="4" fill={color} />
						<rect x="8" y="4" width={102 + i * 4} height="18" rx="2" fill="#ebe2cd" />
						<path d={`M13 11h${92 + i * 4} M13 16h${92 + i * 4}`} stroke="#c9bda4" />
					</g>
				))}
				<g fontSize="15" fontWeight="600" fill="#b8d0dc">
					<text x="22" y="30">
						Elbow
					</text>
					<path d="M59 35 L68 50 M235 35 L273 54 M344 114 L355 99 M286 174 L273 178" stroke="#b8d0dc" />
					<text x="169" y="30">
						Straight wrist
					</text>
					<text x="89" y="134" fill="#ffce79" fontSize="17">
						≈ 90°
					</text>
					<text x="294" y="132">
						Open fingers
					</text>
					<text x="290" y="178">
						Books
					</text>
					<text x="12" y="240">
						Blocked wheels
					</text>
					<text x="154" y="240">
						Level surface
					</text>
					<text x="310" y="240" fill="#7cdec7">
						Front →
					</text>
				</g>
			</svg>
			<p>
				The picture shows the support in place before plugging in. The books support the forearm, not the wrist,
				camera or fingers. The right angle is at the elbow, not a setting for all five motors. In this view the
				SO-101’s upper jaw pivots and the lower finger stays fixed.
			</p>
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
				<strong>Don’t move the arm by hand or remove the books.</strong> You don’t need to reply to save your place.
			</p>
			<details className={css.guideDetails}>
				<summary>How does one arm recording work?</summary>
				<p>
					First the Pi reads all five motor positions with the arm supported in the L shape. Then it tracks the
					lowest and highest readings for each joint in one session, in any order.
				</p>
				<p>
					The starting position can be near one end, especially for the open fingers. The Pi calculates the middle
					from the two ends. These readings need checking before any live test.
				</p>
				<strong>Leave the books in place. Don’t move the plugged-in arm by hand.</strong>
			</details>
			<details className={css.guideDetails} onToggle={(e) => setOpen(e.currentTarget.open)}>
				<summary>What must be checked first?</summary>
				{open && (
					<>
						<p>Before testing any motors, look for written safety checks for your robot. They need to cover:</p>
						<ul className={css.leadSteps}>
							<li>
								<strong>Power.</strong> The wiring and power supply have been tested. A separate emergency
								switch cuts power to the motors even if the Pi stops responding.
							</li>
							<li>
								<strong>Support.</strong> The stand keeps the robot from rolling or tipping and the arm from
								dropping. During wheel tests, the wheels can turn without touching the surface.
							</li>
							<li>
								<strong>Arm movement.</strong> The instructions explain how to measure each joint’s middle and
								both limits with the arm supported and the motors unable to drive it.
							</li>
						</ul>
						<p>
							If anything is missing, pause and have it independently checked. A green light on the Pi or a “yes”
							in chat doesn’t replace those checks.
						</p>
						<p>
							If you’re trained and authorised to review the results, record the approved reports on the Pi with
							motor power physically cut off. Don’t send them in chat.
						</p>
						<a
							href="https://github.com/dctanner/tidybot/blob/main/software/robot/README.md#local-stand-procedure"
							target="_blank"
							rel="noreferrer"
						>
							Read the motor test instructions ↗
						</a>
					</>
				)}
			</details>
			<details className={css.guideDetails}>
				<summary>View the earlier arm position (motors off)</summary>
				<ArmReference />
			</details>
		</>
	);
}

function Stand({ stand, paused }: { stand: NonNullable<Calibration["stand"]>; paused: boolean }) {
	const headings = {
		electrical: "Motor tests on hold",
		arm: "Check all five arm motors",
		ranges: "Compare the joint limits",
		left: "Check the left wheel",
		right: "Check the right wheel",
		hold: "Checks on hold",
		sampling: "Stand check in progress",
		review: "Review your test results",
		reviewed: "Review saved",
	};
	const { stage, verified, ranges, target, session } = stand;
	const sessionTitles = {
		ready: "One recording for all five joints",
		reference: "Reading the starting position",
		recording: "Recording all five joints",
		compare: "Check the recorded ranges",
	};
	function reading(key: "arm" | "ranges" | "left" | "right") {
		if (target === key && stage === "hold") return "On hold";
		if (target === key && stage === "sampling") return "Checking";
		return stage === key ? "Next" : "Pending";
	}
	function joint(id: string) {
		if (verified.includes("ranges")) return "Range recorded";
		if (session === "recording") return ranges?.includes(id) ? "Span detected" : "Tracking";
		if (session === "compare") return "Needs review";
		if (!verified.includes("arm")) return reading("arm");
		if (ranges) return ranges.includes(id) ? "Both directions" : "Waiting";
		return target === "ranges" && stage === "hold" ? "Range on hold" : "Responded";
	}
	return (
		<div aria-live="polite">
			<h2>{paused ? "Guide paused" : session ? sessionTitles[session] : headings[stage]}</h2>
			{(!paused || stage === "hold" || stage === "sampling") && <p>{stand.prompt}</p>}
			{!paused && stage === "electrical" && <StandPreparation />}
			{session === "recording" && <strong>{ranges?.length ?? 0} of 5 joints showing a change in position</strong>}
			{!paused && ["arm", "ranges", "left", "right"].includes(stage) && (
				<p>
					Continue at the Pi only if you’re trained for this test and the safety checks have passed. Otherwise, say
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
				<p>Simulated check error (95th percentile): front 0.87 px · hand 1.06 px. No physical results are saved.</p>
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
	pose: "Compare the arm from the side",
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
										: g.step === "wrist_wait" ||
												g.step === "preflight" ||
												g.stand?.stage === "hold" ||
												g.stand?.stage === "electrical" ||
												g.step === "safety"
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
									: "Check the USB connections"
								: g.step === "top_check" && g.top_detached
									? "USB-C cable still out"
									: titles[g.step]}
					</h2>
					{cables && g.step !== "safety" && !wiringIssue && !g.paused && (
						<>
							{g.step.startsWith("top_") ? (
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
					{g.step === "pose" && (
						<>
							<p>{g.prompt}</p>
							<ArmReference />
						</>
					)}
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
					) : g.step === "paper" || g.step === "pose" ? null : (
						<p>{g.prompt}</p>
					)}
					{g.step === "safety" ? null : g.step === "wrist_wait" ? (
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
				{idle ||
				g.step === "safety" ||
				g.step === "preflight" ||
				g.step === "stand" ||
				g.step === "wrist_wait" ||
				g.step === "paused"
					? "Setup does not authorise motion."
					: g.step === "pose"
						? "If it doesn’t match, pause rather than moving the arm. Don’t adjust the books while the robot is plugged in."
						: cables
							? "Keep the arm supported and motor power physically cut off. Stop if you see a power warning."
							: "Keep yourself and the sheet outside the robot’s reach. Stop if you see a power warning."}
			</footer>
		</section>
	);
}
