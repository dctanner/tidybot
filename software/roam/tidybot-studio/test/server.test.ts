import assert from "node:assert/strict";
import { once } from "node:events";
import { mkdtemp, rm } from "node:fs/promises";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { it } from "node:test";
import { call } from "../bridge.ts";

it("handles an absent tunnel and forwards only the selected action", async () => {
	const dir = await mkdtemp(join(tmpdir(), "studio-"));
	const path = join(dir, "test.sock");
	const srv = createServer((s) =>
		s.once("data", (bytes) => {
			assert.equal(JSON.parse(String(bytes)).op, "status");
			s.end('{"version":1,"robot":"stand"}\n');
		}),
	);
	try {
		assert.equal(JSON.parse(await call("status", {}, path)).state, "offline");
		srv.listen(path);
		await once(srv, "listening");
		assert.equal(JSON.parse(await call("status", { op: "confirm" }, path)).robot, "stand");
	} finally {
		srv.close();
		await rm(dir, { recursive: true, force: true });
	}
});

import { symlink, writeFile } from "node:fs/promises";
import { simulation } from "../simulation.ts";

it("never substitutes a stale or linked feed for a live simulation", async () => {
	const dir = await mkdtemp(join(tmpdir(), "tidy-"));
	const path = join(dir, "sim.json");
	const sample = {
		version: 1,
		seq: 2,
		q: [0, 0, 0, 0, 0],
		meta: { scenario: "block", transport: "pi-roam" },
		timestamp: Date.now() / 1000,
	};
	try {
		await writeFile(path, JSON.stringify(sample), { mode: 0o600 });
		assert.equal(JSON.parse(await simulation(path)).state, "live");
		await symlink(path, `${path}.link`);
		assert.equal(JSON.parse(await simulation(`${path}.link`)).state, "idle");
		await writeFile(path, JSON.stringify({ ...sample, timestamp: sample.timestamp - 3 }));
		assert.equal(JSON.parse(await simulation(path)).state, "idle");
	} finally {
		await rm(dir, { recursive: true, force: true });
	}
});
