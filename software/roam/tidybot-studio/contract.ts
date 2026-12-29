import { int, method, obj, Server, str } from "@earendil-works/pi-roam/v1";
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
		inspect: method(obj({}), str()),
		plan: method(obj({ wheel: int() }), str()),
		confirm: method(obj({ wheel: int(), token: str(), ticket: str() }), str()),
		stop: method(obj({}), str()),
	},
});
