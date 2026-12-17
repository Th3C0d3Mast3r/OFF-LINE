/* OFF-LINE: frontend. No build step, no dependencies. */
(() => {
  "use strict";

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const LS = "ytw.state.v1";  // storage keys keep the old prefix so saved lists survive
  const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const state = {
    urls: [],          // [{id, url}]
    dest: null,
    options: {},       // only user-changed values
    info: null,
    schema: null,
    tools: null,       // /api/tools result
    jobId: null,
    logSince: 0,
    unlocked: new Set(["urls"]),
  };

  // ------------------------------------------------------------ persistence
  function save() {
    localStorage.setItem(LS, JSON.stringify({ urls: state.urls.map(u => u.url), dest: state.dest, options: state.options }));
  }
  function load() {
    try {
      const s = JSON.parse(localStorage.getItem(LS) || "{}");
      state.urls = (s.urls || []).map(url => ({ id: uid(), url }));
      state.dest = s.dest || null;
      state.options = s.options || {};
    } catch { /* fresh start */ }
  }
  const uid = () => Math.random().toString(36).slice(2, 10);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  // ------------------------------------------------------------ api
  async function api(path, body) {
    const res = await fetch(path, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    let data = {};
    try { data = await res.json(); } catch { /* not json */ }
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  }

  // ------------------------------------------------------------ toast
  let toastTimer;
  function toast(msg, bad = false) {
    const t = $("#toast");
    t.textContent = msg;
    t.classList.toggle("bad", bad);
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove("show"), bad ? 4200 : 2200);
  }

  // ------------------------------------------------------------ navigation
  const STEPS = ["urls", "folder", "options", "run"];
  const OPEN_SCREENS = new Set(["setup"]);   // reachable even with tools missing
  const blocked = () => !!state.tools && !state.tools.ready;

  function show(id) {
    if (!OPEN_SCREENS.has(id) && blocked()) { showBlock(id); return; }
    $$(".screen").forEach(s => s.classList.toggle("active", s.id === id));
    const inFlow = STEPS.includes(id);
    $$("#steps button").forEach(b => {
      const i = STEPS.indexOf(b.dataset.step);
      b.classList.toggle("current", b.dataset.step === id);
      b.classList.toggle("done", inFlow && i < STEPS.indexOf(id));
      b.disabled = !state.unlocked.has(b.dataset.step);
    });
    $("#steps").style.visibility = inFlow ? "visible" : "hidden";
    window.scrollTo({ top: 0 });
    if (id === "urls") setTimeout(() => $("#url-input").focus(), 50);
    if (id === "folder") openDir(state.dest || state.info?.default_dir);
    if (id === "options") updatePreview();
    if (id === "setup") refreshTools();
    history.replaceState(null, "", "#" + id);
  }
  const requireTools = next => show(next);

  $$("[data-go]").forEach(b => b.addEventListener("click", () => show(b.dataset.go)));
  $$("#steps button").forEach(b => b.addEventListener("click", () => {
    if (b.dataset.step === "run" && !state.jobId) return;
    show(b.dataset.step);
  }));
  $("#logo").addEventListener("click", () => requireTools("landing"));
  $("#engine").addEventListener("click", () => show("setup"));

  // ------------------------------------------------------------ intro: typed text
  const DISCLAIMER = [
    [["OFF-LINE is a "], ["wrapper", "em"], [" built on top of "], ["yt-dlp", "em"], ["."]],
    [["yt-dlp does the real work: it finds the streams and downloads them."]],
    [["FFmpeg does the converting. This app just gives them a friendlier face."]],
    [["All credit goes to the yt-dlp contributors and the FFmpeg project.", "dim"]],
    [["Not affiliated with YouTube, yt-dlp or FFmpeg.", "dim"]],
    [["Only download what you own or have permission to copy.", "dim"]],
  ];
  let skipTyping = false;
  const typedBox = () => $("#typed");

  async function typeLine(segments, speed = 16) {
    const ln = document.createElement("div");
    ln.className = "ln";
    const caret = document.createElement("span");
    caret.className = "caret";
    typedBox().appendChild(ln);
    for (const [text, cls] of segments) {
      const span = document.createElement("span");
      if (cls) span.className = cls;
      ln.appendChild(span);
      ln.appendChild(caret);
      if (skipTyping || REDUCED) { span.textContent = text; continue; }
      for (const ch of text) {
        span.textContent += ch;
        await sleep(ch === "." || ch === ":" ? speed * 6 : speed);
        if (skipTyping) { span.textContent = text; break; }
      }
    }
    caret.remove();
    return ln;
  }
  const gap = () => { const g = document.createElement("div"); g.className = "ln gap"; typedBox().appendChild(g); };
  function pad(label, width = 20) { return ("  " + label + " ").padEnd(width, "."); }

  async function runIntro(toolsPromise) {
    typedBox().innerHTML = "";
    for (const line of DISCLAIMER) {
      await typeLine(line);
      if (!skipTyping && !REDUCED) await sleep(140);
    }
    gap();
    await typeLine([["Checking the toolbox..."]]);
    let st;
    try { st = await toolsPromise; } catch (err) {
      await typeLine([["Couldn't reach the local server: " + err.message, "miss"]]);
      return;
    }
    for (const c of st.components) {
      const status = c.found ? ["found", "ok"]
        : c.required ? ["missing", "miss"]
        : st.node_fallback ? ["not found, Node.js will stand in", "soft"] : ["missing (optional)", "soft"];
      await typeLine([[pad(c.label, 22), "dim"], [" " + status[0], status[1]]], 10);
    }
    gap();
    if (st.ready) {
      await typeLine([["All set. Let's go."]]);
      $("#intro-go").textContent = "Continue";
    } else {
      const names = st.components.filter(c => c.required && !c.found).map(c => c.label).join(" and ");
      await typeLine([[`${names} ${st.missing_required.length > 1 ? "are" : "is"} needed before we can download anything.`]]);
      $("#intro-go").textContent = "Continue";
    }
    $("#intro-actions").hidden = false;
    $("#intro-skip").hidden = true;
    $("#intro-go").focus();
  }

  function endIntro() {
    const intro = $("#intro");
    if (!intro.classList.contains("active") || $("#intro-actions").hidden) return;
    sessionStorage.setItem("ytw.introSeen", "1");
    intro.classList.add("leaving");
    setTimeout(() => {
      intro.classList.remove("active", "leaving");
      $("#topbar").hidden = false;
      $("#foot").hidden = false;
      requireTools("landing");
    }, 330);
  }
  $("#intro-go").addEventListener("click", endIntro);
  $("#intro-skip").addEventListener("click", () => { skipTyping = true; });
  $("#intro").addEventListener("click", e => { if (!e.target.closest("button")) skipTyping = true; });
  document.addEventListener("keydown", e => {
    if (!$("#intro").classList.contains("active")) return;
    if (e.key === "Enter" || e.key === "Escape" || e.key === " ") {
      if ($("#intro-actions").hidden) { skipTyping = true; e.preventDefault(); }
      else if (e.key !== " ") { e.preventDefault(); endIntro(); }
    }
  });

  // ------------------------------------------------------------ blocking dialog
  const ICON = {
    ok: '<svg class="ico ico-ok" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7"/><path d="M4.6 8.3l2.2 2.2 4.6-4.8"/></svg>',
    miss: '<svg class="ico ico-miss" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7"/><path d="M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8"/></svg>',
    soft: '<svg class="ico ico-soft" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7"/><path d="M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8"/></svg>',
  };
  let pendingTarget = null;

  function showBlock(target) {
    pendingTarget = target || pendingTarget || "landing";
    const missing = state.tools.components.filter(c => c.required && !c.found);
    const names = missing.map(c => c.label);
    $("#block-title").textContent = names.length > 1 ? "Required tools are missing." : `${names[0]} is missing.`;
    $("#block-text").textContent = `${names.join(" and ")} ${names.length > 1 ? "are" : "is"} not installed (or won't run), so the app can't go any further. Set ${names.length > 1 ? "them" : "it"} up first.`;
    const list = $("#block-list");
    list.innerHTML = "";
    for (const c of missing) {
      const li = document.createElement("li");
      li.innerHTML = ICON.miss + "<div><b></b><span></span></div>";
      $("b", li).textContent = c.label;
      $("span", li).textContent = c.problem || "Not installed";
      list.appendChild(li);
    }
    if (!$(".screen.active")) activate("setup");
    $("#block").hidden = false;
    document.body.classList.add("locked");
    $("#block-setup").focus();
  }
  function hideBlock() {
    $("#block").hidden = true;
    document.body.classList.remove("locked");
  }
  function activate(id) {  // show a screen without the guard (used under the dialog)
    $$(".screen").forEach(s => s.classList.toggle("active", s.id === id));
    $("#steps").style.visibility = "hidden";
    if (id === "setup") renderSetup();
  }
  $("#block-setup").addEventListener("click", () => {
    hideBlock();
    show("setup");
  });
  $("#block-recheck").addEventListener("click", async () => {
    const btn = $("#block-recheck");
    btn.disabled = true;
    btn.textContent = "Checking...";
    await refreshTools();
    btn.disabled = false;
    btn.textContent = "Check again";
    if (!blocked()) {
      hideBlock();
      toast("Everything required is installed.");
      show(pendingTarget || "landing");
    } else {
      showBlock(pendingTarget);
      toast("Still missing: " + state.tools.missing_labels.join(", "), true);
    }
  });
  $("#block").addEventListener("keydown", e => {
    if (e.key === "Escape") { e.preventDefault(); return; }  // must be resolved, not dismissed
    if (e.key !== "Tab") return;
    const f = $$("#block button");
    const i = f.indexOf(document.activeElement);
    e.preventDefault();
    f[(i + (e.shiftKey ? f.length - 1 : 1)) % f.length].focus();
  });

  // ------------------------------------------------------------ setup (tools)
  let installId = null, installTimer = null;

  async function refreshTools() {
    try {
      state.tools = await api("/api/tools");
      renderSetup();
      refreshEngine();
    } catch (err) { toast(err.message, true); }
    return state.tools;
  }

  function renderSetup() {
    const st = state.tools;
    if (!st) return;
    const title = $("#setup .title");
    title.innerHTML = st.ready ? "The toolbox is <span>ready.</span>" : "The toolbox is <span>missing a few things.</span>";

    const list = $("#tool-list");
    list.innerHTML = "";
    for (const c of st.components) {
      const li = document.createElement("li");
      const tag = c.found ? ["found", "ok"] : c.required ? ["missing", "miss"] : ["optional", "opt"];
      li.innerHTML = `<span class="tag ${tag[1]}">${tag[0]}</span><span class="tool-name"></span><span class="tool-detail"></span>`;
      $(".tool-name", li).textContent = c.label;
      $(".tool-detail", li).textContent = c.found ? `${c.version ? "v" + c.version + " · " : ""}${c.path}` : (c.problem || c.about);
      list.appendChild(li);
    }
    const note = $("#tool-note");
    note.hidden = !st.node_fallback;
    note.textContent = "Deno isn't installed, but Node.js was found and will be used for YouTube instead. Installing Deno is still recommended.";

    $("#tools-dir").textContent = st.tools_dir;
    const inst = $("#install-list");
    if (!installId) {
      inst.innerHTML = "";
      const missing = st.components.filter(c => !c.found && c.auto);
      for (const c of missing) {
        const li = document.createElement("li");
        li.innerHTML = `<label><input type="checkbox"><span><b></b> <span class="size"></span></span></label>`;
        const cb = $("input", li);
        cb.value = c.id;
        cb.checked = c.required || !st.node_fallback;
        cb.disabled = c.required;
        $("b", li).textContent = c.label;
        $(".size", li).textContent = (c.required ? "required, " : "optional, ") + c.size;
        inst.appendChild(li);
      }
      if (!missing.length) inst.innerHTML = `<li class="muted">Nothing to download${st.components.some(c => !c.found) ? " automatically on this system" : ", everything is here"}.</li>`;
      $("#install-go").disabled = !missing.length || !st.writable;
    }
    $("#install-unavail").hidden = !st.components.some(c => !c.found && c.required && !c.auto);

    const cmds = $("#manual-cmds");
    cmds.innerHTML = "";
    for (const [label, cmd] of st.manual) cmds.appendChild(cmdBlock(label, cmd));

    $("#setup-status").textContent = st.ready ? "yt-dlp and FFmpeg are ready." : "Continue unlocks once yt-dlp and FFmpeg are found.";
  }

  $("#recheck").addEventListener("click", async () => {
    const st = await refreshTools();
    if (st) toast(st.ready ? "Everything required is installed." : "Still missing: " + st.missing_required.join(", "), !st.ready);
  });
  $("#setup-continue").addEventListener("click", async () => {
    await refreshTools();
    show(pendingTarget && pendingTarget !== "setup" ? pendingTarget : "landing");
  });

  $("#install-go").addEventListener("click", async () => {
    const ids = $$("#install-list input:checked").map(i => i.value);
    if (!ids.length) return toast("Pick something to install", true);
    try {
      const r = await api("/api/tools/install", { components: ids });
      installId = r.id;
      $("#install-go").disabled = true;
      $("#install-cancel").hidden = false;
      $$("#install-list input").forEach(i => { i.disabled = true; });
      pollInstall();
    } catch (err) { toast(err.message, true); }
  });
  $("#install-cancel").addEventListener("click", async () => {
    if (!installId) return;
    try { await api(`/api/tools/install/${installId}/cancel`, {}); } catch { /* ignore */ }
  });

  const fmtBytes = n => n < 1024 * 1024 ? (n / 1024).toFixed(0) + " KB" : (n / 1024 / 1024).toFixed(1) + " MB";
  async function pollInstall() {
    clearTimeout(installTimer);
    let j;
    try { j = await api(`/api/tools/install/${installId}`); } catch (err) {
      toast(err.message, true);
      installTimer = setTimeout(pollInstall, 1500);
      return;
    }
    const box = $("#install-progress");
    box.innerHTML = "";
    for (const it of j.items) {
      const pct = it.status === "done" ? 100 : it.total ? (it.done / it.total) * 100 : 0;
      const label = {
        queued: "waiting", downloading: it.total ? `${fmtBytes(it.done)} of ${fmtBytes(it.total)}` : fmtBytes(it.done),
        installing: "unpacking", done: "installed", error: "failed: " + (it.error || ""), cancelled: "cancelled",
      }[it.status] || it.status;
      const div = document.createElement("div");
      div.className = "inst-item " + it.status;
      div.innerHTML = `<div class="inst-head"><b></b><span class="st"></span></div><div class="bar"><div class="fill"></div></div>`;
      $("b", div).textContent = it.label;
      $(".st", div).textContent = label;
      const fill = $(".fill", div);
      fill.style.width = pct + "%";
      fill.classList.toggle("full", it.status === "done");
      box.appendChild(div);
    }
    if (j.state === "running" || j.state === "queued") {
      installTimer = setTimeout(pollInstall, 500);
      return;
    }
    installId = null;
    $("#install-cancel").hidden = true;
    const st = await refreshTools();
    if (j.state === "done") toast("Tools installed.");
    else if (j.state === "cancelled") toast("Setup cancelled.", true);
    else toast("Some downloads failed. Try again, or use option B.", true);
    if (st?.ready && j.state === "done") $("#setup-continue").focus();
    if (st && !st.ready && j.state === "done") toast("Installed, but something still won't run. See the list above.", true);
  }

  function refreshEngine() {
    const st = state.tools;
    const eng = $("#engine");
    if (!st) return;
    const short = { "yt-dlp": "yt-dlp", ffmpeg: "FFmpeg", deno: "Deno" };
    const parts = [], tips = [];
    for (const c of st.components) {
      let kind = c.found ? "ok" : c.required ? "miss" : "soft";
      let label = short[c.id] || c.label;
      if (c.id === "deno" && !c.found && st.node_fallback) label = "Deno (Node.js used)";
      parts.push(`<span class="dep ${kind}">${ICON[kind]}${esc(label)}</span>`);
      tips.push(`${c.label}: ${c.found ? "installed" + (c.version ? " (" + c.version + ")" : "") : (c.required ? "MISSING" : "not installed, optional") + (c.problem ? " - " + c.problem : "")}`);
    }
    eng.innerHTML = parts.join("");
    eng.title = tips.join("\n") + "\n\nClick for details";
    eng.setAttribute("aria-label", "Tools status. " + tips.join(". "));
  }

  // ------------------------------------------------------------ landing / cli
  $("#choose-ui").addEventListener("click", () => requireTools("urls"));
  $("#cli-to-ui").addEventListener("click", () => requireTools("urls"));
  $("#choose-cli").addEventListener("click", () => { renderCli(); show("cli"); });

  function cmdBlock(label, cmd) {
    const div = document.createElement("div");
    div.className = "cmd";
    div.innerHTML = `<div class="cmd-label"></div><div class="cmd-row"><pre class="code"></pre><button class="btn btn-ghost btn-small">Copy</button></div>`;
    $(".cmd-label", div).textContent = label;
    $("pre", div).textContent = cmd;
    $("button", div).addEventListener("click", () => copy(cmd));
    return div;
  }
  function renderCli() {
    const plat = state.info?.platform || "";
    const cmds = plat === "docker" ? [
      ["From your computer, in the project folder", "docker compose run --rm cli"],
      ["Inside this running container", "docker compose exec ui python app/cli.py"],
    ] : plat.startsWith("win") ? [
      ["Windows launcher", ".\\start-cli.bat"],
      ["Or with Python directly", "python app\\cli.py"],
      ["Without prompts", "python app\\cli.py -d \"~/Music\" --preset mp3 https://www.youtube.com/watch?v=VIDEO_ID"],
    ] : [
      ["Linux / macOS launcher", "sh start-cli.sh"],
      ["Or with Python directly", "python3 app/cli.py"],
      ["Without prompts", "python3 app/cli.py -d ~/Music --preset mp3 https://www.youtube.com/watch?v=VIDEO_ID"],
    ];
    const box = $("#cli-cmds");
    box.innerHTML = "";
    for (const [label, cmd] of cmds) box.appendChild(cmdBlock(label, cmd));
  }
  async function copy(text) {
    try { await navigator.clipboard.writeText(text); toast("Copied."); }
    catch { toast("Couldn't copy. Select it by hand.", true); }
  }

  // ------------------------------------------------------------ STEP 1: urls
  const URL_RE = /^https?:\/\/[^\s/$.?#][^\s]*$/i;
  function siteOf(url) {
    try {
      const h = new URL(url).hostname.replace(/^(www|m|music)\./, "");
      if (/youtu\.?be/.test(h)) return url.includes("music.youtube") ? "YT Music" : "YouTube";
      return h.split(".").slice(-2, -1)[0] || h;
    } catch { return "?"; }
  }
  function splitUrls(text) {
    return text.split(/[\s,]+/).map(s => s.trim()).filter(Boolean).filter(s => !s.startsWith("#"));
  }
  function addUrls(list) {
    let added = 0, bad = 0;
    for (const u of list) {
      if (!URL_RE.test(u)) { bad++; continue; }
      state.urls.push({ id: uid(), url: u, fresh: true });
      added++;
    }
    renderUrls();
    save();
    if (bad) toast(`Skipped ${bad} item${bad > 1 ? "s" : ""} that didn't look like a link.`, true);
    else if (added > 1) toast(`${added} links added.`);
    return added;
  }
  function renderUrls() {
    const list = $("#url-list");
    const seen = new Map();
    state.urls.forEach(u => seen.set(u.url, (seen.get(u.url) || 0) + 1));
    list.innerHTML = "";
    state.urls.forEach((u, i) => {
      const li = document.createElement("li");
      li.className = "url-item" + (seen.get(u.url) > 1 ? " dupe" : "") + (URL_RE.test(u.url) ? "" : " invalid");
      if (!u.fresh) li.style.animation = "none";
      u.fresh = false;
      li.innerHTML = `<span class="url-num">${i + 1}</span><span class="url-site"></span>
        <input type="text" spellcheck="false" aria-label="URL ${i + 1}">
        <button class="url-del" title="Remove" aria-label="Remove URL ${i + 1}">&times;</button>`;
      $(".url-site", li).textContent = siteOf(u.url);
      const inp = $("input", li);
      inp.value = u.url;
      inp.addEventListener("change", () => { u.url = inp.value.trim(); renderUrls(); save(); });
      $(".url-del", li).addEventListener("click", () => {
        li.classList.add("removing");
        setTimeout(() => { state.urls = state.urls.filter(x => x.id !== u.id); renderUrls(); save(); }, 170);
      });
      list.appendChild(li);
    });
    const n = state.urls.length;
    $("#url-count").textContent = `${n} link${n === 1 ? "" : "s"}`;
    $("#url-empty").hidden = n > 0;
    $("#url-clear").hidden = n === 0;
    $("#urls-next").disabled = n === 0;
  }
  $("#url-form").addEventListener("submit", e => {
    e.preventDefault();
    const inp = $("#url-input");
    const parts = splitUrls(inp.value);
    if (!parts.length) return toast("Paste a link first.", true);
    if (addUrls(parts)) inp.value = "";
    inp.focus();
  });
  $("#url-input").addEventListener("paste", e => {
    const parts = splitUrls((e.clipboardData || window.clipboardData).getData("text"));
    if (parts.length > 1) { e.preventDefault(); addUrls(parts); }
  });
  $("#url-file").addEventListener("change", async e => {
    const f = e.target.files[0];
    if (!f) return;
    const parts = (await f.text()).split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith("#"));
    const n = addUrls(parts);
    toast(`Imported ${n} link${n === 1 ? "" : "s"} from ${f.name}.`);
    e.target.value = "";
  });
  $("#url-clear").addEventListener("click", () => {
    if (!confirm(`Remove all ${state.urls.length} links?`)) return;
    state.urls = [];
    renderUrls(); save();
  });
  $("#urls-next").addEventListener("click", () => {
    const pending = $("#url-input").value.trim();
    if (pending && addUrls(splitUrls(pending))) $("#url-input").value = "";
    if (!state.urls.length) return toast("Add at least one link.", true);
    if (state.urls.some(u => !URL_RE.test(u.url))) return toast("Fix or remove the links outlined in red.", true);
    state.unlocked.add("folder");
    show("folder");
  });

  // ------------------------------------------------------------ STEP 2: folder
  let fsCurrent = null;
  async function openDir(path) {
    try {
      const d = await api("/api/fs?path=" + encodeURIComponent(path || ""));
      fsCurrent = d;
      state.dest = d.path;
      save();
      renderFs(d);
    } catch (err) {
      toast(err.message, true);
      if (!fsCurrent) renderFs({ path: path || "", dirs: [], places: [], exists: false, writable: false });
    }
  }
  function renderFs(d) {
    $("#path-input").value = d.path;
    $("#fs-up").disabled = !d.parent;
    const plat = state.info?.platform || "";
    const hostDir = state.info?.host_downloads || "./downloads";
    const hostNice = hostDir.startsWith("./") || hostDir === "." ? hostDir + " (next to docker-compose.yml)" : hostDir;
    $("#fs-caption").textContent = plat === "docker"
      ? `Docker can only see one folder of your computer: ${hostNice}. It shows up here as /downloads.`
      : `Browsing this ${plat.startsWith("win") ? "Windows" : plat === "darwin" ? "Mac" : "Linux"} machine. Click a folder to open it.`;

    const places = $("#places");
    places.innerHTML = "";
    for (const p of d.places || []) {
      const b = document.createElement("button");
      b.className = "chip" + (p.path === d.path ? " on" : "");
      b.textContent = p.label;
      b.title = p.path;
      b.addEventListener("click", () => openDir(p.path));
      places.appendChild(b);
    }

    const grid = $("#fs-grid");
    grid.innerHTML = "";
    if (!d.exists) grid.innerHTML = `<div class="fs-empty">This folder doesn't exist yet. It will be created when the download starts.</div>`;
    else if (!d.dirs.length) grid.innerHTML = `<div class="fs-empty">No sub-folders here. Save here, or create one below.</div>`;
    for (const name of d.dirs) {
      const b = document.createElement("button");
      b.className = "fs-dir";
      b.innerHTML = `<span class="folder-ico"></span><span class="name"></span>`;
      $(".name", b).textContent = name;
      b.title = name;
      b.addEventListener("click", () => openDir(join(d.path, name, d.sep)));
      grid.appendChild(b);
    }

    const here = $("#save-here");
    here.className = "save-here" + (!d.exists ? " warn" : !d.writable ? " bad" : "");
    here.innerHTML = `<b>${!d.exists ? "Will create" : !d.writable ? "Read-only" : "Saving to"}</b><span></span>`;
    here.lastChild.textContent = d.path;
    if (plat === "docker" && d.path.startsWith("/downloads")) {
      const host = document.createElement("span");
      host.className = "host";
      host.innerHTML = "On your computer: <code></code>. To use a different folder, set <code>OFFLINE_DOWNLOADS</code> in <code>.env</code> and run <code>docker compose up -d</code>.";
      host.querySelector("code").textContent = hostDir.replace(/\/$/, "") + d.path.slice("/downloads".length);
      here.appendChild(host);
    }
    const help = $("#fs-help"), a = d.access;
    help.hidden = !a;
    if (a) {
      $("#fs-help-why").textContent = `OFF-LINE runs as user ${a.uid}:${a.gid} inside Docker, but this folder belongs to ${a.owner_uid}:${a.owner_gid}` +
        (a.owner_uid === 0 ? " (root). That usually means Docker created it because it didn't exist yet." : ".");
      $("#fs-help-cmd").textContent = `sudo chown -R ${a.uid}:${a.gid} ${a.host.includes(" ") ? JSON.stringify(a.host) : a.host}`;
    }
    $("#folder-next").disabled = d.exists && !d.writable;
  }
  const join = (a, b, sep) => (a.endsWith(sep) ? a + b : a + sep + b);

  $("#path-form").addEventListener("submit", e => { e.preventDefault(); openDir($("#path-input").value.trim()); });
  $("#fs-up").addEventListener("click", () => fsCurrent?.parent && openDir(fsCurrent.parent));
  $("#mkdir-form").addEventListener("submit", async e => {
    e.preventDefault();
    const name = $("#mkdir-name").value.trim();
    if (!name) return;
    try {
      const r = await api("/api/fs/mkdir", { parent: fsCurrent.path, name });
      $("#mkdir-name").value = "";
      toast(`Created "${name}".`);
      openDir(r.path);
    } catch (err) { toast(err.message, true); }
  });
  $("#folder-next").addEventListener("click", () => {
    if (!state.dest) return toast("Pick a folder first.", true);
    state.unlocked.add("options");
    show("options");
  });

  // ------------------------------------------------------------ STEP 3: options
  function currentValues() {
    const vals = {};
    for (const o of state.schema.options) vals[o.id] = o.id in state.options ? state.options[o.id] : o.default;
    return vals;
  }
  const isVisible = (o, vals) => Object.entries(o.show_if || {}).every(([k, allowed]) => allowed.includes(vals[k]));
  function setOpt(id, value) {
    const o = state.schema.options.find(x => x.id === id);
    if (JSON.stringify(value) === JSON.stringify(o.default)) delete state.options[id];
    else state.options[id] = value;
    save();
    refreshOptions();
    updatePreview();
  }

  const BASIC_GROUPS = ["format"];
  function renderOptions() {
    const { groups, options, presets } = state.schema;
    const pbox = $("#presets");
    pbox.innerHTML = "";
    for (const [key, p] of Object.entries(presets)) {
      const b = document.createElement("button");
      b.className = "chip";
      b.dataset.preset = key;
      b.textContent = p.label;
      b.addEventListener("click", () => {
        for (const [k, v] of Object.entries(p.values)) setOpt(k, v);
        renderOptions();
        toast(`Preset: ${p.label}`);
      });
      pbox.appendChild(b);
    }

    const openGroups = new Set($$(".group[open]").map(d => d.dataset.group));
    const gbox = $("#groups");
    gbox.innerHTML = "";
    const adv = document.createElement("details");
    adv.className = "advanced";
    adv.id = "advanced";
    adv.open = sessionStorage.getItem("ytw.advOpen") === "1";
    adv.innerHTML = `<summary><span class="adv-title">Advanced options</span>
      <span class="adv-blurb">Playlists, file names, metadata, subtitles, SponsorBlock, filters, network and raw flags.</span>
      <span class="group-count" id="adv-count"></span>
      <span class="adv-toggle"><span class="show">Show</span><span class="hide">Hide</span></span></summary>
      <div class="groups"></div>`;
    adv.addEventListener("toggle", () => sessionStorage.setItem("ytw.advOpen", adv.open ? "1" : "0"));
    const advBox = $(".groups", adv);
    groups.forEach(g => {
      const opts = options.filter(o => o.group === g.id);
      if (!opts.length) return;
      const basic = BASIC_GROUPS.includes(g.id);
      const det = document.createElement("details");
      det.className = "panel group";
      det.dataset.group = g.id;
      det.open = basic || openGroups.has(g.id);
      det.innerHTML = `<summary><span class="group-title"></span><span class="group-blurb"></span><span class="group-count"></span></summary><div class="group-body"></div>`;
      $(".group-title", det).textContent = g.title;
      $(".group-blurb", det).textContent = g.blurb;
      const body = $(".group-body", det);
      for (const o of opts) body.appendChild(renderOpt(o));
      (basic ? gbox : advBox).appendChild(det);
    });
    gbox.appendChild(adv);
    refreshOptions();
  }

  function renderOpt(o) {
    const v = currentValues()[o.id];
    const wrap = document.createElement("div");
    wrap.className = "opt";
    wrap.dataset.opt = o.id;
    const help = `<span class="opt-help"></span>`;

    if (o.type === "bool") {
      wrap.innerHTML = `<label class="opt-bool"><input type="checkbox"><span class="switch"></span><span class="txt"><span class="opt-label"></span>${help}</span></label>`;
      const cb = $("input", wrap);
      cb.checked = !!v;
      cb.addEventListener("change", () => setOpt(o.id, cb.checked));
    } else if (o.type === "select") {
      wrap.innerHTML = `<span class="opt-label"></span><select></select>${help}`;
      const sel = $("select", wrap);
      for (const [val, label] of o.choices) sel.add(new Option(label, val, false, val === v));
      sel.addEventListener("change", () => setOpt(o.id, sel.value));
    } else if (o.type === "multi") {
      wrap.innerHTML = `<span class="opt-label"></span><div class="multi"></div>${help}`;
      const box = $(".multi", wrap);
      for (const [val, label] of o.choices) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "chip" + (v.includes(val) ? " on" : "");
        b.textContent = label;
        b.setAttribute("aria-pressed", v.includes(val));
        b.addEventListener("click", () => {
          const cur = currentValues()[o.id];
          const next = cur.includes(val) ? cur.filter(x => x !== val) : [...cur, val];
          b.classList.toggle("on", next.includes(val));
          b.setAttribute("aria-pressed", next.includes(val));
          setOpt(o.id, next);
        });
        box.appendChild(b);
      }
    } else {
      const type = o.type === "number" ? "number" : o.type === "date" ? "date" : "text";
      wrap.innerHTML = `<span class="opt-label"></span><input type="${type}" spellcheck="false">${help}`;
      const inp = $("input", wrap);
      if (type === "number") inp.min = "0";
      inp.placeholder = o.placeholder || "";
      inp.value = type === "date" && v && /^\d{8}$/.test(v) ? `${v.slice(0, 4)}-${v.slice(4, 6)}-${v.slice(6)}` : v;
      let t;
      inp.addEventListener("input", () => { clearTimeout(t); t = setTimeout(() => setOpt(o.id, inp.value.trim()), 350); });
    }
    $(".opt-label", wrap).textContent = o.label;
    $(".opt-help", wrap).textContent = o.help || "";
    return wrap;
  }

  function refreshOptions() {
    const vals = currentValues();
    for (const o of state.schema.options) {
      const el = $(`.opt[data-opt="${o.id}"]`);
      if (!el) continue;
      el.classList.toggle("hidden", !isVisible(o, vals));
      el.classList.toggle("changed", o.id in state.options);
    }
    for (const det of $$(".group")) {
      const n = state.schema.options.filter(o => o.group === det.dataset.group && o.id in state.options).length;
      $(".group-count", det).textContent = n ? `${n} changed` : "";
    }
    const advChanged = state.schema.options.filter(o => !BASIC_GROUPS.includes(o.group) && o.id in state.options).length;
    $("#adv-count").textContent = advChanged ? `${advChanged} changed` : "";
    for (const b of $$("#presets .chip")) {
      const p = state.schema.presets[b.dataset.preset].values;
      b.classList.toggle("on", Object.entries(p).every(([k, v]) => vals[k] === v));
    }
  }

  let previewTimer;
  function updatePreview() {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(async () => {
      let optError = null;
      try {
        const r = await api("/api/preview", {
          options: state.options, dest: state.dest, urls: state.urls.length === 1 ? [state.urls[0].url] : ["<each url>"],
        });
        $("#cmd-preview").textContent = r.command;
      } catch (err) { optError = err.message; }
      $("#opt-error").hidden = !optError;
      $("#opt-error").textContent = optError || "";
      $("#opts-go").disabled = !!optError;
    }, 120);
  }

  $("#opts-reset").addEventListener("click", () => {
    state.options = {};
    save();
    renderOptions();
    updatePreview();
    toast("Back to defaults.");
  });

  $("#opts-go").addEventListener("click", async () => {
    await refreshTools();
    if (blocked()) return showBlock("options");
    $("#opts-go").disabled = true;
    try {
      const r = await api("/api/jobs", { urls: state.urls.map(u => u.url), dest: state.dest, options: state.options });
      state.jobId = r.id;
      state.logSince = 0;
      $("#log").textContent = "";
      state.unlocked.add("run");
      setupRun();
      show("run");
      poll();
    } catch (err) {
      toast(err.message, true);
    } finally {
      $("#opts-go").disabled = false;
    }
  });

  // ------------------------------------------------------------ STEP 4: run
  const TAG = { queued: "waiting", running: "working", done: "done", error: "failed", partial: "partly done", cancelled: "stopped" };
  function setupRun() {
    $("#run-title").innerHTML = "Working <span>on it.</span>";
    $("#run-dest").textContent = "Saving to " + state.dest;
    $("#run-cancel").hidden = false;
    $("#run-open").hidden = true;
    $("#run-again").hidden = true;
    $("#job-items").innerHTML = "";
  }

  function renderJob(j) {
    const box = $("#job-items");
    j.items.forEach((it, i) => {
      let card = box.children[i];
      if (!card) {
        card = document.createElement("div");
        card.innerHTML = `<div class="job-head"><span class="tag"></span><span class="job-title"></span></div>
          <div class="job-url"></div><div class="bar"><div class="fill"></div></div>
          <div class="job-meta"></div><div class="job-err" hidden></div><ul class="job-files"></ul>`;
        box.appendChild(card);
      }
      card.className = "job " + it.status;
      const tag = $(".tag", card);
      tag.className = "tag " + it.status;
      tag.textContent = TAG[it.status] || it.status;
      $(".job-title", card).textContent = it.title || `Link ${i + 1}`;
      $(".job-url", card).textContent = it.url;
      const fill = $(".fill", card);
      fill.style.width = (it.status === "done" ? 100 : it.percent || 0) + "%";
      fill.classList.toggle("full", it.status === "done");
      const meta = [];
      if (it.status === "running") {
        if (it.phase && it.phase !== "downloading") meta.push(`<b>${esc(it.phase)}...</b>`);
        else meta.push(`<b>${(it.percent || 0).toFixed(1)}%</b>`);
        if (it.size) meta.push("of " + esc(it.size));
        if (it.speed) meta.push(esc(it.speed));
        if (it.eta) meta.push("ETA " + esc(it.eta));
      }
      if (it.files.length) meta.push(`<b>${it.files.length}</b> file${it.files.length > 1 ? "s" : ""} saved`);
      $(".job-meta", card).innerHTML = meta.join("<span>·</span>");
      const err = $(".job-err", card);
      err.hidden = !(it.error && it.status !== "done");
      err.textContent = it.error || "";
      const ul = $(".job-files", card);
      if (ul.children.length !== it.files.length) {
        ul.innerHTML = "";
        for (const f of it.files) {
          const li = document.createElement("li");
          li.textContent = f.split(/[\\/]/).pop();
          li.title = f;
          ul.appendChild(li);
        }
      }
    });

    const total = j.items.length;
    const finished = j.items.filter(it => !["queued", "running"].includes(it.status)).length;
    const running = j.items.find(it => it.status === "running");
    const pct = ((finished + (running ? (running.percent || 0) / 100 : 0)) / total) * 100;
    $("#overall-fill").style.width = pct + "%";
    $("#overall-fill").classList.toggle("full", j.state !== "running" && j.state !== "queued");
    $("#overall-text").textContent = `${finished} / ${total}`;

    if (j.log.length) {
      const log = $("#log");
      const atBottom = log.scrollTop + log.clientHeight >= log.scrollHeight - 20;
      log.textContent += j.log.join("\n") + "\n";
      if (log.textContent.length > 400000) log.textContent = log.textContent.slice(-300000);
      if (atBottom) log.scrollTop = log.scrollHeight;
    }

    if (j.state === "done" || j.state === "cancelled") {
      const ok = j.items.filter(i => i.status === "done").length;
      const bad = j.items.filter(i => ["error", "partial"].includes(i.status)).length;
      $("#run-title").innerHTML = j.state === "cancelled" ? "Stopped <span>early.</span>"
        : bad ? `${ok} done, <span>${bad} with problems.</span>` : "All <span>done.</span>";
      $("#run-cancel").hidden = true;
      $("#run-open").hidden = state.info?.platform === "docker" || !!state.info?.remote;
      $("#run-again").hidden = false;
      if (bad) { $("#log").hidden = false; $("#log-toggle").textContent = "Hide log"; }
    }
  }

  let pollTimer;
  async function poll() {
    clearTimeout(pollTimer);
    if (!state.jobId) return;
    try {
      const j = await api(`/api/jobs/${state.jobId}?since=${state.logSince}`);
      state.logSince = j.log_total;
      renderJob(j);
      if (j.state === "done" || j.state === "cancelled") return;
    } catch (err) {
      toast("Lost contact with the server: " + err.message, true);
    }
    pollTimer = setTimeout(poll, 700);
  }

  $("#run-cancel").addEventListener("click", async () => {
    if (!confirm("Stop all remaining downloads?")) return;
    try { await api(`/api/jobs/${state.jobId}/cancel`, {}); toast("Stopping..."); }
    catch (err) { toast(err.message, true); }
  });
  $("#run-open").addEventListener("click", async () => {
    try { await api("/api/open-folder", { path: state.dest }); }
    catch (err) { toast(err.message, true); }
  });
  $("#run-again").addEventListener("click", () => {
    state.urls = [];
    renderUrls(); save();
    state.unlocked = new Set(["urls"]);
    show("urls");
    toast("New batch. Folder and options are kept.");
  });
  $("#log-toggle").addEventListener("click", () => {
    const log = $("#log");
    log.hidden = !log.hidden;
    $("#log-toggle").textContent = log.hidden ? "Show log" : "Hide log";
    if (!log.hidden) log.scrollTop = log.scrollHeight;
  });

  $("#to-top").addEventListener("click", () => window.scrollTo({ top: 0, behavior: REDUCED ? "auto" : "smooth" }));

  // ------------------------------------------------------------ boot
  async function boot() {
    load();
    renderUrls();
    const toolsPromise = api("/api/tools").then(st => { state.tools = st; renderSetup(); refreshEngine(); return st; });
    const introSeen = sessionStorage.getItem("ytw.introSeen");
    if (!introSeen) runIntro(toolsPromise);

    try {
      const [info, schema] = await Promise.all([api("/api/info"), api("/api/options")]);
      state.info = info;
      state.schema = schema;
      for (const k of Object.keys(state.options)) if (!schema.options.some(o => o.id === k)) delete state.options[k];
      renderOptions();
    } catch (err) {
      toast("Can't reach the server: " + err.message, true);
    }
    try { await toolsPromise; } catch { /* shown in the intro */ }
    refreshEngine();

    if (state.urls.length) state.unlocked.add("folder");
    if (state.urls.length && state.dest) state.unlocked.add("options");
    if (introSeen) {
      $("#intro").classList.remove("active");
      $("#topbar").hidden = false;
      $("#foot").hidden = false;
      const want = location.hash.slice(1);
      const ok = want === "landing" || want === "cli" || want === "setup" || (STEPS.slice(0, 3).includes(want) && state.unlocked.has(want));
      requireTools(ok ? want : "landing");
    }
  }
  boot();
})();
