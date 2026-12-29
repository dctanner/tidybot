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

import { Aim, type Calibration, Guide, order } from "../guide.tsx";

const calibration: Calibration = {
	step: "idle",
	part: null,
	parts: { arm: "missing", front: "missing", wrist: "missing" },
	needs: ["arm", "front", "wrist"],
	count: 0,
	total: 13,
	hint: "",
	prompt: "",
	paused: false,
};

it("offers the robot chat and correct print, not a setup command", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<Guide guide={calibration} locked={false} />);
	await page.screen.findByText(/Guide me through calibration/);
	assert.match(page.screen.getByRole("link").getAttribute("href") ?? "", /TidyBot-grid-A4.pdf$/);
	assert.equal(page.screen.queryByRole("button"), null);
});
it("fits the side-view reference on a phone", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(<Guide guide={{ ...calibration, part: "arm", step: "reach" }} locked={false} />);
	const diagram = await page.screen.findByRole("img", { name: /Side view/ });
	assert.ok(diagram.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText(/28 mm ahead/);
	page.screen.getByText(/Never force/);
});
it("prioritises the hand camera and gives live feedback during a scan", async () => {
	const page = await componentPage({ as: "owner" });
	const guide: Calibration = { ...calibration, part: "wrist", step: "scanning", count: 12, hint: "Hold it still." };
	assert.equal(order(guide)[0], "wrist");
	page.render(
		<>
			<Guide guide={guide} locked={false} />
			<Aim count={12} />
		</>,
	);
	await page.screen.findByText(/Final check/);
	page.screen.getByText("Hold it still.");
	page.screen.getByRole("img", { name: /Suggested position/ });
	assert.equal((page.screen.getByRole("progressbar") as HTMLProgressElement).value, 12);
});
