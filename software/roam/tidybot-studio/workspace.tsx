import { type Held, useAction } from "@earendil-works/pi-roam/v1/web";
import { useEffect, useRef, useState } from "react";
import type { Robot } from "./contract.ts";
import css from "./studio.module.css";

const keys = ["sim", "usb", "pi"].map((mode) => `studio-setup-v1-${mode}`);

export function Workbench({ held }: { held: Held<typeof Robot> }) {
	const { overlap } = useAction();
	const frame = useRef<HTMLIFrameElement>(null);
	const [attempt, retry] = useState(0);
	const [src, setSrc] = useState("");
	const [state, set] = useState<"loading" | "ready" | "offline">("loading");
	useEffect(() => {
		let closed = false;
		let port: MessagePort | undefined;
		const wait = window.setTimeout(() => set("offline"), 12000 + Math.min(attempt, 1) * 3000);
		set("loading");
		setSrc("");
		function ready(e: MessageEvent) {
			if (
				e.source !== frame.current?.contentWindow ||
				!e.source ||
				e.data !== "tidybot:ready" ||
				e.origin !== "null" ||
				port
			)
				return;
			const { port1, port2 } = new MessageChannel();
			port = port1;
			const checks: Record<string, string> = {};
			try {
				for (const key of keys) checks[key] = localStorage.getItem(key) ?? "[]";
			} catch {
				/* storage restricted */
			}
			port1.onmessage = async ({ data }) => {
				if (closed || !data) return;
				if (data.failed) {
					set("offline");
					return;
				}
				if (
					keys.includes(data.key) &&
					typeof data.value === "string" &&
					/^\[(?:[0-7](?:,[0-7]){0,7})?\]$/.test(data.value)
				) {
					try {
						localStorage.setItem(data.key, data.value);
					} catch {
						/* session-only checklist */
					}
					return;
				}
				if (!Number.isSafeInteger(data.id) || typeof data.path !== "string" || data.path.length > 4300) return;
				const result = await overlap((ctx) => held.plain.readStudio({ path: data.path }, ctx));
				if (!closed) port1.postMessage({ id: data.id, body: result.kind === "done" ? result.value : "" });
			};
			frame.current.contentWindow?.postMessage({ kind: "tidybot:init", checks }, "*", [port2]);
			clearTimeout(wait);
			set("ready");
		}
		window.addEventListener("message", ready);
		void overlap((ctx) => held.plain.workbench({}, ctx)).then((result) => {
			if (closed) return;
			if (result.kind === "done" && result.value) setSrc(result.value);
			else set("offline");
		});
		return () => {
			closed = true;
			clearTimeout(wait);
			window.removeEventListener("message", ready);
			port?.close();
		};
	}, [held, overlap, attempt]);
	return (
		<div className={css.workbench}>
			{state === "loading" && <output>Opening Studio workspace…</output>}
			{state === "offline" ? (
				<div className={css.content}>
					<small>STUDIO WORKSPACE / OFFLINE</small>
					<h1>Connect the Studio service</h1>
					<p>
						On the Roam computer, run these commands from the TidyBot checkout. Leave the terminal open, then
						retry.
					</p>
					<pre>{`cd software/models/astra_amp\nuv sync --frozen\n.venv/bin/tidybot-studio --roam`}</pre>
					<button type="button" onClick={() => retry((n) => n + 1)}>
						Retry connection
					</button>
					<p>3D replay, maps, USB and calibration use this read-only service. No robot or model key required.</p>
				</div>
			) : (
				src && (
					<iframe
						title="Studio workspace"
						ref={frame}
						sandbox="allow-scripts allow-downloads allow-forms"
						allow="fullscreen"
						referrerPolicy="no-referrer"
						src={src}
					/>
				)
			)}
		</div>
	);
}
