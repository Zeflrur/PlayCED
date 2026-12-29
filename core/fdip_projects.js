// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// A project: a question with a name, and the tool that answers it. The ones to start from are data (data/projects.json); your own are
// kept in this browser or in a file. A project holds no results: the tool works them out again and checks them. Contract 45.
// Used by: faces/projects.html, faces/home.html, the calculator.

// ==== PROJECTS BEGIN ====
const PLAYCED_PROJECTS = (function (given) {
  "use strict";
  const KEEP = "playced_projects_v1", MOST = 100, SIZE = 400000, plain = o => !!o && typeof o === "object" && !Array.isArray(o);
  let tooBig = false;
  // Whatever arrives goes through here: only the known fields, or null. The question itself is checked by the tool that opens it.
  function read(raw) {
    tooBig = false;
    let p = raw; if (typeof raw === "string") { if (raw.length > SIZE) { tooBig = true; return null; } try { p = JSON.parse(raw); } catch (e) { return null; } } if (!plain(p) || p.kind !== "playced.project" || p.schemaVersion !== 1 || !/^[a-z][a-z-]{0,30}$/.test(p.side || "") || !plain(p.question)) return null;
    const question = JSON.stringify(p.question); if (question.length > SIZE) { tooBig = true; return null; } const name = typeof p.name === "string" ? p.name.replace(/\s+/g, " ").trim().slice(0, 60) : "";
    return { kind: "playced.project", schemaVersion: 1, id: /^[a-z0-9]{4,20}$/.test(p.id || "") ? p.id : Date.now().toString(36) + Math.random().toString(36).slice(2, 6), name: name || "Project", side: p.side, at: Number.isFinite(p.at) ? p.at : Date.now(), question: JSON.parse(question) };
  }
  const list = () => { try { const l = JSON.parse(localStorage.getItem(KEEP)); return Array.isArray(l) ? l.map(read).filter(Boolean).slice(0, MOST) : []; } catch (e) { return []; } }, write = l => { try { localStorage.setItem(KEEP, JSON.stringify(l.slice(0, MOST))); return true; } catch (e) { return false; } };
  // Keeps one under its id, newest first; returns it, or null when this browser keeps nothing or the list is full. It never pushes an old one out; refusal() says why.
  const full = () => list().length >= MOST, refusal = () => tooBig ? "This project is too large for browser storage (max 400 KB). Use Save JSON instead." : full() ? "There are " + MOST + " projects, which is all it holds. Save some as files and take them out first." : "This browser keeps nothing.";
  function save(p) { tooBig = false; const q = read(Object.assign({ kind: "playced.project", schemaVersion: 1 }, p, { at: Date.now() })); return q && (list().some(x => x.id === q.id) || !full()) && write([q].concat(list().filter(x => x.id !== q.id))) ? q : null; }
  const drop = id => write(list().filter(x => x.id !== id)), get = id => list().find(x => x.id === id) || null;
  return { given, read, list, save, refusal, drop, get, fresh: given.new, examples: given.examples };
})("@@PROJECTS@@");
// ==== PROJECTS END ====
