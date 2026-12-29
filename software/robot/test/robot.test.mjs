import { it } from "node:test";
import assert from "node:assert/strict";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createAssistantMessageEventStream } from "@earendil-works/pi-ai";
import { episode } from "../agent.mjs";
import { controller } from "../server.mjs";

it("Pi runs an offline tool loop, no inherited coding tools or network", async () => {
	const dir = await mkdtemp(join(tmpdir(), "robot-test-"));
	process.env.OPENAI_API_KEY = "fake";
	const e = await episode(
		dir,
		"openai/gpt-6.3-astra",
		async () => ({ state: "idle", host: {}, stand: { id: "local", wheel: 1 } }),
		1,
	);
	try {
		assert.deepEqual(e.session.getActiveToolNames().sort(), [
			"propose_test",
			"robot_status",
		]);
		let i = 0;
		e.session.modelRuntime.streamSimple = (model) => {
			const name = ["robot_status", "propose_test"][i++];
			const message = {
				role: "assistant",
				api: model.api,
				provider: model.provider,
				model: model.id,
				timestamp: Date.now(),
				usage: {
					input: 1,
					output: 1,
					cacheRead: 0,
					cacheWrite: 0,
					totalTokens: 2,
					cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0 },
				},
				stopReason: name ? "toolUse" : "stop",
				content: name
					? [{ type: "toolCall", id: `test${i}`, name, arguments: {} }]
					: [{ type: "text", text: "Proposed." }],
			};
			const stream = createAssistantMessageEventStream();
			stream.push({ type: "start", partial: message });
			stream.push({ type: "done", reason: message.stopReason, message });
			stream.end();
			return stream;
		};
		await e.session.prompt("Check wheel 1");
		assert.equal(e.proposal(), "local");
		assert.equal(e.session.getLastAssistantText(), "Proposed.");
	} finally {
		e.close();
		await rm(dir, { recursive: true, force: true });
	}
});

const stand = { id: "abc", ticket: "fresh", wheel: 1 };
function setup() {
	const sent = [];
	const handle = controller(
		async () => ({ stand }),
		async (message) => {
			sent.push(message);
			return { text: "received" };
		},
		async () => ({ proposal: stand.id, text: "ready" }),
	);
	return { handle, sent };
}
it("no implicit execution, only one confirmation per proposal", async () => {
	const { handle, sent } = setup();
	const { token } = await handle({ op: "plan", wheel: 1 });
	assert.ok(token);
	assert.equal(sent.length, 0);
	const req = { op: "confirm", token, wheel: 1, ticket: "fresh" };
	await Promise.all([handle(req), handle(req)]);
	await handle(req);
	assert.deepEqual(sent, [
		{ op: "pulse", id: "abc", wheel: 1, ticket: "fresh" },
	]);
});
it("stop invalidates pending requests and never replays them", async () => {
	const { handle, sent } = setup();
	const { token } = await handle({ op: "plan", wheel: 1 });
	await handle({ op: "stop" });
	await handle({ op: "confirm", token, wheel: 1, ticket: "fresh" });
	assert.deepEqual(sent, [{ op: "stop" }]);
});
it("no proposal upgrades from inspecting or unknown commands", async () => {
	const { handle, sent } = setup();
	for (const op of ["inspect", "drive", "bash", "confirm"])
		assert.equal((await handle({ op, wheel: 1 })).token, undefined);
	assert.equal(sent.length, 0);
});
