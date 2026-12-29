import { execFile } from "node:child_process";
import { readFile } from "node:fs/promises";
import { isIPv4 } from "node:net";
import { homedir } from "node:os";
import { join } from "node:path";
import { promisify } from "node:util";

// Use only a locally enrolled SSH destination. No user-supplied hostname, command,
// password, key, or trust-on-first-use. The old tunnel stays up during this test.
export async function verifyWifi(raw: string) {
	const result = JSON.parse(raw);
	if (!result.ip || !isIPv4(result.ip) || !/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(result.ip)) return raw;
	try {
		const target = (await readFile(join(homedir(), ".config/tidybot/tunnel-target"), "utf8")).trim();
		if (!/^robot@tidybot-[a-z0-9-]+\.local$/.test(target)) return raw;
		const { stdout } = await promisify(execFile)(
			"ssh",
			[
				"-T",
				"-o",
				"BatchMode=yes",
				"-o",
				"StrictHostKeyChecking=yes",
				"-o",
				"ConnectTimeout=4",
				"-o",
				"ControlMaster=no",
				"-o",
				"ControlPath=none",
				"-o",
				"ForwardAgent=no",
				"-o",
				"ClearAllForwardings=yes",
				"-o",
				`HostKeyAlias=${target.slice(6)}`,
				"-o",
				`HostName=${result.ip}`,
				"--",
				target,
				'test -S "$HOME/.local/state/tidybot/server.sock" && printf "%s" "$SSH_CONNECTION"',
			],
			{ timeout: 5500 },
		);
		result.verified = stdout.trim().split(/\s+/)[2] === result.ip;
	} catch {
		result.verified = false;
	}
	return JSON.stringify(result);
}
