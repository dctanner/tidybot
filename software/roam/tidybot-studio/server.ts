import { defineFacet } from "@earendil-works/pi-roam/v1";
import { switchesValue } from "@earendil-works/pi-roam/v1/harness";
import { admitOwner } from "@earendil-works/pi-roam/v1/server";
import { serveToolSwitches } from "@earendil-works/pi-roam/v1/server/harness";
import { call } from "./bridge.ts";
import { Robot, SIM_TOOLS, Simulation } from "./contract.ts";
import { studioPlugin } from "./plugin.ts";
import { simulation } from "./simulation.ts";

export default defineFacet((host) => {
	serveToolSwitches(host, Simulation, SIM_TOOLS, enabled);
	host.serve(
		Robot,
		() => ({
			status: () => call("status"),
			simulator: () => simulation(),
			inspect: () => call("inspect"),
			stop: () => call("stop"),
			plan: ({ wheel }) => call("plan", { wheel }),
			confirm: ({ wheel, token, ticket }) => call("confirm", { wheel, token, ticket }),
		}),
		{ admit: admitOwner },
	);
});

const enabled = studioPlugin.thingValue(Simulation, "switches", switchesValue(SIM_TOOLS));
