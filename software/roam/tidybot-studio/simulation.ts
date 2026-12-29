import { constants } from "node:fs";
import { open } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";

// A simulator has no robot socket, control action or hardware fallback. Project only
// bounded observations; never forward arbitrary file contents, programs or meshes.
export async function simulation(path = join(homedir(), ".local/state/tidybot/sim.json")) {
	const idle = JSON.stringify({ state: "idle" });
	try {
		const f = await open(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
		try {
			const info = await f.stat();
			if (!info.isFile() || info.uid !== process.getuid?.() || info.mode & 0o077 || info.size > 3000000) return idle;
			const { version, timestamp, meta, q, seq, front, wrist, image_time } = JSON.parse(await f.readFile("utf8"));
			if (
				version !== 1 ||
				!Number.isFinite(timestamp) ||
				Math.abs(Date.now() - timestamp * 1000) > 2000 ||
				!Number.isInteger(seq) ||
				!Array.isArray(q) ||
				q.length !== 5 ||
				!q.every(Number.isFinite)
			)
				return idle;
			function label(value: unknown) {
				return typeof value === "string" && /^[\w.-]{1,80}$/.test(value) ? value : "unknown";
			}
			function png(value: unknown) {
				return typeof value === "string" && value.length <= 1000000 && /^iVBORw0KGgo[A-Za-z0-9+/=]+$/.test(value)
					? value
					: undefined;
			}
			return JSON.stringify({
				state: "live",
				timestamp,
				q,
				seq,
				front: png(front),
				wrist: png(wrist),
				captured: Number.isFinite(image_time) ? image_time : timestamp,
				model: label(meta.model),
				transport: label(meta.transport),
				profile: label(meta.profile),
				geometry: label(meta.geometry),
				scenario: label(meta.scenario),
				episode: label(meta.id),
			});
		} finally {
			await f.close();
		}
	} catch {
		return idle;
	}
}
