// Copyright (c) 2026 Zeflrur. Licensed under the GNU Affero General Public License v3.0 or later (see LICENSE).
// SPDX-License-Identifier: AGPL-3.0-or-later
//
// The list of tools and panels of the drawing window, and the order a person gave them (contract 35). The main screen and the page
// "Shapes" of the Studio both ask it, so a part, and how it is arranged, is the same in both.
// Pages carry the text between the two markers. Used by: fdip_host.py, faces/shapes.html.

// ==== BENCH BEGIN ====
// own(kind, id) throws when an id belongs to someone else; gone(undo) is told how to take a part out again. Both may be left out.
const PLAYCED_BENCH = (own, gone) => {
  const PLACES = ["tools", "options", "side", "top"], KEEP = "playced_studio_v1", parts = new Map(); let face = { off: [], order: {} };
  try { const f = JSON.parse(localStorage.getItem(KEEP)), ids = v => Array.isArray(v) ? v.filter(x => typeof x === "string") : []; if (f) { face.off = ids(f.off); PLACES.forEach(p => { if (f.order && f.order[p]) face.order[p] = ids(f.order[p]); }); } } catch (e) {}
  function order(place) {                          // the person's order; a part that came later stands behind its usual neighbour
    const usual = Array.from(parts.values()).filter(p => p.place === place).map((p, i) => [Number.isFinite(p.order) ? p.order : 100, i, p]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(x => x[2]);
    const row = (face.order[place] || []).map(id => usual.find(p => p.id === id)).filter(Boolean); usual.forEach((p, i) => { if (!row.includes(p)) row.splice(i ? row.indexOf(usual[i - 1]) + 1 : 0, 0, p); }); return row;
  }
  return {
    // { id, apiVersion: 1, name, place, make(studio) -> what it does, and order?, kinds?, of? (the tools whose setting it is), replaces? (the id of a part it stands in for), icon?, title? }
    register(part) {
      const words = v => v === undefined || Array.isArray(v) && v.every(x => typeof x === "string");
      if (!part || typeof part.id !== "string" || !/^[\w-]{1,40}$/.test(part.id) || part.apiVersion !== 1 || typeof part.name !== "string" || !part.name || !PLACES.includes(part.place) || typeof part.make !== "function" || !words(part.of) || !words(part.kinds) || part.replaces !== undefined && typeof part.replaces !== "string" || part.replaces === part.id)
        throw new Error("A studio part needs id (letters, digits, - and _), apiVersion 1, name, place (" + PLACES.join(", ") + ") and make(studio). of and kinds are lists, replaces is another part's id.");
      if (own) own("studio part", part.id); if (parts.has(part.id)) throw new Error("There is already a studio part called " + part.id + ". Give yours its own id; with replaces it can stand in for the other one.");
      parts.set(part.id, part); if (gone) gone(() => { if (parts.get(part.id) === part) parts.delete(part.id); });
    },
    // All of them in order: { part, shown, stoodInBy }.
    list: () => PLACES.flatMap(order).map((part, i, all) => { const other = all.find(p => p.replaces === part.id && !face.off.includes(p.id)); return { part, shown: !face.off.includes(part.id), stoodInBy: other ? other.id : null }; }),
    // arrange({ id, shown }), arrange({ id, by: -1 or 1 }) or arrange("usual").
    arrange(change) {
      if (change === "usual") face = { off: [], order: {} };
      else {
        const part = change && parts.get(change.id); if (!part) throw new Error("There is no studio part called " + (change && change.id) + ".");
        if (typeof change.shown === "boolean") face.off = face.off.filter(x => x !== part.id).concat(change.shown ? [] : [part.id]);
        if (change.by) { const row = order(part.place).map(p => p.id), at = row.indexOf(part.id), to = Math.max(0, Math.min(row.length - 1, at + Math.sign(change.by))); row.splice(to, 0, row.splice(at, 1)[0]); face.order[part.place] = row; }
      }
      try { localStorage.setItem(KEEP, JSON.stringify(face)); } catch (e) {}
    }
  };
};
// ==== BENCH END ====
