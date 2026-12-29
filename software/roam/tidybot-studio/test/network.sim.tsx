// Opt in on a Pi with Wi-Fi connected. No scan, network change or credential entry.
import assert from "node:assert/strict";
import { it } from "node:test";
import { componentPage } from "@earendil-works/pi-roam/v1/testing/component";
import { waitFor } from "@testing-library/dom";
import { Studio } from "../web.tsx";

for (const phone of [false, true]) {
	it(`shows connected Wi-Fi before opening setup (${phone ? "phone" : "desktop"})`, async () => {
		const page = await componentPage({
			as: "owner",
			viewport: { phone, width: phone ? 390 : 1360, height: phone ? 844 : 960 },
		});
		page.render(<Studio />);
		const button = await page.screen.findByRole("button", { name: "Set up Wi-Fi" });
		const card = button.closest("section");
		assert.ok(card);
		await waitFor(
			() => {
				assert.ok(card.querySelector("bdi")?.textContent?.trim());
				assert.ok(/· (?:\d+\.){3}\d+/.test(card.textContent));
			},
			{ timeout: 8000 },
		);
		assert.equal(button.getAttribute("aria-expanded"), "false");
		assert.ok(card.getBoundingClientRect().right <= window.innerWidth);
	});
}
