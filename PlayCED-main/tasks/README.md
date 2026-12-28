# Task cards

One small card per job, so helpers (Claude, Gemini, later a local model) can work at the same time.

1. Copy `TEMPLATE.md` to `open/T-0003-owner-short-name.md` and fill it in. `Files:` lists the only files it may change.
2. Check the cards: `python3 tools/check_tasks.py` (no two open cards may list the same file).
3. Build the helper's bundle: `python3 tools/card_table.py bundle T-0003 --open`. It copies the card's files and the repo map into a folder with a ready `PROMPT.md`, says which helper suits it, and estimates the size. Drag the folder's files into the chat and paste the prompt.
   Prefer to click? `python3 tools/card_table.py serve` shows the same cards as stacks, with the bundle, prompt and folder one click away.
   Other commands: `status` (stacks, open problems, audit meter), `handoff --write` (a session handoff built from the repo), `meter`.
4. A helper works on its own branch, for example `agent/claude-T-0003`, and delivers a patch. Give it the card, `docs/REPO_MAP.md` and only the files named in the card.
5. Merge one patch at a time. Run the full tests after each. Regenerate the map: `python3 tools/make_repo_map.py`.
6. Move the card to `done/` and set `Status: done`.
7. Every so often: `python3 tools/make_audit_pack.py`, give `audit_pack.txt` to Claude, then `git tag audited-DATE`.
