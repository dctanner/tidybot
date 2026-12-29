// Pi Roam Code Mode example. Review before running from the TidyBot checkout root.
// Use a 150000 ms script timeout. Call once with 'smoke', review it, then 'run'.
// Each invocation spends session model quota. No API key or model output in shell commands.
async function simulate(action) {
	if (!["smoke", "run"].includes(action)) throw Error("Choose smoke or run");
	const providers = await tools.pi__providers__model_provider__models({
		query: "gpt-6.3-astra",
	});
	const matches = providers.filter(
		(p) =>
			p.providerName === "OpenAI" &&
			p.models.some((m) => m.model === "gpt-6.3-astra"),
	);
	if (matches.length !== 1)
		throw Error("Select one authorized OpenAI provider first");
	const { provider } = matches[0];
	async function shell(command) {
		const result = await tools.bash({ command });
		if (result.exitCode !== 0) throw Error(result.output.slice(-1500));
		return result.output.trim();
	}
	const suffix = await shell("date -u +%Y%m%dT%H%M%S%N");
	if (!/^[0-9]+T[0-9]+$/.test(suffix)) throw Error("Unexpected clock format");
	const name = `pi-${action}-${suffix}`;
	const dir = `software/runs/astra_amp/${name}`;
	const log = `${dir}.log`;
	await shell(
		`umask 077; mkdir -p software/runs/astra_amp; (cd software/models/astra_amp && exec .venv/bin/tidybot ${action} --geometry cad --publish --provider pi-roam --out ../../runs/astra_amp/${name}) >${log} 2>&1 </dev/null &`,
	);
	let browser;
	for (let turn = 1; turn <= 13; turn++) {
		const path = `${dir}/.pi-exchange/${turn}`;
		const state = await shell(`for n in {1..150}; do
      if [ -d ${path} ]; then ls ${path}/*.part | wc -l; exit; fi
      if [ -f ${dir}/summary.json ]; then echo done; exit; fi
      sleep .1; done; tail -c 800 ${log}; exit 1`);
		if (state === "done") break;
		const count = Number(state);
		if (turn > 12 || !Number.isInteger(count) || count < 1 || count > 100)
			throw Error("Bad simulation request");
		const parts = await Promise.all(
			Array.from({ length: count }, (_, i) =>
				tools.read({ path: `${path}/${i}.part` }),
			),
		);
		const request = parts.join("");
		if (turn === 1) {
			browser = await tools.bash({
				command: "cd software/roam/tidybot-studio && npm run test:live",
			});
			if (browser.exitCode !== 0) throw Error(browser.output.slice(-1500));
		}
		const { reply } = await tools.tidybot__studio__simulation__turn({
			provider,
			request,
		});
		await tools.write({ path: `${path}/pending`, content: reply });
		await shell(`mv ${path}/pending ${path}/reply.json`);
	}
	const ui = browser;
	if (!ui || ui.exitCode !== 0)
		throw Error(ui?.output.slice(-1500) || "No published trial");
	const summary = JSON.parse(await tools.read({ path: `${dir}/summary.json` }));
	const replay = JSON.parse(
		await shell(
			`cd software/models/astra_amp && .venv/bin/python -m astra_amp.replay ../../runs/astra_amp/${name}`,
		),
	);
	const passed =
		action === "smoke"
			? summary.reason === "report_complete" && summary.turns === 2
			: summary.success && replay.physical_events.success;
	return { dir, passed, browser: "passed", summary, replay };
}
