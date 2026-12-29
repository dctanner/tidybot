import assert from "node:assert/strict";
import { it } from "node:test";
import { componentPage } from "@earendil-works/pi-roam/v1/testing/component";
import { Studio } from "../web.tsx";

it("does not offer hardware to a non-owner", async () => {
	const page = await componentPage({ as: "participant" });
	page.render(<Studio />);
	await page.screen.findByText("Owner access required.");
	assert.equal(page.screen.queryByRole("button", { name: "Studio workspace" }), null);
});

it("shows a monitor without robot commands with no tunnel", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<Studio />);
	await page.screen.findByText("MONITOR");
	await page.screen.findByText("Connect your Raspberry Pi");
	page.screen.getByText(/Wi-Fi · Robot offline/);
	assert.equal(page.screen.queryByText(/DDSM210|Raised wheel/), null);
	assert.equal(
		page.screen.queryByRole("button", { name: /plan test|inspect robot|stop test|confirm one wheel/i }),
		null,
	);
});
