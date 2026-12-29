// One inference request, with the session's own model and authorization. No file, shell or robot access.
import { agentTool, defineFacet, obj, str } from "@earendil-works/pi-roam/v1";
import { defineTool, switchedTools, switchesTools } from "@earendil-works/pi-roam/v1/worker/harness";
import { SIM_TOOLS, Simulation } from "./contract.ts";

export default defineFacet((_host, self) => {
	switchedTools(self, Simulation, [
		defineTool({
			name: agentTool(Simulation.name, "turn"),
			description:
				"One billable OpenAI Astra inference for an explicitly requested TidyBot MuJoCo trial. Pass an unmodified Pi simulation request and the session OpenAI provider ID. No hardware or shell access.",
			parameters: obj({ provider: str(), request: str({ max: 4000000 }) }),
			structuredOutputSchema: obj({ reply: str() }),
			execute: async ({ provider, request }, api, ctx) => {
				const input = JSON.parse(request);
				const model = api.models.getModel(provider, "gpt-6.3-astra");
				if (!model || model.api !== "openai-responses") throw Error("Select the OpenAI Astra provider.");
				if (
					!input.systemPrompt?.includes("TidyBot") ||
					!Array.isArray(input.messages) ||
					!input.tools?.length ||
					!input.tools.every((tool: { name: string }) =>
						["inspect_view", "run_program", "report_complete", "give_up"].includes(tool.name),
					)
				)
					throw Error("Expected TidyBot simulation tools");
				const result = await api.models.completeSimple(
					model,
					{ systemPrompt: input.systemPrompt, messages: input.messages, tools: input.tools },
					{ signal: ctx.abortSignal, maxRetries: 0, maxTokens: 2048, reasoning: "medium", transport: "sse" },
				);
				// Do not include provider diagnostics, request headers or credentials in the reply.
				const reply = JSON.stringify({
					role: "assistant",
					model: result.model,
					content: result.content.filter((b) => b.type === "toolCall" || b.type === "text"),
					stopReason: result.stopReason,
					usage: result.usage,
					timestamp: result.timestamp,
				});
				return {
					output: [{ type: "text" as const, text: result.stopReason }],
					structuredOutput: { reply },
					usage: result.usage,
				};
			},
		}),
	]);
	switchesTools(self, Simulation, {
		description: "Opt-in Pi inference for TidyBot simulation, never hardware.",
		names: SIM_TOOLS,
		seed: "TidyBot simulation",
	});
});
