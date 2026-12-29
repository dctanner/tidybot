# TidyBot Studio

Install this folder from **Plugins → Add plugin** on the desktop running Pi Roam. Open **Home → TidyBot Studio** as an owner. The two views are separate; switching remounts the console. There is no automatic fallback.

- **Physical robot** — [install the robot service and start the private SSH tunnel](../../robot/README.md). The robot runs the standalone Pi SDK. The app talks only to `~/.local/state/tidybot/roam.sock`. Motion is locked unless a local operator prepares a single isolated wheel test. Software stop does not replace a physical cutoff.
- **Simulation** — [run a MuJoCo trial with `--publish`](../../docs/PI_HARNESS.md) on the Roam machine. The app reads the private latest sample at `~/.local/state/tidybot/sim.json`, shows front and wrist decision snapshots, model, transport, profile and joint positions, and clears stale feeds. No motor controls. For a 3D timeline, use the separate standalone Studio debugger.

**Session inference:** The plugin also registers a switchable TidyBot simulation tool for agents. `tidybot__studio__simulation__turn` sends one simulation turn to the session's authorized OpenAI provider. This can incur model charges. It has no filesystem, hardware or robot permissions. Use only for an authorized live simulation via [the Code Mode example](../pi-sim.js). New installations seed `turn` off. Follow the [session setup instructions](../../docs/PI_HARNESS.md) to enable it only for the intended session. Opening Studio does not call a model.

**Development:** With Node ≥26.15.1, from this folder, `npm ci --ignore-scripts`, `npm run format`, `npm run check`, `npm test`, `npm run test:page` (Chrome or Chromium, without a robot tunnel). `npm run test:live` requires a currently published `pi-roam` trial. It opens a Roam test server in Chrome and checks actual images and advancing samples. The test runner stages a clean source copy outside its host dependencies to reproduce the installed plugin layout.
