import { defineFacet } from "@earendil-works/pi-roam/v1";
import { admitOwner } from "@earendil-works/pi-roam/v1/server";
import { call } from "./bridge.ts";
import { Robot } from "./contract.ts";
export default defineFacet((host) => {
	host.serve(
		Robot,
		() => ({
			status: () => call("status"),
			inspect: () => call("inspect"),
			stop: () => call("stop"),
			plan: ({ wheel }) => call("plan", { wheel }),
			confirm: ({ wheel, token, ticket }) => call("confirm", { wheel, token, ticket }),
		}),
		{ admit: admitOwner },
	);
});
