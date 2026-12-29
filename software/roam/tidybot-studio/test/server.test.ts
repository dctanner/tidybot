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
