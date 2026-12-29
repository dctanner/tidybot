// One process / Pi session per MuJoCo episode. The Python host owns the physics,
// sandbox, validation, deadline, billing and score. Only JSON crosses this pipe.
import { createInterface } from "node:readline";
import { createAssistantMessageEventStream } from "@earendil-works/pi-ai";
import { openSession } from "./harness.mjs";

const lines = createInterface({ input: process.stdin, crlfDelay: Infinity })[
	Symbol.asyncIterator
]();
async function read() {
	const { value, done } = await lines.next();
	if (done) throw Error("closed");
	return JSON.parse(value);
}
function send(message) {
	process.stdout.write(JSON.stringify(message) + "\n");
}
function observation(frame) {
	return [
		{
			type: "text",
			text: JSON.stringify({ measurements: frame.state, result: frame.result }),
		},
		...frame.images.map((data) => ({
			type: "image",
			mimeType: "image/png",
			data,
		})),
	];
}

// A session-authorized Roam provider never gives this process its OpenAI credential.
function viaStudio(runtime, id) {
	const model = runtime.getModel("openai", id);
	runtime.registerProvider("studio", {
		api: "tidybot-studio",
		baseUrl: "stdio://studio",
		apiKey: "local-pipe",
		models: [{ ...model, api: "tidybot-studio", baseUrl: "stdio://studio" }],
		streamSimple(local, context) {
			const stream = createAssistantMessageEventStream();
			send({
				inference: {
					systemPrompt: context.messages[0].sections.preamble,
					messages: context.messages.filter((m) => m.role !== "system"),
					tools: context.messages[0].toolsAdded,
				},
			});
			void read()
				.then(({ reply }) => {
					if (
						reply.model !== id ||
						!["stop", "toolUse"].includes(reply.stopReason)
					)
						throw Error("provider");
					const message = {
						...reply,
						api: local.api,
						provider: local.provider,
					};
					stream.push({ type: "start", partial: message });
					stream.push({ type: "done", reason: message.stopReason, message });
					stream.end();
				})
				.catch(() => {
					send({ error: "pi_roam_inference" });
					process.exitCode = 1;
					process.stdin.destroy();
				});
			return stream;
		},
	});
}

async function run() {
	const initial = await read();
	const seen = new Set();
	let turn = 0,
		last;
	const tools = initial.tools.map(({ name, description, parameters }) => ({
		name,
		label: name,
		description,
		parameters,
		executionMode: "sequential",
		async execute(id, args) {
			const calls = last?.content.filter((b) => b.type === "toolCall");
			if (
				!id ||
				seen.has(id) ||
				calls?.length !== 1 ||
				calls[0].id !== id ||
				last.stopReason !== "toolUse"
			) {
				send({ error: "pi_invalid_tool_batch" });
				return { content: [], details: {}, terminate: true };
			}
			seen.add(id);
			const u = last.usage;
			send({
				call: { id, name, args },
				usage: [u.input + u.cacheRead + u.cacheWrite, u.output],
			});
			// A terminal decision closes the pipe. Otherwise the next host snapshot
			// and actual execution result become this tool's output, including images.
			const next = await read();
			return { content: observation(next), details: {} };
		},
	}));
	const agent = await openSession(
		process.cwd(),
		`${initial.roam ? "studio" : "openai"}/${initial.model}`,
		initial.brief,
		tools,
		initial.roam ? (runtime) => viaStudio(runtime, initial.model) : undefined,
	);
	try {
		const { session } = agent;
		session.subscribe((e) => {
			if (e.type === "message_end" && e.message.role === "assistant")
				last = e.message;
		});
		const stream = session.agent.streamFunction;
		session.agent.streamFunction = (model, context, opts) => {
			// Never make a second request without a host result and a new budget reservation.
			if (turn !== seen.size || turn >= 12) throw Error("unapproved request");
			const expected = turn++ === 0 ? "inspect_view" : "report_complete";
			const messages = context.messages.map((message, i) => {
				if (message.role === "system" && message.toolsAdded && initial.smoke)
					return {
						...message,
						toolsAdded: message.toolsAdded.filter((t) => t.name === expected),
					};
				if (i < context.messages.length - 1 && Array.isArray(message.content))
					return {
						...message,
						content: message.content.filter((b) => b.type !== "image"),
					};
				return message;
			});
			return stream(
				model,
				{ ...context, messages },
				{ ...opts, maxTokens: 2048, maxRetries: 0, transport: "sse" },
			);
		};
		const [text, ...images] = observation(initial);
		await session.prompt(text.text, { images });

		send({ error: "pi_expected_tool" });
	} finally {
		agent.close();
	}
}
try {
	await run();
} catch {
	send({ error: "pi_runtime" });
}
