import { defineFacet, Translations } from "@earendil-works/pi-roam/v1";
import {
	appView,
	BuildIcon,
	CheckRow,
	type Held,
	homePath,
	ShapesIcon,
	useAction,
	useHeld,
	useMe,
} from "@earendil-works/pi-roam/v1/web";
import { switchesPage } from "@earendil-works/pi-roam/v1/web/harness";
import { type HomeTileProps, homePart } from "@earendil-works/pi-roam/v1/web/home";
import { useEffect, useLayoutEffect, useState } from "react";
import { App, Robot, SIM_TOOLS, Simulation } from "./contract.ts";
import { Aim, type Calibration, Guide, order } from "./guide.tsx";
import { messages } from "./messages.ts";
import { Boards, MotorCard, type Motors, OfflineLeads, type PowerStep } from "./motors.tsx";
import { studioPlugin } from "./plugin.ts";
import css from "./studio.module.css";
import { Wifi } from "./wifi.tsx";
import { Workbench } from "./workspace.tsx";

export default defineFacet((_host, self) => {
	switchesPage(self, Simulation, {
		title: messages.message("toolsTitle"),
		icon: BuildIcon,
		makeRow: CheckRow,
		note: messages.message("toolsNote"),
		hiddenLine: messages.message("toolsHidden"),
		switches: SIM_TOOLS,
		labels: { turn: { label: messages.message("turn") } },
	});
	appView(self, { id: App, title: messages.message("title"), icon: ShapesIcon, component: Studio });
	homePart(self, { slot: "tile", part: studioPlugin.id("tile"), component: Tile });
	self.contribute(Translations, messages.translations);
});
function useOwner() {
	const me = useMe();
	return me?.kind === "person" && me.owner;
}
function Tile({ onTile }: HomeTileProps) {
	const owner = useOwner();
	useLayoutEffect(
		() =>
			onTile(
				owner
					? {
							title: "TidyBot Studio",
							path: homePath([], App),
							glyph: {
								columns: 5,
								cells: [
									[0, 2, "blue"],
									[1, 1, "blue"],
									[1, 2, "blue"],
									[1, 3, "blue"],
									[2, 0, "blue"],
									[2, 2, "blue"],
									[2, 4, "blue"],
									[3, 1, "blue"],
									[3, 2, "blue"],
									[3, 3, "blue"],
									[4, 0, "yellow"],
									[4, 4, "yellow"],
								],
							},
						}
					: null,
			),
		[owner, onTile],
	);
	return null;
}
export function Studio() {
	const owner = useOwner();
	const [tab, choose] = useState(0);
	const connection = useHeld(Robot, owner ? {} : undefined, []);
	return connection.kind === "ready" ? (
		<div className={css.shell}>
			<nav className={css.mode} aria-label="Target">
				{["Physical robot", "Simulation", "Studio workspace"].map((label, i) => (
					<button key={label} type="button" aria-pressed={tab === i} onClick={() => choose(i)}>
						{label}
					</button>
				))}
			</nav>
			{tab === 2 ? (
				<Workbench held={connection.held} />
			) : (
				<Console key={tab} sim={tab === 1} held={connection.held} />
			)}
		</div>
	) : (
		<p>{owner ? "Connecting to Studio…" : "Owner access required."}</p>
	);
}

type Status = {
	transport?: string;
	seq?: number;
	episode?: string;
	geometry?: string;
	profile?: string;
	scenario?: string;
	captured?: number;
	robot?: string;
	model?: string;
	state: string;
	timestamp?: number;
	age?: number;
	depth?: string;
	front?: string;
	wrist?: string;
	ticks?: number[];
	q?: number[];
	host?: { temperature?: number; load?: number; adapters: string[]; uvc: string[]; orbbec: string[] };
	networkLocked?: boolean;
	calibration?: Calibration;
	motors?: Motors;
};
function Console({ held, sim }: { held: Held<typeof Robot>; sim: boolean }) {
	const { overlap } = useAction(held);
	const [sample, set] = useState<{ data: Status; at: number }>();
	// Remember only the diagram during the planned disconnect, never stale telemetry.
	const [cableStep, rememberCable] = useState<"remove" | "restore" | PowerStep>();
	const [depth, showDepth] = useState(false);
	const [now, tick] = useState(Date.now());
	useEffect(() => {
		let closed = false;
		let timer: number;
		async function poll() {
			if (!document.hidden) {
				const at = Date.now();
				const result = await overlap((ctx) => (sim ? held.plain.simulator({}, ctx) : held.plain.status({}, ctx)));
				if (closed) return;
				const data: Status | undefined = result.kind === "done" ? JSON.parse(result.value) : undefined;
				if (!sim && data?.robot) {
					const step = data.calibration?.step;
					rememberCable(
						!data.networkLocked &&
							(step === "remove" || step === "restore" || step === "power_out" || step === "power_back")
							? step
							: undefined,
					);
				}
				set(data ? { data, at } : undefined);
			}
			timer = window.setTimeout(poll, sim ? 750 : 220);
		}
		void poll();
		const clock = window.setInterval(() => tick(Date.now()), 200);
		return () => {
			closed = true;
			clearTimeout(timer);
			clearInterval(clock);
		};
	}, [held, overlap, sim]);
	const data = sample && now - sample.at < 2300 ? sample.data : undefined;
	const online = sim ? data?.state === "live" : !!data?.robot;
	// Use Pi-reported age plus transit time: the viewer may have an unsynchronized clock.
	const age =
		data?.age != null && sample
			? data.age + Math.max(0, now - sample.at) / 1000
			: Math.abs(now / 1000 - (data?.timestamp ?? 0));
	const live = data?.state === "live" && age < 2;
	const guide = !sim && online ? data?.calibration : undefined;
	const scanning = guide?.step === "scanning";
	const haveDepth = !sim && live && !!data.depth && !scanning;
	const count = live ? [data.front, data.wrist].filter(Boolean).length : 0;
	return (
		<div className={css.content}>
			{sim ? (
				<header>
					<div>
						<small>MUJOCO / {online ? "LIVE" : "IDLE"}</small>
						<h1>Simulation monitor</h1>
					</div>
					<small>READ ONLY</small>
				</header>
			) : (
				<>
					<header>
						<div>
							<small>PHYSICAL ROBOT / {online ? "CONNECTED" : "OFFLINE"}</small>
							<h1>{data?.robot ?? "TidyBot Studio"}</h1>
						</div>
						<small>MONITOR</small>
					</header>
					{!online && cableStep && (
						<section>
							{cableStep === "power_out" || cableStep === "power_back" ? (
								<OfflineLeads step={cableStep} />
							) : (
								<>
									<h2>Waiting for the Pi to reconnect</h2>
									<p>
										The cable check is saved. Offline doesn’t mean power is off. Disconnect all power before
										changing any cable.
									</p>
									<Boards stage={cableStep} />
									<p>
										UPS 5 V goes to Pi USB-C. Both drivers use USB, not GPIO. Keep all motors isolated. If
										shutdown was unexpected or you saw a power warning, stop here and get help.
									</p>
								</>
							)}
						</section>
					)}
					{!online && !cableStep && (
						<section>
							<h2>Connect your Raspberry Pi</h2>
							<p>
								Start the TidyBot service, then open the private SSH tunnel from the Roam computer. Studio
								reconnects automatically.
							</p>
							<code>~/tidybot/software/robot/README.md</code>
						</section>
					)}
				</>
			)}
			{sim && !online && (
				<section>
					<h2>Waiting for a simulation</h2>
					<p>
						Start a trial with <code>--publish</code> on the computer running Roam.
					</p>
				</section>
			)}
			<div className={css.grid}>
				{guide && <Guide guide={guide} locked={!!data?.networkLocked} />}
				<div>
					{!sim && online && (
						<p className={css.fresh}>
							{count} / 2 camera feeds ·{" "}
							{count
								? `Preview age ${age.toFixed(1)} s`
								: data?.state === "stale"
									? "Stream expired"
									: "Waiting for frames"}
						</p>
					)}
					{order(guide).map((view) => {
						const channel = view === "front" && haveDepth && depth ? "depth" : view;
						const image = live && data[channel];
						return (
							<section key={view} className={css.camera}>
								<div className={css.legend}>
									<small>
										{view.toUpperCase()} /{" "}
										{image ? (sim ? "SNAPSHOT" : channel === "depth" ? "DEPTH" : "RGB") : "NO FRESH FRAME"}
										{image && sim && data?.captured
											? ` · ${Math.max(0, now / 1000 - data.captured).toFixed(1)} s ago`
											: ""}
									</small>
									{view === "front" && haveDepth && (
										<button type="button" onClick={() => showDepth(!depth)}>
											{depth ? "Show RGB" : "Show depth"}
										</button>
									)}
								</div>
								{image ? (
									<div className={css.frame}>
										<img
											alt={channel}
											src={`data:image/${image.startsWith("iVBOR") ? "png" : "jpeg"};base64,${image}`}
										/>
										{scanning && guide.part === view && <Aim count={guide.count} />}
									</div>
								) : (
									<div className={css.blank}>
										{!online
											? "Not connected"
											: sim
												? "Waiting for sensor data"
												: `No fresh ${view} image · check camera service`}
									</div>
								)}
								{channel === "depth" && (
									<p>Near: red · 1.5 m and beyond: blue · No return: black. Preview only.</p>
								)}
							</section>
						);
					})}
				</div>
				<div>
					{sim ? (
						<section>
							<small>SIMULATED / {data?.transport ?? "IDLE"}</small>
							<h2>{data?.model ?? "No active episode"}</h2>
							{online && (
								<>
									<p>
										{data?.profile} · {data?.geometry} · {data?.scenario}
									</p>
									<p>Sample {data?.seq}</p>
									<small>JOINT POSITION / RAD</small>
									<p>{data?.q?.map((n) => n.toFixed(3)).join(" / ")}</p>
									<small>EPISODE</small>
									<p>{data?.episode}</p>
								</>
							)}
							<p>Decision snapshots update after each tool result. The robot is not connected to this view.</p>
						</section>
					) : (
						<>
							{online && data?.motors && (
								<MotorCard
									guided={guide?.part === "cables"}
									motors={data.motors}
									locked={!!data.networkLocked}
								/>
							)}
							<Wifi held={held} online={online} locked={!!data?.networkLocked} />
							<section>
								<small>HARDWARE</small>
								<h2>{data?.host?.temperature != null ? `${data.host.temperature} °C` : "Host inventory"}</h2>
								<p>{data?.host?.adapters.join(" · ") || "No serial adapters reported"}</p>
								<p>
									{data?.host?.orbbec.join(" · ") || "No Orbbec detected"}
									{data?.host?.uvc.some((name) => name.includes("Xitech")) && " · Xitech USB Camera"}
								</p>
								<p>
									{data?.host?.uvc.length ?? 0} video nodes · {data?.host?.adapters.length ?? 0} serial
									adapters
								</p>
								<p>
									Arm ·{" "}
									{live && data.q
										? `${data.q.map((n) => n.toFixed(2)).join(" / ")} rad`
										: live && data.ticks
											? `${data.ticks.join(" / ")} ticks`
											: "No fresh sample"}
								</p>
							</section>
						</>
					)}
				</div>
			</div>
		</div>
	);
}
