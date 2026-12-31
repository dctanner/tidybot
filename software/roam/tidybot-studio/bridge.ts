import { connect } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";

// The physical console can observe and configure connectivity, not issue robot commands.
const operations = ["status", "network", "wifiKey", "scan", "join"] as const;
export function call(
	op: (typeof operations)[number],
	fields: Record<string, string | number> = {},
	socket = join(homedir(), ".local/state/tidybot/roam.sock"),
): Promise<string> {
	if (!operations.includes(op)) return Promise.reject(new Error("Unsupported Studio operation"));
	return new Promise((resolve) => {
		const s = connect(socket, () => s.write(`${JSON.stringify({ ...fields, op })}\n`));
		let data = "";
		const timer = setTimeout(() => s.destroy(), op === "status" ? 2000 : 34000);
		s.on("error", () => s.destroy());
		s.setEncoding("utf8");
		s.on("data", (chunk) => {
			data += chunk;
			if (data.length > 3200000) s.destroy();
		});
		s.on("close", () => {
			clearTimeout(timer);
			if (data.endsWith("\n") && data.length <= 3200000) {
				try {
					const reply = JSON.parse(data);
					if (op !== "status") {
						if (reply.wifi) return resolve(JSON.stringify(reply.wifi));
					} else if (reply.version === 1) {
						// Keep approvals, stand tickets and onboard agent details out of the browser.
						const {
							robot,
							state,
							host,
							timestamp,
							age,
							front,
							wrist,
							depth,
							ticks,
							q,
							calibration,
							motors,
							preview_dots,
						} = reply;
						return resolve(
							JSON.stringify({
								robot,
								state,
								host,
								timestamp,
								age,
								front,
								wrist,
								depth,
								ticks,
								q,
								calibration:
									calibration?.step === "scanning" && Array.isArray(preview_dots)
										? { ...calibration, dots: preview_dots }
										: calibration,
								motors,
								networkLocked: !!(reply.stand || reply.busy),
							}),
						);
					}
				} catch {
					/* Fail closed. */
				}
			}
			resolve(JSON.stringify({ state: "offline" }));
		});
	});
}
