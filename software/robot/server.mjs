import { execFile } from "node:child_process";
import { randomUUID } from "node:crypto";
import { mkdirSync, lstatSync, unlinkSync } from "node:fs";
import { homedir, hostname } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { connect, createServer } from "node:net";
import { promisify } from "node:util";
import { wifi } from "./wifi.mjs";
import { runAgent } from "./agent.mjs";

const read = promisify(execFile);
const here = fileURLToPath(new URL(".", import.meta.url));
const dir = join(homedir(), ".local/state/tidybot");
const socket = join(dir, "server.sock");
const model = process.env.PI_MODEL || "";
if (model && model !== "openai/gpt-6.3-astra")
	throw Error("Only OpenAI gpt-6.3-astra is allowed");

function standRPC(request) {
	return new Promise((resolve) => {
		const s = connect(join(dir, "stand.sock"), () =>
			s.write(JSON.stringify(request) + "\n"),
		);
		let data = "";
		const timer = setTimeout(() => s.destroy(), 1100);
		s.on("error", () => s.destroy());
		s.on("data", (chunk) => {
			data += chunk;
			if (data.length > 1024) s.destroy();
		});
		s.on("close", () => {
			clearTimeout(timer);
			try {
				resolve(JSON.parse(data));
			} catch {
				resolve(null);
			}
		});
	});
}

async function observe(skipStand = false) {
	const [sample, stand] = await Promise.all([
		read("/usr/bin/python3", ["-I", join(here, "read_status.py")], {
			maxBuffer: 3200000,
			timeout: 1400,
		})
			.then(({ stdout }) => JSON.parse(stdout))
			.catch(() => ({ state: "unavailable" })),
		skipStand ? null : standRPC({ op: "status" }),
	]);
	return { ...sample, stand, robot: hostname(), model, version: 1 };
}

export function controller(status, send, agent, network = wifi()) {
	let configuring = false;
	let pending,
		active,
		moving = false;
	return async function handle(request) {
		const { op, wheel, token, ticket } = request;
		if (["network", "wifiKey", "scan", "join"].includes(op)) {
			if (op === "network") return { wifi: await network(request) };
			if (configuring || moving || active || pending)
				return { wifi: { error: "Robot busy. Finish or stop tests first." } };
			configuring = true;
			try {
				if ((await status(false)).stand)
					return {
						wifi: { error: "Close the local wheel test before setup." },
					};
				return { wifi: await network(request) };
			} finally {
				configuring = false;
			}
		}
		if (op === "status") {
			const sample = await status(moving);
			if (
				pending &&
				(pending.expiry < performance.now() || pending.id !== sample.stand?.id)
			)
				pending = undefined;
			// The stand's own identity stays local. A short-lived ticket also expires on the Pi.
			return {
				...sample,
				stand: sample.stand
					? { wheel: sample.stand.wheel, ticket: sample.stand.ticket }
					: null,
				approval: pending?.token,
				busy: !!active || moving,
			};
		}
		if (op === "stop") {
			pending = undefined;
			active?.abort();
			const stopped = await send({ op: "stop" });
			return {
				text:
					stopped?.text ||
					"No stand acknowledgement. Motion state unknown; use the physical disconnect.",
			};
		}
		if (active || moving || configuring) return { text: "Robot busy." };
		if (op === "confirm") {
			const permit = pending;
			pending = undefined;
			if (
				!permit ||
				permit.token !== token ||
				permit.expiry < performance.now() ||
				permit.wheel !== wheel ||
				typeof ticket !== "string"
			)
				return { text: "Invalid or expired approval." };
			moving = true;
			try {
				const reply = await send({ op: "pulse", id: permit.id, wheel, ticket });
				return {
					text:
						reply?.text ||
						"No feedback. Use the physical disconnect and inspect the wheel.",
				};
			} finally {
				moving = false;
			}
		}
		if (op !== "inspect" && !(op === "plan" && (wheel === 1 || wheel === 2)))
			return { text: "Unsupported request." };
		pending = undefined;
		active = new AbortController();
		const signal = AbortSignal.any([active.signal, AbortSignal.timeout(30000)]);
		try {
			const chosen = op === "plan" ? wheel : 0;
			const answer = await agent(chosen, signal);
			signal.throwIfAborted();
			if (
				chosen &&
				answer.proposal &&
				(await status()).stand?.id === answer.proposal
			) {
				signal.throwIfAborted();
				pending = {
					id: answer.proposal,
					wheel,
					token: randomUUID(),
					expiry: performance.now() + 15000,
				};
			}
			return { text: answer.text, token: pending?.token };
		} catch {
			return {
				text: "Pi did not finish. Check the model, credentials or connectivity. No approval issued.",
			};
		} finally {
			active = undefined;
		}
	};
}

export function serve(path, handle) {
	const server = createServer((s) => {
		let data = "",
			done = false;
		s.setTimeout(35000, () => s.destroy());
		s.on("error", () => s.destroy());
		s.setEncoding("utf8");
		s.on("data", async (chunk) => {
			if (done) return;
			data += chunk;
			if (data.length > 1024) return s.destroy();
			if (!data.includes("\n")) return;
			done = true;
			try {
				const q = JSON.parse(data);
				const response = await handle(q);
				if (q.op !== "status" && !response.wifi)
					console.log(
						new Date().toISOString(),
						"request",
						q.op === "confirm" ? "confirm" : q.op === "stop" ? "stop" : "agent",
					);
				s.end(JSON.stringify(response) + "\n");
			} catch {
				s.destroy();
			}
		});
	});
	server.maxConnections = 12;
	return server.listen(path);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
	process.umask(0o077);
	mkdirSync(dir, { recursive: true, mode: 0o700 });
	const info = lstatSync(dir);
	if (!info.isDirectory() || info.uid !== process.getuid() || info.mode & 0o077)
		throw Error("Private robot directory required");
	// systemd runs one instance. Never replace a live listener.
	if (lstatSync(socket, { throwIfNoEntry: false })?.isSocket()) {
		const stale = await new Promise((resolve) => {
			const s = connect(socket, () => {
				s.destroy();
				resolve(false);
			});
			s.on("error", (e) => resolve(e.code === "ECONNREFUSED"));
		});
		if (stale) unlinkSync(socket);
	}
	serve(
		socket,
		controller(observe, standRPC, (wheel, signal) => {
			if (!model) throw Error("PI_MODEL not set");
			return runAgent(dir, model, observe, wheel, signal);
		}),
	);
	console.log("TidyBot server ·", socket, model || "monitor only");
}
