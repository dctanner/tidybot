// Shared, in-memory Pi harness. Callers supply disjoint tool sets and explicit models.
import { join } from "node:path";
import { InMemoryCredentialStore } from "@earendil-works/pi-ai";
import {
	createAgentSession,
	DefaultResourceLoader,
	ModelRuntime,
	SessionManager,
	SettingsManager,
} from "@earendil-works/pi-coding-agent";
export async function openSession(
	dir,
	modelName,
	systemPrompt,
	tools,
	configure,
) {
	const runtime = await ModelRuntime.create({
		credentials: new InMemoryCredentialStore(),
		modelsPath: null,
		modelsStorePath: join(dir, "models-cache.json"),
		allowModelNetwork: false,
	});
	try {
		configure?.(runtime);
		const [provider, id] = modelName.split(/\/(.*)/);
		const model = runtime.getModel(provider, id);
		if (!model) throw Error("Unrecognized PI_MODEL");
		const settingsManager = SettingsManager.inMemory({
			retry: { enabled: false },
			cacheWarming: "off",
			compaction: { enabled: false },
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
			systemPrompt,
		});
		await resourceLoader.reload();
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
		return { session, close };
	} catch (e) {
		runtime.dispose();
		throw e;
	}
}
