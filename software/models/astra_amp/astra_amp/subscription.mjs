// One trusted process per request. Python locks a private TidyBot directory and
// supplies it as HOME and cwd. Only the OAuth provider ever receives a token.
import { randomUUID } from "node:crypto";
import { closeSync, constants, fstatSync, openSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { createModels, InMemoryCredentialStore } from "@earendil-works/pi-ai";
import { openaiCodexProvider } from "@earendil-works/pi-ai/providers/openai-codex";

const provider = "openai-codex";
const file = join(homedir(), "chatgpt.json");

function valid(credential) {
  return credential?.type === "oauth" && Number.isFinite(credential.expires) &&
    credential.expires > 0 && [credential.access, credential.refresh, credential.accountId]
      .every(value => typeof value === "string" && value.trim().length > 0);
}

class ChatGPTStore extends InMemoryCredentialStore {
  async load() {
    const fd = openSync(file, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
    try {
      const info = fstatSync(fd);
      if (!info.isFile() || info.uid !== process.getuid() || info.nlink !== 1 || (info.mode & 0o077))
        throw new Error();
      const credential = JSON.parse(readFileSync(fd, "utf8"))[provider];
      if (!valid(credential)) throw new Error();
      await super.modify(provider, async () => credential);
    } finally {
      closeSync(fd);
    }
  }

  // Pi calls modify for both browser login and token rotation. Persist before
  // allowing a request to proceed; never overwrite the previous file in place.
  async modify(id, update, options) {
    if (id !== provider) throw new Error();
    return super.modify(id, async current => {
      const next = await update(current);
      if (next === undefined) return;
      if (!valid(next) || next.expires <= Date.now()) throw new Error();
      const temp = `${file}.${randomUUID()}`;
      try {
        writeFileSync(temp, JSON.stringify({ [provider]: next }), { mode: 0o600, flag: "wx" });
        renameSync(temp, file);
      } finally {
        rmSync(temp, { force: true });
      }
      return next;
    }, options);
  }
}

function browserLogin(signal) {
  return {
    signal,
    notify(event) {
      if (event.type === "auth_url" && new URL(event.url).origin === "https://auth.openai.com")
        console.error(`Open this OpenAI sign-in link on this desktop:\n${event.url}`);
    },
    async prompt(step) {
      if (step.type === "select") return "browser";
      // Wait for Pi's state-checked loopback callback. Don't accept pasted secrets.
      if (step.type === "manual_code")
        return new Promise(resolve => step.signal.addEventListener("abort", () => resolve("")));
      throw new Error();
    },
  };
}

async function request() {
  const action = process.argv[2];
  if (!["request", "login", "check"].includes(action) || process.cwd() !== homedir())
    throw new Error();
  const req = JSON.parse(readFileSync(0, "utf8"));
  const credentials = new ChatGPTStore();
  const runtime = createModels({ credentials });
  runtime.setProvider(openaiCodexProvider());
  const model = runtime.getModel(provider, req.model);
  if (!model || model.provider !== provider || model.api !== "openai-codex-responses" ||
      !model.input.includes("image")) return { error: "subscription_model_unavailable" };
  const signal = AbortSignal.timeout(req.timeout);
  if (action === "login") {
    await runtime.login(provider, "oauth", browserLogin(signal), { agentName: "tidybot" });
    return { ready: true };
  }
  try {
    await credentials.load();
  } catch {
    return { error: "chatgpt_sign_in_required" };
  }
  if (action === "check") return { ready: true };
  const messages = [];
  for (const turn of req.prior) {
    messages.push({
      role: "user", content: turn.state, timestamp: Date.now(),
    }, {
      role: "assistant", api: model.api, model: model.id, provider,
      content: [{type: "toolCall", ...turn.call}], stopReason: "toolUse",
      usage: {input: turn.usage[0], output: turn.usage[1], cacheRead: 0, cacheWrite: 0,
        totalTokens: turn.usage[0]+turn.usage[1], cost: {input:0,output:0,cacheRead:0,cacheWrite:0,total:0}},
      timestamp: Date.now(),
    }, {
      role: "toolResult", toolCallId: turn.call.id, toolName: turn.call.name,
      content: [{type: "text", text: JSON.stringify(turn.result)}],
      isError: !!turn.result.rejected, timestamp: Date.now(),
    });
  }
  messages.push({
    role: "user", timestamp: Date.now(),
    content: [{type:"text", text: req.state},
      ...req.images.map(data => ({type:"image", mimeType:"image/png", data}))],
  });
  const result = await runtime.completeSimple(model, {
    systemPrompt: req.brief, messages, tools: req.tools,
  }, {
    transport: "sse", reasoning: "medium", maxTokens: 4096, maxRetries: 0,
    signal,
  });
  const usage = [result.usage.input + result.usage.cacheRead + result.usage.cacheWrite, result.usage.output];
  if (["error", "aborted"].includes(result.stopReason)) {
    return { error: `subscription_${result.stopReason}`, usage };
  }
  const calls = result.content.filter(p => p.type === "toolCall");
  if (calls.length !== 1) return {error:"expected_one_tool", usage};
  const {id, name, arguments: args} = calls[0];
  return {call: {id, name, arguments: args}, usage};
}

try {
  console.log(JSON.stringify(await request()));
} catch {
  // SDK error strings may contain headers or sensitive response data.
  console.log(JSON.stringify({error: "subscription_runtime_error"}));
}
