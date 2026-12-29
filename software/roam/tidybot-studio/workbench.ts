// This is not an HTTP proxy: only this account's local Studio socket and the
// read-only GET resources used by the shared workbench are reachable.
import { lstat } from "node:fs/promises";
import { get } from "node:http";
import { homedir } from "node:os";
import { join } from "node:path";
import { studioPlugin } from "./plugin.ts";

export const framePath = studioPlugin.route("workbench");
const state = join(homedir(), ".local/state/tidybot");
const resources = [
	/^\/api\/(index|live-scene|maps)$/,
	/^\/api\/(state|reference)\/(usb|pi|sim)$/,
	/^\/api\/mesh\/[0-9a-f]{24}$/,
	/^\/api\/run\/[0-9a-f]{20}$/,
	/^\/api\/frame\/[0-9a-f]{20}\/\d{3}-(front|wrist)\.png$/,
	/^\/api\/depth\/[0-9a-f]{20}\/\d{3}$/,
	/^\/api\/maps\/[a-zA-Z0-9_-]{1,96}(?:\?preview=[%a-zA-Z0-9_.!~*'()-]{1,4088})?$/,
];
export function allowed(path: string) {
	return resources.some((re) => re.test(path));
}

export async function studioSocket(dir = state) {
	const socketPath = join(dir, "studio.sock");
	const [folder, socket] = await Promise.all([lstat(dir), lstat(socketPath)]);
	if (
		!folder.isDirectory() ||
		!socket.isSocket() ||
		[folder, socket].some((s) => s.uid !== process.getuid?.() || s.mode & 0o077)
	)
		throw Error("Not a private Studio socket");
	return socketPath;
}

export async function resource(path: string, dir = state): Promise<Buffer> {
	if (path !== "/workbench" && !allowed(path)) throw Error("Not a Studio resource");
	const socketPath = await studioSocket(dir);
	return new Promise((resolve, reject) => {
		const req = get(
			{
				socketPath,
				path,
				agent: false,
				headers: { host: "localhost:0" },
				signal: AbortSignal.timeout(path.startsWith("/api/state/") ? 1550 : 14500),
			},
			(res) => {
				const size = Number(res.headers["content-length"]);
				const fail = () => reject(Error("Invalid Studio response"));
				res.on("error", fail);
				if (res.statusCode !== 200 || !Number.isSafeInteger(size) || size <= 0 || size > 12000000) {
					res.destroy();
					fail();
					return;
				}
				const chunks: Buffer[] = [];
				let total = 0;
				res.on("data", (chunk: Buffer) => {
					total += chunk.length;
					if (total > size) {
						res.destroy();
						fail();
					} else chunks.push(chunk);
				});
				res.on("end", () => (total === size ? resolve(Buffer.concat(chunks)) : fail()));
			},
		);
		req.on("error", reject);
	});
}
