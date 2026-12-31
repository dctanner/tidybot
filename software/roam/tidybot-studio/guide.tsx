import { Boards } from "./motors.tsx";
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
	step:
		| "usb_check"
		| "usb_remove"
		| "usb_restore"
		| "stand"
		| "remove"
		| "restore"
		| "idle"
		| "safety"
		| "reach"
		| "rise"
		| "gap"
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
		| "fitted"
	>;
	part: Part | null;
	stand?: {
		stage: "electrical" | "arm" | "left" | "right" | "hold" | "sampling" | "review" | "reviewed";
		verified: ("arm" | "left" | "right")[];
		prompt: string;
	} | null;
	needs: Part[];
	count: number;
	total: number;
	hint: string;
	prompt: string;
	paused: boolean;
};

export function order(guide?: Calibration) {
	return guide?.part === "wrist" ? (["wrist", "front"] as const) : (["front", "wrist"] as const);
}

const targets = [
	[320, 240, 310, "Centre the pattern"],
	[200, 158, 280, "Top left · tilt the left edge toward you"],
	[440, 158, 280, "Top right · tilt the right edge toward you"],
	[200, 322, 280, "Bottom left · tilt the bottom toward you"],
	[440, 322, 280, "Bottom right · tilt the top toward you"],
	[320, 240, 410, "Closer · tilt the left edge toward you"],
	[320, 160, 340, "Higher · tilt the top toward you"],
	[320, 320, 340, "Lower · tilt the bottom toward you"],
	[320, 240, 240, "Further back · tilt the right edge toward you"],
	[211, 240, 354, "Left · tilt the right edge toward you"],
	[429, 240, 354, "Right · tilt the left edge toward you"],
	[320, 240, 455, "Closer · tilt the top toward you"],
	[320, 230, 360, "Final check · tilt the bottom toward you"],
] as const;

export function Aim({ count }: { count: number }) {
	const [x, y, w] = targets[count] ?? targets[0];
	return (
		<svg className={css.aim} viewBox="0 0 640 480" role="img" aria-label="Suggested position for the printed pattern">
			<rect
				x={x - w / 2}
				y={y - w * 0.375}
				width={w}
				height={w * 0.75}
				rx={10}
				fill="none"
				stroke="#96ffde"
				strokeWidth={4}
				strokeDasharray="13 7"
			/>
		</svg>
	);
}

function Arm({ step }: { step: Calibration["step"] }) {
	const accent = "#ffce79";
	const muted = "#748b9a";
	const reach = step === "reach",
		rise = step === "rise";
	return (
		<svg
			viewBox="0 0 410 265"
			className={css.arm}
			role="img"
			aria-label="Side view: elbow just ahead of the base, forearm nearly level, hand pointing forward, fingers one above the other"
		>
			<g fill="#2b404e" stroke={muted} strokeWidth={2}>
				<rect x={21} y={180} width={154} height={62} rx={17} />
				<circle cx={66} cy={225} r={29} fill="#121e26" />
				<circle cx={66} cy={225} r={12} />
				<rect x={148} y={197} width={26} height={12} rx={5} fill="#7cdec7" />
			</g>
			<g strokeLinecap="round" fill="none">
				<path d="M69 175 L97 62 L232 57 L315 57" stroke={muted} strokeWidth={28} />
				<path d="M69 175 L97 62 L232 57 L315 57" stroke="#344c59" strokeWidth={19} />
				<path d="M364 36 H323 V78 H364" stroke={!reach && !rise ? accent : muted} strokeWidth={11} />
			</g>
			{[
				[69, 175],
				[97, 62],
				[232, 57],
			].map(([x, y], i) => (
				<g key={x} fill="#13212a" stroke={(reach ? i < 2 : rise && i > 0) ? accent : "#9cb1bd"} strokeWidth={3}>
					<circle cx={x} cy={y} r={17} />
					<circle cx={x} cy={y} r={3} />
				</g>
			))}
			<g fill="#b4c2ca" fontSize={15}>
				<text x={78} y={28}>
					Elbow
				</text>
				<text x={205} y={24}>
					Wrist
				</text>
				<text x={192} y={210}>
					Front camera →
				</text>
				<text x={192} y={239} fontSize={13}>
					SIDE VIEW · NOT LIVE
				</text>
			</g>
			<g stroke={accent} strokeWidth={2} fill="none">
				{reach ? (
					<>
						<path d="M69 154 V95 M97 86 V128" strokeDasharray="4 3" />
						<path d="M69 119 H97 M69 113 V125 M97 113 V125" />
					</>
				) : rise ? (
					<>
						<path d="M118 62 H283 M252 57 H283" strokeDasharray="4 3" />
						<path d="M275 47 V72 L299 102" />
					</>
				) : (
					<path d="M370 42 H397 M370 72 H397 M387 42 V72 M387 72 L356 110" />
				)}
			</g>
			<text x={reach ? 111 : rise ? 202 : 252} y={126} fill={accent} fontSize={18} fontWeight={600}>
				{reach ? "≈ 28 mm ahead" : rise ? "≈ 5 mm higher" : "Inside gap"}
			</text>
		</svg>
	);
}

function Stand({ stand, paused }: { stand: NonNullable<Calibration["stand"]>; paused: boolean }) {
	const headings = {
		electrical: "Review the electrical supply and stand",
		arm: "Verify the arm",
		left: "Verify the left wheel",
		right: "Verify the right wheel",
		hold: "Checks on hold",
		sampling: "Stand check in progress",
		review: "Review qualification reports",
		reviewed: "Qualification recorded",
	};
	return (
		<div aria-live="polite">
			<small>QUALIFIED TECHNICIAN ONLY</small>
			<h2>{paused ? "Guide paused" : headings[stand.stage]}</h2>
			<p>{stand.prompt}</p>
			<div className={css.checks}>
				{(
					[
						["arm", "Five arm motors"],
						["left", "Left wheel"],
						["right", "Right wheel"],
					] as const
				).map(([key, name]) => (
					<div key={key}>
						<span>{name}</span>
						<span>{stand.verified.includes(key) ? "Verified" : stand.stage === key ? "Next" : "Pending"}</span>
					</div>
				))}
			</div>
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
					: "Studio updates from the technician’s stand checks. A chat reply cannot pass this step."}
			</p>
			<strong>Keep clear of the robot. Never rely on chat to stop a motor.</strong>
		</div>
	);
}

const titles = {
	usb_check: "Check the USB connection first",
	usb_remove: "Identify the arm USB cable",
	usb_restore: "Reconnect the arm USB cable",
	remove: "Identify the arm cable",
	restore: "Reconnect the arm cable",
	reach: "Line up the elbow",
	rise: "Check the long section",
	gap: "Measure the opening",
	safety: "Before you touch the arm",
	paper: "Get the printed sheet",
	scanning: "Show the pattern",
};
const pdf =
	"https://raw.githubusercontent.com/dctanner/tidybot/main/software/models/astra_amp/calibration/TidyBot-grid-A4.pdf";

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
								cameras together. A qualified technician must complete the powered checks and review.
							</p>
						</>
					)}
				</>
			) : (
				<>
					<h2>
						{g.paused
							? "Paused · check again"
							: cables && g.step === "safety"
								? wiringIssue
									? "Check the USB cables"
									: "Check both driver boards"
								: titles[g.step]}
					</h2>
					{cables && !wiringIssue && !g.paused && (
						<>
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
							{(g.step === "usb_remove" || g.step === "usb_restore") && (
								<output className={css.hint}>
									USB only · No reboot. Leave both board supplies, the UPS cable and all motor leads untouched.
								</output>
							)}
							{g.step === "safety" && (
								<p>
									Do not change any connections yet. The separate lead from the UPS supplies 5 V to the Pi’s
									USB-C power port. Neither board connects through the GPIO pins.
								</p>
							)}
						</>
					)}
					{["reach", "rise", "gap"].includes(g.step) && <Arm step={g.step} />}
					{scan && (
						<div aria-live="polite">
							<progress value={g.count} max={g.total} />
							<strong>
								{g.count} / {g.total} captured · {targets[g.count]?.[3]}
							</strong>
						</div>
					)}
					{g.hint && <output className={css.hint}>{g.hint}</output>}
					<p>{g.prompt}</p>
					{scan ? (
						<p>
							When asked, tilt about a quarter of the way from flat to edge-on. Say “pause” in chat to take a
							break.
						</p>
					) : (
						<strong>Reply in TidyBot Robot · say “pause” anytime.</strong>
					)}
				</>
			)}
			{(g.step === "paper" || (idle && (g.needs.includes("front") || g.needs.includes("wrist")))) && (
				<a href={pdf} target="_blank" rel="noreferrer">
					Open A4 pattern · print page 1 ↗
				</a>
			)}
			<footer>
				{idle || g.step === "stand"
					? "Setup does not authorise motion."
					: "Keep all motors physically isolated from power and the arm supported. Never force a joint. Stop on any power warning."}
			</footer>
		</section>
	);
}
