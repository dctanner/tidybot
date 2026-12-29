import assert from "node:assert/strict";
import { it } from "node:test";
import { wifi } from "../wifi.mjs";
import { controller } from "../server.mjs";
it("a sealed Wi-Fi join goes only to the network helper and cannot be replayed", async () => {
	const requests = [];
	const handle = controller(
		async () => ({ stand: null }),
		assert.fail,
		assert.fail,
		wifi(async (request) => {
			requests.push(request);
			return { ip: "192.168.0.90" };
		}),
	);
	const {
		wifi: { key, nonce },
	} = await handle({ op: "wifiKey" });
	const pub = await crypto.subtle.importKey(
		"jwk",
		key,
		{ name: "RSA-OAEP", hash: "SHA-256" },
		false,
		["encrypt"],
	);
	const data = {
		ssid: "Tést",
		password: "not-a-real-password",
		security: "sae",
	};
	const raw = new TextEncoder().encode(JSON.stringify({ ...data, nonce }));
	const box = Buffer.from(
		await crypto.subtle.encrypt({ name: "RSA-OAEP" }, pub, raw),
	).toString("base64");
	const joined = await handle({ op: "join", box });
	assert.deepEqual(joined, { wifi: { ip: "192.168.0.90" } });
	assert.ok((await handle({ op: "join", box })).wifi.error);
	assert.deepEqual(requests, [{ op: "join", ...data }]);
});
it("wireless configuration is locked while a local wheel permit is active", async () => {
	const handle = controller(
		async () => ({ stand: { wheel: 1 } }),
		assert.fail,
		assert.fail,
		assert.fail,
	);
	for (const op of ["wifiKey", "join", "scan"])
		assert.match((await handle({ op })).wifi.error, /wheel/);
});
