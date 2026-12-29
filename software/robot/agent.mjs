import { Type } from "typebox";
import { openSession } from "./harness.mjs";
export async function episode(dir, modelName, observe, wheel) {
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
					calibration: observed.calibration,
					motors: observed.motors,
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
	return {
		...(await openSession(
			dir,
			modelName,
			"You are TidyBot on a physical Raspberry Pi. Call robot_status first. For incomplete calibration or changed cameras suggest the TidyBot Robot SSH session and Studio guide. Never calibrate or infer a pose here. Report only observed facts, missing data and next checks in under 80 words. Only when explicitly asked for a matching raised wheel test, call propose_test once. This stages a request, never moves hardware. No other motion is available. Never claim safety clearance.",
			tools,
		)),
		proposal: () => proposal,
	};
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
