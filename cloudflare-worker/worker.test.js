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
    WINDOWS_ONLY:'false',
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
  assert.ok(Object.keys(dispatch.client_payload).length <= 10);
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
  assert.ok(Object.keys(dispatch.client_payload).length <= 10);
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
  assert.ok(Object.keys(dispatch.client_payload).length <= 10);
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
  assert.ok(Object.keys(dispatch.client_payload).length <= 10);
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

function makeCallback(callback, updateId = 9001, secret = undefined) {
  return new Request("https://worker.example/webhook", {
    method: "POST",
    body: JSON.stringify({ update_id: updateId, callback_query: callback }),
    headers: { "Content-Type": "application/json", ...(secret ? { "X-Telegram-Bot-Api-Secret-Token": secret } : {}) },
  });
}

function memoryKV(seed = {}) {
  const values = new Map(Object.entries(seed));
  return {
    values,
    async get(key) {
      return values.get(key) ?? null;
    },
    async put(key, value) {
      values.set(key, value);
    },
    async delete(key) {
      values.delete(key);
    },
  };
}

test("sends the studio menu with live news and daily buttons", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "/menu" }),
    makeEnv()
  );

  assert.equal(response.status, 200);
  const sent = JSON.parse(calls.find((call) => call.url.includes("sendMessage")).body);
  const buttons = sent.reply_markup.inline_keyboard.flat();
  assert.ok(buttons.some((button) => button.callback_data === "menu:news"));
  assert.ok(buttons.some((button) => button.callback_data === "menu:daily"));
  assert.ok(buttons.some((button) => button.callback_data === "menu:reference"));
  assert.ok(buttons.some((button) => button.callback_data === "menu:product"));
  assert.ok(buttons.some((button) => button.callback_data === "menu:series"));
  assert.ok(buttons.some((button) => button.callback_data === "menu:stop"));
});

test("stop command cancels the tracked GitHub run and never queues a render", async () => {
  const calls = [];
  const kv = memoryKV({
    "active-job:123": "telegram-42",
    "job:telegram-42": JSON.stringify({
      request_id: "telegram-42",
      chat_id: "123",
      stage: "assembly",
      run_id: "48966834124",
      message: "Rendering",
    }),
  });
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body, method: init?.method });
    if (String(url).includes("/actions/runs/48966834124/cancel")) {
      return new Response(null, { status: 202 });
    }
    return new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "/stop" }),
    makeEnv({ PROMPT_CONTEXT_KV: kv })
  );

  assert.equal(response.status, 200);
  assert.ok(calls.some((call) => call.url.includes("/actions/runs/48966834124/cancel")));
  assert.equal(calls.some((call) => call.url.includes("/dispatches")), false);
  const job = JSON.parse(kv.values.get("job:telegram-42"));
  assert.equal(job.stage, "cancelled");
  assert.equal(job.cancel_requested, true);
});

test("unknown slash commands show the menu and never become production prompts", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeRequest({ chat: { id: 123 }, text: "/stpo" }),
    makeEnv({ PROMPT_CONTEXT_KV: memoryKV() })
  );

  assert.equal(response.status, 200);
  assert.equal(calls.some((call) => call.url.includes("/dispatches")), false);
  const sent = JSON.parse(calls.find((call) => call.url.includes("sendMessage")).body);
  assert.match(sent.text, /Unknown command/i);
  assert.ok(sent.reply_markup);
});

test("a bare slash opens the production menu", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: 200 });
  };
  const response = await worker.fetch(makeRequest({ chat: { id: 123 }, text: "/" }), makeEnv());
  assert.equal(response.status, 200);
  assert.match(JSON.parse(calls.at(-1).body).text, /What should I create/i);
});

test("product and series commands preserve their briefs", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  await worker.fetch(makeRequest({ chat: { id: 123 }, text: "/product Promote the IFX VPS" }), makeEnv());
  await worker.fetch(makeRequest({ chat: { id: 123 }, text: "/series Day One of Trading Gold" }), makeEnv());
  const dispatches = calls.filter((call) => call.url.includes("dispatches")).map((call) => JSON.parse(call.body));
  assert.match(dispatches[0].client_payload.text, /^Create an IFX Trades product commercial/);
  assert.ok(dispatches[0].client_payload.text.endsWith("Promote the IFX VPS"));
  assert.match(dispatches[1].client_payload.text, /^Create an educational trading series episode/);
  assert.ok(dispatches[1].client_payload.text.endsWith("Day One of Trading Gold"));
});

test("news callback fetches the IFX wire and offers three headline choices", async () => {
  const calls = [];
  const kv = memoryKV();
  const headlines = [
    "Gold jumps as dollar cools",
    "EUR/USD weekly outlook",
    "Bitcoin holds above support",
    "US CPI preview",
  ];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    if (String(url).includes("/api/news")) {
      return Response.json({
        success: true,
        news: headlines.map((headline, index) => ({
          id: `wire_${index}`,
          headline,
          summary: `Summary ${index}`,
          source: "IFX Wire",
          timestamp: "2026-12-12T05:00:00Z",
          symbols: ["XAUUSD"],
        })),
      });
    }
    return new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeCallback({ id: "cb-news", data: "menu:news", message: { chat: { id: 123 } }, from: { id: 123 } }),
    makeEnv({ PROMPT_CONTEXT_KV: kv })
  );

  assert.equal(response.status, 200);
  const menuMessage = calls
    .filter((call) => call.url.includes("sendMessage"))
    .map((call) => JSON.parse(call.body))
    .find((body) => body.reply_markup);
  const newsButtons = menuMessage.reply_markup.inline_keyboard
    .flat()
    .filter((button) => button.callback_data.startsWith("news:"));
  assert.equal(newsButtons.length, 3);
  assert.match(newsButtons[0].text, /Gold jumps/);
  assert.ok(kv.values.has("news-options:123"));
  assert.ok(calls.some((call) => call.url.includes("answerCallbackQuery")));
});

test("selected news callback dispatches a grounded news production", async () => {
  const calls = [];
  const stored = JSON.stringify({
    items: [{
      id: "wire_1",
      headline: "Gold jumps as dollar cools",
      summary: "Gold rose after the dollar index slipped.",
      source: "IFX Wire",
      timestamp: "2026-12-12T05:00:00Z",
      symbols: ["XAUUSD"],
      imageUrl: "https://example.com/gold.jpg",
    }],
  });
  const kv = memoryKV({ "news-options:123": stored });
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };

  const response = await worker.fetch(
    makeCallback({ id: "cb-pick", data: "news:0", message: { chat: { id: 123 } }, from: { id: 123 } }),
    makeEnv({ PROMPT_CONTEXT_KV: kv })
  );

  assert.equal(response.status, 200);
  const dispatch = JSON.parse(calls.find((call) => call.url.includes("dispatches")).body);
  assert.ok(Object.keys(dispatch.client_payload).length <= 10);
  assert.equal(dispatch.event_type, "telegram_video_request");
  assert.equal(dispatch.client_payload.mode, "news");
  assert.match(dispatch.client_payload.text, /Gold jumps as dollar cools/);
  const newsItem = JSON.parse(dispatch.client_payload.news_item);
  assert.equal(newsItem.headline, "Gold jumps as dollar cools");
  assert.deepEqual(newsItem.symbols, ["XAUUSD"]);
  assert.equal(kv.values.has("news-options:123"), false);
});

test("daily callback dispatches a daily market update", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };

  const response = await worker.fetch(
    makeCallback({ id: "cb-daily", data: "menu:daily", message: { chat: { id: 123 } }, from: { id: 123 } }),
    makeEnv({ PROMPT_CONTEXT_KV: memoryKV() })
  );

  assert.equal(response.status, 200);
  const dispatch = JSON.parse(calls.find((call) => call.url.includes("dispatches")).body);
  assert.ok(Object.keys(dispatch.client_payload).length <= 10);
  assert.equal(dispatch.client_payload.mode, "daily");
  assert.match(dispatch.client_payload.text, /DAILY MARKET UPDATE/i);
  assert.equal(dispatch.client_payload.format, "vertical");
});

test("rejects callbacks from an unauthorized chat", async () => {
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: 200 });
  };

  const response = await worker.fetch(
    makeCallback({ id: "cb-bad", data: "menu:daily", message: { chat: { id: 999 } }, from: { id: 999 } }),
    makeEnv({ PROMPT_CONTEXT_KV: memoryKV() })
  );

  assert.equal(response.status, 403);
  assert.equal(calls.some((call) => call.url.includes("dispatches")), false);
});



test("product menu remembers selection for the next plain brief and consumes it after dispatch", async () => {
  const calls = [];
  const kv = memoryKV();
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const env = makeEnv({ PROMPT_CONTEXT_KV: kv });
  await worker.fetch(makeCallback({ id: "product-mode", data: "menu:product", message: { chat: { id: 123 } } }), env);
  assert.equal(kv.values.get("creation-mode:123"), "product");
  await worker.fetch(makeRequest({ chat: { id: 123 }, text: "Tradebook journal for beginners" }, 9876), env);
  const dispatch = JSON.parse(calls.find((call) => call.url.includes("dispatches")).body);
  assert.match(dispatch.client_payload.text, /product commercial/);
  assert.ok(dispatch.client_payload.text.endsWith("Tradebook journal for beginners"));
  assert.equal(kv.values.has("creation-mode:123"), false);
});

test("story menu preserves supplied script and explicit reel overrides an earlier mode", async () => {
  const calls = [];
  const kv = memoryKV();
  globalThis.fetch = async (url, init) => {
    calls.push({ url: String(url), body: init?.body });
    return new Response(null, { status: String(url).includes("dispatches") ? 204 : 200 });
  };
  const env = makeEnv({ PROMPT_CONTEXT_KV: kv });
  await worker.fetch(makeCallback({ id: "story-mode", data: "menu:story", message: { chat: { id: 123 } } }), env);
  await worker.fetch(makeRequest({ chat: { id: 123 }, text: "SCRIPT:\nA customer returned. She found the lost letter." }, 9877), env);
  const dispatch = JSON.parse(calls.find((call) => call.url.includes("dispatches")).body);
  assert.match(dispatch.client_payload.text, /original story reel/);
  assert.ok(dispatch.client_payload.text.endsWith("SCRIPT:\nA customer returned. She found the lost letter."));
  kv.values.set("creation-mode:123", "product");
  calls.length = 0;
  await worker.fetch(makeRequest({ chat: { id: 123 }, text: "/reel Explain tides" }, 9878), env);
  assert.equal(JSON.parse(calls.find((call) => call.url.includes("dispatches")).body).client_payload.text, "Explain tides");
});

test("failed news dispatch preserves the headline selection for a retry", async () => {
  const kv = memoryKV({ "news-options:123": JSON.stringify({ items: [{ headline: "Gold outlook" }] }) });
  globalThis.fetch = async (url) => new Response(null, { status: String(url).includes("dispatches") ? 503 : 200 });
  const response = await worker.fetch(makeCallback({ id: "failed-news", data: "news:0", message: { chat: { id: 123 } } }), makeEnv({ PROMPT_CONTEXT_KV: kv }));
  assert.equal(response.status, 502);
  assert.equal(kv.values.has("news-options:123"), true);
});

function filmEnv() {
  const values=new Map();
  return makeEnv({TELEGRAM_WEBHOOK_SECRET:'hook',PIPELINE_CALLBACK_SECRET:'callback',
    PROMPT_CONTEXT_KV:{
      get:async k=>values.get(k)??null, put:async(k,v)=>values.set(k,v),delete:async k=>values.delete(k),
      list:async({prefix})=>({keys:Array.from(values.keys()).filter(k=>k.startsWith(prefix)).map(name=>({name}))}),
    }});
}
function filmRequest(text,id=400,type='private') {
  return makeRequest({chat:{id:123,type},from:{id:123},text},id,'hook');
}
function pc(path,key,body='',headers={}) {
  return new Request('https://worker.example/studio/'+path,{method:'POST',headers:{
    Authorization:'Bearer '+key,...headers},body});
}

test('IFX dispatch is independent of any Windows pairing, preserves briefs and deduplicates',async()=>{
  const env=filmEnv();
  const events=[];
  globalThis.fetch=async(url,init)=>{
    if(String(url).endsWith('dispatches'))events.push(JSON.parse(init.body));
    return new Response(null,{status:200});
  };
  for(const id of [7,7,8])assert.equal((await worker.fetch(filmRequest(id===7?'/ifx Tradebook':'/film जोखिम',id),env)).status,200);
  assert.deepEqual(events.map(x=>[x.event_type,x.client_payload.text]),[['ifx_film','Tradebook'],['ifx_film','/film जोखिम']]);
  assert.equal((await worker.fetch(filmRequest('/pairwindows',1,'group'),env)).status,403);
});

test('one-use pairing, authenticated plans, owner-only upload, replay and revocation',async()=>{
  const env=filmEnv();
  const messages=[];
  let files=0;
  globalThis.fetch=async(url,init)=>{
    if(String(url).endsWith('sendDocument')){
      assert.equal(init.body.get('chat_id'),'123');
      files++;
    } else messages.push(JSON.parse(init.body).text);
    return Response.json({ok:true});
  };
  await worker.fetch(filmRequest('/pairwindows'),env);
  const token=messages[0].split('#')[1];
  const call=(...args)=>worker.fetch(pc(...args),env);
  const {key}=await (await call('pair',token)).json();
  assert.equal((await call('pair',token)).status,403);
  assert.equal((await call('next',key)).status,204);
  const plan=JSON.stringify({id:'44',plan:{kind:'custom',shots:[]}});
  assert.equal((await call('plan',key,plan)).status,403);
  assert.equal((await call('plan','callback',plan)).status,200);
  assert.equal((await (await call('next',key)).json()).id,'44');
  const body=new Uint8Array(100100);
  body.set(new TextEncoder().encode('ftyp'),4);
  const headers={'X-Job':'44','Content-Length':String(body.length)};
  for(let i=0;i<2;i++)assert.equal((await call('result',key,body,headers)).status,200);
  assert.equal(files,1);
  assert.equal((await call('next',key)).status,204);
  await worker.fetch(filmRequest('/unpairwindows'),env);
  assert.equal((await call('next',key)).status,403);
});

test('WhatsApp verifies the Meta signature and owner before enqueueing', async()=>{
  const env={...filmEnv(),WA_VERIFY_TOKEN:'challenge',WA_APP_SECRET:'test',WA_OWNER:'555',WA_PHONE_ID:'27'};
  const url='https://worker.example/whatsapp';
  const r=await worker.fetch(new Request(url+'?hub.mode=subscribe&hub.verify_token=challenge&hub.challenge=123'),env);
  assert.equal(await r.text(),'123');
  let dispatches=0;
  globalThis.fetch=async url=>{if(String(url).includes('dispatches'))dispatches++;return new Response(null,{status:200});};
  for(const from of ['123','555']){
    const body=JSON.stringify({entry:[{changes:[{value:{metadata:{phone_number_id:'27'},
      messages:[{type:'text',from,id:'wa1',text:{body:'/ifx tradebook'}}]}}]}]});
    const {createHmac}=await import('node:crypto');
    const sig=createHmac('sha256','test').update(body).digest('hex');
    const send=mac=>worker.fetch(new Request(url,{method:'POST',body,headers:{'X-Hub-Signature-256':'sha256='+mac}}),env);
    assert.equal((await send('0'.repeat(64))).status,403);
    assert.equal((await send(sig)).status,200);
    assert.equal(dispatches,from==='555'?1:0);
  }
});

test('ordinary owner briefs choose IFX Studio, preserve context and keep special modes',async()=>{
  const env=filmEnv(), events=[], replies=[];
  globalThis.fetch=async(url,init)=>{
    if(String(url).endsWith('dispatches'))events.push(JSON.parse(init.body));
    else replies.push(JSON.parse(init.body).text);
    return new Response(null,{status:200});
  };
  const prompt='how to trade in gold Day 1';
  for(const [id,brief] of [[51,prompt],[51,prompt],[52,'make it shorter'],[53,'/reel gold day 2'],
    [54,'/ifx Explain an ETF'],[55,'/movie currency basics'],[56,'/video 80 seconds on gold'],
    [57,'/video 25 seconds on spreads'],[58,'/series margin episode 2']]){
    assert.equal((await worker.fetch(filmRequest(brief,id),env)).status,200);
  }
  assert.deepEqual(events[0],{event_type:'ifx_film',client_payload:{text:'/film '+prompt,request_id:'telegram-51'}});
  assert.match(replies[0],/IFX Studio/);
  assert.match(events[1].client_payload.text,/gold Day 1[\s\S]*make it shorter/);
  assert.equal(events[2].client_payload.text,'/film gold day 2');
  assert.equal(events[3].client_payload.text,'/film Explain an ETF');
  assert.deepEqual(events.slice(4).map(x=>x.event_type),['telegram_video_request','telegram_video_request','ifx_film','ifx_film']);
});

test('preserves supplied SCRIPT and routes plain pit stop requests to studio',async()=>{
  const env=filmEnv(), events=[];
  globalThis.fetch=async(url,init)=>{
    if(String(url).endsWith('dispatches'))events.push(JSON.parse(init.body));
    return new Response(null,{status:200});
  };
  await worker.fetch(filmRequest('F1 pit stop in 32 seconds',701),env);
  await worker.fetch(filmRequest('F1 SCRIPT: Preserve this voice.',702),env);
  assert.equal(events[0].client_payload.text,'/film F1 pit stop in 32 seconds');
  assert.equal(events[1].event_type,'telegram_video_request');
});

test('default private Windows queue holds briefs offline and requires a real receipt',async()=>{
  const env=filmEnv();
  delete env.WINDOWS_ONLY;
  const messages=[];
  let valid=false;
  globalThis.fetch=async(url,init)=>{
    assert.match(String(url),/^https:\/\/api.telegram.org\//);
    if(String(url).endsWith('sendDocument')) return Response.json({ok:true,result:valid?{document:{file_id:'abc'},chat:{id:123}}:{}});
    messages.push(JSON.parse(init.body).text);
    return Response.json({ok:true});
  };
  const post=(...args)=>worker.fetch(filmRequest(...args),env);
  const call=(...args)=>worker.fetch(pc(...args),env);
  assert.equal((await post('hello',1,'group')).status,403);
  assert.equal((await call('plan','callback')).status,403);
  await post('/pairwindows');
  const {key}=await (await call('pair',messages.pop().split('#')[1])).json();
  await post('https://example.org/',30);
  await post('https://example.org/',30);
  assert.equal(messages.length,1);
  assert.equal((await call('next',key)).status,204);
  const next=()=>call('next',key,'',{'X-Studio-Protocol':'2'});
  assert.deepEqual(await (await next()).json(),{id:'30',brief:'https://example.org/'});
  const headers={'X-Job':'30','Content-Length':'100008'};
  const send=()=>call('result',key,'0000ftyp'+'a'.repeat(100000),headers);
  assert.equal((await send()).status,502);
  assert.equal((await next()).status,200);
  valid=true;
  assert.equal((await send()).status,200);
  assert.equal((await next()).status,204);
  await post('/film example',31);
  await call('progress',key,'',{'X-Job':'31','X-Phase':'failed'});
  assert.equal((await next()).status,204);
  await post('/status');
  assert.match(messages.pop(),/31 failed/);
  await post('/unpairwindows');
  assert.equal((await next()).status,403);
});

test('explicit cloud fallback is available without moving normal briefs off Windows',{concurrency:false},async()=>{
  const env=filmEnv();
  delete env.WINDOWS_ONLY;
  let queued='';
  const messages=[];
  globalThis.fetch=async(url,init)=>{
    if(String(url).endsWith('dispatches')) {
      queued=JSON.parse(init.body).client_payload.request_id;
      return new Response(null,{status:204});
    }
    messages.push(JSON.parse(init.body).text);
    return Response.json({ok:true});
  };
  assert.equal((await worker.fetch(filmRequest('/cloud 24 second reel on risk',88),env)).status,200);
  assert.match(queued,/^telegram-/);
  assert.match(messages.join('\n'),/Cloud production queued/);
  assert.equal((await worker.fetch(filmRequest('24 second reel on risk',89),env)).status,200);
  assert.match(messages.join('\n'),/pair Windows/);
  await worker.fetch(filmRequest('/reel example',90),env);
  assert.equal(queued,'telegram-90');
  const callback=new Request('https://worker.example/internal/progress',{method:'POST',
    headers:{Authorization:'Bearer callback'},body:JSON.stringify({request_id:queued,stage:'assembly',notify:false})});
  assert.equal((await worker.fetch(callback,env)).status,200);
  await worker.fetch(filmRequest('/status',91),env);
  assert.match(messages.at(-1),/Latest cloud reel: assembly/);
});
