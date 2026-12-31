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
	stage: "robot",
	part: null,
	parts: {
		cables: "missing",
		arm: "missing",
		front: "missing",
		wrist: "missing",
		powered: "pending",
		qualification: "pending",
	},
	needs: ["cables", "arm", "front", "wrist"],
	count: 0,
	total: 4,
	hint: "",
	prompt: "",
	paused: false,
};

it("offers three stages and chat without premature sheet placement", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<Guide guide={calibration} locked={false} />);
	await page.screen.findByText(/Guide me through calibration/);
	assert.equal(page.screen.queryByRole("link"), null);
	const steps = page.screen.getByRole("list", { name: "Calibration stages" });
	assert.equal(steps.children.length, 3);
	assert.match(steps.textContent ?? "", /Robot checks.*Arm and wheels.*Cameras/);
	assert.equal(page.screen.queryByRole("button"), null);
});
it("fits the side-view reference on a phone", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(<Guide guide={{ ...calibration, part: "arm", stage: "motors", step: "pose" }} locked={false} />);
	const diagram = await page.screen.findByRole("img", { name: /Side view/ });
	assert.ok(diagram.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText("≈ 90°");
	page.screen.getByText("Blocked wheels");
	page.screen.getByText("Level surface");
	page.screen.getByText("Books");
	assert.match(diagram.getAttribute("aria-label") ?? "", /forearm resting on a stack of books/);
	assert.match(diagram.getAttribute("aria-label") ?? "", /SO-101 hinged upper jaw open above the fixed lower finger/);
	page.screen.getByText("Straight wrist");
	page.screen.getByText("Open fingers");
	page.screen.getByText(/not a setting for all five motors/);
	page.screen.getByText(/pause rather than moving the arm/);
	page.screen.getByText(/Don’t adjust the books while the robot is plugged in/);
	assert.equal(page.screen.queryByText(/28 mm|resting position|cut off separately|disconnected/i), null);
});
it("shows live front camera feedback during a stationary scan", async () => {
	const page = await componentPage({ as: "owner" });
	const guide: Calibration = {
		...calibration,
		part: "front",
		step: "scanning",
		stage: "cameras",
		count: 3,
		seen: [21, 34],
		hint: "Hold it still.",
	};
	assert.equal(order(guide)[0], "front");
	page.render(
		<>
			<Guide guide={guide} locked={false} />
			<Aim
				dots={[
					[0, 140, 80],
					[1, 400, 300],
				]}
			/>
		</>,
	);
	await page.screen.findByText(/automatic frames · Left 21 · Right 34/);
	page.screen.getByText("Hold it still.");
	page.screen.getByText(/outside the robot’s reach/);
	page.screen.getByRole("img", { name: /Codes seen/ });
	assert.equal((page.screen.getByRole("progressbar") as HTMLProgressElement).value, 3);
});

import { MotorCard, OfflineLeads } from "../motors.tsx";

it("shows separate arm and wheel numbers without motor controls", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	const rows = (parts: string[]) =>
		parts.map((name, i) => ({ name, id: i + 1, at: null, last: "unchecked" as const }));
	page.render(
		<MotorCard
			locked={false}
			motors={{
				step: "remove",
				prompt: "Turn off all power.",
				connected: 2,
				arm: rows(["shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]),
				wheels: rows(["left", "right"]),
			}}
		/>,
	);
	const diagram = await page.screen.findByRole("img", { name: /Lower board/ });
	assert.ok(diagram.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText("1 · Shoulder");
	page.screen.getByText("5 · Fingers");
	page.screen.getByText("1 · Left wheel");
	page.screen.getByText("2 · Right wheel");
	assert.equal(page.screen.getAllByText("Not tested").length, 7);
	assert.equal(page.screen.queryByRole("button"), null);
});

it("places cable identification in the main guide before the arm reference", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			guide={{ ...calibration, part: "cables", step: "remove", prompt: "Shut down the Pi normally first." }}
			locked={false}
		/>,
	);
	await page.screen.findByText("Identify the arm cable");
	assert.equal(page.screen.getByText("Robot checks").getAttribute("aria-current"), "step");
	page.screen.getByRole("img", { name: /Lower board.*USB, not GPIO.*UPS 5 V powers Pi USB-C/ });
	page.screen.getByText("UPS · 5 V out");
	page.screen.getByText(/Shut down/);
	assert.equal(page.screen.queryByText(/Line up the elbow/), null);
});

it("does not show cable removal instructions to a newly plugged-in user", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(
		<Guide
			locked={false}
			guide={{ ...calibration, step: "safety", part: "cables", prompt: "Leave both cables connected." }}
		/>,
	);
	await page.screen.findByText("Leave both cables connected.");
	page.screen.getByText("On hold");
	assert.equal(page.screen.queryByRole("img"), null);
	assert.equal(page.screen.queryByText(/unplug|reply in|disconnect/i), null);
});

it("keeps the book-supported reference separate from powered tests", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			locked={false}
			guide={{
				...calibration,
				stage: "motors",
				step: "stand",
				part: "powered",
				stand: { stage: "electrical", verified: [], prompt: "The books are only for checking the arm’s position." },
			}}
		/>,
	);
	await page.screen.findByText("Motor tests on hold");
	page.screen.getByText("On hold");
	page.screen.getByText(/Don’t move the arm by hand or remove the books/);
	page.screen.getByText(/don’t need to reply to save your place/);
	page.screen.getByText(/How does one arm recording work/).click();
	page.screen.getByText(/in one session, in any order/);
	page.screen.getByText(/Leave the books in place/);
	page.screen.getByText(/View the earlier arm position/).click();
	page.screen.getByRole("img", { name: /Side view: blocked wheels on a level surface/ });
	page.screen.getByText(/What must be checked first/).click();
	await page.screen.findByText(/separate emergency switch cuts power/);
	page.screen.getByText(/rolling or tipping/);
	page.screen.getByText(/each joint’s middle/);
	assert.equal(page.screen.queryByText(/fixture|approved setup|I have a stand/i), null);
	const link = page.screen.getByRole("link", { name: /motor test instructions/ });
	assert.match(link.getAttribute("href") ?? "", /README.md#local-stand-procedure$/);
	assert.ok(link.getBoundingClientRect().right <= window.innerWidth);
	assert.equal(page.screen.queryByText(/qualified operator|waiting for|stand check in progress/i), null);
	assert.equal(page.screen.queryByRole("button"), null);
	assert.equal(page.screen.queryByRole("textbox"), null);
});

it("shows powered verification as a stand stage, not a motor control or a pass", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(
		<Guide
			locked={false}
			guide={{
				...calibration,
				part: "powered",
				step: "stand",
				stage: "motors",
				stand: { stage: "right", verified: ["arm", "ranges", "left"], prompt: "Only the right wheel." },
			}}
		/>,
	);
	await page.screen.findByText("Check the right wheel");
	assert.equal(page.screen.getAllByText("Verified").length, 1);
	assert.equal(page.screen.getAllByText("Range recorded").length, 5);
	page.screen.getByText(/Continue at the Pi only if you’re trained/);
	assert.equal(page.screen.queryByRole("link"), null);
	assert.equal(page.screen.queryByRole("button"), null);
	assert.equal(page.screen.queryByText("Qualification review recorded"), null);
});

it("shows the same-boot USB-only check without asking to cut board power", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			guide={{
				...calibration,
				part: "cables",
				step: "usb_restore",
				prompt: "Reconnect only the original USB cable.",
			}}
			locked={false}
		/>,
	);
	await page.screen.findByText("Reconnect the arm USB cable");
	page.screen.getByText(/No reboot/);
	page.screen.getByText("Same USB cable");
	assert.equal(page.screen.queryByText(/shut down/i), null);
	assert.equal(page.screen.queryByRole("button"), null);
});

it("shows the two leads without asking users to certify hot plugging", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			guide={{ ...calibration, part: "cables", step: "cold_check", prompt: "Can you see both leads?" }}
			locked={false}
		/>,
	);
	await page.screen.findByText("Find the two arm board leads");
	const svg = page.screen.getByRole("img", { name: /Lower arm board/ });
	assert.ok(svg.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText("1 · USB to Pi");
	page.screen.getByText("2 · Power in");
	page.screen.getByText(/two restarts/);
	assert.equal(page.screen.queryByText(/technician|hot.plug|no reboot/i), null);
});

it("keeps the two-lead reminder visible while the Pi is off", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<OfflineLeads step="power_out" />);
	await page.screen.findByText(/doesn’t mean power is off/);
	page.screen.getByText(/USB cable at the Pi and its power lead at the board/);
	assert.equal(page.screen.queryByRole("button"), null);
});

it("highlights only the top USB-C data cable on a phone, with power and the middle board left alone", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			guide={{ ...calibration, part: "cables", step: "top_check", prompt: "Leave everything connected for now." }}
			locked={false}
		/>,
	);
	await page.screen.findByText("Find the top board’s USB-C cable");
	const svg = page.screen.getByRole("img", { name: /Top wheel board USB-C data cable/ });
	assert.ok(svg.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText("Arm · middle");
	page.screen.getByText(/UPS → Pi power/);
	page.screen.getByText(/Leave both power leads and the middle board connected/);
	assert.equal(page.screen.queryByText(/two restarts|unplug just|arm board leads/i), null);
});

it("waits for confirmation rather than repeating the top USB-C removal", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(<Guide guide={{ ...calibration, part: "cables", step: "top_unplugged" }} locked={false} />);
	await page.screen.findByText(/One board detected · leave the cable out/);
	page.screen.getByRole("img", { name: /Top wheel board/ });
	assert.equal(page.screen.queryByText(/Unplug just|Reconnect the top/i), null);
	assert.equal(page.screen.queryByRole("button"), null);
});

it("distinguishes a saved visual reference from servo verification", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(
		<Guide
			guide={{
				...calibration,
				part: "front",
				stage: "cameras",
				step: "paper",
				parts: { ...calibration.parts, arm: "visual" },
			}}
			locked={false}
		/>,
	);
	(await page.screen.findByText("View details")).click();
	await page.screen.findByText("visual");
	assert.equal(page.screen.queryByText("verified"), null);
	assert.equal(page.screen.queryByRole("img", { name: /Side view/ }), null);
});

it("shows one measured placement and a fold instead of 13 moves", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(<Guide guide={{ ...calibration, part: "front", stage: "cameras", step: "paper" }} locked={false} />);
	const image = (await page.screen.findByRole("img", { name: /3D view: TidyBot/ })) as HTMLImageElement;
	await image.decode();
	assert.match(page.screen.getByRole("link").getAttribute("href") ?? "", /TidyBot-book-A4.pdf$/);
	assert.equal(image.naturalWidth, 1360);
	assert.ok(image.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText(/No cutting/);
	page.screen.getByText(/See measurements from above/).click();
	const svg = await page.screen.findByRole("img", { name: /600 mm from the shoulder/ });
	assert.ok(svg.getBoundingClientRect().right <= window.innerWidth);
	page.screen.getByText(/Print one landscape/);
	page.screen.getByText(/not the bumper/);
	assert.equal(page.screen.queryByText(/tilt|13 views|trim/i), null);
});
it("tracks all five joints together without counting detected spans as calibration", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			locked={false}
			guide={{
				...calibration,
				step: "stand",
				part: "powered",
				stage: "motors",
				stand: {
					stage: "sampling",
					session: "recording",
					target: "arm",
					verified: [],
					ranges: ["elbow_flex", "gripper"],
					prompt: "Keep clear.",
				},
			}}
		/>,
	);
	await page.screen.findByText("Recording all five joints");
	page.screen.getByText(/2 of 5 joints/);
	assert.equal(page.screen.getAllByText("Tracking").length, 3);
	assert.equal(page.screen.getAllByText("Span detected").length, 2);
	assert.equal(page.screen.queryByText("Range recorded"), null);
	assert.equal(page.screen.queryByRole("button"), null);
});

it("shows stand range progress for five joints without controls", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(
		<Guide
			guide={{
				...calibration,
				part: "powered",
				step: "stand",
				stage: "motors",
				stand: { stage: "sampling", verified: ["arm"], ranges: ["wrist_roll"], prompt: "Stay clear." },
			}}
			locked={false}
		/>,
	);
	await page.screen.findByText("Wrist roll");
	page.screen.getByText("Both directions");
	assert.equal(page.screen.getAllByText("Waiting").length, 4);
	assert.equal(page.screen.queryByRole("button"), null);
});

it("never treats a stand review as an automatic wrist calibration", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(
		<Guide
			guide={{
				...calibration,
				part: "wrist",
				step: "wrist_wait",
				stage: "cameras",
				needs: ["wrist"],
				stand: { stage: "reviewed", verified: ["arm", "ranges", "left", "right"], prompt: "Review complete" },
				prompt: "Automatic arm movement is available only in simulation.",
			}}
			locked={false}
		/>,
	);
	await page.screen.findByText(/Hand camera on hold/);
	page.screen.getByText(/Do not position the arm by hand/);
	page.screen.getByText(/only in simulation/);
	assert.equal(page.screen.queryByRole("button"), null);
	assert.equal(page.screen.queryByRole("link"), null);
	assert.equal(page.screen.queryByText(/riser|ready to scan/i), null);
});

it("shows the preflight problem instead of a stale camera or cable prompt", async () => {
	const page = await componentPage({ as: "owner" });
	page.render(
		<Guide
			guide={{
				...calibration,
				step: "preflight",
				prompt: "No fresh preview from the hand camera.",
				preflight: { previews: ["front"], power_clear: true },
			}}
			locked={false}
		/>,
	);
	await page.screen.findByText(/No fresh preview/);
	assert.equal(page.screen.queryByRole("link"), null);
	assert.equal(page.screen.queryByRole("img"), null);
	(await page.screen.findByText("View details")).click();
	await page.screen.findByText("1 / 2");
});

it("keeps all 12 replay views separate from physical progress and pausable on a phone", async () => {
	const page = await componentPage({ as: "owner", viewport: { phone: true, width: 390, height: 844 } });
	page.render(
		<Guide
			guide={{
				...calibration,
				stage: "motors",
				step: "stand",
				part: "powered",
				stand: { stage: "electrical", verified: [], prompt: "The books are only for checking the arm’s position." },
			}}
			locked={false}
		/>,
	);
	(await page.screen.findByText("View details")).click();
	page.screen.getByText("Preview the simulated camera session").click();
	const img = await page.screen.findByRole("img", { name: "Simulated Hand camera · view 1" });
	assert.ok(img.getBoundingClientRect().right <= window.innerWidth);
	const atlas = new Image();
	atlas.src = getComputedStyle(img).backgroundImage.slice(5, -2);
	await atlas.decode();
	assert.equal(atlas.naturalHeight, 3456);
	page.screen.getByRole("button", { name: "Play simulation" }).click();
	(await page.screen.findByRole("button", { name: "Pause replay" })).click();
	const slider = page.screen.getByRole("slider") as HTMLInputElement;
	Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set?.call(slider, "12");
	slider.dispatchEvent(new Event("input", { bubbles: true }));
	await page.screen.findByText(/View 12 of 12/);
	page.screen.getByText(/Simulated check error/);
	assert.equal(page.screen.getByText("Arm and wheels").getAttribute("aria-current"), "step");
	assert.equal(page.screen.queryByRole("link"), null);
});
