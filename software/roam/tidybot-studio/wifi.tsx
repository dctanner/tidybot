import { type Held, useAction } from "@earendil-works/pi-roam/v1/web";
import { useEffect, useRef, useState } from "react";
import type { Robot } from "./contract.ts";
import css from "./studio.module.css";

const regionNames = new Intl.DisplayNames(["en"], { type: "region" });
const countries =
	"AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW"
		.split(" ")
		.map((code) => ({ code, name: regionNames.of(code) ?? code }))
		.sort((a, b) => a.name.localeCompare(b.name));

type Network = {
	ip: string;
	ethernet: string;
	ssid: string;
	country: string;
	networks?: string[];
	verified?: boolean;
	enabled: boolean;
};
export function Wifi({ held, online, locked }: { held: Held<typeof Robot>; online: boolean; locked: boolean }) {
	const [open, expand] = useState(false);
	const [network, update] = useState<Network>();
	const [country, select] = useState("");
	const [ssid, choose] = useState("");
	const [security, secure] = useState("wpa-psk");
	const password = useRef<HTMLInputElement>(null);
	const [busy, wait] = useState("");
	const [problem, report] = useState("");
	const { overlap } = useAction(held);
	const [current, show] = useState<Network | null>();
	useEffect(() => {
		if (!online) {
			show(undefined);
			update(undefined);
			expand(false);
			return;
		}
		if (busy) return;
		let closed = false;
		let refreshing = false;
		let timer: number;
		async function refresh() {
			if (document.hidden || refreshing) return;
			refreshing = true;
			try {
				const result = await overlap((ctx) => held.plain.networkStatus({}, ctx));
				const value = result.kind === "done" ? JSON.parse(result.value) : null;
				if (!closed) show(typeof value?.ssid === "string" && typeof value.ip === "string" ? value : null);
			} catch {
				if (!closed) show(null);
			} finally {
				refreshing = false;
				if (!closed && !document.hidden) timer = window.setTimeout(refresh, 15000);
			}
		}
		function visibility() {
			clearTimeout(timer);
			if (!document.hidden) void refresh();
		}
		void refresh();
		document.addEventListener("visibilitychange", visibility);
		return () => {
			closed = true;
			clearTimeout(timer);
			document.removeEventListener("visibilitychange", visibility);
		};
	}, [held, overlap, online, busy]);
	async function request(op: "network" | "scan" | "join") {
		if (busy || !online || locked) return;
		wait(
			op === "network"
				? "Checking connection…"
				: op === "scan"
					? "Applying country and scanning…"
					: "Connecting and checking SSH…",
		);
		report("");
		try {
			let box = "";
			if (op === "join") {
				if (!window.isSecureContext || !crypto.subtle) {
					report("Use Studio over HTTPS or localhost to enter Wi-Fi credentials.");
					return;
				}
				const input = password.current;
				if (!input) return;
				const secret = input.value;
				input.value = "";
				const encoder = new TextEncoder();
				if (
					encoder.encode(ssid).length > 32 ||
					encoder.encode(secret).length < 8 ||
					encoder.encode(secret).length > 63
				) {
					report("Check network name (1–32 bytes) and password (8–63 bytes).");
					return;
				}
				const reply = await overlap((ctx) => held.plain.wifiKey({}, ctx));
				if (reply.kind !== "done") throw Error();
				const { key, nonce } = JSON.parse(reply.value);
				if (!key || !nonce) throw Error();
				const pub = await crypto.subtle.importKey("jwk", key, { name: "RSA-OAEP", hash: "SHA-256" }, false, [
					"encrypt",
				]);
				const raw = encoder.encode(JSON.stringify({ ssid, password: secret, security, nonce }));
				box = btoa(
					String.fromCharCode(...new Uint8Array(await crypto.subtle.encrypt({ name: "RSA-OAEP" }, pub, raw))),
				);
			}
			const result = await overlap((ctx) =>
				op === "network"
					? held.plain.network({}, ctx)
					: op === "scan"
						? held.plain.scan({ country }, ctx)
						: held.plain.join({ box }, ctx),
			);
			if (result.kind !== "done") throw Error();
			const value = JSON.parse(result.value);
			if (value.error) {
				report(value.error);
				return;
			}
			if (typeof value.ethernet !== "string") throw Error();
			show(value);
			update(value);
			select(value.country);
			if (op !== "join") choose(value.ssid || "");
		} catch {
			report("Cannot confirm Wi-Fi. Keep Ethernet connected and check again.");
		} finally {
			wait("");
		}
	}
	const disabled = !!busy || locked || !online;
	return (
		<section className={css.wifi}>
			<div className={css.legend}>
				<small>NETWORK</small>
				<button
					type="button"
					aria-expanded={open}
					disabled={!!busy || (!open && (!online || locked))}
					onClick={() => {
						expand(!open);
						if (!open) {
							update(undefined);
							void request("network");
						}
					}}
				>
					{open ? "Close" : "Set up Wi-Fi"}
				</button>
			</div>
			<p className={css.connection}>
				Wi-Fi ·{" "}
				{!online ? (
					"Robot offline"
				) : current === undefined ? (
					"Checking…"
				) : !current ? (
					"Status unavailable"
				) : current.ip ? (
					<>
						<strong>
							<bdi>{current.ssid || "Hidden network"}</bdi>
						</strong>{" "}
						· {current.ip}
					</>
				) : (
					"Not connected"
				)}
				{online && current && (open || current.ethernet) && (
					<>
						<br />
						Ethernet · {current.ethernet || "Disconnected"}
					</>
				)}
			</p>
			{open && (
				<>
					{network?.ethernet && current?.ethernet && (
						<>
							<label>
								Country of operation
								<select disabled={disabled} value={country} onChange={(e) => select(e.target.value)}>
									<option value="">Select country</option>
									{countries.map((c) => (
										<option key={c.code} value={c.code}>
											{c.name} ({c.code})
										</option>
									))}
								</select>
							</label>
							<button type="button" disabled={!country || disabled} onClick={() => void request("scan")}>
								Apply country & scan
							</button>
							{network.networks && network.country === country && (
								<>
									<label>
										Wi-Fi network
										<select
											disabled={disabled}
											value={ssid}
											onChange={(e) => {
												choose(e.target.value);
												if (password.current) password.current.value = "";
											}}
										>
											<option value="">Choose network</option>
											{network.networks.map((n) => (
												<option key={n} value={n}>
													{n}
												</option>
											))}
										</select>
									</label>
									<label>
										Security
										<select disabled={disabled} value={security} onChange={(e) => secure(e.target.value)}>
											<option value="wpa-psk">WPA2 Personal</option>
											<option value="sae">WPA3 Personal</option>
										</select>
									</label>
									<label>
										Wi-Fi password
										<input
											ref={password}
											type="password"
											autoComplete="off"
											maxLength={63}
											disabled={disabled}
										/>
									</label>
									<button type="button" disabled={disabled || !ssid} onClick={() => void request("join")}>
										Connect Wi-Fi
									</button>
								</>
							)}
							<p>
								{network.verified &&
								current?.ip === network.ip &&
								current?.ssid === network.ssid &&
								!!current.ip &&
								!busy &&
								!problem &&
								online
									? "SSH verified at the Wi-Fi address. Unplug Ethernet to switch; Studio may briefly reconnect."
									: "Keep Ethernet plugged in until Wi-Fi is verified. Saved on the Pi for automatic reconnection."}
							</p>
						</>
					)}
					<button type="button" disabled={disabled} onClick={() => void request("network")}>
						Check connection
					</button>
					<output>
						{!online
							? "Robot offline"
							: locked
								? "Network setup is unavailable while the robot is busy."
								: busy || problem}
					</output>
				</>
			)}
		</section>
	);
}
