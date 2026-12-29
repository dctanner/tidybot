# TidyBot Studio

A native Pi Roam Home tile and owner-only physical robot console. The robot runs the standalone Pi agent; this plugin is a client. No remote agent tools. One trusted SSH socket at `~/.local/state/tidybot/roam.sock` on the Roam host. See `software/robot/README.md` in the TidyBot checkout for flashing, installation, safety prerequisites, limits and the tunnel. The connection is offline until configured; there is no simulator fallback.

Install this folder from Plugins. With Chrome available, develop here with `npm ci --ignore-scripts`, `npm run format`, `npm run check`, `npm test` and `npm run test:page`. The latter tests the disconnected state; do not run tests with a live robot tunnel.
