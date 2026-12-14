// Node preload for the public Pi transport test. No browser, listener or network.
import { EventEmitter } from "node:events";
import { appendFileSync } from "node:fs";
import http from "node:http";
import { syncBuiltinESMExports } from "node:module";
import { Socket } from "node:net";
import { zstdDecompressSync } from "node:zlib";

Socket.prototype.connect = () => { throw new Error("unexpected network"); };
let callback;
http.createServer = handler => {
  callback = handler;
  return Object.assign(new EventEmitter(), {
    listen(port, host, ready) { if (host === "127.0.0.1" && port === 1455) ready(); },
    address() { return { port: 1455 }; },
    close() {}, closeAllConnections() {},
  });
};
syncBuiltinESMExports();
console.error = message => {
  const url = new URL(message.split("\n")[1]);
  if (url.origin !== "https://auth.openai.com") throw new Error();
  const state = url.searchParams.get("state");
  callback({ method: "GET", url: `/auth/callback?code=test&state=${state}` },
           { writeHead() {}, end() {} });
};

const account = { "https://api.openai.com/auth": { chatgpt_account_id: "test" } };
const access = `fake.${btoa(JSON.stringify(account))}.test`;
globalThis.fetch = async (url, { headers, body }) => {
  if (url === "https://auth.openai.com/oauth/token") {
    const grant = body.get("grant_type");
    if (grant === "refresh_token" && body.get("refresh_token") !== "initial-test")
      return new Response("secret-failure-data", { status: 401 });
    return Response.json({ access_token: access, expires_in: 3600,
      refresh_token: grant === "authorization_code" ? "initial-test" : "rotated-test" });
  }
  if (url !== "https://chatgpt.com/backend-api/codex/responses" ||
      headers.get("authorization") !== `Bearer ${access}`) throw new Error();
  if (headers.get("content-encoding") === "zstd") body = zstdDecompressSync(body).toString();
  appendFileSync("requests.jsonl", `${body}\n`);
  const request = JSON.parse(body);
  if (request.input.some(item => item.content === "fail")) return new Response("secret-failure-data", { status: 500 });
  const item = { type: "function_call", call_id: "call_test", id: "fc_test",
    name: "inspect_view", arguments: '{"view":"wrist"}' };
  const usage = { input_tokens: 23, input_tokens_details: { cached_tokens: 3, cache_write_tokens: 2 },
    output_tokens: 7 };
  const events = [
    { type: "response.output_item.done", output_index: 0, item },
    { type: "response.completed", response: { status: "completed", output: [item], usage } },
  ];
  return new Response(events.map(e => `data: ${JSON.stringify(e)}\n\n`).join(""),
                      { headers: { "Content-Type": "text/event-stream" } });
};
