// Local Responses fixture at the actual fetch boundary of the Pi SDK.
import { Socket } from "node:net";
import { appendFileSync } from "node:fs";
Socket.prototype.connect = () => {
	throw Error("network disabled");
};
let turn = 0;
globalThis.fetch = async (url, { body }) => {
	if (String(url) !== "https://api.openai.com/v1/responses")
		throw Error("unexpected URL");
	const data = JSON.parse(body);
	appendFileSync("requests.jsonl", JSON.stringify(data) + "\n");
	if (process.env.FAIL_OFFLINE)
		return new Response("unavailable", { status: 503 });
	const item = {
		type: "function_call",
		call_id: `call_${turn}`,
		id: `fc_${turn}`,
		name: turn ? "report_complete" : "inspect_view",
		arguments: turn ? '{"reason":"done"}' : '{"view":"wrist"}',
	};
	turn++;
	const usage = {
		input_tokens: 100,
		input_tokens_details: { cached_tokens: 0 },
		output_tokens: 15,
	};
	const events = [
		{ type: "response.output_item.done", output_index: 0, item },
		{
			type: "response.completed",
			response: { status: "completed", output: [item], usage },
		},
	];
	return new Response(
		events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join(""),
		{ headers: { "content-type": "text/event-stream" } },
	);
};
