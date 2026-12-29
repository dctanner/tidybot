import { connect } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";

export function call(
	op: "status" | "inspect" | "plan" | "confirm" | "stop",
	fields: Record<string, string | number> = {},
	socket = join(homedir(), ".local/state/tidybot/roam.sock"),
): Promise<string> {
	return new Promise((resolve) => {
		const s = connect(socket, () => s.write(`${JSON.stringify({ ...fields, op })}\n`));
		let data = "";
		const timer = setTimeout(() => s.destroy(), op === "inspect" || op === "plan" ? 34000 : 2000);
		s.on("error", () => s.destroy());
		s.on("data", (chunk) => {
			data += chunk;
			if (data.length > 3200000) s.destroy();
		});
		s.on("close", () => {
			clearTimeout(timer);
			if (data.endsWith("\n") && data.length <= 3200000) {
				try {
					const reply = JSON.parse(data);
					if (op === "status" ? reply.version === 1 : typeof reply.text === "string") {
						resolve(data);
						return;
					}
				} catch {
					/* Fail closed. */
				}
			}
			resolve(
				JSON.stringify({
					state: "offline",
					text: "No robot acknowledgement. State unknown. Use the physical disconnect if necessary.",
				}),
			);
		});
	});
}
