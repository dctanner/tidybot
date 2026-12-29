// One isolated Pi episode for one operator intent. Neither tool can open a device.
import { join } from "node:path";
import { InMemoryCredentialStore } from "@earendil-works/pi-ai";
import {
	createAgentSession,
	DefaultResourceLoader,
	ModelRuntime,
	SessionManager,
	SettingsManager,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

export async function episode(dir, modelName, observe, wheel) {
	const runtime = await ModelRuntime.create({
		credentials: new InMemoryCredentialStore(),
		modelsPath: null,
		modelsStorePath: join(dir, "models-cache.json"),
		allowModelNetwork: false,
	});
	try {
		const [provider, id] = modelName.split(/\/(.*)/);
		const model = runtime.getModel(provider, id);
		if (!model) throw Error("Unrecognized PI_MODEL");
		const settingsManager = SettingsManager.inMemory({
			retry: { enabled: false },
		});
		const resourceLoader = new DefaultResourceLoader({
			cwd: dir,
			agentDir: dir,
			settingsManager,
			noContextFiles: true,
			noExtensions: true,
			noSkills: true,
			noPromptTemplates: true,
			noThemes: true,
			systemPrompt:
				"You are TidyBot on a physical Raspberry Pi. Call robot_status first. Report only observed facts, missing data and next checks in under 80 words. Only when explicitly asked for a matching raised wheel test, call propose_test once. This stages a request, never moves hardware. No other motion is available. Never claim safety clearance.",
		});
		await resourceLoader.reload();
		let observed, proposal;
		const tool = (name, description, fn) => ({
			name,
			label: name,
			description,
			parameters: Type.Object({}),
			async execute() {
				return {
					content: [{ type: "text", text: JSON.stringify(await fn()) }],
					details: {},
				};
			},
		});
		const tools = [
			tool(
				"robot_status",
				"Read host, sensor and local wheel permit status.",
				async () => {
					observed = await observe();
					const { host, state, stand, q, ticks } = observed;
					return {
						state,
						temperature: host?.temperature,
						adapters: host?.adapters?.length,
						cameras: host?.uvc?.length,
						q,
						ticks,
						raisedWheel: stand?.wheel ?? null,
					};
				},
			),
		];
		if (wheel)
			tools.push(
				tool(
					"propose_test",
					"Propose one positive 3 rpm, 150 ms test of the operator-selected hub.",
					async () => {
						if (!observed?.host || observed.stand?.wheel !== wheel || proposal)
							return "No matching permit";
						proposal = observed.stand.id;
						return "Proposed only. Operator confirmation required.";
					},
				),
			);
		const names = tools.map((t) => t.name);
		const { session } = await createAgentSession({
			cwd: dir,
			agentDir: dir,
			model,
			modelRuntime: runtime,
			resourceLoader,
			settingsManager,
			sessionManager: SessionManager.inMemory(dir),
			tools: names,
			customTools: tools,
		});
		const close = () => {
			session.dispose();
			runtime.dispose();
		};
		if (session.getActiveToolNames().sort().join() !== names.sort().join()) {
			close();
			throw Error("Unexpected tools");
		}
		return { session, close, proposal: () => proposal };
	} catch (e) {
		runtime.dispose();
		throw e;
	}
}

export async function runAgent(dir, model, observe, wheel, signal) {
	const agent = await episode(dir, model, observe, wheel);
	const abort = () => void agent.session.abort();
	signal.addEventListener("abort", abort, { once: true });
	try {
		signal.throwIfAborted();
		await agent.session.prompt(
			wheel
				? `Inspect status and propose one raised wheel ${wheel} commissioning test if permitted.`
				: "Inspect TidyBot status. What is connected and what is missing?",
		);
		signal.throwIfAborted();
		const last = agent.session.messages.at(-1);
		if (last?.role !== "assistant" || last.stopReason !== "stop")
			throw Error("Pi did not complete");
		return {
			text:
				agent.session.getLastAssistantText()?.slice(0, 1000) || "No response.",
			proposal: agent.proposal(),
		};
	} finally {
		signal.removeEventListener("abort", abort);
		agent.close();
	}
}
