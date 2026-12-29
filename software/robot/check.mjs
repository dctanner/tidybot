// Local first-boot probe. Does not invoke the model or request a permit.
import { connect } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";
const path = join(homedir(), ".local/state/tidybot/server.sock");
const until = Date.now() + 8000;
function check() {
	const s = connect(path, () => s.write('{"op":"status"}\n'));
	let data = "";
	s.setTimeout(2500, () => s.destroy());
	s.on("error", () => s.destroy());
	s.on("data", (chunk) => {
		data += chunk;
		if (data.length > 3200000) s.destroy();
	});
	s.on("close", () => {
		if (!data && Date.now() < until) {
			setTimeout(check, 250);
			return;
		}
		const reply = data && JSON.parse(data);
		if (!reply?.host || reply.version !== 1 || reply.stand) {
			console.error(
				"Expected a healthy monitor with no wheel permit. Check journalctl --user -u tidybot.service",
			);
			process.exitCode = 1;
			return;
		}
		console.log(
			"Robot:",
			reply.robot,
			"· sensor feed:",
			reply.state,
			"· model:",
			reply.model || "not configured",
			"· no wheel permit",
		);
	});
}
check();
