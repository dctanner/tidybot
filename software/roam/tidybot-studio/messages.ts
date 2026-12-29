import { studioPlugin } from "./plugin.ts";
export const messages = studioPlugin.messages({
	en: {
		title: "TidyBot Studio",
		toolsTitle: "TidyBot simulation",
		toolsNote: "Each turn uses the selected OpenAI provider and may incur charges. No robot access.",
		toolsHidden: "Simulation inference disabled.",
		turn: "Run one model turn",
	},
});
