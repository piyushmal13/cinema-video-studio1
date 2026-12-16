/* ProfileForge single-page app. No external dependencies. All user data goes through textContent. */
(function () {
  "use strict";

  const state = {
    health: null,
    bundle: null,
    editing: null,
    manualExports: {},
    busy: false,
    demoLoaded: false,
  };

  const $ = (id) => document.getElementById(id);
  const form = $("profile-form");
  const runBtn = $("run-btn");
  const runLabel = $("run-label");
  const postsInput = $("posts");
  const fileInput = $("file");
  const filePill = $("file-pill");
  const formNote = $("form-note");
  const toastEl = $("toast");
  let toastTimer = null;

  function toast(message, kind) {
    toastEl.textContent = message;
    toastEl.className = "toast show" + (kind === "error" ? " error" : "");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => { toastEl.className = "toast"; }, 4200);
  }

  function h(tag, attrs, ...children) {
    const el = document.createElement(tag);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        if (value === null || value === undefined || value === false) continue;
        if (key === "class") el.className = value;
        else if (key === "text") el.textContent = value;
        else if (key.startsWith("on") && typeof value === "function") el.addEventListener(key.slice(2), value);
        else el.setAttribute(key, value === true ? "" : String(value));
      }
    }
    for (const child of children.flat(4)) {
      if (child === null || child === undefined || child === false) continue;
      el.appendChild(typeof child === "string" || typeof child === "number" ? document.createTextNode(String(child)) : child);
    }
    return el;
  }

  async function api(path, options) {
    const opts = Object.assign({ headers: { "Content-Type": "application/json" } }, options || {});
    const res = await fetch(path, opts);
    let data = null;
    try { data = await res.json(); } catch (err) { data = null; }
    if (!res.ok) throw new Error((data && data.error) || "Request failed (" + res.status + ")");
    return data;
  }

  // ---------- health pills ----------
  async function loadHealth() {
    const container = $("health-pills");
    try {
      const health = await api("/api/health");
      state.health = health;
      container.textContent = "";
      const engine = health.engine || {};
      const pub = health.publisher || {};
      container.appendChild(h("span", { class: "pill " + (engine.llm_configured ? "ok" : "warn"), text: engine.llm_configured ? "Engine · LLM + local" : "Engine · local deterministic" }));
      container.appendChild(h("span", { class: "pill " + (pub.configured ? "ok" : "warn"), text: pub.configured ? "Publisher · LinkedIn API" : "Publisher · manual export" }));
      container.appendChild(h("span", { class: "pill", text: "v" + (health.version || "") }));
    } catch (err) {
      container.textContent = "";
      container.appendChild(h("span", { class: "pill warn", text: "Server unreachable" }));
    }
  }

  // ---------- intake ----------
  async function loadDemo() {
    const btn = $("demo-btn");
    btn.disabled = true;
    try {
      const demo = await api("/api/demo");
      $("profile-url").value = demo.profile_url || "";
      $("name").value = demo.name || "";
      $("headline").value = demo.headline || "";
      $("about").value = demo.about || "";
      postsInput.value = (demo.content || []).map((item) => item.text).join("\n\n---\n\n");
      state.demoLoaded = true;
      formNote.textContent = "Demo profile loaded (fictional data, 8 posts). Click “Analyze & generate drafts”.";
      toast("Demo profile loaded.");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  }

  fileInput.addEventListener("change", async () => {
    const file = fileInput.files && fileInput.files[0];
    if (!file) return;
    filePill.textContent = file.name;
    try {
      const text = await file.text();
      if (file.name.toLowerCase().endsWith(".json")) {
        try {
          const parsed = JSON.parse(text);
          if (parsed && !Array.isArray(parsed) && typeof parsed === "object") {
            if (parsed.name) $("name").value = parsed.name;
            if (parsed.headline) $("headline").value = parsed.headline;
            if (parsed.about) $("about").value = parsed.about;
            if (parsed.profile_url) $("profile-url").value = parsed.profile_url;
          }
        } catch (err) { /* server will validate JSON */ }
      }
      postsInput.value = text;
      state.demoLoaded = false;
      formNote.textContent = "Loaded " + file.name + " (" + text.length.toLocaleString() + " characters). Click “Analyze & generate drafts”.";
    } catch (err) {
      toast("Could not read that file.", "error");
    }
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (state.busy) return;
    const payload = state.demoLoaded ? { demo: true } : {
      profile_url: $("profile-url").value.trim(),
      name: $("name").value.trim(),
      headline: $("headline").value.trim(),
      about: $("about").value.trim(),
      content_text: postsInput.value,
      source: "manual",
    };
    if (!state.demoLoaded && !payload.content_text.trim()) {
      toast("Add some posts first, or load the demo profile.", "error");
      return;
    }
    state.busy = true;
    runBtn.disabled = true;
    runLabel.textContent = "Running multi-agent pipeline…";
    formNote.textContent = "Scout → VoiceAnalyst → Strategist → IdeaMiner → PostWriter → VisualDirector → Critic → ApprovalGate";
    try {
      const bundle = await api("/api/profiles", { method: "POST", body: JSON.stringify(payload) });
      state.bundle = bundle;
      state.manualExports = {};
      state.editing = null;
      renderBundle();
      toast("Drafts are ready for approval.");
      $("analysis-section").scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      toast(err.message, "error");
      formNote.textContent = "Run failed: " + err.message;
    } finally {
      state.busy = false;
      runBtn.disabled = false;
      runLabel.textContent = "Analyze & generate drafts";
    }
  });

  // ---------- rendering ----------
  function renderBundle() {
    const bundle = state.bundle;
    if (!bundle) return;
    renderAnalysis(bundle);
    renderPosts(bundle);
    renderLogs(bundle.logs || []);
    $("analysis-section").classList.remove("hidden");
    $("drafts-section").classList.remove("hidden");
    $("log-section").classList.remove("hidden");
  }

  function addCard(parent, title, ...children) {
    const card = h("div", { class: "analysis-card" }, h("h3", { text: title }), ...children);
    parent.appendChild(card);
  }

  function renderAnalysis(bundle) {
    const a = bundle.analysis;
    const profile = bundle.profile || {};
    const run = bundle.run || {};
    const body = $("analysis-body");
    body.textContent = "";
    $("analysis-mode").textContent = a ? ((a.generated_by === "llm+deterministic" ? "LLM enriched" : "Local deterministic") + (run.summary ? " · " + run.summary : "")) : "";
    if (!a) { body.appendChild(h("div", { class: "panel", text: "No analysis yet." })); return; }

    const chips = h("div", { class: "chips" });
    chips.appendChild(h("span", { class: "chip tag", text: (profile.source || "manual") + " input" }));
    chips.appendChild(h("span", { class: "chip", text: (profile.content_count || 0) + " posts imported" }));
    const cadence = a.stats && a.stats.cadence;
    if (cadence) chips.appendChild(h("span", { class: "chip", text: "≈ " + cadence.posts_per_month + " posts / month" }));
    const strip = h("div", { class: "profile-strip" },
      h("div", null,
        h("h3", { text: profile.name || "Unnamed profile" }),
        h("p", { text: profile.headline || "" }),
        chips
      ),
      profile.url ? h("a", { class: "mini-link", href: profile.url, target: "_blank", rel: "noopener noreferrer", text: "Profile link ↗" }) : null
    );
    body.appendChild(strip);

    const stats = a.stats || {};
    const statGrid = h("div", { class: "stat-grid" },
      h("div", { class: "stat" }, h("b", { text: String(stats.posts_analyzed || 0) }), h("span", { text: "Posts analyzed" })),
      h("div", { class: "stat" }, h("b", { text: String(Math.round(stats.avg_words || 0)) }), h("span", { text: "Avg words / post" })),
      h("div", { class: "stat" }, h("b", { text: Number(stats.total_engagement || 0).toLocaleString() }), h("span", { text: "Total engagement" })),
      h("div", { class: "stat" }, h("b", { text: String(stats.avg_engagement || 0) }), h("span", { text: "Avg engagement" }))
    );
    body.appendChild(statGrid);

    const grid = h("div", { class: "analysis-grid" });
    const left = h("div");
    const right = h("div");

    // voice
    const voice = a.voice || {};
    const signals = [
      ["Top hook", (voice.top_hook_type || "direct")],
      ["First person", Math.round((voice.first_person_ratio || 0) * 100) + "% of posts"],
      ["Data mentions", Math.round((voice.data_posts_ratio || 0) * 100) + "% of posts"],
      ["Question posts", Math.round((voice.question_posts_ratio || 0) * 100) + "% of posts"],
      ["Avg sentence", (voice.avg_sentence_words || 0) + " words"],
      ["Second person", Math.round((voice.second_person_ratio || 0) * 100) + "% of posts"],
    ];
    const signalRow = h("div", { class: "signal-row" });
    signals.forEach(([label, value]) => signalRow.appendChild(h("div", { class: "signal" }, h("b", { text: value }), h("span", { text: label }))));
    addCard(left, "Voice signature",
      h("p", { class: "voice-summary", text: voice.summary || "" }),
      signalRow
    );

    // themes / pillars
    const pillarChips = h("div", { class: "chips" });
    (a.pillars || []).forEach((pillar) => {
      pillarChips.appendChild(h("span", { class: "chip tag", text: "#" + (pillar.theme || "") + (pillar.mentions ? " · " + pillar.mentions : "") }));
    });
    addCard(left, (a.llm_enriched ? "Positioning pillars" : "Recurring themes (keyword signals)"), pillarChips);

    if (a.beliefs && a.beliefs.length) {
      const list = h("ul", { class: "angles" });
      a.beliefs.forEach((belief) => list.appendChild(h("li", { text: belief })));
      addCard(left, "Beliefs the author repeats", list);
    }
    if (a.audience) addCard(left, "Who this speaks to", h("p", { style: "margin:0;font-size:13.5px;", text: a.audience }));
    if (a.tone_do && a.tone_do.length) addCard(left, "Tone rules to follow", h("div", { class: "chips" }, ...a.tone_do.map((x) => h("span", { class: "chip", text: x }))));
    if (a.tone_dont && a.tone_dont.length) addCard(left, "Tone rules to avoid", h("div", { class: "chips" }, ...a.tone_dont.map((x) => h("span", { class: "chip", text: x }))));

    // hooks
    const hookList = h("ul", { class: "mini-list" });
    (a.hooks || []).forEach((hook) => {
      hookList.appendChild(h("li", null,
        h("span", { class: "type", text: hook.type || "direct" }),
        h("span", { text: hook.line || "" }),
        h("span", { class: "eng", text: Number(hook.engagement || 0).toLocaleString() + " eng" })
      ));
    });
    addCard(right, "Hooks that earned attention", hookList);

    // proof lines
    if (a.strongest_lines && a.strongest_lines.length) {
      const quotes = h("ul", { class: "quote-list" });
      a.strongest_lines.slice(0, 4).forEach((line) => quotes.appendChild(h("li", { text: "“" + line + "”" })));
      addCard(right, "Proof lines from your own posts", quotes);
    }

    // angles
    if (a.content_angles && a.content_angles.length) {
      const angles = h("ul", { class: "angles" });
      a.content_angles.slice(0, 6).forEach((angle) => angles.appendChild(h("li", { text: angle })));
      addCard(right, "Next content angles", angles);
    }

    // top posts
    if (a.top_posts && a.top_posts.length) {
      const list = h("div", { class: "top-posts" });
      a.top_posts.forEach((post) => {
        list.appendChild(h("div", { class: "top-post" },
          h("p", { text: post.excerpt || "" }),
          h("small", { text: Number(post.reactions || 0).toLocaleString() + " reactions · " + Number(post.comments || 0).toLocaleString() + " comments" })
        ));
      });
      addCard(left, "Top posts by engagement", list);
    }

    grid.appendChild(left);
    grid.appendChild(right);
    body.appendChild(grid);
  }

  function statusLabel(status) {
    return ({
      pending_approval: "Pending approval",
      approved: "Approved",
      rejected: "Rejected",
      published: "Published",
      publish_failed: "Publish failed",
    })[status] || status;
  }

  function fmtLabel(format) {
    return String(format || "post").replace(/[_-]/g, " ").replace(/\b\w/g, (m) => m.toUpperCase());
  }

  function renderPosts(bundle) {
    const container = $("post-list");
    container.textContent = "";
    const posts = bundle.posts || [];
    if (!posts.length) {
      container.appendChild(h("div", { class: "panel", text: "No drafts in this run." }));
      return;
    }
    posts.forEach((post) => container.appendChild(postCard(post)));
  }

  function postCard(post) {
    const visual = h("div", { class: "post-visual" });
    if (post.image_file) {
      visual.appendChild(h("img", { src: "/api/images/" + post.image_file, alt: "Rendered visual for: " + (post.hook || "post"), loading: "lazy" }));
      const actions = h("div", { class: "visual-actions" });
      actions.appendChild(h("a", { class: "mini-link", href: "/api/images/" + post.image_file, download: "post-" + post.id + ".svg", text: "Download SVG" }));
      if (post.image_png) {
        actions.appendChild(h("a", { class: "mini-link", href: "/api/images/" + post.image_png, download: "post-" + post.id + ".png", text: "Download PNG" }));
      } else {
        actions.appendChild(h("button", { type: "button", class: "mini-link", onclick: () => downloadPng(post), text: "Download PNG" }));
      }
      visual.appendChild(actions);
    } else {
      visual.appendChild(h("div", { class: "empty", text: "No visual rendered." }));
    }

    const body = h("div", { class: "post-body" });
    const badges = h("div", { class: "row" },
      h("span", { class: "badge format", text: fmtLabel(post.format) }),
      h("span", { class: "badge status-" + post.status, text: statusLabel(post.status) })
    );
    body.appendChild(badges);

    if (state.editing === post.id) {
      const hookInput = h("input", { type: "text", id: "edit-hook-" + post.id, value: post.hook || "", maxlength: "200" });
      const bodyInput = h("textarea", { id: "edit-body-" + post.id, rows: "10", maxlength: "3000" });
      bodyInput.value = post.body || "";
      const tagsInput = h("input", { type: "text", id: "edit-tags-" + post.id, value: (post.hashtags || []).join(", ") });
      const form = h("div", { class: "edit-form" },
        h("label", null, "Hook", hookInput),
        h("label", null, "Post body", bodyInput),
        h("label", null, "Hashtags (comma separated)", tagsInput),
        h("div", { class: "edit-actions" },
          h("button", { type: "button", class: "btn primary small", onclick: () => saveEdit(post), text: "Save & re-approve" }),
          h("button", { type: "button", class: "btn ghost small", onclick: () => { state.editing = null; renderBundle(); }, text: "Cancel" })
        )
      );
      body.appendChild(form);
    } else {
      body.appendChild(h("h3", { class: "hook", text: post.hook || "" }));
      body.appendChild(h("p", { class: "post-text", text: post.body || "" }));
      if (post.hashtags && post.hashtags.length) {
        const tags = h("div", { class: "chips hashtags" });
        post.hashtags.forEach((tag) => tags.appendChild(h("span", { class: "chip tag", text: "#" + tag })));
        body.appendChild(tags);
      }
      if (post.rationale) body.appendChild(h("p", { class: "rationale" }, h("strong", { text: "Why this post: " }), post.rationale));

      const critic = post.critic || {};
      if (Object.keys(critic).length) {
        const criticBox = h("div", { class: "critic-box" });
        const top = h("div", { class: "critic-top" },
          h("span", { class: "critic-score", text: "Critic " + (critic.overall || 0) + "/100" }),
          h("span", { text: "hook " + (critic.hook || 0) }),
          h("span", { text: "specificity " + (critic.specificity || 0) }),
          h("span", { text: "voice " + (critic.voice_match || 0) }),
          h("span", { text: "CTA " + (critic.cta || 0) })
        );
        criticBox.appendChild(top);
        if (critic.notes && critic.notes.length) {
          const notes = h("ul");
          critic.notes.forEach((note) => notes.appendChild(h("li", { text: note })));
          criticBox.appendChild(notes);
        }
        body.appendChild(criticBox);
      }
    }

    if (post.publish_error && post.status === "publish_failed") {
      body.appendChild(h("p", { class: "error-text", text: post.publish_error }));
    }

    const actions = h("div", { class: "post-actions" });
    if (state.editing !== post.id) {
      if (post.status === "pending_approval") {
        actions.appendChild(h("button", { type: "button", class: "btn primary small", onclick: () => act(post.id, "approve"), text: "Approve" }));
        actions.appendChild(h("button", { type: "button", class: "btn ghost small", onclick: () => { state.editing = post.id; renderBundle(); }, text: "Edit" }));
        actions.appendChild(h("button", { type: "button", class: "btn danger small", onclick: () => rejectPost(post.id), text: "Reject" }));
      } else if (post.status === "approved") {
        actions.appendChild(h("button", { type: "button", class: "btn primary small", onclick: () => publishPost(post.id), text: "Publish to LinkedIn" }));
        actions.appendChild(h("button", { type: "button", class: "btn ghost small", onclick: () => { state.editing = post.id; renderBundle(); }, text: "Edit" }));
        actions.appendChild(h("button", { type: "button", class: "btn danger small", onclick: () => rejectPost(post.id), text: "Reject" }));
      } else if (post.status === "rejected") {
        actions.appendChild(h("button", { type: "button", class: "btn ghost small", onclick: () => { state.editing = post.id; renderBundle(); }, text: "Edit & resubmit" }));
      } else if (post.status === "publish_failed") {
        actions.appendChild(h("button", { type: "button", class: "btn primary small", onclick: () => publishPost(post.id), text: "Retry publish" }));
        actions.appendChild(h("button", { type: "button", class: "btn ghost small", onclick: () => { state.editing = post.id; renderBundle(); }, text: "Edit" }));
      } else if (post.status === "published") {
        if (post.external_url) {
          actions.appendChild(h("a", { class: "published-link", href: post.external_url, target: "_blank", rel: "noopener noreferrer", text: "View on LinkedIn ↗" }));
        } else {
          actions.appendChild(h("span", { class: "published-link", text: "Published" }));
        }
      }
    }
    body.appendChild(actions);

    const manual = state.manualExports[post.id];
    if (manual && manual.export) {
      const box = h("div", { class: "manual-box" });
      box.appendChild(h("p", { text: manual.message || "Manual export mode: copy the text and attach the visual yourself." }));
      box.appendChild(h("pre", { text: manual.export.text || "" }));
      const mActions = h("div", { class: "manual-actions" });
      mActions.appendChild(h("button", { type: "button", class: "mini-link", onclick: () => copyText(manual.export.text || ""), text: "Copy text" }));
      if (manual.export.image_file) mActions.appendChild(h("a", { class: "mini-link", href: "/api/images/" + manual.export.image_file, download: "post-" + post.id + ".svg", text: "SVG" }));
      if (manual.export.image_png) mActions.appendChild(h("a", { class: "mini-link", href: "/api/images/" + manual.export.image_png, download: "post-" + post.id + ".png", text: "PNG" }));
      box.appendChild(mActions);
      body.appendChild(box);
    }

    return h("article", { class: "post-card", id: "post-" + post.id }, visual, body);
  }

  function renderLogs(logs) {
    const container = $("logs");
    container.textContent = "";
    logs.forEach((log) => {
      container.appendChild(h("div", { class: "log-row" },
        h("span", { class: "log-agent", text: log.agent || "" }),
        h("span", { class: "log-action", text: log.action || "" }),
        h("span", { class: "log-detail", text: log.detail || "" })
      ));
    });
  }

  // ---------- actions ----------
  async function refreshBundle(profileId) {
    state.bundle = await api("/api/profiles/" + profileId);
    renderBundle();
  }

  async function act(postId, action) {
    if (state.busy) return;
    state.busy = true;
    try {
      const data = await api("/api/posts/" + postId + "/" + action, { method: "POST", body: "{}" });
      if (data.bundle) { state.bundle = data.bundle; renderBundle(); }
      toast(action === "approve" ? "Post approved. You can publish it now." : "Post updated.");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      state.busy = false;
    }
  }

  async function rejectPost(postId) {
    if (state.busy) return;
    if (!window.confirm("Reject this draft? You can still edit it to resubmit.")) return;
    await act(postId, "reject");
  }

  async function saveEdit(post) {
    if (state.busy) return;
    let hook = $("edit-hook-" + post.id).value.trim();
    const body = $("edit-body-" + post.id).value;
    const firstLine = body.trim().split(/\r?\n/)[0].trim();
    if (firstLine && (!hook || (hook === (post.hook || "") && firstLine !== hook))) hook = firstLine;
    const tags = $("edit-tags-" + post.id).value.split(/[,\s]+/).map((x) => x.trim()).filter(Boolean);
    state.busy = true;
    try {
      const data = await api("/api/posts/" + post.id + "/edit", { method: "POST", body: JSON.stringify({ hook: hook, body: body, hashtags: tags }) });
      state.editing = null;
      state.manualExports[post.id] = null;
      state.bundle = data.bundle;
      renderBundle();
      toast("Saved. Approval is required again.");
    } catch (err) {
      toast(err.message, "error");
    } finally {
      state.busy = false;
    }
  }

  async function publishPost(postId) {
    if (state.busy) return;
    state.busy = true;
    try {
      const data = await api("/api/posts/" + postId + "/publish", { method: "POST", body: "{}" });
      if (data.bundle) { state.bundle = data.bundle; }
      const result = data.result || {};
      if (result.published) {
        toast("Published to LinkedIn.");
      } else if (result.mode === "manual") {
        state.manualExports[postId] = result;
        toast("Manual export ready: copy the text and download the visual.");
      } else {
        toast(result.message || "Publish failed.", "error");
      }
      renderBundle();
    } catch (err) {
      toast(err.message, "error");
    } finally {
      state.busy = false;
    }
  }

  // ---------- downloads & clipboard ----------
  function triggerDownload(url, filename) {
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  async function downloadPng(post) {
    if (!post.image_file) return;
    try {
      const res = await fetch("/api/images/" + post.image_file);
      const svgText = await res.text();
      const blob = new Blob([svgText], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = function () {
        const canvas = document.createElement("canvas");
        canvas.width = 1200;
        canvas.height = 627;
        canvas.getContext("2d").drawImage(img, 0, 0);
        URL.revokeObjectURL(url);
        canvas.toBlob(function (png) {
          if (!png) { toast("PNG export failed.", "error"); return; }
          const pngUrl = URL.createObjectURL(png);
          triggerDownload(pngUrl, "post-" + post.id + ".png");
          window.setTimeout(() => URL.revokeObjectURL(pngUrl), 3000);
        }, "image/png");
      };
      img.onerror = function () { toast("Could not rasterize this visual in the browser.", "error"); };
      img.src = url;
    } catch (err) {
      toast("PNG export failed.", "error");
    }
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      toast("Post text copied.");
    } catch (err) {
      const area = document.createElement("textarea");
      area.value = text;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      try { document.execCommand("copy"); toast("Post text copied."); }
      catch (e) { toast("Copy failed. Select and copy the text manually.", "error"); }
      area.remove();
    }
  }

  $("demo-btn").addEventListener("click", loadDemo);
  ["profile-url", "name", "headline", "about", "posts"].forEach((id) => {
    $(id).addEventListener("input", () => { state.demoLoaded = false; });
  });
  loadHealth();
})();
