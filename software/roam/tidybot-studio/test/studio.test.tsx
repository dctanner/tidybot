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

it("shows a locked console with no tunnel", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<Studio />);
	await page.screen.findByText("Motion locked");
	await page.screen.findByText("Connect your Raspberry Pi");
});
