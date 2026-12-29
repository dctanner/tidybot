// Opt in with node test/browser.mjs cameras while the SSH preview is live.
import assert from "node:assert/strict";
import { it } from "node:test";
import { componentPage } from "@earendil-works/pi-roam/v1/testing/component";
import { waitFor } from "@testing-library/dom";
import { Studio } from "../web.tsx";

for (const phone of [false, true]) {
	it(`decodes advancing front, wrist and depth previews without robot controls (${phone ? "phone" : "desktop"})`, async () => {
		const page = await componentPage({
			as: "owner",
			viewport: { phone, width: phone ? 390 : 1360, height: phone ? 844 : 960 },
		});
		page.render(<Studio />);
		await page.screen.findByText(/2 \/ 2 camera feeds/, {}, { timeout: 8000 });
		page.screen.getByText("MONITOR");
		const check = async (view: string, prior?: string) => {
			await waitFor(
				() => {
					const img = page.screen.getByAltText(view) as HTMLImageElement;
					assert.ok(img.naturalWidth === 640 && img.naturalHeight === 480 && img.src !== prior);
					assert.ok(img.width > 200 && img.getBoundingClientRect().right <= window.innerWidth);
				},
				{ timeout: 4500 },
			);
			return (page.screen.getByAltText(view) as HTMLImageElement).src;
		};
		const front = await check("front"),
			wrist = await check("wrist");
		await check("front", front);
		await check("wrist", wrist);
		await page.user.click(page.screen.getByRole("button", { name: "Show depth" }));
		const depth = await check("depth", front);
		await check("depth", depth);
		await page.user.click(page.screen.getByRole("button", { name: "Show RGB" }));
		await check("front", depth);
		assert.equal(page.screen.queryByText(/DDSM210|Raised wheel/), null);
		assert.equal(
			page.screen.queryByRole("button", { name: /plan test|inspect robot|stop test|confirm one wheel/i }),
			null,
		);
	});
}
