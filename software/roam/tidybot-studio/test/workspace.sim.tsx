// The cross-origin frame is driven externally by tools/check_studio.py --roam.
import { it } from "node:test";
import { componentPage } from "@earendil-works/pi-roam/v1/testing/component";
import { waitFor } from "@testing-library/dom";
import { Studio } from "../web.tsx";

it("opens the full Studio workbench in an owner session", async () => {
	const page = await componentPage({ as: "owner", viewport: { width: 1360, height: 960, phone: false } });
	page.render(<Studio />);
	await page.user.click(await page.screen.findByRole("button", { name: "Studio workspace" }));
	await waitFor(
		() => {
			if (document.body.dataset.parity !== "passed") throw Error("Waiting for Studio browser checks");
		},
		{ timeout: 105000 },
	);
});
