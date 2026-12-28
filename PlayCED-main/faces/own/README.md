# Pages of your own

Every `NAME.html` in this folder is a tool behind the "+" of the home screen. Load the home screen again and it is there. Press its circle to give it a place among the others.

- `NAME` is made of small letters, digits and `-`.
- `<title>` is its name, and `<meta name="description" content="...">` says what it is for.
- Write `/*__FDIP_KERNEL__*/` where you want a part of PlayCED. The parts: `FACE_CSS` (the look), `KERNEL` (the engine), `SHAPES`, `DRAW`, `CUT`, `BOARD`, `THINGS`, `MENU`, `LIMITS`, `AUDIT` (looks at a result in ways of its own; needs `CUT`), `SPACE`, `BOX`, `SHEET`, `SOLID` (bodies in three dimensions), `WHEEL` (cards on wheels of cylinders), `STEPS` (a formula as a list of steps, and machine code made of it), `LANES` (the inner loops that use it, and the graphics chip), `PICTURE` (cuts and turns a picture), `TABLE` (rows and columns that calculate; needs `AUDIT`), `WORK` (parts, strings and the pages made of them; needs `TABLE`), `SUMS` (cards that work out a rule), `GAUGE` (settings and picture of the wheels), `AIR`, `SCENE`, `STAGE` (draws three dimensions). Each stands in `core/`, with its contract in `docs/KERNEL_CONTRACTS.md`.
- To keep a file, call `PLAYCED_SAVED.give(name, data)`. It is there in every page, and does what the person chose under "What Save does".
- The page runs with the same rights as a plugin: it can reach this server and nothing outside. Safe mode leaves it out. Only put a page here that you trust.

A page to start from. Save it as `rows.html`:

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Rows</title>
<meta name="description" content="How many circles stand in one row" />
<style>/*__FDIP_FACE_CSS__*/ main { max-width: 420px; margin: 40px auto; }</style>
</head>
<body>
<main>
  <h1>Rows</h1>
  <label class="field">Width <input id="w" type="number" value="300" /></label>
  <label class="field">Across one circle <input id="d" type="number" value="24" /></label>
  <h2 id="says"></h2>
</main>
<script>
const $ = id => document.getElementById(id), work = () => { $("says").textContent = Math.floor($("w").value / $("d").value + 1e-9) + " in a row"; };
["w", "d"].forEach(id => $(id).addEventListener("input", work)); work();
</script>
</body>
</html>
```

# Parts of the bar

Every `NAME.js` in this folder runs in the home screen and can add a part to the bar at the bottom. `PLAYCED_BAR.button` makes a button with an id, so "Report a problem" can say which code works there. Save it as `dice.js`:

```js
PLAYCED_BAR.add({ id: "dice", name: "Dice", says: "One to six", make: box => { PLAYCED_BAR.button(box, "diceGo", "Dice", "Throw a dice", throwDice); } });
function throwDice() { document.getElementById("diceGo").textContent = "Dice: " + (1 + Math.floor(Math.random() * 6)); }
```

# Cards on the home screen

The same file can add a card that floats on the home screen. The person opens it under "Edit", "Cards". `card.keep` writes down what the card has to remember, and `card.shown()` is false while nobody can see it. Save it as `tally.js`:

```js
PLAYCED_FLOATS.add({ id: "tally", name: "Tally", says: "Counts your presses", make: tallyCard });
function tallyCard(box, card) {
  const b = document.createElement("button"), show = () => { b.textContent = "Counted: " + (card.data.count || 0); };
  b.id = "tallyGo"; b.addEventListener("click", () => { card.keep({ count: (card.data.count || 0) + 1 }); show(); }); show(); box.append(b);
}
```
