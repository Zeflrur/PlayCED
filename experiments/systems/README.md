# Unlike systems, side by side

<!-- Copyright (c) 2026 Zeflrur. SPDX-License-Identifier: AGPL-3.0-or-later -->

**The question:** can very different mathematical systems be looked at on their own terms, and only then related, without
changing any of them? If so, PlayCED can take in other kinds of mathematics later beside the engine, not by rewriting it.

Run `python3 experiments/systems/run.py` for a short list, then pick one, for example `run.py discs`. Each question gets a card, such as:

```text
If neither number is zero, is their product never zero?
  No.
  Counterexample: (-3-3j) times (-3+3j) is 0
  How: the example was checked, and one is enough.
```

## What is in it

| System | Why it was chosen |
|---|---|
| Rock-paper-scissors as an operation | Who plays first changes the winner |
| Split-complex numbers | Two numbers that are not zero can multiply to zero |
| Classical logic, K3 and LP | They disagree about what follows from what |
| The MIU puzzle | No equations and no true or false, only rewriting |
| Discs measured in three ways: by ruler, by the longer side, and on a surface that wraps around | The link to packing. The wrapped surface was the maintainer's idea |
| Swapping tokens | Chosen by an outside reviewer, after the format was frozen |

Six relations between them say what carries over and where it stops. For one pair the honest answer is that nobody has proposed a relation.

## Rules it keeps

- A system never mentions another system or a relation. Take one away and every other answer stays the same, byte for byte.
- An answer says how it is known. A search that stopped at a limit can never be written as "yes".
- A proof is written by a person and belongs to one version of a system. Change the system and the answer becomes "not checked".
- After a change, exactly the answers that depended on it are marked old.

The Python file `record.py` holds the format. It was frozen on 2026-12-24, before the sixth system was chosen.

## Result so far

| Condition, written down before building | Result |
|---|---|
| Removing a system or relation changes no other answer | Met |
| A partial check is never shown as "yes" | Met |
| Every relation says what it covers and where it stops | Met |
| No logic borrows a conclusion from another | Met |
| After a change, the marks match a full recheck | Met |
| A sixth system, chosen by someone else, fits the frozen format | Met, with the token system. Both answers match the reviewer's own |
| A reader who did not write it understands a card | **Not met** at first: the cards never said what a system was, and "where did the U come from?" had no answer. Rewritten in 0.7.2.1, to be tried again |

The engine needed no change. That is evidence for the idea on a handful of small examples, not proof for all mathematics. The first five conditions
were checked by the same author who built it, so the last two matter most.

**What it does not do:** check proofs, search for proofs, or handle infinite systems beyond what a person proves.
Nothing here is in the app.
