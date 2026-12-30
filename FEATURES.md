# PlayCED - An FDIP Engine: Features

What works today, listed once each. Plans are in the [roadmap](ROADMAP.md), problems in
[known issues](KNOWN_ISSUES.md), history in the [changelog](CHANGELOG.md). Missing pictures are listed in the
[screenshot backlog](docs/SCREENSHOTS.md).

## The home screen
**Use it to** have your tools beside each other and carry things between them.
**Steps:** start PlayCED. The tools stand around one point. Press one.

![Five circles around the point, three small ones for news, for adding and for what you saved, and the bar at the bottom](docs/images/home.webp)

- **Calculator** counts and says why, **Studio** makes shapes, art, bodies, formulas and the engine, **Playground** has a game and **Ideas**, and **Textbook** explains it all.
- **Room picker and Radial view:** pressing a multi-mode room (`Studio`, `Playcer`, `Calculator`, `Playground`) opens the **Picker** with crisp geometric SVG symbols beside every mode and **Recent works** below inside your chosen Home shape. Switch to **Radial** at the top right for the optional cluster view.
- **Top corners and Help:** `About`, `Citations` and `Help` stand in the top-left corner on wide screens (or in the bottom handle on phones). A movable **`?`** sits in the sidebar beside `Home` and `Programs` (or wherever you place it in `Edit`): click once to inspect anything on screen, click again for Help, or drag it onto a control.
- **Playcer** places, packs and fills. It begins with your [projects](#projects). "Flat" is the main screen, "Packing box" puts different things into one box, and "Space" works with balls. Each keeps its work while you look at another. "Bring along the unit and container" takes over what you have in hand.
- **The small "+"** adds something: open a file, add a plugin, create a [module circle](#module-circles), add a page of your own, or report a problem. It also lists every tool and opens the **Ctrl+K** [card finder](#unified-cards-and-finder). Press the circle in front of one to give it a place around the point, or to take it away again. The circles stay in sight beside the list, so you see where it goes.
- **Open a file** takes a saved run, a look, a formula sheet, a unit, a plugin, an artwork (`playced.art`), a module circle (`playced.module`) or a picture for this screen, and gives it to the tool that reads it. You can also drop the file on the home screen. A plugin is only laid out for you to read; nothing is installed without your press.
- **Pages of your own:** put a page into the folder `faces/own` and it is a tool too. The [README there](faces/own/README.md) has one to start from.
- Dashed circles are planned and not built yet.

![Studio picker showing geometric SVG symbols for each mode, Picker and Radial view toggle, and Recent works](docs/images/studio-picker.webp)

![What the "+" holds: things to add, and every tool with its circle](docs/images/tools.webp)

- **Home and Programs:** on the left sidebar beside an open tool, the primary blue **Home** circle minimizes open panes back to the Home screen while keeping every tool alive behind the **Resume** bar at the bottom. **Programs** below it opens the tool overlay without hiding what is open, so one more press opens another tool beside the first. Drag the bar between two tools to give one more room.
- "Own window" is for a second screen. Things you carry reach it there too.
- Everything opens in this one window. "Close" at the top of a tool closes that tool. On the home screen, the point in the middle leads back to what is open.
- "Workshop", behind the "+", has the sandbox and the Control Center. They open and close like the others. The sandbox runs code that nobody has checked, so it says so and is kept apart from your work. Both need PlayCED to be started with `fdip_launcher.py`, as the icon does.

![The sidebar with Home, Programs and the basket beside Calculator and Playcer open side by side](docs/images/home-tools.webp)

- **Dockable taskbar & balanced window tab tags (`0.9.4.0`):** press the edge flip button (or pick **Where taskbar sits** in **Edit**) to dock the taskbar Left, Right, Top, or Bottom. Open windows appear as narrower-than-sidebar tab tags balanced across top and bottom around `Home`/`Programs`/`Basket` with `×` close, mute toggle, and right-click menus (`Switch to tab`, `Open in separate window`, `Mute/Unmute`, `Move taskbar`, `Close tab`, `Close other tabs`).

**Carry things:** drag a unit or a container from the basket onto Playcer, or press "Place". It goes to the side you see, or to "Flat" when that side cannot use it. In the calculator's "How many fit", "Take it along" has the unit, the container and the whole question of your answer. Drop a thing on the basket to keep it; the picture beside "Start Sweep" can be dragged there too.

A thing changes only what it is: a unit leaves your container alone. Nothing starts by itself, and "Undo" puts back what was there.

## Your home screen
**Use it to** put the tools where you want them, in the shape you like.
**Steps:** press "Edit" at the top right. Or just take a circle and put it somewhere else.

![Ten hexagons in two rings, and beside them the page where their order, rings and shape are set](docs/images/home-edit.webp)

- **Drag a circle** to any place around the middle or to the outer ring. The others move aside. On the "+" it is put away, and Esc puts it back. "Take it back" is there after every change that takes something away.
- **They keep their size:** six stand around the middle, and the next one goes to the outer ring, first to the sides where a wide window has room. There is room for 18.
- **So many on a ring:** say how many, from 3 to 12, and the size of all follows.
- **Shape:** circle, hexagon, square, triangle, or a container or unit from your basket. A shape stands inside its circle, so nothing overlaps. Higher-dimensional layouts project the flat 2D face with fewest overlaps and widest span facing you.
- **Room view and `?` place:** choose **Picker** (default) or **Radial** for multi-mode rooms, create or edit [Module circles](#module-circles), and place `?` at top/bottom of the sidebar, top corner, or inside the bottom bar.
- **By keyboard:** the arrows in the list move a circle one place on, "Outer" puts it on the outer ring.
- "Less movement" lets everything stand in its new place at once. It is on by itself when your system asks for it.
- "Back to how it came" undoes all of it, and can itself be taken back.

## Module circles
**Use it to** group your own favorite rooms, modes, saved files, saved projects, and card adjusters into a branching circle on the Home screen.
**Steps:** press **+** (or **Edit**), choose **Create a module circle**, add items, and save. Module circles stay absent and empty at startup until you create or import one.

![A user-created Module Circle branching into Studio, Art, Shapes, and Look](docs/images/module-circle.webp)

- **Mix anything you use:** each Module circle holds up to 12 items of five kinds (`room`, `mode`, `saved`, `project`, `adjuster`) and up to 12 modules per browser.
- **Branch and find:** clicking the circle opens its items as satellite circles around the hub with **Edit items** and **Export JSON** controls below. Every Module circle also registers as a `local/module.<id>` card in the **Ctrl+K** finder.
- **Share safely:** export/import `playced.module` JSON files directly through `+`. Validation in `core/fdip_house.js` blocks path traversal (`..`, `/`, `\`), control characters, empty names, and invalid item kinds.

## Unified cards and finder
**Use it to** find any room, tool, module circle, or registered action from the keyboard and inspect its four standard sides before running it.
**Steps:** press **Ctrl+K** (or **Cmd+K**) on the Home screen, type to filter, then press **Open** or **Inspect**.

![Card finder and four-side inspector showing Read, Adjust, Audit, and Feedback](docs/images/card-finder.webp)

- **One schema, four sides (`cardSchemaVersion: 1`):** `core/fdip_card.js` gives registered cards **Read** (lineage, asks, does, gives), **Adjust** (defaults and overridden fields), **Audit** (origin, declared `touches`, SHA-256 hash, Two-Tier Audit Stack status), and **Feedback** (last change, measured runs/ops/weight).
- **Traceable safety:** non-bypassable Tier 1 core safety checks run on every card alongside optional Tier 2 policy auditors, rejecting circular `extends` chains, builtin overwrites, and undeclared privilege escalations.
- **Live AI helper prompt:** `PLAYCED_CARD.buildPrompt()` generates a prompt straight from the live registry so helper instructions never drift out of date.

## A picture and cards
**Use it to** make the first screen yours, and keep small things in sight.
**Steps:** press "Edit", then "Choose a picture", or press a card. A picture can also be dropped on the home screen.

![Hills under an evening sky behind the circles, with a clock, a note and what the computer is doing](docs/images/home-mine.webp)

- **The picture tool** cuts, turns, zooms and mirrors, and changes light, contrast, color and softness. Drag the picture under its frame, drag an edge of the frame, or use the wheel or two fingers. With the keyboard: arrows, plus, minus, comma and period.
- **The picture itself stays as it was.** "Cut, turn, light" opens it again where you left it. The file lies in [Saved](#saved).
- **How strong** lets more or less of it shine through, so the letters stay readable.

![The picture tool: a frame over the hills, and sliders for zoom, turn, light and color](docs/images/picture-tool.webp)

- **Cards:** a note, a clock with hands that can show another place, "This computer", and "Go on" with the projects you kept last. Take one by its top edge, or move it with the arrow keys. A note grows when you pull its corner, and it is in the [basket](#at-hand) too.
- **"This computer"** shows how busy the processor and the graphics chip are, memory, disk, warmth and battery. What a system does not tell is left out. On a Steam Deck it should show all of them; on Windows and macOS less.
- On a phone the cards lie in a row below the circles.
- A card of your own is a small file in `faces/own`. The [README there](faces/own/README.md) has one to start from.

## At hand
**Use it to** keep notes with your work, and find your projects and your own tools without leaving it.
**Steps:** press "Basket" at the side. Write under "For ..." and press "Keep".

![The basket beside a house in the snow: a note for this project, a line to write another, and the things to carry](docs/images/handy.webp)

- **A note belongs to what is open:** the tool, and the project if it has a name. Open that project again and the note is there. The basket has a yellow mark then, and says so once.
- **"Other notes"** belong to something else. "Open" leads there.
- **Your projects** are one press away, the newest first, and so are the plugins and pages you added.
- **The search** looks through all of it at once, the things you carry too.
- Press a note to change it or to remove it. "Save the notes as a text" makes a file of them.
- In [Bodies](#studio-bodies), "Note it down" writes what was measured and found.

Notes stay in this browser and are sent nowhere. The things you carry are in the same basket, [as before](#the-home-screen).

## The bar at the bottom
**Use it to** set or look up small things without leaving your tool.
**Steps:** move the pointer to the bottom of the window, or press the thin line there. The bar rises. Move away and it hides again.

![The bar kept open under a tool, with the month above the clock](docs/images/bar.webp)

- It holds the opening screen, the look, the text size, full screen, the clock with a month, and "About".
- "Pin" keeps it open. Then it takes room of its own and covers nothing.
- The three dots choose what stands in it. A right-click does the same.
- A part of your own is a small file in `faces/own`. The [README there](faces/own/README.md) has one to start from.
- "Report a problem" knows every part of it, also yours, and says which code works there.

There is no volume control, because PlayCED makes no sound.

## Look and text size
**Use it to** make PlayCED light, or easier to see.
**Steps:** in the [bar](#the-bar-at-the-bottom) press one of the three circles, or "More". On the main screen it is under "System & Settings".

![Light and high contrast, and the choice between them](docs/images/looks.webp)

- **Look:** dark, light, high contrast, or like this computer.
- **Colors:** "Easy to tell apart" uses blue-green and orange in place of green and red.
- **Text size** makes the tools on the home screen larger as a whole, pictures too. In a window of its own, Ctrl and + do the same.

One choice counts for every screen and stays in this browser. Pictures you save look as they do on the screen.

## Your own colors
**Use it to** give PlayCED the colors you want, and to pass them on.
**Steps:** press "More" beside the looks in the [bar](#the-bar-at-the-bottom), then "Make your own colors". Choose a color in the list, then its shade. "Save and wear" keeps it under its name.

![The list of colors, what the chosen one touches, and whether it can be read](docs/images/colors.webp)

- **What it touches:** the example shows a part, a module and the whole system. The color you choose blinks there. "Show it on this page" does the same on the page behind.
- **Can it be read?** Each color is held against those it meets. "Mend it" finds the nearest shade that can be read.
- **Can it be told apart?** Three rows show what is drawn as most eyes see it, and as eyes do that see red and green alike.
- **To pass it on:** "Save as a file", and "Open a file" on the other side. Nothing else is in the file.

## What's new
**Use it to** see what an update brought.
**Steps:** nothing to do: at the first start and after an update the newest lies open on the home screen. "Make it small" turns it into the small circle between two others, which shows everything when you press it. It is also under "System & Settings".

![What the last versions brought, with pictures](docs/images/news.webp)

Going on to a tool makes it small too, so it never waits for an answer. A plugin can say what is new in its version too. Nothing is fetched: it all comes with PlayCED.

## Citations
**Use it to** cite PlayCED in your work, and to see on whose work it stands.
**Steps:** press "Citations" in the [bar](#the-bar-at-the-bottom), or in "About" on any screen. "Copy" takes the reference along, as APA, MLA or BibTeX.

![The citation page: one disc for each release, in a sunflower swirl](docs/images/citations.webp)

It names the AI systems that helped, with the model and the releases as far as they are known, says what is still missing in that record, and names every paper, standard and tool that PlayCED uses. Where each one is used is in [SOURCES.md](SOURCES.md).

## Report a problem
**Use it to** show what went wrong, so that somebody can mend it.
**Steps:** press "About" on any screen, then "Report a problem". Say what happened and what you expected. "Note what I do", go and do it again, and press "Done": your steps stand in a list, each with room for what happened then.

![Steps, and a picture with the highlighter, a frame and a step number](docs/images/report.webp)

- **"Point at a part"** picks a button, a box or a picture without pressing it.
- **"Take a picture"** shows this page only. Mark it with the highlighter, a frame or step numbers, and cover what nobody should see.
- **"Which code works together there"** shows, for each part, the functions that read it and what those call. It is read from the code that runs, your plugins too.
- **To pass it on:** copy the text, save all of it as one file, or open the form on GitHub with the text in it. A picture has to be pasted there.

Nothing leaves your computer before you open the form. That hands the text to GitHub, and everybody can read it once you press the button there. The report also holds the version, the browser, the plugins, the settings and the last mistakes the page noticed; read it and take out what you like.

## Try an example
**Use it to** see what PlayCED can do before you type anything.
**Steps:** press "Examples" under Start Sweep and choose one. It puts its settings in place and runs. "Back to my settings" brings yours back.

![The window with the examples](docs/images/examples.webp)

- "What to look at" says what is special about it, and what to change next.
- Sizes and rules that come from someone else name their source there and in [SOURCES.md](SOURCES.md).

## Run a sweep
**Use it to** pack a space and see which attempt does best.
**Steps:** pick a shape and sizes, set the target count, press Start Sweep. Attempts run in turn or side by side.

![Two attempts side by side, leader outlined](docs/images/host-sweep.webp)

### Something missing?
**Use it to** start with only two of the three numbers. The app asks instead of guessing.
**Steps:** leave out the unit size, the count or the container size and press Start Sweep. It can work that one out from the other two,
or use the default. The size search can be stopped; it finds a size that fits with your formula, not a proven largest one. A message
also appears when the formula gives no usable position.

![The app asking for a missing unit size](docs/images/ask-missing.webp)

### Stop, reload, undo
**Use it to** change your mind without losing anything.
**No picture:** these are buttons you already know.

- "Pause" keeps your place. "Stop" ends the sweep and keeps the best of the attempts that are done.
- Your settings are there again after a reload. "Usual settings" gives every setting its usual value, and "Undo" brings yours back.
- A drawing you closed without using it waits in the drawing window.

## Choose the goal
**Use it to** place a set number of units, fill a container (Fill) or find the smallest container (Fit).
**Steps:** choose a Goal, then Start Sweep. Fit has a [known limit](KNOWN_ISSUES.md) at high counts.

![Fill result: as many units as fit, in rows](docs/images/fill-mode.webp)

- Fill and Fit also try rows, and the better one wins. Untick "Try rows as well" under Placement to see what your formula does alone.
- In Fill the attempt with the most full-size units wins, then the one that covers most; small fillers do not count.
- In Fit, rows search first and the formula then has to beat them. A formula that has lost is not worked out to the end.
- **A few circles in a round container** lie closest in no rows and on no spiral. For up to 61 of them, Fill and Fit also push them together again and again and keep the best try. Up to 31 circles this comes within 0.4% of the best known size. The results say "Close together, found by trying".
- "Place this many units" always follows your formula.

![Fit result for five circles](docs/images/fit-five.webp)

## Shape the container
**Use it to** match a real outline: circle, square, hexagon, a rectangular sheet or a border you draw.
**Steps:** choose a Container. A rectangle asks for its width and height. The small picture beside Start Sweep shows the container with one unit at the same scale.

![A sheet of 300 by 200 mm, filled](docs/images/sheet.webp)

## Shapes
**Use it to** choose what is filled, with what, and what stays empty.
**Steps:** choose a shape under "Shapes". "Draw your own" beside the container or the unit, and "Add some" beside the areas to keep free, open the [mini studio](#the-mini-studio) for that one.

![Container, unit and areas to keep free, each with a small picture](docs/images/shapes.webp)

The small pictures show what each is now. All numbers are below, under "Size and units".

## The mini studio
**Use it to** draw the container, the areas to keep free and the unit, all in one window.
**Steps:** open it from [Shapes](#shapes). Choose at the top what you design, take a tool at the left, and press "Use" at the right.

![Painting an area to keep free, with the settings of the brush at the side](docs/images/studio-brush.webp)

| Tool | Key | What it does |
|---|---|---|
| Select | V | Moves, turns, mirrors and stretches a whole shape. Copies it too |
| Lasso | L | Draw a loop round some corners and areas, then drag or remove them. "Choose the others" turns the choice round |
| Pen | P | Corner after corner. Drag one to move it, click a side to add one |
| Freehand | F | The whole shape in one go |
| Shapes | S | Ready-made shapes, your last drawing, and the container you have |
| Formula | M | An outline from a rule, such as `1 + 0.15 * cos(6 * a)` for a flower |
| Brush | B | Paints areas to keep free, or rubs them out. On a border or a unit it adds to the shape or cuts from it |
| Round area | O | A bolt hole, a knot, a stain |
| Picture | I | Traces a shape in a photo or a scan |

- What a tool can do unfolds at the right while you use it. The panels below it fold, and say what they hold.
- With the brush, Shift paints straight, Alt does the opposite, and `[` and `]` change its size.
- "Reverse" keeps everything free that was not, and turns the areas into the room.
- You can go from container to areas to unit without closing the window. "Use" puts everything you drew in place.
- "Sizes in", under "Size and units", switches between millimetres, centimetres and inches. The drawing stays as it is.

**Make it yours:** "Arrange" at the lower left leaves tools and panels out and changes their order. "The usual arrangement" brings everything back. Plugins can add tools and panels, or replace the ones there are ([guide](docs/PLUGINS.md#tools-and-panels-of-the-mini-studio)).

![Choosing which tools and panels you see, and their order](docs/images/studio-arrange.webp)

## Draw your own border
**Use it to** fill a shape of your own: a scrap of leather, an odd sheet, a room.
**Steps:** press "Draw your own" beside "Container", make the border, and press "Use this border".

![An L shape with rounded corners, 300 by 200 mm](docs/images/drawing-board.webp)

| Way | How |
|---|---|
| Pen | Click corner after corner, then the first one again. Drag a corner to move it; click a side to add one |
| Sizes | Type the length and direction of a side, the place of a corner, or the width and height of the whole border |
| Shapes | Start from a rectangle, oval, hexagon, L, U, T, plus, star, triangle, cut corners or half circle, or from the container you have, and change it |
| Freehand, Brush | Hold and draw the border in one go, or paint it. The brush also adds to a border and cuts from it |
| Picture | Open a file and click on the shape. For real sizes, press "Set its size", click two points and type their distance |

The green circles show how plain rows would fill it. They are a look ahead; your formula may hold fewer. Under "Filled with" you can try another unit. Ctrl + Z takes a step back.

![The edge of a shape found in a picture](docs/images/drawing-picture.webp)

## Turn, mirror and stretch
**Use it to** set a border, an area or a unit straight, askew or the other way round.
**Steps:** in the mini studio take "Select". Drag the shape to move it, the round handle to turn it, a square one to stretch it. Or use the buttons at the right.

![A border turned by 20 degrees, with its handles](docs/images/drawing-turn.webp)

- Turning eases into every 15 degrees. For any other angle type the degrees and press "Turn".
- "Lay it flat" turns the shape until its longest side is level. It is made for shapes from a tilted photo.
- A handle on a side stretches one way; a handle in a corner keeps the proportions.
- The areas to keep free move, turn and mirror with their border, unless you switch that off. They keep their size when the border is stretched.
- Ctrl + C and Ctrl + V copy a shape, also from one kind to another. The keys `[` and `]` turn by 15 degrees.

## Keep areas free
**Use it to** leave out bolt holes, knots, stains or anything else units must not cover.
**Steps:** press "Add some" beside "Areas to keep free". Hold at the middle of the area and drag outward for a round one, paint it with the brush, or press "+ Drawn area" and click its corners. Then press "Use these areas".

![A sheet with four bolt holes and a damaged spot kept free](docs/images/keep-free.webp)

- Every size and place can be typed. "One in each corner" and "Repeat round the middle" make the rest of a pattern.
- The edge margin counts around these areas too.
- With "Fit" the container shrinks or grows around them; the areas stay where they are and keep their size.
- A shape found in a picture can bring its openings along: press "Keep the openings in it free".

## Units of other shapes
**Use it to** place squares, rectangles, hexagons, triangles, pentagons, octagons or capsules instead of circles.
**Steps:** choose one beside "Unit", under "Shapes", and give its size below. Everything else works as with circles.

![Pentagons in rows, every second one upside down](docs/images/unit-shapes.webp)

- "How units stand" says whether each one is turned as it fits best, all stand the same way, or all point away from the middle.
- "In rows, without a formula" looks for the pattern with the least room between units. For triangles, squares, rectangles and hexagons nothing is left between them. For a shape with dents there may be a tighter one that it misses.
- Where a border runs askew or an area is kept free, rows leave room. More units go there, if they fit.
- The formulas work too: each unit goes to the nearest free place where it touches others, if possible two at once, turned to lie against them.
- These units never overlap. They can touch or keep a gap.
- "How good is it?" shows a limit by area only: no table of best layouts exists for them here.

## Right-click
**Use it to** reach what you can do with the thing under the pointer.
**Steps:** right-click a picture, a setting, a drawing, a kept run, or a tool on the home screen. On a touch screen press and hold. With the keyboard, press the menu key or Shift + F10.

![The menu in the mini studio](docs/images/right-click.webp)

- Everything in a menu also has a button somewhere. A menu is the short way.
- **"What is ...?"** says in a sentence or two what a word means, and "Read more" opens its whole chapter beside your tool ([more](#what-is-what)).
- On a setting it says what the setting does, puts its usual value back, or plans a sweep set that tries several values.
- Text boxes, links and marked text keep the browser's own menu, for copying and pasting. Shift + right-click brings it anywhere.
- Safari on an iPhone or iPad does not tell a page about a long press, so the menu does not open there.

## Draw your own unit
**Use it to** place parts of any shape, such as brackets, letters or leaves.
**Steps:** press "Draw your own" beside "Unit". Draw as you would a [border](#draw-your-own-border), then press "Use this shape".

![A rounded bracket in the mini studio, with its neighbours around it](docs/images/drawing-unit.webp)

- The green neighbours show how the shape fits together with others like it. The text says how much they cover side by side, and how many your container would hold.
- A unit can have 64 corners. A finer drawing is made simpler, and the window says how far a line may have moved.
- "Fit" and the size search keep its proportions. To change its size, type another width or height in the window.
- "How many fit" has the ready-made shapes only.

## What is what?
**Use it to** find out what a word on the screen means, without leaving what you do.
**Steps:** right-click a word or a setting, then "What is ...?". Or press "What is what?" at the top of any tool and choose a word from that page.

![The word "Unit radius" explained, and the other words on the page](docs/images/what-is-what.webp)

- First a sentence or two. "Read more" opens the whole chapter of the [Textbook](#textbook) beside your tool.
- The explanation stands once, in the Textbook, and every screen points to it. So it says the same everywhere.
- On an iPhone or iPad use "What is what?", because a long press opens no menu there.

## Audit
**Use it to** know whether a result is right without having to believe the engine.
**Steps:** nothing to do: every result is audited by itself. Press "How" beside it to see who looked and what they found.

![Two ways that share nothing with the engine looked at this layout, and both found nothing wrong](docs/images/audit.webp)

| Way | What it does | In common with the engine |
|---|---|---|
| Measured with a ruler | Measures every gap with plain geometry | Nothing |
| Counted with points | Throws 40,000 points evenly and asks what each one lies in. It checks the covered share too | Nothing |
| Whole numbers only | The same sums without rounding a digit, for circles and balls | Nothing |
| The engine once more | Works the whole run out again from its recipe. It notices a changed file, never a mistake of the engine | All of it |

- **Tick the ways you want** and press "Audit with these". Plugins can add more; plugin ways are labelled `(from plugin: <name>)` in results, logs, and verdicts.
- **When two ways disagree, nobody is right by default.** The layout is in question, and so are the ways. You can ask one more way, or accept it as it is with a reason, which stands beside the result from then on.
- **Every audit is written down** in [Saved](#saved), under "Audits": what was asked, who looked, what they found, how long it took. "Earlier audits" lists them. A log grows for ever; its older parts are packed and only read when you ask.
- **A run you open from a file** is audited at once, by ways that run nothing from it.
- **Switched off** under "Settings", every result says "Not audited".
- **The Calculator** works each line out a second time, with fractions or with 40 digits. Try `0.1 + 0.2 == 0.3`: the two do not agree. In **Engine** and **Bodies** the counter wheel is the audit; press "Audit it".

## Saved
**Use it to** find everything you kept: runs, cut files, pictures, projects, notes, looks, artworks (`Art` shelf) and logs.
**Steps:** press the small circle "Saved" on the home screen. The basket shows the newest files below your notes.

![Saved, with one search, its shelves and the newest files](docs/images/saved.webp)

- **Every "Save" in PlayCED** downloads the file as before and keeps a copy here. "What Save does" changes that to one of the two.
- **Leave no trace this time:** switch on the session-only toggle in Saved to skip audit log writes and Saved copies for the current tab session (downloads only).
- One search looks through all of it. The shelves are folders; rename a file with a "/" in its name to make one of your own.
- "Open" takes a file to the tool that reads it, or shows a text or a picture here.
- "Throw away" puts it into the bin, and "Bring it back" is one press away.
- **"Backup of this browser"** writes your projects, notes, looks and settings into one file, because a browser can forget them.
- "Take all as a zip" gives you everything for another computer.
- "Where it is" names the folder on your computer. Nothing in it leaves by itself.

## Place in rows
**Use it to** fill a space as full as plain rows allow, or to see how a formula measures up.
**Steps:** choose "In rows, without a formula" under "Placement" and start a sweep. The goal "Fill the container" gives the most.

![A sheet filled with staggered rows](docs/images/rows.webp)

Staggered rows are the densest way to lay equal circles on an endless plane. In a container the edge decides, so PlayCED tries staggered and straight rows, side to side and upright, from the corner and around
the middle, and keeps what holds the most units. More attempts try more places for the rows. For a handful of units, or along a round edge, a freer layout can hold one or two more.

To put rows beside the formulas, press "Compare with other formulas" in the results and leave "In rows" ticked.

## Work in real sizes
**Use it to** design in millimetres, centimetres or inches instead of plain numbers.
**Steps:** choose "Sizes in" under "Size and units". Type sizes in that unit. The line below says how far things measure across.

![A layout in inches, with an edge margin and a ruler in the corner](docs/images/real-sizes.webp)

Every screen then shows real lengths and areas, pictures get a small ruler, and "How many fit" uses the same unit. Changing the unit changes only how sizes are
shown, never the layout: PlayCED counts in millimetres and a saved run says so, so it opens at the right size for someone who works in another unit.

"Edge margin" keeps a strip free along the edge of the container, also when you fill it or look for the smallest one.

## Control growth and spacing
**Use it to** change the pattern: editable `r(n)` and `θ(n)` with presets, overlap or a required gap, clumping and gap filling.
**Steps:** open "Placement" in the sidebar, change values, run.

Small fillers go in first, clumping pulls everything inward, and the gaps that opens are filled again. "Fill the gaps after every force"
also fills between forces; it is off by default and only matters once two or more plugins move units.

![A sweep with a required gap between units](docs/images/spacing-gap.webp)

A gap or an overlap is set under "Placement", or in "Tolerance & Clumping", which changes the same setting. Units are placed with it. The
summary of the results reads it back: "Closest units" is measured on the finished layout.

The card at the end of the sidebar says how clumping is set and opens its window.

![The sidebar card of Tolerance & Clumping](docs/images/sidebar-card.webp)

## Read the results
**Use it to** see the winner, its numbers, the efficiency of every attempt, and how the layout was built.
**Steps:** press "Results", or "See the results" after a sweep. "Wide view" makes the layout or the replay large. "Exports" at the top jumps to saving and
comparing. "Main screen", Esc or the browser's Back button lead back.

![Results for a circle](docs/images/results-circle.webp)
![Results for a hexagon](docs/images/results-hexagon.webp)

### Look at every attempt
**Use it to** see how each attempt did, and what it looked like.
**Steps:** point at a dot in "All attempts" for its layout and numbers. Click it to see it large. "Back to the winner" leads back.

![The graph large, with the attempt you clicked beside it](docs/images/attempts-graph.webp)

- "Up" and "Across" say what the graph shows. Dashed lines mark what is known to be possible.
- While you look at another attempt, everything in the window is about that one, also the cut file and the table of positions. "Save run" always saves the whole run with its winner.
- A file that was saved with the steps of the winner only cannot show the others.

### Change it and run again
**Use it to** try a wider gap or a margin and see at once what it costs.
**Steps:** beside the summary, change a number and press "Run again". The results open again with the numbers from before beside the new ones. "Back to how it was" undoes it.

![Changing the gap in the results, with the numbers before and after, and whether it can be cut](docs/images/change-again.webp)

"Can it be cut?" below it needs one number, the width of your cut. When there is no room for the cut, it offers to place the units again with that room.

### Replay
The replay places one unit at a time and says what the formula asked for, where the unit ended, and how far apart those are. Small fillers come in one step;
choose "10x faster" or "same speed" to see them one by one.

![Wide view of the replay](docs/images/results-replay.webp)
![Replay](docs/images/replay.webp)

In a round container, tick "show the smallest possible circle". The dashed ring is a proven limit: no arrangement of the same
full-size units at the same spacing fits in a smaller circle. Beside it you see how much wider the circle around
them is now. Small gap fillers are not counted.

![Five units with the smallest possible circle as a dashed ring](docs/images/small-count.webp)

## How good is it?
**Use it to** know whether a layout can still get better, and by how much at most.
**Steps:** open the results. The panel stands beside the picture, and beside each answer of [How many fit](#how-many-fit).

![A layout beside its yardsticks](docs/images/yardsticks.webp)

| Bar | What it is |
|---|---|
| This layout | Your full-size units. In "Fit" the bars show the size of the container instead, and shorter is better |
| Plain rows | What staggered or straight rows would hold, worked out on the spot. "Place them in rows" tries it |
| Best known | The best layout anyone has published, for up to 100 circles in a circle. The link leads to the source. Not always proven |
| Proven limit | No layout can ever pass it. The true best often lies a little below |

Small fillers are not counted, because nobody has a yardstick for them.

## Take a run with you
**Use it to** show a layout to someone without PlayCED, or use it in another program.
**Steps:** open the results and pick what you need:

| Button | You get |
|---|---|
| Save picture (under the layout) | A PNG of the finished layout |
| Save as video (in the replay) | A video of how it was built, at the speed and with the fillers you chose. It takes as long to make as to watch, so keep the tab in view |
| Save positions as a table | A CSV file with every unit's place and size, x to the right and y up from the middle of the container |
| Save formula as text | The formula, what its names stand for, and what it gave |
| Save run to a file | The whole run, which PlayCED can [open and check again](#save-open-and-check-a-run) |

Most browsers write the video as WebM, which plays in browsers and in players such as VLC. Some players show no length for it. Safari writes MP4.

**No picture:** the buttons are in the replay picture under [Read the results](#read-the-results).

## Make a cut file
**Use it to** cut a layout from real material with a laser cutter or CNC machine.
**Steps:** open the results and press "Cut file for a laser or CNC". Say whether you keep the units or the sheet, and how wide your cut is (the kerf). Save SVG or DXF.

![The cut file window, with the gaps that are too tight marked](docs/images/cut-file.webp)

The window says whether the layout can be cut, and why not if it cannot. Units that touch leave no room for the tool, so the first answer is often no. "Place them again with room for the cut" runs
the sweep once more with that gap and margin and comes back here. Gaps are measured by code of its own, and every file is read back and measured before you get it.

- **The units:** the lines move outward by half a cut, so each piece keeps its size. Round an outer corner the line is a true arc. **The sheet:** holes shrink by half a cut and the border grows by it, and the border is cut last.
- Tick "My cutting program moves the lines" if your program makes room for the kerf itself. The gaps are still checked.
- Fillers, holes and border are on layers of their own, in their own colours.
- A run in plain numbers asks how large 1 is.

DXF files cannot say their unit, so the file name does. Choose the same unit in your program, and compare one size before you cut. PlayCED does not know your machine or material: cut a test piece first.

## One summary everywhere
**Use it to** see at a glance what a run achieved: units placed, small fillers, share covered, container size, area left over, and whether the
layout is sound. In Fit it also says how much container was saved.
**Steps:** run a sweep. The line above the picture is the short version. "See the results" opens the full one. The run history and the
Save window show the same line, from the same source.

![The short summary above a finished layout](docs/images/summary-line.webp)

The check looks at every unit's size, every edge and every close pair, and says what it did not look at. Replaying the steps is a separate check.

**Swap or hide it:** "System & Settings", then "Screen Parts". Tick what you want in each place. A plugin can put its own summary beside this one or
instead of it ([guide](docs/PLUGINS.md#screen-parts)).

![Choosing which parts are shown where](docs/images/screen-parts.webp)

## Save, open and check a run
**Use it to** keep a run, share it, or prove it. Runs on the main engine can be saved, also the finished part of one you stopped.
**Steps:** press "Save run". Keep every attempt, or the winner's steps only for a smaller file. Up to 5 MB it is a plain `.json` file; above
that it is a zip of the same file, or tick the box for the plain one. "Open run" takes either.

Opening shows the run and checks it by replaying its saved steps: checksums, positions, overlaps, edges, efficiency and who won. It never runs the
formula in the file. "Rerun to check" does. It asks first when the formula is code; plain arithmetic
is worked out without running anything. A damaged file is refused with the reason.

The file also says how the run began and ended, who won and why, and what the engine remarked on the way. The replay check compares
that story with the result. Remarks from an opened run appear in the technical notes under the run history. Nothing is ever cut from
the log to save space.

![Save dialog](docs/images/save-export.webp)
![A run opened from a file, replayed and checked](docs/images/open-run.webp)

## Sweep sets
**Use it to** try many algorithms or settings at once instead of one change at a time, then see which wins.
**Steps:** press "Sweep set". Choose what to change: formula, target units, unit or container size, offsets, overlap or gap, container
shape, placement, gap filling, settling, or a setting of an installed plugin such as clumping strength. Tick the choices, or give a
range and how many values. Add a second factor to try every combination, then press "Start the set".

![Planning a set: target units from 28 to 83 with all six formulas](docs/images/sweep-set-plan.webp)

The set runs beside the page and leaves the run on screen alone. Pause it, close the page and resume later: the plan and the finished
runs stay in this browser. The chart and table fill in as it goes. Sort by any column, press "Show" to bring a run to the main screen,
or tick two runs to compare them.

![A finished set: efficiency by target units, one line per formula](docs/images/sweep-set.webp)

"Save set" writes one zip with every run and a `results.csv` for a spreadsheet. "Open run" takes that zip back for looking and
comparing. A set from a file is never resumed, because that would run formulas from the file. Every run in it is replayed first; one that does not match its own record is listed
without results. A set holds up to 10,000 runs. The browser keeps one set at a time, for all its windows: a second window asks before it
replaces a set and cannot touch one that is running.

A row marked "!" is a real run, but something was left out; rest the pointer on the mark to read what. If a size is missing, the planner asks for it.

## Compare two runs
**Use it to** see what a change did, or how a saved run differs from this one.
**Steps:** run a sweep, change something, run again and press "Compare". Or choose a saved run to compare with.

It says in one line which run is more efficient and at which step the two winners part ways, draws both over each other, and lists the
results, the settings that differ and the units that moved. Units are matched by the formula step that placed them.

![Two runs drawn over each other, with their results side by side](docs/images/compare-runs.webp)

## Compare formulas
**Use it to** see which growth formula suits your settings.
**Steps:** open the results, go to "Exports" and press "Compare with other formulas". Untick what you do not need and start the set. The engine runs every formula with your
settings, and the table ranks them.

![A sweep set that compares every formula](docs/images/series.webp)

## Run history
**Use it to** go back to any sweep you did: see it again, bring its settings back, or compare it with another.
**Steps:** press "Run history". The newest run is on top.

![Run history with a picture, the result and what changed for each run](docs/images/run-history.webp)

Each line says what came out, and below it what you changed since the run before. "Show" puts the run back on the main screen and checks it again.
"Use settings" fills the sidebar the way it was, plugin settings included. Tick two runs and press "Compare". "More" has the attempts, a name, "Run it again",
"Save to a file" and "Take away".

A sweep you stopped is kept with the best attempt it had finished, and says after how many attempts it was stopped. One that failed or was cut off is kept as a
recipe: its settings, without a layout. "Run it to the end" starts it afresh; the same settings give the same run. If something cannot be put back, such as a plugin that is switched off now, it says so before running.

After a restart, "Show last run" brings back the last one that has a result. The runs are kept in your browser, on your computer, and nothing is removed by itself.
"Clear" leaves the runs with a star, and you can bring the others back for a day. The browser keeps them for the address the app runs at, and clearing the browser's data removes them, so save a
run you want to keep for good to a file. Untick "Keep my runs in this browser" to keep no new ones.

**Pause:** while a sweep runs, "Pause" stops the work and "Continue" picks it up at the same point. (Fit cannot pause.)

**Technical notes** sit under the runs: details most people do not need, such as a recheck that cannot tell. They stay
there unless you tick "Expert mode", which also shows the newest one on the main screen. This browser remembers the choice.

## Projects
**Use it to** say what you want to solve and have the right tool open with it.
**Steps:** press Playcer on the home screen. Choose something new, or an example. "Projects" at the top of Playcer leads back here.

![Ways to begin, and examples for every tool](docs/images/projects.webp)

- **New:** many of one kind, different things in one box, balls in space, numbers and limits, just a calculation, a shape of your own, or a body in three dimensions.
- **Examples** in every tool: a camera case with foam, oranges in a crate, drones in a corridor, a wind farm at sea, a vase full of marbles, cost and material, and more. Dashed ones are on the roadmap.
- **"Keep"** at the top gives your question a name. It is then under "Your projects". "Save" there makes a file of it, and dropping that file on the home screen opens it.
- **Nothing gets lost:** a new project takes the place of the one before, and one press brings that back.
- **"+ Another kind of unit"** on the main screen goes on in the packing box, with your unit and your container.

A project holds the question and not the answer. The tool works it out again and checks it. To keep an answer, use "Save run".

## Studio: shapes
**Use it to** design containers, units and fillers with room to draw, and to hand them to the tools.
**Steps:** press "Studio" on the home screen. It opens into circles of its own. Press "Shapes" in the middle. Draw, then press "Use this".

![The circles of the Studio: Shapes in the middle, Blocks and the planned Game builder beside it](docs/images/studio-circles.webp)

![A gear from a formula, how gears fit together, and below it a container and a solid unit that wait](docs/images/studio-shapes.webp)

- **Every tool of the [mini studio](#the-mini-studio)** is here, at full size. What you arrange in one is arranged in the other, and tools that plugins add come along.
- **"Formula"** draws an outline from a rule: how far the edge is from the middle in every direction. Take a flower, a gear, an egg or a saw blade, and change its formula. It is in the mini studio too.
- **What you use waits below** as a container and a unit. Place it in Playcer, or keep it in the basket under a name.
- **A height makes a unit solid.** "Into the packing box" puts it there with its height and how many you need.
- **"As a filler"** puts in as many as fit in what the other things leave over.
- Drop a unit or a container from the basket here to change it.

"Solid" means one outline with one height. "Into a body" goes on with it in [Bodies](#studio-bodies), where shapes in three dimensions are free. The game builder and a bench for tools and faces are planned, so their circles are dashed.

## Studio: bodies
**Use it to** build something in three dimensions, print it, fill it, or see what wind and rain make of it.
**Steps:** press "Studio" on the home screen, then "Bodies". Take a body from "Start from", or press "+ Box" and the others at the top. Press a part to choose it. Drag it, or pull one of its three handles. Drag beside it to turn the view.

![A small car in the wind: the skin shows where the air is held up, and the chosen part has its handles](docs/images/bodies.webp)

- **Parts are worked through in order.** Each is added, cut away from what stands before it, or keeps only what is in both. The arrows in the list change the order.
- **"Melted on"** rounds the seam between a part and what stands before it.
- **"How often"** sets a part several times, in a circle or in a row: fins, spokes, holes, windows.
- **"+ Outline"** takes a gear, a flower or your own rule, and gives it a height or turns it round like clay on a wheel. "Into a body" in [Shapes](#studio-shapes) brings what you drew, and a unit from the basket can be dropped here.
- **Walls** make it hollow, and "Open at the top" takes the lid away. That is a container of your own.
- **Layers** stand around it. "Wind" shows where the air is held up and where it runs past. "Things that fall" says how many meet the body and how many stay on it. "Scenery" sets trees, blocks or stones around it, and the wind can feel them. "Balls inside" finds how many fit; the engine checks every one.
- **Degrees:** each layer goes from quick to fine. You choose, and nothing is made coarser behind your back.
- **It tells you what you did not ask:** that it is two loose pieces, that it would tip over, that it hangs above the floor. Often one press mends it.
- **"Cut"** takes the upper part away, so you see inside.
- **Take it along:** an STL file for a 3D printer, the picture, its outline and height into the [packing box](#packing-box), the balls as a run, or all of it as a project. "Note it down" writes what was found into the [basket](#the-home-screen).
- Keys: the arrows move the chosen part, Page up and Page down lift it, Ctrl and D copies, Delete removes, Ctrl and Z goes back. On a phone two fingers move and zoom.

The wind is ideal air: it does not rub and does not swirl. It is right in front of a body and wrong behind it, and it gives no drag. "What this is" under each layer says so in full. The most balls means the most that was found, not proven.

## The engine behind the layers
**Use it to** decide how the work of [Bodies](#studio-bodies) is done, or to watch it.
**Steps:** open "Engine" at the right of Bodies. Choose the number of cylinders and how they fire.

![A vase cut open with marbles in it, and four wheels of six cylinders that fired 1-5-3-6-2-4](docs/images/bodies-fill.webp)

- **Each layer is a card in a cylinder.** The cylinders fire one after another, and each firing does a fixed amount of work.
- **Only what your change touches fires.** Turn the wind, and the air itself is kept, because it was worked out for every direction. The layer then says "kept".
- **The firing order** is a pattern, a list such as 1-3-4-2, or a formula for cylinder k of n.
- **Wheels:** layers that need each other share a wheel, and every wheel has a thread of its own, so the picture stays smooth. They run beside each other, or one after another when the computer should stay calm.
- **"Speed"** slows it down until you can watch each firing.
- **The counter wheel** does everything once more in the opposite order. Both have to come to the same result, down to the last bit.

A long calculation asks before it begins, and "Stop" ends whatever works. The order and the speed decide when something is ready, never what comes out. "Save how it was worked out" writes the order, the degrees, what helped and a print of every result into a file. "What helps it here" opens the [Engine](#studio-the-engine-and-cards-of-your-own).

## Studio: the engine and cards of your own
**Use it to** let the engine work out something of your own, and to see what this computer can do to help it.
**Steps:** press "+" on the home screen, then "Run the engine". Or open the Studio, then "Engine". "Start from" has four examples, "New card" makes one of yours.

![Three cards that count golden points to find pi, the wheel that ran them, and what helped each card on this computer](docs/images/engine.webp)

- **A card is a rule for every whole number k** from one number to another, such as `1 / k^2`. It keeps one result: the sum, the mean, the least, the most, or how often the rule is true. "The least" and "the most" also say at which k. "Work it out once" is a card without k.
- **Cards further down use that result by its name.** Only what your change touches is worked out again.
- **Ten thousand million numbers** is the most for one card. When a rule has no value somewhere, the card says at which k and why.
- **This computer** lists its cores, whether it runs machine code, and its graphics chip, with the cards that gain by each.
- **A long calculation asks first.** It says how many steps it could take, about how long, and that it runs at full power. "Work it out" begins it and "Stop" ends it. Saved as a file, it can be opened on a stronger computer ([picture](docs/images/asks-first.webp)).
- **"How it is worked out"** under a card lists its steps in plain words. A step that is needed twice stands there once and says how often it is used. Below it are the instructions for the processor that were made from these steps. "The formulas behind it" shows the same for the wind.
- **"Measure it here"** runs each card alone and with each kind of help, and shows the times. The body is the one you have in Bodies. "Use the quickest" keeps the best way for each card.

| Help | What it is | The result |
|---|---|---|
| Helpers | Other cores do pieces of a card at the same time | the same in every bit |
| Machine code | The inner loop as WebAssembly, for the wind and your own cards | the same in every bit |
| Graphics chip | Thousands of cells at once, for the wind, through WebGPU | as exact, but not the same in the last digits |

Hardware decides how fast something is done, never quietly what comes out. That is why the graphics chip is off until you switch it on: it proposes, and the processor checks and finishes. With "Check with a counter wheel" the page says how far apart the two are.

## Studio: formulas from blocks
**Use it to** build the formula that places units, without writing one.
**Steps:** press "Studio" on the home screen, then "Blocks". Choose something to start with, or "Nothing". Press a place in the formula, then a block on the shelf. "Place it in Playcer" hands it on.

![The swirl as blocks, with what each one gives for unit 7, beside the picture](docs/images/studio.webp)

- **A formula has two parts:** how far a unit is from the middle, and in which direction.
- **A block takes in what was there.** Press a part, then "√ □", and that part stands inside. "Take it out" leaves an empty place, and "Keep only what is inside" removes the shell.
- **"What each block gives"** shows the number under every block. Move the slider to look at another unit, or press "Play" to see them come one by one.
- **Text and blocks are the same thing.** Change the text and the blocks follow. A number also takes a small formula, such as `2 * pi`.
- **The picture** shows the formula alone, with units that lie on each other in red, or what the engine makes of it.
- Dragging works too, and so does the keyboard: the arrows walk through the blocks, Delete takes one out, Ctrl and Z goes back.

It builds formulas for the flat side of Playcer. Blocks for rules, shapes and forces of your own come later. "Draw a shape instead" goes to [Shapes](#studio-shapes).

## Studio: art
**Use it to** paint, draw vector curves, edit photos non-destructively, and animate layered artwork with theme-token colors, per-layer erasers, live 2D tone curves, provenance, and process history.
**Steps:** press **Studio** on the home screen, then **Art** (or open `/art`).

![Art Studio showing the layered Honeycomb Emblem placeholder, left vertical tool rail, contextual Tool Options, and layer stack](docs/images/studio-art.webp)

- **Canvas-first Studio layout & resize handles:** a left vertical tool rail (matching **Shapes** Studio, drag buttons to reorder, dock Left/Right/Top via **Edit workspace…**) keeps the canvas primary, while a slim top dropdown bar (`File`, `Edit`, `View`, `More Tools`, `Window`) holds `Save As…`, Canvas Size, exports, guides, zoom, and niche tools. Drag `#railSplitter`, `#dockSplitter`, floating `#toolOptionsPane` corners, or `#canvasResizeHandle` to resize live.
- **Contextual Tool Options:** clicking any tool opens its dedicated Tool Options window on the right (separate from collapsed docks) with **Pin**, **Float** (draggable & resizable), and **Close**, paired slider + number inputs, and an editable `8×8` / `16×16` custom pattern grid.
- **Core and niche tools (14 `art_tool` cards):** `Select & Edit` (hit-test, drag to move, scale/rotate/flip, numeric X/Y, drag Pen Bezier nodes & handles with symmetric toggle/sharp reset/delete node, inline Text edit), `Brush` (`round`/`tapered`/`calligraphy`/`flat` nibs, per-point pressure & speed fallback, `taperStart`/`taperEnd` variable-width ribbons, `solid`/`soft`/`wash`, opacity, weight, textures), `Pattern & Stamp` (8 presets plus custom `8×8`/`16×16` editor), `Shape` (`circle`, `hexagon`, `rect`, `star`, `band`, `arc`, `polygon`), `Pen (Vector)` (cubic Bezier curves with sharp corners, drag handles, close-on-node-0/dblclick), `Lasso Select` (freehand/rect/ellipse clip, true clipped `fill` & masked erase inside, invert, convert to shape), `Gradient` (linear/radial layers), `Text` (first-class `"text"` layers with 7 offline fonts, 5 weights, italic, kerning `-4..24 px`, line height, align, rotation, outline), `Eraser` (isolated per layer), `Photo` (PNG/JPEG/WebP only; SVG data URLs rejected), plus **More Tools** niche additions (`Symmetry`, `Photo Morph`, `Red-Eye Fix`, `Eyedropper`).
- **Right-side collapsible docks:** **Layers** (open by default, `+ Text`, blend modes, duplicate, flip H/V, opacity, recolor, notes, right-click menu), **Tone & Color** (collapsed by default: 16 paired slider + number controls, presets, **Hold to Compare**, live 2D **Curve / Histogram / RGB** graphs), **Animation** (frames, FPS, onion skinning, play/pause, frames-to-Report slides), **History** (clickable snapshots), and **Provenance & Audit**.
- **Cross-studio copy/paste, Save As, guides, and exports:** `Copy Artwork` / `Copy Selected` / `Paste` move editable vector shapes from **Shapes** into Art Studio, send Art pictures to **Shapes** as labeled background trace overlays (not cut geometry), or paste into **Report**. `Save As…` writes to any PlayCED shelf/subfolder or your computer (honoring **Leave no trace**). Right-click works across canvas and layers. Erasing isolates per layer via offscreen canvas and SVG `<mask>` export. Optional non-destructive `room`/`thirds` guides stay out of exports. Exports PNG, SVG (gradients, tapered ribbons, cubic Bezier, clip paths, `8×8`/`16×16` textures, styled `<text>`), or JSON into the `Art` shelf of [Saved](#saved).
- **Placeholder & makeup:** ships with the in-house `"Honeycomb Emblem"` placeholder (`CC0-1.0 (placeholder)`, [KI-71](KNOWN_ISSUES.md)) until personal artwork is added. Press **See makeup** to inspect layers and tokens or save them to Notes.

![Art Studio Tone & Color dock showing live 2D tone curve, histogram tabs, and paired slider controls](docs/images/studio-art-tone.webp)

## Prompt and attribution ledger
**Use it to** log prompts, ideas, credited AI models, delivered outputs, and `built_on` provenance chains without hunting through old chat exports.
**Steps:** run `python3 tools/log_prompt.py add --to "Gemini" --release "0.9.3.0" --kind release --summary "..." --built-on PL-0007` (zero dependencies, Python stdlib only).
**No picture:** command-line tool with no screen of its own.

- **Commands:** `add` appends a validated `PL-NNNN` entry to `data/prompt_log.json`; `list` filters by model, release, or kind; `lineage <id>` displays upstream (`built_on`) and downstream trees; `check` verifies schema, dates, dangling refs, and acyclicity; `sync-citations [--write]` writes a model summary into `data/citations.json` **without** flipping `record.complete`.
- **History seeded:** `data/prompt_log.json` starts with verified lineage entries `PL-0001` through `PL-0009` covering Gemini (V1.06–V1.08), Claude Sonnet 5.5, ChatGPT, Claude Opus 5.6, Grok, Claude Opus 5.5, Gemini `0.9.2.0`, Gemini `0.9.3.0`, and Gemini `0.9.4.0`.

## Studio: project showcase
**Use it to** walk one artwork through Art Studio, Report process slides, and an honest claim-audited advertisement side by side.
**Steps:** press **+** then **Project showcase** (or open `/showcase`).

![Project Showcase comparing Example placeholder artwork with your saved piece](docs/images/project-showcase.webp)

- **Example vs Yours:** compare the built-in `"Honeycomb Emblem"` placeholder against your saved Art Studio piece with hover/focus preview or the split slider (never auto-advancing).
- **Process, claims, and staleness:** displays a 5-step process strip, a tied-artwork ad card with live `claimAudit` badges (`number`, `source`, `opinion`, or `Says who?`), and a staleness banner whenever your saved Art Studio piece changes after pinning.
- **Honest frames:** links directly to Shapes and Report while showing planned Studio rooms (`Game builder`, `Tools and faces`) as dashed frames. Press **See makeup** for formulas, provenance, and Textbook links.

## Packing box
**Use it to** put different things into one box, bare or with foam around them.
**Steps:** press Playcer on the home screen, then "Different things in one box". List what goes in: a rectangle, a circle, or a shape you draw. Say how many there are. Then press "Pack the box".

![Two boxes, three round tins and a bracket in foam, with the squares to pull out](docs/images/box.webp)

- **Each thing has its own room:** "Free on every side", how it may be turned, and its height if that matters.
- **"As many as fit in what is left"** makes a thing a filler. It goes in last and takes no place from the others.
- **Foam with squares to pull out:** the picture shows which squares come out, and how many. Enough foam stays between two holes and along the walls.
- **Foam to cut:** save the holes as SVG or DXF, moved by the width of your cut.
- **The box:** use the one you have, or find the smallest. Room that is left over is shared out, so everything lies well protected.
- **Your own shape:** draw it corner by corner on a grid, or drag a unit over from the basket.
- **Take it along:** a drawing at true size to lay on the foam, the positions, the picture, or the run as a file.

The engine checks every place: no overlaps, all inside. The smallest box is the smallest that was found, not proven. It packs one layer, seen from above, in a rectangular box.

## Three dimensions
**Use it to** see how many balls fit into a box, a tube or a ball, and how they lie.
**Steps:** press Playcer on the home screen, then "Balls in space". Choose what you want to know, type the sizes, and press "Place the balls". Drag the picture to turn it, and move "Cut at height" to look inside.

![Balls in a box, cut open, with the slice from above and how full each height is](docs/images/space.webp)

- **What you can ask:** place this many, fill the container, or find the smallest one. For a box and a tube the smallest can also mean "only its height": how high has it to be?
- **How they go in:** in neat layers, poured in like real balls, or by a formula of yours. "Try the other ways too" shows all three beside each other.
- **Press a ball** to see where it lies and which ones it touches.
- **"How good is it?"** holds the layout against poured and shaken balls, the densest there is, and the number that can never be passed.
- **Take it along:** positions for a spreadsheet, the picture, or the run as a file. "Open run" checks every ball again.

Every ball is checked by the engine: no overlaps, all inside. The smallest container is the smallest that was found; for 2, 3, 4, 8, 9, 13, 14, 27 and 32 balls in a cube it is as small as the best that is published.
It places balls of one size, up to 20,000. Other shapes and more dimensions come later.

## Calculator
**Use it to** work something out as on any calculator, and see why the answer is what it is.
**Steps:** press "Calculator" on the home screen. Type, or press the keys. "=" keeps the line on the tape.

![Keys on the left, every step with its reason in the middle, the tape on the right](docs/images/calculator.webp)

- **It reads what people write:** `2pi`, `3(4 + 5)`, `√16`, `5²`, `200 + 10%`, `sin(30)` in degrees. It counts while you type.
- **"Why it is so"** shows every step in order, with the rule behind it: "Times before plus", "Brackets go first".
- **"What if a number were another one?"** Press a number of your line and move it. The curve shows the answer along it. Below stands from where to where there is an answer at all, and why not beyond.
- **"Looks like"** tells when an answer is a fraction, a part of π or a square root: 0.7071 looks like √2/2.
- **Names:** `side = 3 * 4` keeps 12 as `side`. For a name it does not know, it asks for a number.
- **"Formulas to take"** has the usual formulas, the ready-made blocks, and what you built in the [Studio](#studio-formulas-from-blocks).
- **"Make a sheet of it"** turns the tape into a [formula sheet](#formula-sheet), where one changed number changes every line.

The engine does the sums with the same formulas as everywhere in PlayCED, and nothing you type can run as code. "From where to where" is found by trying, up to ten times the number, so a very narrow gap can be missed.
"Formula sheet" and "How many fit" stand at the top of the calculator.

## Formula sheet
**Use it to** try a formula and a rule of your own on an example, about anything: paint, circles, a swing.
**Steps:** press "Calculator" on the home screen, then "Formula sheet". Pick a starting point or an empty page. Write one step on each line, such as `area = width * height`, and a rule,
such as `cost <= budget`. A box appears for every number that is missing. The report follows as you type.

![A sheet about paint and its report](docs/images/formula-sheet.webp)

The report says what comes out, whether the rule holds and with how much to spare. "What matters most" changes each number alone and shows how far the answer moves. Beside it stands how far that
number can go before the rule breaks, or what would mend it. Press a number to see the answer along it. "Step by step" shows every line with its numbers filled in.

"Keep this example" puts it in a table below; change the formula and all kept examples are worked out again. "Save" writes a small file that anyone can open here. It holds text and
numbers only, and nothing in it can run as code. The report is about your example; it is not a proof for other numbers.

## How many fit
**Use it to** get a quick answer: how many fit, how small the container can be, how large a unit can be.
**Steps:** press "Calculator" on the home screen, then "How many fit". Pick a question, fill in what you know, press Calculate.
Leave out a value and it offers to work that one out.

![Three answers about units and a container](docs/images/fits.webp)

Each answer shows the layout, the summary and the layout check. "Your calculations" keeps them while the page is open: show one again, change its
question, save it as a run for the main screen, or copy the whole list into a spreadsheet. "More settings" holds overlap or gap, the formula and the rest.
Answers found by searching say so; they are not proven to be the smallest or largest. It places units [in rows](#place-in-rows) unless you choose a formula under "More settings".

This page uses the engine alone. The main screen also runs plugins such as clumping, so its answer can differ.

## Report
**Use it to** show others what you found: tie everything to your main idea, then read the same work as a page, a sheet or a presentation.
**Steps:** open Report from the home screen, choose what you want to make, and write your question or main idea. Or press an example first.

![A web: the question "Why do bees build hexagons?" in the middle, tied with strings to a text, a sheet, a shape and a presentation](docs/images/report-web.webp)

- **The web:** your main idea stands in the middle. Texts, sheets, pictures, shapes, layouts, files and a presentation are bubbles around it. "+" adds one and ties it to the bubble you chose.
- **Strings:** pull the green hand of a bubble to another one. A string takes words, "leads to" or "costs less near", so it says how two things belong together. Several strings may lead to one bubble.
- **Move a bubble** and it stays there. "Put in order" lets a rule place them again. Drag the ground, use the wheel or two fingers, or press "See all". From far away only the names stay, and they get larger, so a web of 100 bubbles can still be read.
- **Pattern lens and analysis:** press **Layers** to filter the web by **All**, **Attention**, **In report**, **Depth**, or **Evidence** (and by part kind). `PLAYCED_WORK.analyze()` organizes dense reports into **Trust**, **Structure**, and **Craft** layers inside **Check** with noise clustering, a **Patterns & multi-dimensional summary** panel, and **Save analysis to Notes**.
- **By keyboard:** Tab goes from bubble to bubble, the arrows move one, Enter opens it at the side, Del takes it out. Ctrl+Z goes back a step, as often as you like.
- **"From Saved"** brings what you kept: a layout with its numbers and what the audit says, a table, a picture, a text, or another work of yours: "Present it" shows its presentation right there. In the results of Playcer, "Into a report" hands over the run you look at.
- **One work, four faces:** Web, Report, Sheet and Presentation at the top show the same parts. A correction is made once.
- **Keep** puts the work into [Saved](#saved). Until then it is remembered in this browser, also when you close the window. **Save as** gives a page to read or print, the web as a page, slides, or the work itself. Each is one file that needs nothing else, not even the internet. Ctrl+P prints what you look at, without the buttons.

![Report web with the Pattern lens panel open and Depth selected](docs/images/report-patterns.webp)

### The page to read
**Use it to** write what a reader needs, with numbers that stay true.
**Steps:** press "Report" at the top. Press a text to change it.

![A page with an amber number: 703.30, now 815.30, because a price in the sheet has changed](docs/images/report-page.webp)

- **A number is tied to its calculation.** While you write, "Put in a number" lists every total of your sheets and every count of your layouts. When one changes later, the text shows both, amber: "703.30 (now 815.30)". It never changes behind your back. Press it to take the new one.
- **Let a rule write it:** a summary, how it was done, what belongs together, what is still open, what was left out, sources. These parts have a line at their edge until you press "I have read it" or change a word. At the end stands how much a rule wrote.
- **What was left out** names the parts you took out of the report and how many runs you made in all, so nobody thinks that the best one was picked in silence.
- **"Check"** lists what deserves a look before anybody else sees it: old numbers, empty parts, a formula that fails, a row without its reason. It stops nothing.

### The sheet
**Use it to** calculate with rows, and see at once where a number comes from.
**Steps:** press "Sheet", or paste a table from any other program into a cell.

![A sheet for a garden shed with one formula at the top of each column, a reason for the number you point at, and a chart](docs/images/report-sheet.webp)

- **One formula for a column,** at its top and in words: `price * count`. It holds for every row. `sum_cost`, `mean_cost`, `min_cost`, `max_cost` and `count_cost` stand for a whole column, `before_cost` for the row above.
- **A row that has to differ** gets a number of its own and a reason. It is amber, and the reason goes along into the report as a footnote.
- **Press a cell** and it says how it came about: the formula, then the same with its numbers.
- **Every number is worked out a second time** with fractions, by other code. A sheet says when the two do not agree.
- **A number that does not fit in,** twenty times the others, is pointed at once: is that right? An empty cell stays empty and is never taken for 0.
- **Charts:** bars, a line or points, with at most three columns, always from 0 where length says how much. Point at a bar for its number.
- **Patterns in this sheet:** a collapsible sidebar panel lists strong numeric column correlations (`|r| >= 0.75`).
- Give a column another name and every formula and every text goes along.

### Presenting
**Use it to** tell it to others, one step at a time.
**Steps:** press "Presentation", look through the steps, then "Present".

![A walk through a web: one bubble large at the left, and beside it a chart with its sentence](docs/images/report-show.webp)

- **A walk through the web** goes from bubble to bubble, with what is in them beside it. **One slide after another** is the plain way. Both use the same steps.
- **The steps are proposed** from the branches of your web. Change their order, their titles and what each one shows, or add your own.
- **While presenting:** arrows, space, or a press on the right or left. N shows your notes, Esc ends it. With "Less movement" nothing flies.
- Nothing turns or tumbles on the way, because that makes some people dizzy.

## Playground
**Use it to** play. The first game is "Make room".
**Steps:** press "Playground" on the home screen. Choose how many coins. Push them around, then press "Press together".

![Ten coins in a ring, against the engine and the best known](docs/images/playground.webp)

- **The ring** always holds all your coins. Make it as small as you can.
- **"Press together"** finds the best place near your layout, never a quite different one. That part is yours.
- **You play against the engine,** which has to follow a formula or rows. It can be beaten. "Show the engine's layout" lays its coins over yours.
- **Three stars** are as good as the best layout anyone has published. Where it says "Proven", nobody can do better.
- By keyboard: N and P choose a coin, the arrows push it, Enter presses, Z goes back.
- "Ask Playcer the same question" goes on with your number of coins in Playcer.

A game of your own and "Rescue this" are planned. The best known sizes come from [Packomania](SOURCES.md).

## Playground: ideas
**Use it to** explore mathematical experiments separately from the games: circles vs primes, the `1/sqrt(n)` cover line with fillers, which primes each lattice lets through, and stacking from 1D to 4D.
**Steps:** open Playground, then choose **Ideas** (or open `/ideas`).

![Playground Ideas showing the Circles and primes interactive chart and three-way unit switch](docs/images/playground-ideas.webp)

- **Three-way unit switch:** view counts with **Circle 1 across** (default), **Circle radius 1**, or **Container 1 across**. Your choice persists across visits (`localStorage["playced_ideas_unit_v1"]`).
- **Four interactive tabs:** *Circles & primes* (detrending, Pearson & average-rank Spearman, fake-primes test), *The line & fillers* (honeycomb clearance slider), *Prime sieve of dimensions* (5 lattices up to 200), and *Stacking 1D to 4D*.
- **Inspectable makeup:** press **See makeup** to inspect formulas and save notes, or **Walkthrough in Textbook** for the guided `ideas-lab` chapter. Every theorem cites its source in [SOURCES.md](SOURCES.md).

## Textbook
**Use it to** read up on something: how a tool works, why things fit the way they do, or how to set up a problem.
**Steps:** press "Textbook" on the home screen. Choose a chapter. "Show me" lights up the place in the tool beside it.

![A chapter on the left, and the place it talks about lit up in Playcer](docs/images/textbook.webp)

- **First steps** walk through a tool. The tool stands beside the book, and "Show me" puts a frame around the button a step talks about.
- **The ideas:** why circles leave gaps, why one hair too large costs a whole row, what the edge and the cut take, coins in a ring, the sunflower, and balls in layers. Every figure moves.
- **The engine:** how to let it count for you, and why the order of its cylinders never changes an answer.
- **Set up a problem:** what to write down first, how to guess before you ask, seven short questions, and what to do when money decides.
- **Words** says what unit, kerf, seed and the others mean here.
- A question takes a number or a calculation, such as `104 - 91`. "Tell me" shows the way to the answer.
- A tick marks what you have read. "Find a word" looks through everything.

![A figure that moves: discs on a sheet, and the number that jumps](docs/images/textbook-figure.webp)

Every number that comes from someone else names its source at the end of the chapter. The Textbook is for reading on your own. The Classroom, for assignments, is planned.

## Plugins
**Use it to** add or remove parts of the app, with hot reload, and test a plugin before installing it.
**Steps:** "System & Settings", then "History & Health", lists every plugin with what it does. "Switch off" takes one out at once and "Switch on" brings it back, without a reload. The list is saved in `.fdip_disabled.json` beside the app, so every host on the machine agrees. To test one first, press "+" on the home screen, then "Sandbox", paste it or start from a template, and press "Test it". "Add to PlayCED" saves it when it passes. While it is tested, a plugin has no files, no network and nothing the browser keeps, and it is stopped after 8 seconds. Once added it can reach your runs and settings, so add only what you trust.
"Sync New Plugins" loads new and changed plugins without a page reload. The old version is taken out completely first. If a new version cannot start, the one that worked is kept and you are told. No plugin can take the place of another by accident: if a name is taken, the newcomer does not start and "History & Health" says whose it is.

![Module list](docs/images/history.webp)
![Sandbox testing a plugin](docs/images/sandbox.webp)

**Make your own:** "Start from a template" in the sandbox has a small one that runs. "Write it with an AI" makes one text out of your wish, the rules, the skeleton, every function and the guide. You copy it and give it to the assistant you like; PlayCED sends nothing. What PlayCED passes on is under the AGPL or an approved license like it, so a plugin says its license and whose work it uses. The [guide](docs/PLUGIN_AUTHORING.md) also says what you can count on: a plugin names the number of the plugin API it was written for, and nothing it uses is taken away while that number stays.

![What the sandbox copies for an AI](docs/images/ask-an-ai.webp)

The plugins that come with PlayCED:

<!-- plugins:start (written by tools/generate_api_surface.py) -->

| Plugin | What it does |
|---|---|
| **Audit** (`audit.js`) | Has every result checked by ways that share nothing with the engine, and says what they found. You choose which ways look at it, and other plugins can add some; When two ways disagree, nobody is right by default; Every audit is written down in Saved; Switched off, every result says that it was not audited. |
| **Change and run again** (`change_and_rerun.js`) | Change the gap, the margin or the number of units from the results, and compare. Smallest gap between units, room along the edge, number of units, small fillers; Says what the change brought; One press goes back. |
| **Compare formulas** (`step3_series.js`) | Compares formulas in a sweep set, with your settings, and adds four more to choose from. Every formula run by the engine itself; Four extra growth patterns; Save the run, its positions as a table, or its formula as text. |
| **Cut files** (`cut_files.js`) | Writes a layout as SVG or DXF for a laser cutter or CNC machine, after checking that it can be cut. Cut out units of any shape, or cut them as holes; Makes room for the width of the cut; Material left over, length of the cut and cost; Refuses a layout that cannot be cut, and offers a way to mend it. |
| **Examples** (`examples.js`) | Real questions, ready to run: brackets from a scrap sheet, coins on a tray, a wind farm and more. Try one with a single press; Your own settings wait, and come back with one press; Every number from someone else names its source; Other plugins can add their own. |
| **Graph of all attempts** (`step2b_graph.js`) | Shows every attempt as a point you can look at. Point at an attempt to see its layout and numbers; Click it to see it large, and go back to the winner; Choose what each axis shows; Lines for what is possible; The same as a table. |
| **History and health** (`version_history.js`) | Lists the plugins, shows their health and switches them on and off. What each plugin does; On and off without a reload; A log of changes. |
| **Into a report** (`to_report.js`) | Hands a finished run to Report, with its picture, its numbers and what the audit says. One press in the results; The run is kept in Saved, so somebody else can do it again; Its numbers can be used in every text of the report. |
| **Menus and sidebar** (`core_ui_layout.js`) | Gathers the system buttons in a menu and folds or hides the sidebar. The System & Settings menu; Sidebar sections that fold; Side tab, also on the H key; A sidebar card for each plugin that asks for one. |
| **Mini studio** (`drawing_board.js`) | The window to draw your own border, areas to keep free and units. Its tools are parts that can be arranged, left out or replaced. One window for the container, the areas and the unit; Tools at the left, what the chosen one can do at the right; Shows how many units would fit while you draw; Shows how a unit fits together with others; Undo, redo, and your last drawing is kept; A menu on right-click; Arrange: your own order of tools and panels. |
| **Plugin sync** (`hot_reload_plugins.js`) | Loads new and changed plugins without reloading the page. Sync New Plugins button; Auto-Sync checks every few seconds; Keeps the version that worked if a new one cannot start. |
| **Results window** (`step2a_results.js`) | Shows the finished layout large, with its details, formula and what other plugins add. Large picture of the winner, and a wide view of it; Shows any other attempt, with a way back to the winner; The proven smallest circle for round containers; Works before the first sweep too. |
| **Run summary** (`run_summary.js`) | Shows what a run achieved, in one line or in full, from one source. Units, fillers, area and container; Layout check for overlaps and units outside; Real sizes in your own unit; Can be hidden or replaced in Screen Parts. |
| **Screen parts** (`screen_parts.js`) | Lets you choose which parts of the screen are shown where. One tick per part and place; Remembers your choice in this browser. |
| **Slow-motion replay** (`step2c_replay.js`) | Replays how the formula placed each unit, step by step. Play, single steps and four speeds; Small fillers at once, faster or one by one; Shows the math of each step; Saves the replay as a video. |
| **Spacing and clumping** (`tolerance_and_clumping.js`) | Pulls units inward after they were placed. Clumping strength; Keeps the first unit in place if you want; Shows and changes the gap or overlap of the run. |
| **Studio tools** (`studio_tools.js`) | The tools of the mini studio: select, lasso, pen, freehand, ready-made shapes, brush, round areas and tracing a picture. Select: move, turn, mirror, stretch, copy and paste a whole shape; Lasso: choose some corners, or all the others; Pen: corners that snap to a grid and to straight lines; Brush: paint areas to keep free, or add to a shape and cut from it; Reverse: what was kept free becomes the room; Ready-made shapes with small pictures; Finds the edge of a shape in a picture; Real sizes: type a length, a place or a total width; Every tool and panel can be moved, left out or replaced. |
| **Yardsticks** (`yardsticks.js`) | Shows how good a layout is: beside plain rows, the best known layout and the proven limit. The most that can ever fit, by a proven bound; The best published layouts for circles in a circle; What plain rows would hold, with a way to try them. |

<!-- plugins:end -->

## Control Center
**Use it to** start without plugins (Safe Mode), build a single file, rank many offsets without drawing them, and quit PlayCED.
**Steps:** on the home screen press "+", then "Control Center". `python3 fdip_launcher.py --control` opens it first.

![Control Center](docs/images/launcher.webp)

## Install check and safe updater
**Use it to** verify which PlayCED version sits in a folder, catch nested duplicate copies, and apply update zips safely with backups.
**Steps:** run `python3 fdip_launcher.py --check` to inspect the install, or `python3 fdip_launcher.py --update FILE.zip` (with `--dry-run` to preview first). The updater refuses path traversal, symlink escapes, duplicate/case-clashing entries, and oversized archives; backs up replaced files into `.playced_backups/`; and preserves `LICENSE`, `.fdip_tests.json`, `.git`, `sandbox_plugins`, and `saved`.
**No picture:** command-line check and zip updater; startup status also appears in the Control Center.

## Backup engine
**Use it to** fall back if the main engine misbehaves. Manual mode only.
**Steps:** add `?engine=v1` to the app address.

![Backup engine](docs/images/backup-engine.webp)

## Card Table (developer tool)
**Use it to** see the task cards as stacks, turn one over, and hand it to a helper (Claude, Gemini or, later, a local model).
**Steps:** run `python3 tools/card_table.py serve`. Click a card to see its files, tests and what it is for, then press "Prepare bundle" to get a folder and a ready prompt, with "Copy prompt" and "Open folder". The left bar shows progress and the audit meter. It listens on this machine only and cannot edit a card.

![The Card Table stacks page](docs/images/card-table.webp)

## For programmers
One engine file that needs no page (`core/fdip_kernel.js`), with `run(request)`; pluggable geometries and solve modes
checked in up to 32 dimensions (placement is 2D only); energy and QUBO adapters. Settings are plain data: `FDIP.getSettings()`, `FDIP.setSettings()`. `runPipeline({ eventLevel })` logs more: `"standard"` adds every rejected
placement, `"verbose"` adds how an energy settle progressed. The result is the same at every level.
`compileQUBO` writes "which of these places?" as a yes/no problem for an outside solver, such as an annealer, and `scoreQuboSamples`
checks and ranks what comes back. The small offline solver in `experiments/qubo_ref` reads it as it is. See the [contracts](docs/KERNEL_CONTRACTS.md).
Small tools that are not part of the app, such as the shielding calculators and a study of very different mathematical systems, are in [experiments](experiments/README.md).
**No picture:** code only.
