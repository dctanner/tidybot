import assert from "node:assert/strict";
import { once } from "node:events";
import { mkdtemp, rm } from "node:fs/promises";
import { createServer } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { it } from "node:test";
import { call } from "../bridge.ts";

it("keeps robot commands and approval tickets out of the physical console", async () => {
	const dir = await mkdtemp(join(tmpdir(), "studio-"));
	const path = join(dir, "test.sock");
	const srv = createServer((s) =>
		s.once("data", (bytes) => {
			assert.equal(JSON.parse(String(bytes)).op, "status");
			s.end(
				'{"version":1,"robot":"stand","stand":{"ticket":"private"},"approval":"token","calibration":{"step":"scanning"},"preview_dots":[[1,84,64]]}\n',
			);
		}),
	);
	try {
		assert.equal(JSON.parse(await call("status", {}, path)).state, "offline");
		srv.listen(path);
		await once(srv, "listening");
		assert.deepEqual(JSON.parse(await call("status", { op: "confirm" }, path)), {
			robot: "stand",
			calibration: { step: "scanning", dots: [[1, 84, 64]] },
			networkLocked: true,
		});
		for (const op of ["plan", "confirm", "inspect", "stop"]) {
			// Simulate a stale client even if it bypasses the TypeScript contract.
			await assert.rejects(call(op as never, {}, path), /Unsupported Studio operation/);
		}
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

import { chmod } from "node:fs/promises";
import { allowed, studioSocket } from "../workbench.ts";

it("limits the workbench to Studio reads; never accepts shell, network or robot requests", () => {
	for (const path of [
		"/api/maps/survey?preview=%7B%22goals%22%3A%5B%5D%7D",
		"/api/mesh/0123456789abcdef01234567",
		"/api/state/pi",
		"/api/frame/0123456789abcdef0123/012-wrist.png",
	])
		assert.ok(allowed(path));
	for (const path of [
		"/workbench",
		"/api/status",
		"/api/state/robot",
		"/api/confirm",
		"/api/inspect",
		"/api/stop",
		"/api/maps/../robot",
		"/api/maps/survey?preview=abc&other=1",
		"//localhost",
		"/api/index\r\nhost:example.org",
		"/api/run/../secret",
		"/api/maps/%2e%2e",
	])
		assert.equal(allowed(path), false);
});
it("requires a private socket, not a regular file or a symlink", async () => {
	const dir = await mkdtemp(join(tmpdir(), "studio-socket-"));
	const path = join(dir, "studio.sock");
	const server = createServer();
	try {
		await writeFile(path, "not a server", { mode: 0o600 });
		await assert.rejects(studioSocket(dir));
		await rm(path);
		server.listen(path);
		await once(server, "listening");
		await chmod(path, 0o600);
		assert.equal(await studioSocket(dir), path);
		await chmod(path, 0o660);
		await assert.rejects(studioSocket(dir));
		await chmod(path, 0o600);
		const other = await mkdtemp(join(dir, "alt-"));
		await symlink(path, join(other, "studio.sock"));
		await assert.rejects(studioSocket(other));
	} finally {
		server.close();
		await rm(dir, { recursive: true, force: true });
	}
});
