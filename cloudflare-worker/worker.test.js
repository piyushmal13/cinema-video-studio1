import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import worker from "./worker.js";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
});

function makeRequest(message, updateId = undefined, secret = undefined) {
  return new Request("https://worker.example/webhook", {
    method: "POST",
    body: JSON.stringify({ message, ...(updateId === undefined ? {} : { update_id: updateId }) }),
    headers: { "Content-Type": "application/json", ...(secret ? { "X-Telegram-Bot-Api-Secret-Token": secret } : {}) },
  });
}

function makeEnv(overrides = {}) {
  return {
    TELEGRAM_BOT_TOKEN: "test-token",
    GITHUB_PAT: "test-pat",
    GITHUB_REPO: "owner/repo",
    ALLOWED_CHAT_ID: "123",
    ...overrides,
  };
}

test("dispatches a request and stores it in per-chat context", async () => {
  const calls = [];
  const values = new Map();
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const env = makeEnv({
    PROMPT_CONTEXT_KV: {
      async get(key) {
        return values.get(key) ?? null;
      },
      async put(key, value, options) {
        values.set(key, value);
        assert.ok([7 * 24 * 60 * 60, 30 * 24 * 60 * 60].includes(options.expirationTtl));
      },
    },
  });

  const response = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "/video Explain ocean tides" }),
    env
  );

  assert.equal(response.status, 200);
  const dispatch = JSON.parse(calls[0].body);
  assert.equal(dispatch.client_payload.text, "Explain ocean tides");
  assert.equal(dispatch.client_payload.format, "vertical");
  assert.equal(dispatch.client_payload.prompt_context, "");
  assert.deepEqual(JSON.parse(values.get("chat:123")).prompts, [
    { text: "Explain ocean tides", format: "vertical" },
  ]);
});

test("passes prior requests only for a clear follow-up and supports forgetting", async () => {
  const calls = [];
  const values = new Map([
    [
      "chat:123",
      JSON.stringify({
        prompts: [{ text: "A film about ocean science", format: "landscape" }],
      }),
    ],
  ]);
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const env = makeEnv({
    PROMPT_CONTEXT_KV: {
      async get(key) {
        return values.get(key) ?? null;
      },
      async put(key, value) {
        values.set(key, value);
      },
      async delete(key) {
        values.delete(key);
      },
    },
  });

  await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "Make it more emotional" }),
    env
  );
  const dispatch = JSON.parse(calls[0].body);
  assert.equal(dispatch.client_payload.prompt_context, "A film about ocean science");
  assert.equal(dispatch.client_payload.format, "landscape");

  await worker.fetch(makeRequest({ chat: { id: 123 }, text: "/forget" }), env);
  assert.equal(values.has("chat:123"), false);
  assert.match(JSON.parse(calls.at(-1).body).text, /context cleared/i);
});

test("honors natural landscape intent and reports GitHub dispatch failures", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return String(url).includes("dispatches")
      ? new Response("denied", { status: 403 })
      : new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeRequest({
      chat: { id: 123 },
      text: "/video Make a 60-second widescreen explainer about tides",
    }),
    makeEnv()
  );

  assert.equal(response.status, 502);
  assert.equal(JSON.parse(calls[0].body).client_payload.format, "landscape");
  assert.match(JSON.parse(calls[1].body).text, /could not be queued/);
});

test("blocks unauthorized commands before revealing the chat id", async () => {
  let fetchCalls = 0;
  globalThis.fetch = async () => {
    fetchCalls += 1;
    return new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeRequest({ chat: { id: 999 }, text: "/id" }),
    makeEnv()
  );

  assert.equal(response.status, 403);
  assert.equal(fetchCalls, 0);
});

test("acknowledges oversized prompts so Telegram does not retry them, then accepts new messages", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };

  const response = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: `/video ${"x".repeat(4001)}` }),
    makeEnv()
  );
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "Oversized prompt acknowledged with notice");
  assert.match(JSON.parse(calls[0].body).text, /too long/i);

  const standalone = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "Explain ocean tides" }),
    makeEnv()
  );
  assert.equal(standalone.status, 200);
  assert.equal(JSON.parse(calls[1].body).client_payload.prompt_context, "");
  assert.match(JSON.parse(calls[2].body).text, /memory is not configured/i);
});


test("dispatches Telegram photo references with their file metadata", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const response = await worker.fetch(
    makeRequest({
      chat: { id: 123 },
      photo: [
        { file_id: "small-photo", file_unique_id: "small", file_size: 1000 },
        { file_id: "large-photo", file_unique_id: "large", file_size: 5000 },
      ],
      caption: "/reel Create a premium product reel",
    }),
    makeEnv()
  );
  assert.equal(response.status, 200);
  const dispatch = JSON.parse(calls[0].body);
  assert.equal(dispatch.client_payload.reference_file_id, "large-photo");
  assert.equal(dispatch.client_payload.reference_kind, "image");
  assert.equal(dispatch.client_payload.reference_mime_type, "image/jpeg");
  assert.equal(dispatch.client_payload.text, "Create a premium product reel");
});

test("accepts a reference video without caption and supplies a style-only brief", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const response = await worker.fetch(
    makeRequest({
      chat: { id: 123 },
      video: { file_id: "reference-video", file_unique_id: "v1", file_size: 900000, mime_type: "video/mp4" },
    }),
    makeEnv()
  );
  assert.equal(response.status, 200);
  const dispatch = JSON.parse(calls[0].body);
  assert.equal(dispatch.client_payload.reference_kind, "video");
  assert.match(dispatch.client_payload.text, /editing rhythm/i);
});

test("rejects unsupported and oversized reference attachments", async () => {
  const messages = [];
  globalThis.fetch = async (url, init) => {
    messages.push(JSON.parse(init.body));
    return new Response(null, { status: 200 });
  };
  const unsupported = await worker.fetch(
    makeRequest({ chat: { id: 123 }, document: { file_id: "zip", mime_type: "application/zip" }, caption: "make a video" }),
    makeEnv()
  );
  assert.equal(unsupported.status, 415);
  const oversized = await worker.fetch(
    makeRequest({ chat: { id: 123 }, video: { file_id: "big", file_size: 21 * 1024 * 1024, mime_type: "video/mp4" }, caption: "make a video" }),
    makeEnv()
  );
  assert.equal(oversized.status, 415);
  assert.match(messages.at(-1).text, /20 MB/i);
});


test("health endpoint reports degraded when job tracking and callback config are missing", async () => {
  const response = await worker.fetch(new Request("https://worker.example/healthz"), makeEnv());
  assert.equal(response.status, 503);
  const body = await response.json();
  assert.equal(body.status, "degraded");
  assert.equal(body.service, "telegram-video-bridge");
  assert.equal(body.github_repo_configured, true);
  assert.equal(body.allowed_chat_configured, true);
  assert.equal(body.job_store_configured, false);
  assert.equal(body.progress_callback_configured, false);
  assert.match(body.note, /does not prove a successful render/);
});

test("health endpoint reports ready only with complete dispatch and Telegram credentials", async () => {
  const response = await worker.fetch(
    new Request("https://worker.example/healthz"),
    makeEnv({
      PROMPT_CONTEXT_KV: { get: async () => null, put: async () => {} },
      PIPELINE_CALLBACK_SECRET: "callback-secret",
    })
  );
  assert.equal(response.status, 200);
  const body = await response.json();
  assert.equal(body.status, "ready");
  assert.equal(body.github_dispatch_configured, true);
  assert.equal(body.telegram_configured, true);
  assert.equal(body.job_store_configured, true);
  assert.equal(body.progress_callback_configured, true);
});

test("health endpoint requires an allowlist to report ready", async () => {
  const response = await worker.fetch(
    new Request("https://worker.example/healthz"),
    makeEnv({
      ALLOWED_CHAT_ID: "",
      PROMPT_CONTEXT_KV: { get: async () => null, put: async () => {} },
      PIPELINE_CALLBACK_SECRET: "callback-secret",
    })
  );
  assert.equal(response.status, 503);
  const body = await response.json();
  assert.equal(body.status, "degraded");
  assert.equal(body.allowed_chat_configured, false);
});

test("rejects webhook requests with an invalid Telegram secret", async () => {
  let calls = 0;
  globalThis.fetch = async () => { calls += 1; return new Response(null, { status: 200 }); };
  const response = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "Create a video" }, 991, "wrong-secret"),
    makeEnv({ TELEGRAM_WEBHOOK_SECRET: "expected-secret" })
  );
  assert.equal(response.status, 401);
  assert.equal(calls, 0);
});

test("deduplicates Telegram webhook retries using update_id", async () => {
  const calls = [];
  const values = new Map();
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const env = makeEnv({
    PROMPT_CONTEXT_KV: {
      async get(key) { return values.get(key) ?? null; },
      async put(key, value) { values.set(key, value); },
    },
  });
  const message = { chat: { id: 123 }, text: "/video Make a film about ocean science" };
  const first = await worker.fetch(makeRequest(message, 70001), env);
  const second = await worker.fetch(makeRequest(message, 70001), env);
  assert.equal(first.status, 200);
  assert.equal(second.status, 200);
  assert.equal(calls.filter((call) => call.url.includes("/dispatches")).length, 1);
  assert.equal(values.get("telegram-update:70001"), "telegram-70001");
});

test("authenticated progress callback persists job stage and sends a Telegram message", async () => {
  const values = new Map([["job:telegram-55", JSON.stringify({
    request_id: "telegram-55", chat_id: "123", stage: "queued"
  })]]);
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(JSON.stringify({ ok: true }), { status: 200 });
  };
  const kv = {
    async get(key) { return values.get(key) ?? null; },
    async put(key, value) { values.set(key, value); },
  };
  const response = await worker.fetch(new Request("https://worker.example/internal/progress", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: "Bearer callback-secret" },
    body: JSON.stringify({ request_id: "telegram-55", stage: "assembly", message: "Film assembled" }),
  }), makeEnv({ PROMPT_CONTEXT_KV: kv, PIPELINE_CALLBACK_SECRET: "callback-secret" }));
  assert.equal(response.status, 200);
  assert.equal(JSON.parse(values.get("job:telegram-55")).stage, "assembly");
  assert.equal(JSON.parse(calls[0].body).chat_id, "123");
  assert.match(JSON.parse(calls[0].body).text, /Film assembled/);
});

test("progress callback rejects invalid authentication", async () => {
  const response = await worker.fetch(new Request("https://worker.example/internal/progress", {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: "Bearer wrong" },
    body: JSON.stringify({ request_id: "telegram-55", stage: "assets" }),
  }), makeEnv({ PIPELINE_CALLBACK_SECRET: "right" }));
  assert.equal(response.status, 401);
});

test("status command reports the latest stored job for its chat", async () => {
  const values = new Map([
    ["active-job:123", "telegram-77"],
    ["job:telegram-77", JSON.stringify({
      request_id: "telegram-77", chat_id: "123", stage: "quality",
      message: "Quality checks passed", updated_at: "2026-11-30T12:00:00.000Z"
    })],
  ]);
  let sent;
  globalThis.fetch = async (_url, init) => {
    sent = JSON.parse(init.body);
    return new Response(JSON.stringify({ ok: true }), { status: 200 });
  };
  const kv = { async get(key) { return values.get(key) ?? null; } };
  const response = await worker.fetch(makeRequest({ chat: { id: 123 }, text: "/status" }), makeEnv({ PROMPT_CONTEXT_KV: kv }));
  assert.equal(response.status, 200);
  assert.match(sent.text, /Stage: quality/);
  assert.match(sent.text, /Quality checks passed/);
});
