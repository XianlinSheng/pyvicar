"use strict";

const byId = id => document.getElementById(id);
const main = document.querySelector("main");
const cards = new Map();
const key = "present:" + location.pathname;
const secret = location.hash.slice(1) || sessionStorage.getItem(key);
if (secret) sessionStorage.setItem(key, secret);
history.replaceState(null, "", location.pathname);
let revision = 0, run = 0, tab, stopped = false;

function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function statusLine(text, notice = "") {
  byId("connection").textContent = text;
  byId("connection").className = text === "Live" ? "live" : "";
  byId("notice").textContent = notice;
  byId("notice").hidden = !notice;
}

function end(message) {
  stopped = true;
  sessionStorage.removeItem(key);
  byId("stop").disabled = true;
  statusLine("Offline", message);
}

async function request(path, leaving = false) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 24000);
  try {
    const response = await fetch(path, {
      method: "POST", keepalive: leaving, signal: controller.signal,
      headers: {"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
      body: JSON.stringify({tab, after: revision})
    });
    if (response.status === 403) return {denied: true};
    if (!response.ok) throw Error("Viewer unavailable");
    return await response.json();
  } finally {
    clearTimeout(timer);
  }
}

async function preview(item) {
  if (["text", "log", "csv", "json"].includes(item.type)) {
    const response = await fetch(item.url + "?preview", {signal: AbortSignal.timeout(12000)});
    if (!response.ok) throw Error("Preview unavailable");
    const data = await response.json();
    const box = element("div");
    if (data.truncated) box.append(element("small",
      item.type === "log" ? "Showing the latest lines" : "Partial preview · download for the full file", "note"));
    if (data.rows) {
      const container = element("div", undefined, "table");
      const table = element("table");
      data.rows.forEach((row, index) => {
        const tr = element("tr");
        for (const value of row) tr.append(element(index ? "td" : "th", value));
        table.append(tr);
      });
      container.append(table);
      box.append(container);
    } else {
      box.append(element("pre", data.text, item.type));
    }
    return box;
  }
  if (item.type === "download") return element("p", item.name, "note");
  const tag = {html: "iframe", image: "img", video: "video", audio: "audio"}[item.type];
  const node = element(tag);
  if (tag === "iframe") {
    node.title = item.title;
    node.setAttribute("sandbox", item.scripts ? "allow-scripts" : "");
    node.referrerPolicy = "no-referrer";
  } else if (tag === "img") {
    node.alt = item.title;
  } else {
    node.controls = true;
    node.preload = "metadata";
  }
  node.src = item.url;
  return node;
}

function install(item, content) {
  let card = cards.get(item.id);
  if (!card) {
    const box = element("article");
    const heading = element("div", undefined, "heading");
    const link = element("a", "Download");
    link.download = item.name;
    heading.append(element("h2"), element("small"), link);
    box.append(heading);
    card = {box, heading, link};
    cards.set(item.id, card);
  }
  const {box, heading, link} = card;
  heading.firstChild.textContent = item.title;
  const unit = Math.min(3, Math.floor(Math.log2(Math.max(1, item.size)) / 10));
  heading.querySelector("small").textContent = (item.size / 1024 ** unit).toLocaleString(
    undefined, {maximumFractionDigits: 1}) + " " + ["B", "KiB", "MiB", "GiB"][unit];
  link.href = item.url + "?download";
  link.download = item.name;
  card.url = item.url;
  if (!content) return;
  const old = box.children[1];
  card.content = content;
  if (card.pending) card.pending.remove();
  if (old && old.matches("video, audio") && !old.paused && !old.ended) {
    const swap = () => {
      if (card.content !== content) return;
      old.replaceWith(content);
      card.pending.remove();
      card.pending = null;
    };
    card.pending = element("button", "Play updated version");
    card.pending.onclick = () => { swap(); content.play().catch(() => {}); };
    heading.insertBefore(card.pending, link);
    old.addEventListener("ended", swap, {once: true});
    return;
  }
  const scroll = old?.querySelector("pre, .table");
  const follow = item.type === "log" &&
    (!scroll || scroll.scrollHeight - scroll.clientHeight - scroll.scrollTop < 8);
  const top = scroll?.scrollTop || 0;
  const left = scroll?.scrollLeft || 0;
  if (old) old.replaceWith(content);
  else box.append(content);
  const next = content.querySelector("pre, .table");
  if (next) {
    next.scrollTop = follow ? next.scrollHeight : top;
    next.scrollLeft = left;
  }
}

async function display(doc, generation) {
  const updates = await Promise.all(doc.items.map(async item => {
    const card = cards.get(item.id);
    return [item, card?.url === item.url ? null : await preview(item)];
  }));
  if (generation !== run || stopped || doc.revision <= revision) return;
  const keep = new Set(doc.items.map(item => item.id));
  for (const [id, card] of cards) {
    if (!keep.has(id)) {
      card.box.remove();
      cards.delete(id);
    }
  }
  main.classList.toggle("solo", doc.items.length === 1 && doc.items[0].type === "html");
  updates.forEach(([item, content], index) => {
    install(item, content);
    const box = cards.get(item.id).box;
    if (main.children[index] !== box) main.insertBefore(box, main.children[index] || null);
    if (content && item.type === "log" && !box.dataset.seen) {
      const log = box.querySelector("pre");
      log.scrollTop = log.scrollHeight;
    }
    box.dataset.seen = "true";
  });
  document.title = byId("title").textContent = doc.title;
  byId("state").hidden = !doc.state;
  byId("state").textContent = doc.state;
  byId("revision").textContent = "r" + doc.revision + " · " + new Date(doc.updated * 1000).toLocaleTimeString();
  revision = doc.revision;
}

async function listen() {
  if (stopped) return;
  if (!secret) return end("Open the private link from the presenter.");
  const generation = ++run;
  tab = Array.from(crypto.getRandomValues(new Uint8Array(16)),
    n => n.toString(16).padStart(2, "0")).join("");
  let wait = 500;
  while (run === generation && !stopped) {
    try {
      const doc = await request("/poll");
      if (generation !== run || stopped) return;
      if (doc.denied) return end("This link has expired. Request a fresh private link.");
      if (doc.stopped) return end("Viewer stopped. Published files are still saved.");
      if (doc.items) await display(doc, generation);
      if (generation !== run || stopped) return;
      statusLine("Live");
      byId("stop").disabled = false;
      wait = 500;
    } catch {
      if (generation !== run || stopped) return;
      statusLine("Reconnecting", "Updates paused. Check your tunnel or reopen the viewer if it has stopped.");
      await new Promise(resolve => setTimeout(resolve, wait));
      wait = Math.min(wait * 2, 5000);
    }
  }
}

byId("stop").onclick = async () => {
  if (!confirm("Stop the viewer for all tabs? Published files will remain available on disk.")) return;
  try {
    const result = await request("/stop");
    if (result.stopped) end("Viewer stopped. Published files are still saved.");
  } catch {
    statusLine("Offline", "Could not confirm shutdown. Check the session status.");
  }
};
window.addEventListener("pagehide", () => {
  ++run;
  if (secret && !stopped) request("/leave", true).catch(() => {});
});
window.addEventListener("pageshow", event => { if (event.persisted) listen(); });
listen();
