import { connect } from "node:net";
import { generateKeyPairSync, randomUUID, privateDecrypt } from "node:crypto";

// A one-use challenge binds credentials to this Pi process. Roam transports ciphertext only.
export function wifi(run = helper) {
	let pair, pending;
	return async ({ op, country, box }) => {
		if (op === "network" || op === "scan") return run({ op, country });
		if (op === "wifiKey") {
			pair ??= generateKeyPairSync("rsa", { modulusLength: 3072 });
			pending = { nonce: randomUUID(), until: performance.now() + 45000 };
			return {
				key: pair.publicKey.export({ format: "jwk" }),
				nonce: pending.nonce,
			};
		}
		if (op === "join") {
			const challenge = pending;
			pending = undefined;
			try {
				if (
					!challenge ||
					performance.now() > challenge.until ||
					typeof box !== "string" ||
					box.length !== 512
				)
					throw Error();
				const data = JSON.parse(
					privateDecrypt(
						{ key: pair.privateKey, oaepHash: "sha256" },
						Buffer.from(box, "base64"),
					).toString(),
				);
				if (data.nonce !== challenge.nonce) throw Error();
				return run({
					op,
					ssid: data.ssid,
					password: data.password,
					security: data.security,
				});
			} catch {
				return { error: "Wi-Fi challenge expired. Please retry." };
			}
		}
		return { error: "Invalid network request." };
	};
}
function helper(request) {
	return new Promise((resolve) => {
		const s = connect("/run/tidybot-wifi.sock", () =>
			s.end(JSON.stringify(request)),
		);
		s.setTimeout(32500, () => s.destroy());
		s.on("error", () => s.destroy());
		let out = "";
		s.setEncoding("utf8");
		s.on("data", (chunk) => {
			out += chunk;
			if (out.length > 32768) s.destroy();
		});
		s.on("close", () => {
			try {
				resolve(JSON.parse(out));
			} catch {
				resolve({
					error: "Wi-Fi setup unavailable. Check the helper on the Pi.",
				});
			}
		});
	});
}
