// Explicit integration test during a published MuJoCo Pi trial. Not part of offline tests.
import assert from "node:assert/strict";
import { it } from "node:test";
import { componentPage } from "@earendil-works/pi-roam/v1/testing/component";
import { waitFor } from "@testing-library/dom";
import { Studio } from "../web.tsx";

it("Roam receives a live Pi episode and both simulated camera frames, never hardware controls", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<Studio />);
	await page.user.click(await page.screen.findByRole("button", { name: "Simulation" }));
	await page.screen.findByText("MUJOCO / LIVE", {}, { timeout: 8000 });
	await page.screen.findByText("SIMULATED / pi-roam");
	await page.screen.findByText("gpt-6.3-astra");
	assert.equal(page.screen.queryByText("Stop test"), null);
	const first = page.screen.getByText(/^Sample /).textContent;
	await waitFor(
		() => {
			assert.notEqual(page.screen.getByText(/^Sample /).textContent, first);
			for (const view of ["front", "wrist"]) {
				const img = page.screen.getByAltText(view) as HTMLImageElement;
				assert.equal(img.naturalWidth, 320);
				assert.equal(img.naturalHeight, 240);
			}
		},
		{ timeout: 5000 },
	);
});
