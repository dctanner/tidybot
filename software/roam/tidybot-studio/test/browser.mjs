// Chord rejects published API contracts under the plugin's own node_modules.
// Stage the source separately so the test host and its API live outside the plugin,
// just as on an installed Roam server. No bundling, rewriting or API mocks.
import { spawnSync } from "node:child_process";
import { copyFileSync, cpSync, mkdirSync, mkdtempSync, readdirSync, rmSync } from "node:fs";
import { join } from "node:path";

mkdirSync(".tmp", { recursive: true });
const dir = mkdtempSync(".tmp/browser-");
try {
	for (const file of readdirSync("."))
		if (/\.(ts|tsx|css|webp)$|^(package|plugin)\.json$/.test(file)) copyFileSync(file, join(dir, file));
	cpSync("test", join(dir, "test"), { recursive: true });
	const target =
		process.argv[2] === "workspace"
			? "test/workspace.sim.tsx"
			: process.argv[2] === "live"
				? "test/live.sim.tsx"
				: process.argv[2] === "cameras"
					? "test/cameras.sim.tsx"
					: process.argv[2] === "wifi"
						? "test/wifi.sim.tsx"
						: process.argv[2] === "network"
							? "test/network.sim.tsx"
							: "test/*.test.tsx";
	const result = spawnSync(
		process.execPath,
		[
			"--disable-warning=ExperimentalWarning",
			"--import",
			"@earendil-works/pi-roam/v1/testing/register",
			"--test",
			"--test-timeout=120000",
			"--test-force-exit",
			target,
		],
		{ cwd: dir, stdio: "inherit" },
	);
	process.exitCode = result.status ?? 1;
} finally {
	rmSync(dir, { recursive: true, force: true });
}
