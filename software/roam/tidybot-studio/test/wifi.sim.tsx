// Opt in only on an Ethernet-connected Pi already set to UK. No joins or credentials.
import assert from "node:assert/strict";
import { it } from "node:test";
import { componentPage } from "@earendil-works/pi-roam/v1/testing/component";
import { Studio } from "../web.tsx";

it("owner can scan UK networks and see cameras without submitting any credentials", async () => {
	const page = await componentPage({ as: "owner", viewport: { width: 390, height: 844, phone: true } });
	page.render(<Studio />);
	await page.screen.findByText(/2 \/ 2 camera feeds/, {}, { timeout: 6500 });
	await page.user.click(page.screen.getByRole("button", { name: "Set up Wi-Fi" }));
	const country = (await page.screen.findByLabelText(
		/Country of operation/,
		{},
		{ timeout: 5000 },
	)) as HTMLSelectElement;
	assert.equal(country.value, "GB");
	assert.ok(country.options.length > 200);
	await page.user.click(page.screen.getByRole("button", { name: "Apply country & scan" }));
	const list = (await page.screen.findByLabelText(/Wi-Fi network/, {}, { timeout: 15000 })) as HTMLSelectElement;
	assert.ok(list.options.length > 1 && list.getBoundingClientRect().right <= window.innerWidth);
	assert.equal(page.screen.getByLabelText("Wi-Fi password").getAttribute("type"), "password");
	assert.ok(page.screen.getByRole("button", { name: "Connect Wi-Fi" }).hasAttribute("disabled"));
	page.screen.getByText("Motion locked");
});
