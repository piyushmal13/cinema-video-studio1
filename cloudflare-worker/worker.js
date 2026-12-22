import {windowsOnly, windowsInbox, telegramFilm, whatsapp, device} from './film.js';
const CONTEXT_TTL_SECONDS = 30 * 24 * 60 * 60;
const MAX_CONTEXT_PROMPTS = 4;
const MAX_PROMPT_LENGTH = 3500;
const UPDATE_DEDUPE_TTL_SECONDS = 7 * 24 * 60 * 60;
const NEWS_OPTIONS_TTL_SECONDS = 60 * 60;
const IFX_API_BASE = "https://ifxtrades-api.onrender.com";

async function sendMessage(env, chatId, text, replyMarkup = undefined) {
  if (!env.TELEGRAM_BOT_TOKEN) {
    throw new Error("TELEGRAM_BOT_TOKEN is not configured.");
  }
  const body = { chat_id: chatId, text };
  if (replyMarkup) body.reply_markup = replyMarkup;
  const response = await fetch(
    `https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }
  );
  if (!response.ok) {
    throw new Error(`Telegram sendMessage failed with status ${response.status}.`);
  }
}

async function answerCallbackQuery(env, callbackQueryId, text = "") {
  if (!env.TELEGRAM_BOT_TOKEN || !callbackQueryId) return;
  try {
    await fetch(
      `https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/answerCallbackQuery`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          callback_query_id: callbackQueryId,
          ...(text ? { text: text.slice(0, 180) } : {}),
        }),
      }
    );
  } catch (error) {
    console.error("Could not answer Telegram callback query.", error);
  }
}

function mainMenu() {
  return {
    inline_keyboard: [
      [
        { text: "📰 Live News Reel", callback_data: "menu:news" },
        { text: "🌅 Daily Market Update", callback_data: "menu:daily" },
      ],
      [
        { text: "🎬 New Reel", callback_data: "menu:new" },
        { text: "📊 Job Status", callback_data: "menu:status" },
      ],
      [
        { text: "💼 IFX Product Promo", callback_data: "menu:product" },
        { text: "📚 Trading Series", callback_data: "menu:series" },
      ],
      [
        { text: "📖 Story Reel", callback_data: "menu:story" },
      ],
      [
        { text: "🎥 Reference Video", callback_data: "menu:reference" },
        { text: "⛔ Stop Current Job", callback_data: "menu:stop" },
      ],
    ],
  };
}

function newsKeyboard(items) {
  const rows = items.map((item, index) => [{
    text: `${index + 1}. ${String(item.headline || "News").slice(0, 52)}`,
    callback_data: `news:${index}`,
  }]);
  rows.push([
    { text: "🔄 Refresh", callback_data: "menu:news" },
    { text: "⬅️ Menu", callback_data: "menu:help" },
  ]);
  return { inline_keyboard: rows };
}

async function fetchIfxNews(limit = 6) {
  const response = await fetch(`${IFX_API_BASE}/api/news?limit=${limit}`, {
    headers: { Accept: "application/json", "User-Agent": "IFX-Reels-Telegram/1.0" },
  });
  if (!response.ok) {
    throw new Error(`IFX news API returned ${response.status}.`);
  }
  const payload = await response.json();
  const items = Array.isArray(payload) ? payload : payload.news || payload.data || [];
  return items.filter((item) => item && String(item.headline || "").trim());
}

function dailyUpdatePrompt() {
  return (
    "IFXTRADES DAILY MARKET UPDATE — build today's verified market and news reel. " +
    "Use the latest IFX Trades market board, live news wire and economic calendar. " +
    "Lead with the biggest verified move, explain one consequence for traders, and show real values with their source and timestamp. " +
    "Use English for market terms and simple Hinglish for the explanation. Never invent a price, level, event or direction call."
  );
}

function newsReelPrompt(item) {
  const headline = String(item.headline || "").trim();
  const summary = String(item.summary || "").trim().slice(0, 900);
  const source = String(item.source || "IFXTrades Market Desk").trim();
  const timestamp = String(item.timestamp || "").trim();
  const rawSymbols = Array.isArray(item.symbols)
    ? item.symbols
    : Array.isArray(item.relatedSymbols) ? item.relatedSymbols : [];
  const symbols = rawSymbols.join(", ");
  return [
    `IFXTRADES NEWS REEL — ${headline}`,
    summary ? `Verified wire summary: ${summary}` : "",
    `Source: ${source}${timestamp ? ` · ${timestamp}` : ""}${symbols ? ` · ${symbols}` : ""}`,
    "Create a 35–45 second vertical IFXTrades news reel grounded only in this wire item and the live market board.",
    "Write the narration in clear English, lead with the verified headline, and show any price with its exact source and timestamp.",
    "Do not invent values, causes, quotes or trade calls. If the wire does not prove a cause, say the context is still developing.",
  ].filter(Boolean).join("\n");
}

function isCallbackAllowed(env, chatId) {
  return !env.ALLOWED_CHAT_ID || String(chatId) === String(env.ALLOWED_CHAT_ID);
}

async function readChatJson(env, key) {
  if (!env.PROMPT_CONTEXT_KV) return null;
  try {
    const raw = await env.PROMPT_CONTEXT_KV.get(key);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

async function selectCreationMode(env, chatId, mode) {
  if (env.PROMPT_CONTEXT_KV) {
    await env.PROMPT_CONTEXT_KV.put(`creation-mode:${chatId}`, mode, { expirationTtl: 3600 });
  }
}

async function sendMenu(env, chatId) {
  if (env.PROMPT_CONTEXT_KV?.delete) await env.PROMPT_CONTEXT_KV.delete(`creation-mode:${chatId}`);
  await sendMessage(
    env,
    chatId,
    "What should I create for you today?\n\n" +
      "Choose a production mode below, or type any topic / script directly.\n\n" +
      "• /ifx Tradebook Pro — 3D risk comparison\n" +
      "• /film your brief — English financial explainer\n" +
      "• /pairwindows or /unpairwindows — optional PC master\n" +
      "• 📰 Live News Reel — latest IFX Trades wire, you choose the story\n" +
      "• 🌅 Daily Market Update — verified market board + news in one reel\n" +
      "• 🎬 New Reel — type any original brief or script\n" +
      "• 💼 IFX Product Promo — market an IFX Trades product or feature\n" +
      "• 📚 Trading Series — build Day One, Day Two and continuing episodes\n" +
      "• 📖 Story Reel — develop your characters, turning point and ending\n" +
      "• 🎥 Reference Video — send a video/photo with a caption to reverse-engineer its style\n\n" +
      "Commands: /reel · /story · /product · /series · /news · /daily · /status · /stop · /menu",
    mainMenu()
  );
}

async function sendNewsChoices(env, chatId) {
  let items = [];
  try {
    items = (await fetchIfxNews(6)).slice(0, 3);
  } catch (error) {
    console.error("IFX news fetch failed.", error);
    await sendMessage(env, chatId, "Live news feed is unavailable right now. Try again in a minute.", mainMenu());
    return new Response("News fetch failed", { status: 502 });
  }
  if (!items.length) {
    await sendMessage(env, chatId, "No fresh headlines were returned by the IFX wire. Try again shortly.", mainMenu());
    return new Response("No news items", { status: 204 });
  }
  const compact = items.map((item) => ({
    id: String(item.id || "").slice(0, 80),
    headline: String(item.headline || "").slice(0, 300),
    summary: String(item.summary || "").slice(0, 1500),
    source: String(item.source || "IFXTrades Market Desk").slice(0, 120),
    timestamp: String(item.timestamp || "").slice(0, 60),
    imageUrl: String(item.imageUrl || "").slice(0, 500),
    symbols: Array.isArray(item.symbols)
      ? item.symbols
      : Array.isArray(item.relatedSymbols) ? item.relatedSymbols : [],
  }));
  if (!env.PROMPT_CONTEXT_KV) {
    return dispatchProduction(env, chatId, newsReelPrompt(compact[0]), "vertical", {
      mode: "news",
      newsItem: compact[0],
    });
  }
  try {
    await env.PROMPT_CONTEXT_KV.put(
      `news-options:${chatId}`,
      JSON.stringify({ items: compact, createdAt: new Date().toISOString() }),
      { expirationTtl: NEWS_OPTIONS_TTL_SECONDS }
    );
  } catch (error) {
    console.error("Could not save news options.", error);
    await sendMessage(env, chatId, "Could not save the news choices. Please try again.", mainMenu());
    return new Response("News options could not be saved", { status: 500 });
  }
  await sendMessage(
    env,
    chatId,
    "Choose today's story for the IFX news reel:",
    newsKeyboard(items)
  );
  return new Response("News choices sent");
}

async function processCallback(update, env) {
  const callback = update.callback_query;
  const chatId = String(callback.message?.chat?.id || callback.from?.id || "");
  const data = String(callback.data || "");
  await answerCallbackQuery(env, callback.id);

  if (!isCallbackAllowed(env, chatId)) {
    return new Response("Unauthorized", { status: 403 });
  }

  const dedupeKey = `callback:${callback.id}`;
  if (env.PROMPT_CONTEXT_KV) {
    try {
      if (await env.PROMPT_CONTEXT_KV.get(dedupeKey)) {
        return new Response("Duplicate callback ignored");
      }
      await env.PROMPT_CONTEXT_KV.put(dedupeKey, "1", { expirationTtl: UPDATE_DEDUPE_TTL_SECONDS });
    } catch (error) {
      console.error("Could not check Telegram callback deduplication key.", error);
    }
  }

  if (data === "menu:help") {
    await sendMenu(env, chatId);
    return new Response("Menu handled");
  }
  if (data === "menu:new") {
    await selectCreationMode(env, chatId, "reel");
    await sendMessage(env, chatId, "Send /reel followed by your topic or script. Example: /reel Explain why gold spreads widen during major news.", mainMenu());
    return new Response("New reel instructions sent");
  }
  if (data === "menu:product") {
    await selectCreationMode(env, chatId, "product");
    await sendMessage(env, chatId, "Send the IFX Trades feature, product or offer to promote. You can also use /product followed by your brief. Add the audience and call to action if you have them.", mainMenu());
    return new Response("Product instructions sent");
  }
  if (data === "menu:series") {
    await selectCreationMode(env, chatId, "series");
    await sendMessage(env, chatId, "Send the episode, or use /series followed by your brief. Example: /series Day One of Trading Gold.", mainMenu());
    return new Response("Series instructions sent");
  }

  if (data === "menu:story") {
    await selectCreationMode(env, chatId, "story");
    await sendMessage(env, chatId, "Send your story idea, characters and ending if you have one. For exact narration, start with SCRIPT:. You can also use /story followed by your brief.", mainMenu());
    return new Response("Story instructions sent");
  }
  if (data === "menu:news") {
    return sendNewsChoices(env, chatId);
  }

  if (data.startsWith("news:")) {
    const index = /^news:[0-2]$/.test(data) ? Number(data.slice(5)) : -1;
    const saved = await readChatJson(env, `news-options:${chatId}`);
    const items = Array.isArray(saved?.items) ? saved.items : [];
    const item = Number.isInteger(index) ? items[index] : null;
    if (!item) {
      await sendMessage(env, chatId, "That news choice expired. Tap 📰 Live News Reel again.", mainMenu());
      return new Response("News choice expired", { status: 410 });
    }
    const response = await dispatchProduction(env, chatId, newsReelPrompt(item), "vertical", {
      mode: "news",
      newsItem: item,
      updateId: update.update_id,
    });
    if (response.ok && env.PROMPT_CONTEXT_KV) {
      await env.PROMPT_CONTEXT_KV.delete(`news-options:${chatId}`);
    }
    return response;
  }

  if (data === "menu:daily") {
    return dispatchProduction(env, chatId, dailyUpdatePrompt(), "vertical", {
      mode: "daily",
      updateId: update.update_id,
    });
  }

  if (data === "menu:status") {
    const message = await statusMessage(env, chatId);
    await sendMessage(env, chatId, message, mainMenu());
    return new Response("Status handled");
  }

  if (data === "menu:reference") {
    await selectCreationMode(env, chatId, "reel");
    await sendMessage(
      env,
      chatId,
      "🎥 Reference Video\n\nSend a video or photo as an attachment with a caption like:\n" +
        "“Make an original reel in this editing style about gold vs the dollar.”\n\n" +
        "The studio measures cut rhythm, shot scale, palette, typography and motion, then directs an original reel. It does not copy the reference's footage, audio or exact edit.",
      mainMenu()
    );
    return new Response("Reference help handled");
  }

  if (data === "menu:stop") {
    return cancelActiveJob(env, chatId);
  }

  await sendMenu(env, chatId);
  return new Response("Unknown callback; menu sent");
}

async function statusMessage(env, chatId) {
  if (!env.PROMPT_CONTEXT_KV) {
    return "Job tracking is not configured yet. The owner must bind PROMPT_CONTEXT_KV in Cloudflare.";
  }
  const activeId = await env.PROMPT_CONTEXT_KV.get(`active-job:${chatId}`);
  const job = activeId ? await readJob(env, activeId) : null;
  return job
    ? `Job ${job.request_id}\nStage: ${job.stage}\nStatus: ${job.message || "Queued"}\nUpdated: ${job.updated_at}`
    : "No recent production job was found for this chat.";
}

async function cancelActiveJob(env, chatId) {
  if (!env.PROMPT_CONTEXT_KV) {
    await sendMessage(env, chatId, "Job cancellation is not configured yet.", mainMenu());
    return new Response("Job tracking unavailable", { status: 503 });
  }
  const activeId = await env.PROMPT_CONTEXT_KV.get(`active-job:${chatId}`);
  const job = activeId ? await readJob(env, activeId) : null;
  if (!job) {
    await sendMessage(env, chatId, "No active production was found for this chat.", mainMenu());
    return new Response("No active job");
  }
  if (["completed", "failed", "cancelled"].includes(String(job.stage || "").toLowerCase())) {
    await sendMessage(env, chatId, `Job ${job.request_id} is already ${job.stage}.`, mainMenu());
    return new Response("Job already terminal");
  }

  let cancellationAccepted = false;
  if (job.run_id && env.GITHUB_REPO && env.GITHUB_PAT) {
    const response = await fetch(
      `https://api.github.com/repos/${env.GITHUB_REPO}/actions/runs/${job.run_id}/cancel`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GITHUB_PAT}`,
          Accept: "application/vnd.github+json",
          "Content-Type": "application/json",
          "User-Agent": "Ifxreelsm-Cinema-Bridge",
        },
      }
    );
    cancellationAccepted = response.status === 202 || response.status === 409;
    if (!cancellationAccepted) {
      await sendMessage(
        env,
        chatId,
        `GitHub did not accept the cancellation request (${response.status}). Check /status and try again.`,
        mainMenu()
      );
      return new Response("Cancellation rejected", { status: 502 });
    }
  }

  job.stage = job.run_id ? "cancelled" : "cancel_requested";
  job.message = job.run_id
    ? "Cancellation requested from GitHub Actions; delivery is disabled."
    : "Cancellation recorded before the GitHub run ID was available; the runner will stop at its next callback.";
  job.updated_at = new Date().toISOString();
  job.cancel_requested = true;
  await writeJob(env, job);
  await sendMessage(env, chatId, `⛔ ${job.message}`, mainMenu());
  return new Response(cancellationAccepted ? "Cancellation accepted" : "Cancellation recorded");
}

function queueGitHubRender(env, clientPayload, eventType = "telegram_video_request") {
  return fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_PAT}`,
      Accept: "application/vnd.github+json",
      "Content-Type": "application/json",
      "User-Agent": "Ifxreelsm-Cinema-Bridge",
    },
    body: JSON.stringify({
      event_type: eventType,
      client_payload: clientPayload,
    }),
  });
}

async function dispatchProduction(env, chatId, prompt, format, options = {}) {
  if (!env.GITHUB_REPO || !env.GITHUB_PAT) {
    await sendMessage(env, chatId, "The video pipeline is not configured yet. Please contact the bot owner.");
    return new Response("GitHub dispatch is not configured", { status: 503 });
  }
  const telegramUpdateId = Number.isSafeInteger(options.updateId) ? options.updateId : null;
  const requestId = options.requestId ||
    (telegramUpdateId === null ? crypto.randomUUID() : `telegram-${telegramUpdateId}`);
  const newsItem = options.newsItem
    ? JSON.stringify({
        headline: String(options.newsItem.headline || "").slice(0, 300),
        summary: String(options.newsItem.summary || "").slice(0, 1500),
        source: String(options.newsItem.source || "IFXTrades Market Desk").slice(0, 120),
        timestamp: String(options.newsItem.timestamp || "").slice(0, 60),
        url: String(options.newsItem.url || options.newsItem.link || "").slice(0, 500),
        imageUrl: String(options.newsItem.imageUrl || "").slice(0, 500),
        symbols: (Array.isArray(options.newsItem.symbols)
          ? options.newsItem.symbols
          : Array.isArray(options.newsItem.relatedSymbols) ? options.newsItem.relatedSymbols : [])
          .map((symbol) => String(symbol).slice(0, 12)).slice(0, 8),
      })
    : "";

  const response = await queueGitHubRender(env, {
    text: prompt,
    format,
    chat_id: chatId,
    prompt_context: options.promptContext || "",
    request_id: requestId,
    mode: options.mode || "standard",
    ...(newsItem ? { news_item: newsItem } : {}),
  });
  if (!response.ok) {
    await sendMessage(
      env,
      chatId,
      `The render could not be queued (GitHub returned ${response.status}). Please try again later.`,
      mainMenu()
    );
    return new Response("GitHub dispatch failed", { status: 502 });
  }

  if (env.PROMPT_CONTEXT_KV) {
    const job = {
      request_id: requestId,
      chat_id: chatId,
      stage: "queued",
      message: "Accepted by GitHub; waiting for the production runner.",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      format,
      mode: options.mode || "standard",
      prompt: prompt.slice(0, 1000),
    };
    try {
      await writeJob(env, job);
      await env.PROMPT_CONTEXT_KV.put(`active-job:${chatId}`, requestId, { expirationTtl: 7 * 24 * 60 * 60 });
    } catch (error) {
      console.error("Could not persist callback job.", error);
    }
  }

  if (env.PROMPT_CONTEXT_KV?.delete) {
    await env.PROMPT_CONTEXT_KV.delete(`creation-mode:${chatId}`);
  }
  const label = options.mode === "news"
    ? "News reel"
    : options.mode === "daily"
      ? "Daily market update"
      : "Production";
  await sendMessage(
    env,
    chatId,
    `${label} queued (${format === "landscape" ? "16:9" : "9:16"}).\n\n` +
      `Brief: ${prompt.slice(0, 600)}${prompt.length > 600 ? "..." : ""}\n\n` +
      "The finished MP4 will be sent here when the render completes. Send /status any time for the latest stage.",
    mainMenu()
  );
  return new Response("Dispatched");
}


function getReferenceAttachment(message) {
  const photo = Array.isArray(message.photo) && message.photo.length
    ? message.photo[message.photo.length - 1]
    : null;
  const candidate = photo
    ? { file_id: photo.file_id, file_unique_id: photo.file_unique_id, kind: "image", mime_type: "image/jpeg", file_size: photo.file_size }
    : message.video
      ? { ...message.video, kind: "video", mime_type: message.video.mime_type || "video/mp4" }
      : message.document
        ? { ...message.document, kind: (message.document.mime_type || "").startsWith("image/") ? "image" : "video" }
        : null;
  if (!candidate || !candidate.file_id) return null;
  const mime = String(candidate.mime_type || "").toLowerCase();
  if (!["image/jpeg", "image/png", "image/webp", "video/mp4", "video/quicktime"].includes(mime)) {
    return { error: "Unsupported reference format. Send JPG, PNG, WEBP or MP4." };
  }
  if (Number(candidate.file_size || 0) > 20 * 1024 * 1024) {
    return { error: "Reference file is larger than Telegram's 20 MB download limit for this workflow." };
  }
  return {
    file_id: candidate.file_id,
    file_unique_id: candidate.file_unique_id || "",
    kind: candidate.kind,
    mime_type: mime,
    file_name: candidate.file_name || "",
    file_size: Number(candidate.file_size || 0),
  };
}

function stripCommand(text) {
  return text.replace(/^\/(?:video|movie|cinema|reel|product|series|story)(?:@\w+)?\s*/i, "").trim();
}

function isFollowUp(text) {
  return /^(?:(?:and|also|now)\s+)?(?:make it|change it|keep it|add to it|remove from it|make that|change that|same(?: story| style| format)?|continue|revise|shorter|longer|more\b|less\b|use the same)\b/i.test(
    text.trim()
  ) || /\b(?:the previous video|that video|the last one|same story)\b/i.test(text);
}

function getHistory(value) {
  if (!value) {
    return [];
  }
  const parsed = JSON.parse(value);
  return Array.isArray(parsed.prompts)
    ? parsed.prompts
        .map((item) =>
          typeof item === "string"
            ? {
                text: item,
                format: /\/(?:movie|cinema)|--(?:movie|cinema|landscape)|\b(?:landscape|widescreen|16\s*:\s*9)\b/i.test(
                  item
                )
                  ? "landscape"
                  : "vertical",
              }
            : item
        )
        .filter(
          (item) =>
            item &&
            typeof item.text === "string" &&
            ["vertical", "landscape"].includes(item.format)
        )
        .slice(-MAX_CONTEXT_PROMPTS)
    : [];
}


async function readJob(env, jobId) {
  if (!env.PROMPT_CONTEXT_KV) return null;
  const raw = await env.PROMPT_CONTEXT_KV.get(`job:${jobId}`);
  return raw ? JSON.parse(raw) : null;
}

async function writeJob(env, job) {
  if (!env.PROMPT_CONTEXT_KV) return;
  await env.PROMPT_CONTEXT_KV.put(`job:${job.request_id}`, JSON.stringify(job), {
    expirationTtl: 7 * 24 * 60 * 60,
  });
}

async function handleProgress(request, env) {
  if (!env.PIPELINE_CALLBACK_SECRET) return new Response("Progress callback is not configured", { status: 503 });
  const supplied = request.headers.get("Authorization") || "";
  if (supplied !== `Bearer ${env.PIPELINE_CALLBACK_SECRET}`) return new Response("Unauthorized", { status: 401 });
  let payload;
  try { payload = await request.json(); } catch { return new Response("Invalid JSON", { status: 400 }); }
  const jobId = String(payload.request_id || "");
  const stage = String(payload.stage || "");
  const allowed = new Set(["planning", "assets", "voice", "assembly", "quality", "repair", "delivery", "completed", "failed"]);
  if (!jobId || !allowed.has(stage)) return new Response("Invalid job or stage", { status: 400 });
  const job = await readJob(env, jobId);
  if (!job) return new Response("Job not found or KV is not configured", { status: 404 });
  if (job.cancel_requested && payload.run_id && /^\d+$/.test(String(payload.run_id))) {
    const cancelResponse = await fetch(
      `https://api.github.com/repos/${env.GITHUB_REPO}/actions/runs/${payload.run_id}/cancel`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GITHUB_PAT}`,
          Accept: "application/vnd.github+json",
          "Content-Type": "application/json",
          "User-Agent": "Ifxreelsm-Cinema-Bridge",
        },
      }
    );
    job.run_id = String(payload.run_id);
    job.stage = "cancelled";
    job.message = cancelResponse.status === 202 || cancelResponse.status === 409
      ? "Cancellation requested from GitHub Actions; delivery is disabled."
      : `Cancellation is pending; GitHub returned ${cancelResponse.status}.`;
    job.updated_at = new Date().toISOString();
    await writeJob(env, job);
    return Response.json({
      ok: cancelResponse.status === 202 || cancelResponse.status === 409,
      request_id: jobId,
      stage: job.stage,
      cancelled: true,
    }, { status: cancelResponse.status === 202 || cancelResponse.status === 409 ? 200 : 502 });
  }
  job.stage = stage;
  job.message = String(payload.message || stage).slice(0, 500);
  if (payload.run_id && /^\d+$/.test(String(payload.run_id))) {
    job.run_id = String(payload.run_id);
  }
  job.updated_at = new Date().toISOString();
  await writeJob(env, job);
  if (payload.notify !== false) await sendMessage(env, job.chat_id, `🎬 ${job.message}`);
  return Response.json({ ok: true, request_id: jobId, stage });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/studio/')) return device(request,env,url.pathname);
    if (url.pathname==='/whatsapp') return windowsOnly(env)?new Response('Paused',{status:403}):whatsapp(request,env,msg=>sendMessage(env,env.ALLOWED_CHAT_ID,msg));
    if (request.method === "GET") {
      if (url.pathname === "/healthz") {
        const configured = Boolean(
          env.TELEGRAM_BOT_TOKEN &&
          env.GITHUB_REPO &&
          env.GITHUB_PAT &&
          env.ALLOWED_CHAT_ID &&
          env.PROMPT_CONTEXT_KV &&
          env.PIPELINE_CALLBACK_SECRET
        );
        return Response.json({
          production: windowsOnly(env)?'windows-only':'legacy',
          status: configured ? "ready" : "degraded",
          service: "telegram-video-bridge",
          ingress: "cloudflare-worker",
          github_repo_configured: Boolean(env.GITHUB_REPO),
          github_dispatch_configured: Boolean(env.GITHUB_REPO && env.GITHUB_PAT),
          telegram_configured: Boolean(env.TELEGRAM_BOT_TOKEN),
          allowed_chat_configured: Boolean(env.ALLOWED_CHAT_ID),
          job_store_configured: Boolean(env.PROMPT_CONTEXT_KV),
          progress_callback_configured: Boolean(env.PIPELINE_CALLBACK_SECRET),
          note: "Ingress configuration only; this does not prove a successful render or Telegram delivery."
        }, { status: configured ? 200 : 503 });
      }
      return new Response("Cinema Telegram Bridge Online. POST / for Telegram updates; GET /healthz for health.");
    }
    if (request.method !== "POST") {
      return new Response("Method not allowed", { status: 405, headers: { Allow: "GET, POST" } });
    }
    if (url.pathname === "/internal/progress") return handleProgress(request, env);

    if (env.TELEGRAM_WEBHOOK_SECRET) {
      const suppliedSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "";
      if (suppliedSecret !== env.TELEGRAM_WEBHOOK_SECRET) {
        return new Response("Unauthorized webhook", { status: 401 });
      }
    }

    let update;
    try {
      update = await request.json();
    } catch {
      return new Response("Invalid JSON", { status: 400 });
    }
    if (windowsOnly(env)) return windowsInbox(request,env,update,text=>sendMessage(env,env.ALLOWED_CHAT_ID,text));
    if (update.callback_query) {
      return processCallback(update, env);
    }

    const message = update.message;
    if (!message) {
      return new Response("OK");
    }

    const chatId = String(message.chat.id);
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID)) {
      return new Response("Unauthorized", { status: 403 });
    }

    const text = (message.text || message.caption || "").trim();
    const film = await telegramFilm(request,env,message,update,msg=>sendMessage(env,chatId,msg));
    if (film) return film;
    const reference = getReferenceAttachment(message);
    if (reference?.error) {
      await sendMessage(env, chatId, reference.error);
      return new Response("Unsupported reference attachment", { status: 415 });
    }
    if (!text && !reference) {
      await sendMessage(env, chatId, "Send a video idea, or attach a reference photo/video with a caption describing what to create.");
      return new Response("Text or reference required", { status: 400 });
    }

    if (/^\/id(?:@\w+)?$/i.test(text)) {
      await sendMessage(env, chatId, `Your Telegram Chat ID is: ${chatId}`);
      return new Response("Command handled");
    }

    if (/^\/(?:start|help|menu)(?:@\w+)?$/i.test(text) || text === "/") {
      await sendMenu(env, chatId);
      return new Response("Command handled");
    }

    if (/^\/(?:reel|product|series|story)(?:@\w+)?$/i.test(text)) {
      const command = text.match(/^\/([a-z]+)/i)?.[1]?.toLowerCase();
      const instructions = command === "product"
        ? "Tell me which IFX Trades product or feature to promote, the target audience and the desired call to action."
        : command === "series"
          ? "Tell me the episode, such as Day One of Trading Gold, and any learning goal to cover."
          : "Add a topic, story or script after /reel.";
      await selectCreationMode(env, chatId, command);
      await sendMessage(env, chatId, command === "story" ? "Send your story idea and characters, or prefix exact narration with SCRIPT:." : instructions, mainMenu());
      return new Response("Prompt requested");
    }

    if (/^\/(?:stop|cancel)(?:@\w+)?$/i.test(text)) {
      return cancelActiveJob(env, chatId);
    }

    if (/^\/news(?:@\w+)?$/i.test(text)) {
      return sendNewsChoices(env, chatId);
    }

    if (/^\/daily(?:@\w+)?$/i.test(text)) {
      return dispatchProduction(env, chatId, dailyUpdatePrompt(), "vertical", {
        mode: "daily",
        updateId: update.update_id,
      });
    }

    if (/^\/forget(?:@\w+)?$/i.test(text)) {
      if (env.PROMPT_CONTEXT_KV) {
        await env.PROMPT_CONTEXT_KV.delete(`chat:${chatId}`);
        await env.PROMPT_CONTEXT_KV.delete(`creation-mode:${chatId}`);
      }
      await sendMessage(
        env,
        chatId,
        env.PROMPT_CONTEXT_KV
          ? "Saved prompt context cleared."
          : "Prompt memory is not configured; no saved context was available."
      );
      return new Response("Context cleared");
    }

    if (/^\/status(?:@\w+)?$/i.test(text)) {
      await sendMessage(env, chatId, await statusMessage(env, chatId), mainMenu());
      return new Response("Status handled");
    }

    // Never turn a misspelled or unsupported slash command into an expensive
    // production brief. `/stop` previously rendered a full video because the
    // generic command stripper treated it as ordinary prompt text.
    const productionCommandWithBrief = /^\/(?:video|reel|product|series|story|movie|cinema)(?:@\w+)?\b/i.test(text);
    if (/^\//.test(text) && !reference && !productionCommandWithBrief) {
      await sendMessage(env, chatId, "Unknown command. Choose an option below or send a normal topic without a slash.", mainMenu());
      return new Response("Unknown command ignored");
    }

    const explicitCommand = text.match(/^\/(video|movie|cinema|reel|product|series|story)(?:@\w+)?\b/i)?.[1]?.toLowerCase();
    const selectedMode = explicitCommand || (env.PROMPT_CONTEXT_KV
      ? await env.PROMPT_CONTEXT_KV.get(`creation-mode:${chatId}`) : null);
    const productionBrief = stripCommand(text);
    const modeInstruction = {
      product: "Create an IFX Trades product commercial. Preserve the supplied brief and its requested claims, audience and CTA.",
      series: "Create an educational trading series episode. Preserve the supplied episode number and topic.",
      story: "Create an original story reel with a coherent beginning, turning point and ending. Follow the supplied characters and events.",
    }[selectedMode];
    const prompt = (productionBrief && modeInstruction ? `${modeInstruction}\n\n${productionBrief}` : productionBrief) || (
      reference?.kind === "image"
        ? "Create an original video using the attached reference image as a visual asset. Understand its subject and composition, preserve important details, and build a relevant story around it."
        : "Create an original video guided by the attached reference footage. Analyze its editing rhythm, shot structure, framing and visual mood; do not copy its footage or audio."
    );
    const telegramUpdateId = Number.isSafeInteger(update.update_id) ? update.update_id : null;
    const requestId = telegramUpdateId === null ? crypto.randomUUID() : `telegram-${telegramUpdateId}`;
    if (telegramUpdateId !== null && env.PROMPT_CONTEXT_KV) {
      try {
        const dedupeKey = `telegram-update:${telegramUpdateId}`;
        if (await env.PROMPT_CONTEXT_KV.get(dedupeKey)) {
          return new Response("Duplicate update ignored");
        }
      } catch (error) {
        console.error("Could not check Telegram update deduplication key.", error);
      }
    }
    if (!prompt) {
      await sendMessage(env, chatId, "Add a topic, story, or script after the command.");
      return new Response("Prompt required", { status: 400 });
    }
    if (prompt.length > MAX_PROMPT_LENGTH) {
      // Persist the update ID before notifying. Telegram may redeliver webhook
      // updates; KV deduplication prevents repeated oversized-prompt replies.
      if (telegramUpdateId !== null && env.PROMPT_CONTEXT_KV) {
        await env.PROMPT_CONTEXT_KV.put(
          `telegram-update:${telegramUpdateId}`,
          "oversized-prompt-acknowledged",
          { expirationTtl: UPDATE_DEDUPE_TTL_SECONDS }
        );
      }
      // The update ID is stored above, so Telegram redeliveries are deduped
      // even when we reply here. Tell the user why nothing was produced so an
      // oversized brief does not look like a silently stuck "queued" job.
      await sendMessage(
        env,
        chatId,
        `Your prompt is too long (maximum ${MAX_PROMPT_LENGTH} characters). Please resend a shorter brief so production can start.`
      );
      return new Response("Oversized prompt acknowledged with notice", { status: 200 });
    }
    if (!env.GITHUB_REPO || !env.GITHUB_PAT) {
      await sendMessage(env, chatId, "The video pipeline is not configured yet. Please contact the bot owner.");
      return new Response("GitHub dispatch is not configured", { status: 503 });
    }

    let previousPrompts = [];
    let contextNotice = "";
    if (env.PROMPT_CONTEXT_KV) {
      try {
        const saved = await env.PROMPT_CONTEXT_KV.get(`chat:${chatId}`);
        previousPrompts = getHistory(saved);
      } catch (error) {
        console.error("Could not read Telegram prompt context.", error);
        contextNotice = "\nSaved context could not be read; this request is standalone.";
      }
    }
    const useContext = isFollowUp(prompt) && previousPrompts.length > 0;
    const promptContext = useContext
      ? previousPrompts.map((item) => item.text).join("\n")
      : "";
    const asksLandscape = /^\/(?:movie|cinema)\b/i.test(text) ||
      /--(?:movie|cinema|landscape)\b|\b(?:landscape|widescreen|horizontal|16\s*:\s*9)\b/i.test(prompt);
    const asksVertical = /^\/reel(?:@\w+)?\b/i.test(text) ||
      /--(?:portrait|vertical|reel)\b|\b(?:portrait|vertical|9\s*:\s*16|reel|shorts?)\b/i.test(prompt);
    const format = asksLandscape
      ? "landscape"
      : asksVertical
        ? "vertical"
        : useContext
          ? previousPrompts[previousPrompts.length - 1].format
          : "vertical";

    // Preserve the brief. A bare IFX payload selects the authored Tradebook film.
    const seconds = prompt.match(/\b(\d+)\s*(?:s\b|sec|सेकंड)/i);
    const studioBrief = useContext ? `Revise this earlier brief:\n${promptContext}\nNew direction:\n${prompt}` : prompt;
    const studio = Boolean(env.TELEGRAM_WEBHOOK_SECRET && env.ALLOWED_CHAT_ID &&
      message.chat.type === "private" && String(message.from?.id) === chatId &&
      !reference && !/\bscript\s*:/i.test(prompt) && format === "vertical" && !["movie","cinema","story"].includes(selectedMode) &&
      (!seconds || (+seconds[1] >= 18 && +seconds[1] <= 60)) &&
      !/\b(?:\d+\s*min(?:ute)?s?|live (?:price|news|market)|today.s news|verbatim|exact script|(?:hindi|hinglish) (?:voice|audio|narration)|(?:speak|narrate|voice(?:over)?) in (?:hindi|hinglish))\b|हिंदी (?:आवाज़|वॉइस)/i.test(prompt) &&
      studioBrief.length <= 1794);

    // GitHub allows ten top-level fields. Plain and reference requests use
    // the workflow's default standard mode. Only references need these five fields.
    const response = studio
      ? await queueGitHubRender(env, { text: "/film " + studioBrief, request_id: requestId }, "ifx_film")
      : await queueGitHubRender(env, {
      text: prompt,
      format,
      chat_id: chatId,
      prompt_context: promptContext,
      request_id: requestId,
      ...(reference ? {
        reference_file_id: reference.file_id,
        reference_file_unique_id: reference.file_unique_id || "",
        reference_kind: reference.kind,
        reference_mime_type: reference.mime_type || "",
        reference_file_name: reference.file_name || "",
      } : {}),
    });
    if (!response.ok) {
      await sendMessage(
        env,
        chatId,
        `The render could not be queued (GitHub returned ${response.status}). Please try again later.`
      );
      return new Response("GitHub dispatch failed", { status: 502 });
    }

    if (env.PROMPT_CONTEXT_KV) {
      const job = {
        request_id: requestId,
        chat_id: chatId,
        stage: "queued",
        message: "Accepted by GitHub; waiting for the production runner.",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        format,
        prompt: prompt.slice(0, 1000)
      };
      await writeJob(env, job);
      await env.PROMPT_CONTEXT_KV.put(`active-job:${chatId}`, requestId, { expirationTtl: 7 * 24 * 60 * 60 });
    }

    if (env.PROMPT_CONTEXT_KV?.delete) {
      await env.PROMPT_CONTEXT_KV.delete(`creation-mode:${chatId}`);
    }
    if (telegramUpdateId !== null && env.PROMPT_CONTEXT_KV) {
      try {
        await env.PROMPT_CONTEXT_KV.put(
          `telegram-update:${telegramUpdateId}`,
          requestId,
          { expirationTtl: UPDATE_DEDUPE_TTL_SECONDS }
        );
      } catch (error) {
        console.error("Could not save Telegram update deduplication key.", error);
      }
    }

    if (env.PROMPT_CONTEXT_KV) {
      const nextPrompts = useContext
        ? [...previousPrompts, { text: prompt, format }].slice(-MAX_CONTEXT_PROMPTS)
        : [{ text: prompt, format }];
      try {
        await env.PROMPT_CONTEXT_KV.put(
          `chat:${chatId}`,
          JSON.stringify({ prompts: nextPrompts, updatedAt: new Date().toISOString() }),
          { expirationTtl: CONTEXT_TTL_SECONDS }
        );
      } catch (error) {
        console.error("Could not save Telegram prompt context.", error);
        contextNotice = "\nThis video was queued, but its context could not be saved.";
      }
    } else {
      contextNotice = "\nContext memory is not configured, so follow-ups will be standalone.";
    }

    await sendMessage(
      env,
      chatId,
      `${studio ? "IFX Studio • 60 fps" : "Production"} queued (${format === "landscape" ? "16:9 widescreen" : "9:16 vertical"}).\n\n` +
        `Brief: ${prompt.slice(0, 600)}${prompt.length > 600 ? "..." : ""}\n\n` +
        (reference ? "The reference attachment will guide the visual style and image treatment. " : "") +
        "The render includes narrated voice, word-timed captions, a free generated score, and scene transition sounds. " +
        "The finished MP4 will be sent here when the GitHub Actions render completes. Send /status any time for the latest stage." +
        contextNotice
    );
    return new Response("Dispatched");
  },
};

