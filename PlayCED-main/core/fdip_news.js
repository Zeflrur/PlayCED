// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// "What's new": shown once after an update, and whenever somebody asks. What PlayCED says stands in data/news.json. A plugin says its own
// with meta.news. All of it is text: nothing of a plugin runs here or is read as HTML. Contract 36.

// ==== NEWS BEGIN ====
const PLAYCED_NEWS = (function () {
  const KEEP = "playced_news_v1", about = window.FDIP_ABOUT || {}, entries = ((window.FDIP_NEWS || {}).entries || []).slice(), { make, sheet } = PLAYCED_LOOK, source = String(about.source || "").replace(/\/+$/, "");
  const parts = v => String(v || "").split(".").map(n => parseInt(n, 10) || 0), newer = (a, b) => { const x = parts(a), y = parts(b); for (let i = 0; i < 4; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); return false; };
  const read = () => { try { const v = JSON.parse(localStorage.getItem(KEEP)); return v && typeof v === "object" ? { app: typeof v.app === "string" ? v.app : null, plugins: v.plugins && typeof v.plugins === "object" ? v.plugins : null, seen: typeof v.seen === "string" ? v.seen : null } : null; } catch (e) { return null; } }, keep = v => { try { localStorage.setItem(KEEP, JSON.stringify(v)); } catch (e) {} };
  const link = (text, href) => { const a = make("a", text, "color:var(--sky);"); a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer"; return a; };
  function card(title, small, lines, picture, more) {
    const box = make("section", undefined, "display:flex;flex-wrap:wrap;gap:8px 16px;padding:12px 0;border-top:1px solid var(--edge-soft);"), words = make("div", undefined, "flex:1 1 260px;min-width:0;"); words.append(make("h3", title, "margin:0;font-size:15px;"), make("div", small, "color:var(--soft);font-size:12.5px;margin-bottom:4px;"));
    lines.forEach(t => words.append(make("p", t, "margin:4px 0;"))); if (more) words.append(more); box.append(words);
    if (picture) { const i = make("img", undefined, "flex:0 1 240px;width:240px;max-width:100%;height:auto;max-height:190px;object-fit:cover;object-position:top left;border:1px solid var(--edge-soft);border-radius:8px;"); i.alt = ""; i.addEventListener("error", () => i.remove()); i.src = picture; box.append(i); }      // a single-file build has no pictures
    return box;
  }
  // fresh: only these are open, the others wait below. plugins: [{ title, version, news: { text, help, picture } }].
  function open(o) {
    o = o || {}; const d = sheet("playcedNews", "What's new", 700), since = o.since, own = o.plugins || [], shown = entries.filter(e => !since || newer(e.version, since)), first = own.length && !o.app ? [] : (shown.length ? shown : entries).slice(0, since ? 6 : 3), rest = entries.filter(e => !first.includes(e));
    const draw = e => card(e.title, "PlayCED " + e.version + " \u00b7 " + e.date, e.text, e.picture ? "/news/" + e.picture + ".webp" : null, e.more && source ? link("How it works", source + "/blob/main/FEATURES.md#" + e.more) : null);
    own.forEach(p => d.append(card(p.title, "Plugin, version " + (p.version || "not said"), [p.news.text], p.news.picture, p.news.help ? link("Help from its author", p.news.help) : null))); first.forEach(e => d.append(draw(e)));
    if (rest.length) { const more = make("details", undefined, "border-top:1px solid var(--edge-soft);padding-top:10px;margin:0;"); more.append(make("summary", own.length && !first.length ? "News about PlayCED" : "Earlier", "cursor:pointer;color:var(--sky);")); rest.forEach(e => more.append(draw(e))); d.append(more); }
    if (source) { const end = make("div", undefined, "display:flex;flex-wrap:wrap;gap:6px 18px;border-top:1px solid var(--edge-soft);padding-top:10px;margin-top:10px;"); end.append(link("Every change", source + "/blob/main/CHANGELOG.md"), link("Ask or tell something", source + "/issues")); d.append(end); } return d;
  }
  // For the home screen: the newest entry, whether this person has seen it, and the version they had before.
  function latest() {
    const was = read(), entry = entries.find(e => !newer(e.version, about.version)) || entries[0] || null, since = was && was.app && was.app !== about.version ? was.app : null; if (!was) keep({ app: about.version, plugins: null, seen: null });      // a first visit is no update, on no other screen either
    return { entry, since, fresh: !!entry && !(was && was.seen === entry.version), seen: () => { const now = read(); keep({ app: about.version, plugins: now && now.plugins, seen: entry && entry.version }); } };
  }
  // On a main screen that stands alone: after an update, once. Somebody who is here for the first time has no update to hear about.
  function greet(own) {
    const was = read(), known = was && was.app || (["playced_home_v1", "playced_face_v1", "playced_settings_v1", "playced_drawing_v1", "playced_calculator_v1"].some(k => localStorage.getItem(k) !== null) ? "0.7.20.0" : null); keep({ app: about.version, plugins: was && was.plugins, seen: was && was.seen }); if (known && entries.some(e => newer(e.version, known) && !newer(e.version, about.version))) return open({ since: known, plugins: own, app: true }); return own && own.length ? open({ plugins: own }) : null;
  }
  // list: [{ name, title, version, news }] of the plugins that run. Those with news that was not shown yet come back; all are noted.
  function plugins(list) {
    const was = read() || { app: null, plugins: null }, before = was.plugins; keep({ app: was.app, seen: was.seen, plugins: Object.assign({}, before, Object.fromEntries(list.map(p => [p.name, p.version]))) }); return before ? list.filter(p => p.news && p.news.text && before[p.name] !== p.version) : [];
  }
  return { open, greet, plugins, latest };
})();
// ==== NEWS END ====
