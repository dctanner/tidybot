import { contribute, defineFacet } from "@earendil-works/pi-roam/v1";
import { switchesValue } from "@earendil-works/pi-roam/v1/harness";
import { admitOwner, Http } from "@earendil-works/pi-roam/v1/server";
import { serveToolSwitches } from "@earendil-works/pi-roam/v1/server/harness";
import { SignIns } from "@earendil-works/pi-roam/v1/server/sign-in";
import { call } from "./bridge.ts";
import { Robot, SIM_TOOLS, Simulation } from "./contract.ts";
import { studioPlugin } from "./plugin.ts";
import { simulation } from "./simulation.ts";
import { verifyWifi } from "./verify.ts";
import { allowed, framePath, resource, studioSocket } from "./workbench.ts";

export default defineFacet((host) => {
	serveToolSwitches(host, Simulation, SIM_TOOLS, enabled);
	contribute(host, studioPlugin.id("workbench"), (self) => {
		self.contribute(Http, {
			csp: { "frame-src": ["'self'"] },
			routes: {
				[`GET ${framePath}`]: {
					handler: async (request, ctx) => {
						// Check admission again for the one-use signed URL. The frame only gets
						// application assets here. All data requests need the owner's live hold.
						try {
							await ctx.get(Robot, {});
						} catch {
							return { kind: "error", status: 403 };
						}
						try {
							const body = (await resource("/workbench")).toString("utf8");
							const parent = request.framer ? ` ${request.framer}` : "";
							return {
								kind: "html",
								body,
								headers: {
									"Content-Security-Policy": `sandbox allow-scripts allow-downloads allow-forms; default-src 'none'; script-src 'unsafe-inline' data:; style-src 'unsafe-inline'; img-src data: blob:; frame-ancestors 'self'${parent}; base-uri 'none'; form-action 'none'`,
									"Cache-Control": "no-store",
									"Referrer-Policy": "no-referrer",
								},
							};
						} catch {
							return { kind: "error", status: 503 };
						}
					},
				},
			},
		});
	});
	host.serve(
		Robot,
		() => ({
			status: () => call("status"),
			network: async () => verifyWifi(await call("network")),
			scan: ({ country }) => call("scan", { country }),
			wifiKey: () => call("wifiKey"),
			join: async ({ box }) => verifyWifi(await call("join", { box })),
			simulator: () => simulation(),
			workbench: async (_, ctx) => {
				const person = ctx.principal;
				if (person?.kind !== "person" || !person.signIn) return "";
				try {
					await studioSocket();
				} catch {
					return "";
				}
				return (await (await ctx.get(SignIns, {})).urlToken({ signIn: person.signIn, path: framePath }, ctx)).url;
			},
			readStudio: async ({ path }) => {
				if (!allowed(path)) return "";
				try {
					return (await resource(path)).toString("base64");
				} catch {
					return "";
				}
			},
			inspect: () => call("inspect"),
			stop: () => call("stop"),
			plan: ({ wheel }) => call("plan", { wheel }),
			confirm: ({ wheel, token, ticket }) => call("confirm", { wheel, token, ticket }),
		}),
		{ admit: admitOwner },
	);
});

const enabled = studioPlugin.thingValue(Simulation, "switches", switchesValue(SIM_TOOLS));
