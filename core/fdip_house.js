// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// How the home screen is set: the page "Edit" beside the circles, with their order, their rings, their shape, a picture behind them, the cards that
// float, and their movement. What it holds is plain data that is checked when it is read. The places themselves come from core/fdip_rings.js. Contracts 66 to 68.
// Uses: PLAYCED_RINGS, PLAYCED_PICTURE, PLAYCED_SAVED, PLAYCED_FLOATS. Used by: faces/home.html.

// ==== HOUSE BEGIN ====
const PLAYCED_HOUSE = (() => {
  "use strict";
  const make = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; if (tag === "button") e.type = "button"; return e; };
  // --- The shapes a circle can take. Each one is given by its corners inside a circle of radius 1. "own" uses the corners that somebody drew.
  const even = (n, from) => Array.from({ length: n }, (_, i) => { const a = (from + 360 * i / n) * Math.PI / 180; return [Math.cos(a), Math.sin(a)]; });
  const FORMS = { circle: { name: "Circle", corners: null }, hexagon: { name: "Hexagon", corners: even(6, 30) }, square: { name: "Square", corners: even(4, 45) }, triangle: { name: "Triangle", corners: even(3, -90) }, own: { name: "Yours", corners: null } };
  // Corners somebody drew, moved and scaled so that they lie in that circle. y points up in a drawing and down on a screen. null when it is no outline.
  function outlineOf(corners) {
    if (!Array.isArray(corners) || corners.length < 3 || corners.length > 2000 || !corners.every(c => Array.isArray(c) && c.length === 2 && c.every(v => typeof v === "number" && Math.abs(v) < 1e9))) return null;
    const mid = [0, 1].map(k => (Math.min(...corners.map(c => c[k])) + Math.max(...corners.map(c => c[k]))) / 2), far = Math.max(...corners.map(c => Math.hypot(c[0] - mid[0], c[1] - mid[1]))); if (!(far > 0)) return null;
    const keep = corners.length > 240 ? corners.filter((_, i) => i % Math.ceil(corners.length / 240) === 0) : corners; return keep.map(c => [+((c[0] - mid[0]) / far).toFixed(4), +((mid[1] - c[1]) / far).toFixed(4)]);
  }
  // The widest circle around the middle that stays inside the shape: is there room for more than a name?
  const roomIn = corners => Math.min(...corners.map((a, i) => { const b = corners[(i + 1) % corners.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return Math.abs(a[0] * b[1] - a[1] * b[0]) / l; }));

  const ROOM_VIEWS = ["picker", "bubbles"];
  const HELP_SPOTS = ["edge-top", "edge-bottom", "corner", "bar"];
  const EDGE_SPOTS = ["left", "right", "top", "bottom"];
  const MODULE_KINDS = ["room", "mode", "saved", "project", "adjuster"];
  function slugModId(raw, name) {
    const s = String(raw || "").trim().toLowerCase();
    if (/^mod-[a-z0-9_-]{1,36}$/.test(s)) return s;
    const base = String(name || "").toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 32);
    return base ? "mod-" + base : "";
  }
  function cleanText(raw, maxLen) {
    return typeof raw === "string" ? raw.replace(/[\u0000-\u001f]/g, " ").trim().slice(0, maxLen) : "";
  }
  function readModule(raw) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
    const name = cleanText(raw.name, 48);
    if (!name) return null;
    const id = slugModId(raw.id, name);
    if (!id) return null;
    const says = cleanText(raw.says, 120);
    const items = [];
    if (Array.isArray(raw.items)) {
      for (const it of raw.items) {
        if (items.length >= 12) break;
        if (!it || typeof it !== "object" || Array.isArray(it)) continue;
        if (!MODULE_KINDS.includes(it.kind)) continue;
        if (typeof it.target !== "string" || /[\u0000-\u001f]/.test(it.target)) continue;
        const target = it.target.trim();
        if (!target || target.length > 200) continue;
        if (it.kind === "saved" && (target.startsWith("/") || target.includes("\\") || target.split("/").includes(".."))) continue;
        const label = cleanText(it.label, 48) || target.split("/").pop().slice(0, 48);
        if (!label) continue;
        const note = cleanText(it.note, 120);
        items.push({ kind: it.kind, target, label, note });
      }
    }
    return { id, name, says, items };
  }
  function readModules(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [], seen = new Set();
    for (const entry of raw) {
      if (out.length >= 12) break;
      const mod = readModule(entry);
      if (!mod || seen.has(mod.id)) continue;
      seen.add(mod.id);
      out.push(mod);
    }
    return out;
  }
  function exportModule(mod) {
    const clean = readModule(mod);
    if (!clean) return null;
    return {
      kind: "playced.module",
      schemaVersion: 1,
      id: clean.id,
      name: clean.name,
      says: clean.says,
      items: clean.items.map(it => ({ kind: it.kind, target: it.target, label: it.label, note: it.note })),
    };
  }
  // What is kept: { per, form, outline, called, calm, back, roomView, helpAt, edgeAt }. per: how many stand on a ring, 0 when they keep their size. back: the picture behind it all, as
  // the name of a file in Saved, what was done to it, and how strong it is (10 to 100). Only known values get in.
  function read(raw) {
    const r = raw && typeof raw === "object" ? raw : {}, outline = Array.isArray(r.outline) && r.outline.length > 2 && r.outline.length < 300 && r.outline.every(c => Array.isArray(c) && c.length === 2 && c.every(v => typeof v === "number" && Math.abs(v) <= 1.0001)) ? r.outline.map(c => c.slice()) : null;
    const form = Object.prototype.hasOwnProperty.call(FORMS, r.form) && (r.form !== "own" || outline) ? r.form : "circle";
    const roomView = ROOM_VIEWS.includes(r.roomView) ? r.roomView : "picker";
    const helpAt = HELP_SPOTS.includes(r.helpAt) ? r.helpAt : "edge-top";
    const edgeAt = EDGE_SPOTS.includes(r.edgeAt) ? r.edgeAt : "";
    return { per: PLAYCED_RINGS.readPer(r.per), form, outline, called: outline && typeof r.called === "string" ? r.called.slice(0, 60) : "", calm: r.calm === true, back: readBack(r.back), roomView, helpAt, edgeAt };
  }
  function readBack(b) { return b && typeof b === "object" && typeof b.name === "string" && /^[^\\:*?"<>|\u0000-\u001f]{1,200}$/.test(b.name) ? { name: b.name, edit: PLAYCED_PICTURE.read(b.edit), strong: typeof b.strong === "number" && b.strong >= 10 && b.strong <= 100 ? Math.round(b.strong) : 60 } : null; }

  // --- The picture behind the circles. The file stays as it is in Saved; it is cut and turned anew for the window of today. Gives "" or what went wrong.
  const ground = { picture: null, name: "" };
  async function paintGround(canvas, back) {
    if (!back) { canvas.hidden = true; ground.picture = null; ground.name = ""; return ""; }
    try { if (ground.name !== back.name || !ground.picture) { ground.picture = await PLAYCED_PICTURE.load(await PLAYCED_SAVED.blob(back.name)); ground.name = back.name; } } catch (e) { canvas.hidden = true; ground.name = ""; return "The picture of the home screen is not in Saved any more."; }
    const made = PLAYCED_PICTURE.render(ground.picture, back.edit, innerWidth / innerHeight, Math.min(2560, innerWidth * Math.min(2, window.devicePixelRatio || 1))); canvas.width = made.width; canvas.height = made.height; canvas.getContext("2d").drawImage(made, 0, 0); canvas.style.opacity = back.strong / 100; canvas.hidden = false; return "";
  }
  const cornersOf = h => h.form === "own" ? h.outline : FORMS[h.form].corners;
  function drawing(corners) { const NS = "http://www.w3.org/2000/svg", s = document.createElementNS(NS, "svg"), p = document.createElementNS(NS, "polygon"); s.setAttribute("viewBox", "-1 -1 2 2"); s.setAttribute("aria-hidden", "true"); p.setAttribute("points", corners.map(c => c.join(",")).join(" ")); s.append(p); return s; }
  // Gives a circle of the home screen the shape that was chosen.
  function shape(e, h) {
    const corners = cornersOf(h), key = h.form === "own" ? JSON.stringify(corners).length + ":" + h.called : h.form; if ((e.dataset.form || "circle") === key) return; e.dataset.form = key; const old = e.querySelector("svg"); if (old) old.remove();
    e.classList.toggle("form", !!corners); e.classList.toggle("slim", !!corners && roomIn(corners) < 0.62); if (corners) e.append(drawing(corners));
  }

  // --- The page. host: { kept, rings, name(id), change(id), away(id), add(), close(), say(text, label, act), mine() -> [{ name, corners }], start() -> ids, backdrop() }. kept.cards is the list of core/fdip_floats.js.
  let now = null; const again = () => { if (now && !now.box.hidden) now.fill(); };
  function panel(box, host) {
    const kept = host.kept, R = host.rings, act = (id, text, label, fn, on) => { const b = make("button", text); b.id = id; if (label) { b.title = label; b.setAttribute("aria-label", label); } if (on !== undefined) b.setAttribute("aria-pressed", String(on)); b.addEventListener("click", fn); return b; };
    const refresh = focus => { fill(); const e = focus && document.getElementById(focus); if (e && !e.disabled) e.focus({ preventScroll: true }); };
    // One circle earlier or later. From the end of the first ring it goes on to the outer one and back.
    function step(id, by) { const { inner, outer } = R.share(kept.doors, kept.outside, kept.house.per), all = inner.concat(outer), i = all.indexOf(id), j = i + by; if (j < 0 || j >= all.length) return; [all[i], all[j]] = [all[j], all[i]]; const out = new Set(kept.outside), a = out.has(id), b = out.has(all[i]); if (a !== b) { out.delete(id); out.delete(all[i]); out.add(a ? all[i] : id); } kept.doors = all; kept.outside = all.filter(x => out.has(x)); host.change(id); refresh("house-" + (by < 0 ? "up-" : "down-") + id); }
    function outside(id, on) { kept.outside = kept.outside.filter(x => x !== id).concat(on ? id : []); host.change(id); refresh("house-out-" + id); }
    function circles() {
      const { inner, outer } = R.share(kept.doors, kept.outside, kept.house.per), all = inner.concat(outer), list = make("ul"); list.id = "houseList";
      all.forEach((id, i) => {
        const li = make("li"), name = host.name(id), out = i >= inner.length, put = kept.outside.includes(id), says = make("span", name), row = make("div"); li.dataset.circle = id; if (out) says.append(" ", make("small", "outer ring", "out"));
        const up = act("house-up-" + id, "\u2191", name + ": one place earlier", () => step(id, -1)), down = act("house-down-" + id, "\u2193", name + ": one place later", () => step(id, 1)); up.disabled = !i; down.disabled = i === all.length - 1;
        row.append(up, down, act("house-out-" + id, "Outer", name + (put ? ": back to the first ring" : ": put it on the outer ring"), () => outside(id, !put), put), act("house-off-" + id, "\u00d7", name + ": take its circle away", () => host.away(id))); li.append(says, row); list.append(li);
      });
      return [make("h3", "Home circles"), make("p", "Drag a circle to any place around the middle, to the outer ring, or onto the \"+\" to put it away. These buttons do the same."), list, act("houseAdd", "Add a circle", "Every tool there is, with a circle to give it a place", host.add)];
    }
    function modulesSection() {
      const mods = typeof host.modules === "function" ? host.modules() : [];
      const out = [make("h3", "Module circles"), make("p", "Custom branching circles holding any mix of tools, complete faces, saved files, projects, or card adjusters. Hidden at startup until you create one.")];
      if (mods.length) {
        const list = make("ul"); list.id = "houseModList";
        mods.forEach(m => {
          const li = make("li"), on = kept.doors.includes(m.id);
          const says = make("span", m.name);
          says.append(" ", make("small", m.items.length + (m.items.length === 1 ? " item" : " items"), "out"));
          const row = make("div");
          row.append(
            act("houseModDoor-" + m.id, on ? "\u2713" : "+", on ? "Take " + m.name + " off Home" : "Put " + m.name + " on Home", () => { if (host.toggleModuleDoor) host.toggleModuleDoor(m.id); fill(); }, on),
            act("houseModEdit-" + m.id, "Edit", "Edit " + m.name, () => { if (host.editModule) host.editModule(m.id); })
          );
          li.append(says, row);
          list.append(li);
        });
        out.push(list);
      }
      out.push(act("houseNewModule", "+ New module circle", "Create a custom branching circle", () => { if (host.newModule) host.newModule(); }));
      return out;
    }
    function rings() {
      const per = kept.house.per, pick = (id, on, name, says, fn) => { const l = make("label"), i = make("input"), t = make("span", name); i.type = "radio"; i.name = "houseRings"; i.id = id; i.checked = on; i.addEventListener("change", fn); t.append(make("small", says)); l.append(i, t); return l; }, n = make("input"); n.type = "number"; n.id = "housePer"; n.min = R.LEAST_PER; n.max = R.MOST_PER; n.value = per || 8; n.setAttribute("aria-label", "How many circles on a ring");
      const set = v => { kept.house.per = R.readPer(v); host.change(); }; n.addEventListener("change", () => { const v = Math.max(R.LEAST_PER, Math.min(R.MOST_PER, Math.round(+n.value) || 8)); n.value = v; set(v); refresh("housePer"); });
      const row = make("div", undefined, "rowed"); row.append(make("span", "On each ring"), n); row.style.paddingInlineStart = "26px"; row.hidden = !per;
      return [make("h3", "Rings"), pick("houseKeep", !per, "They keep their size", "Six around the middle. The next one goes to the outer ring", () => { set(0); refresh("houseKeep"); }), pick("houseSet", !!per, "So many on a ring", "You say how many, and their size follows", () => { set(+n.value); refresh("housePer"); }), row];
    }
    function forms() {
      const row = make("div", undefined, "forms"), h = kept.house, choose = (form, outline, called) => { h.form = form; if (outline) { h.outline = outline; h.called = called; } host.change(); refresh("houseForm-" + form); }, out = [make("h3", "Shape"), row];
      Object.entries(FORMS).forEach(([id, f]) => { if (id === "own" && !h.outline) return; const b = act("houseForm-" + id, "", id === "own" ? "Shape: " + h.called : "Shape: " + f.name, () => choose(id), h.form === id); b.append(drawing(id === "own" ? h.outline : f.corners || even(48, 0)), make("span", f.name)); row.append(b); });
      const mine = host.mine(), l = make("label", "One you designed"), s = make("select"); s.id = "houseOwn"; l.htmlFor = s.id; s.append(make("option", mine.length ? "Choose" : "None in the basket yet")); s.disabled = !mine.length; mine.forEach((m, i) => { const o = make("option", m.name); o.value = String(i); s.append(o); }); s.addEventListener("change", () => { const m = mine[+s.value], o = m && outlineOf(m.corners); if (o) choose("own", o, m.name); }); const row2 = make("div", undefined, "rowed"); row2.append(l, s); out.push(row2, make("p", "Containers and units from the basket. Draw one in Studio, Shapes, and keep it there.")); return out;
    }
    // A picture of your own behind the circles. host.backdrop() draws it anew.
    async function take(file) {
      let p; try { p = await PLAYCED_PICTURE.load(file); } catch (e) { return host.say(e.message); }
      PLAYCED_PICTURE.open({ picture: p, edit: null, want: () => innerWidth / innerHeight, place: "The window", title: "Picture behind the circles", choose: chooseFile, use: async edit => {
        if (typeof PLAYCED_SAVED.noTrace === "function" && PLAYCED_SAVED.noTrace()) { host.say("Leave no trace is on; home picture was not written to Saved."); return; }
        try { const b = await PLAYCED_PICTURE.shrink(p), name = await PLAYCED_SAVED.put("Pictures/Home picture" + PLAYCED_PICTURE.ending(b), b); kept.house.back = { name, edit, strong: kept.house.back ? kept.house.back.strong : 60 }; await host.backdrop(); host.change(); refresh("houseCrop"); host.say("Kept in Saved as " + name + "."); } catch (e) { host.say("It was not kept: " + e.message); } } });
    }
    const chooseFile = () => { const i = make("input"); i.type = "file"; i.accept = "image/*"; i.id = "housePicture"; i.hidden = true; const old = document.getElementById("housePicture"); if (old) old.remove(); box.append(i); i.addEventListener("change", () => { const f = i.files[0]; i.remove(); if (f) take(f); }); i.click(); };
    function backdrop() {
      const back = kept.house.back, row = make("div", undefined, "rowed"), out = [make("h3", "Picture behind them"), row]; row.append(act("houseChoose", back ? "Another picture" : "Choose a picture", "From this computer. You can also drop one on the home screen", chooseFile)); if (!back) { out.push(make("p", "A copy goes into Saved. It never leaves this computer.")); return out; }
      row.prepend(act("houseCrop", "Cut, turn, light", "Open it in the picture tool again", async () => { if (!ground.picture) return host.say("Its file is not in Saved any more. Choose another picture."); PLAYCED_PICTURE.open({ picture: ground.picture, edit: back.edit, want: () => innerWidth / innerHeight, place: "The window", title: "Picture behind the circles", choose: chooseFile, use: async edit => { back.edit = edit; await host.backdrop(); host.change(); } }); }));
      row.append(act("houseNoPicture", "No picture", "The file stays in Saved", () => { const was = kept.house.back; kept.house.back = null; host.backdrop(); host.change(); refresh("houseChoose"); host.say("The picture is gone from here. Its file is in Saved.", "Take it back", () => { kept.house.back = was; host.backdrop(); host.change(); fill(); }); }));
      const l = make("label", "How strong"), i = make("input"); l.style.alignItems = "center"; i.type = "range"; i.id = "houseStrong"; i.min = 10; i.max = 100; i.step = 5; i.value = back.strong; i.style.cssText = "flex:1;accent-color:var(--sky);padding:0;"; i.addEventListener("input", () => { back.strong = +i.value; host.backdrop(); }); i.addEventListener("change", () => host.change()); l.append(i); out.push(l); return out;
    }
    function cards() { const F = PLAYCED_FLOATS, row = make("div", undefined, "rowed"), here = kept.cards.map(c => c.kind); F.kinds().forEach(k => row.append(act("houseCard-" + k.id, "+ " + k.name, k.says + (here.includes(k.id) && !k.many ? ". It is there already" : ""), () => { F.open(k.id); refresh("houseCard-" + k.id); }))); return [make("h3", "Cards"), row, make("p", "They float wherever you put them. Take one by its top edge.")]; }
    function moves() { const l = make("label"), c = make("input"), t = make("span", "Less movement"); c.type = "checkbox"; c.id = "houseCalm"; c.checked = kept.house.calm; c.addEventListener("change", () => { kept.house.calm = c.checked; host.change(); }); t.append(make("small", "Everything stands in its new place at once. If your system asks for that, it is so already")); l.append(c, t); return [make("h3", "Movement"), l]; }
    function views() {
      const h = kept.house;
      const pick = (id, on, name, says, fn) => { const l = make("label"), i = make("input"), t = make("span", name); i.type = "radio"; i.name = "houseRoomView"; i.id = id; i.checked = on; i.addEventListener("change", fn); t.append(make("small", says)); l.append(i, t); return l; };
      const setView = v => { h.roomView = v; host.change(); refresh("houseView-" + v); };
      const helpLabel = make("label", "Where ? sits");
      const helpSel = make("select");
      helpSel.id = "houseHelpAt";
      helpLabel.htmlFor = helpSel.id;
      [
        ["edge-top", "Top-left of sidebar"],
        ["edge-bottom", "Bottom of sidebar"],
        ["corner", "Top corner"],
        ["bar", "Bottom bar"],
      ].forEach(([val, text]) => {
        const opt = make("option", text);
        opt.value = val;
        if ((h.helpAt || "edge-top") === val) opt.selected = true;
        helpSel.append(opt);
      });
      helpSel.addEventListener("change", () => { h.helpAt = helpSel.value; host.change(); });
      const row = make("div", undefined, "rowed");
      row.append(helpLabel, helpSel);
      const edgeLabel = make("label", "Where taskbar sits");
      const edgeSel = make("select");
      edgeSel.id = "houseEdgeAt";
      edgeLabel.htmlFor = edgeSel.id;
      [
        ["left", "Left edge"],
        ["right", "Right edge"],
        ["top", "Top edge"],
        ["bottom", "Bottom edge"],
      ].forEach(([val, text]) => {
        const opt = make("option", text);
        opt.value = val;
        if ((h.edgeAt || (kept.right ? "right" : "left")) === val) opt.selected = true;
        edgeSel.append(opt);
      });
      edgeSel.addEventListener("change", () => {
        h.edgeAt = edgeSel.value;
        kept.right = edgeSel.value === "right";
        host.change();
      });
      const edgeRow = make("div", undefined, "rowed");
      edgeRow.append(edgeLabel, edgeSel);
      return [
        make("h3", "Rooms & Help"),
        pick("houseView-picker", (h.roomView || "picker") === "picker", "Picker & recent", "Show distilled choices and recent work in your chosen shape", () => setView("picker")),
        pick("houseView-bubbles", h.roomView === "bubbles", "Radial", "Open multi-mode rooms as a radial cluster around the middle", () => setView("bubbles")),
        row,
        edgeRow,
      ];
    }
    function reset() { const b = act("houseReset", "Back to how it came", "The circles, rings, shape and ground of a new PlayCED, without cards", () => { const was = JSON.stringify({ doors: kept.doors, outside: kept.outside, house: kept.house, cards: kept.cards }), put = o => { const { cards: c, ...rest } = o; Object.assign(kept, rest); kept.cards.splice(0, kept.cards.length, ...c); host.backdrop(); PLAYCED_FLOATS.draw(); host.change(); fill(); }; put({ doors: host.start(), outside: [], house: read(null), cards: [] }); host.say("The home screen is as it came.", "Take it back", () => put(JSON.parse(was))); }); b.style.marginTop = "18px"; return [b]; }
    function fill() { const top = box.scrollTop, head = make("header"); head.append(make("h2", "Your home screen"), act("houseShut", "Done", "Close this", host.close)); box.replaceChildren(head, ...circles(), ...modulesSection(), ...rings(), ...forms(), ...backdrop(), ...cards(), ...moves(), ...views(), ...reset()); box.scrollTop = top; }
    now = { box, fill, take }; return now;
  }
  return { read, shape, panel, again, paintGround, outlineOf, roomIn, FORMS, MODULE_KINDS, readModule, readModules, exportModule };
})();
// ==== HOUSE END ====
