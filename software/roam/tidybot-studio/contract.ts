import { int, method, obj, Server, str } from "@earendil-works/pi-roam/v1";
import { toolSwitches } from "@earendil-works/pi-roam/v1/harness";
import { studioPlugin } from "./plugin.ts";

export const App = studioPlugin.app("app");
export const Robot = studioPlugin.remote("robot", {
	version: 1,
	params: {},
	hostAddress: () => Server(),
	admission: obj({}),
	state: {},
	methods: {
		status: method(obj({}), str()),
		network: method(obj({}), str()),
		scan: method(obj({ country: str({ min: 2, max: 2 }) }), str()),
		wifiKey: method(obj({}), str()),
		join: method(obj({ box: str({ min: 512, max: 512 }) }), str()),
		simulator: method(obj({}), str()),
		workbench: method(obj({}), str()),
		readStudio: method(obj({ path: str({ max: 4300 }) }), str()),
		inspect: method(obj({}), str()),
		plan: method(obj({ wheel: int() }), str()),
		confirm: method(obj({ wheel: int(), token: str(), ticket: str() }), str()),
		stop: method(obj({}), str()),
	},
});

export const SIM_TOOLS = ["turn"] as const;
// Viewing Studio must not give every new Roam installation a billable inference tool.
const switches = toolSwitches(SIM_TOOLS, "TidyBot simulation");
export const Simulation = studioPlugin.thing("simulation", {
	...switches,
	seed: { ...switches.seed, input: { disabled: [...SIM_TOOLS] } },
});
