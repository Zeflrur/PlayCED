# Making a plugin, alone or with an AI

A plugin is one JavaScript file. It can add a button, a formula, a piece of screen, a drawing tool or a whole way of settling units. You need no
tools for it: PlayCED has an editor and a place to try things. This page is the way from an idea to a plugin that runs.
What each function does is in [PLUGINS.md](PLUGINS.md), and all of them are listed in [API_SURFACE.md](../API_SURFACE.md).

## Five steps
1. Open the sandbox: press "+" on the home screen, then "Sandbox".
2. Press "Start from a template" and take "A plugin for the app". Or let an AI write the first version: "Write it with an AI".
3. Press "Test it". Your plugin meets a stand-in for the app with a made-up run. If something is wrong, you read what, and in which line.
4. Press "Add to PlayCED". The app picks it up by itself.
5. Change it, test it, add it again. The app takes the old version out first, so nothing is there twice.

## What a plugin may do
In the sandbox a plugin sees nothing of yours: no runs, no files, no internet. The browser sees to that.

**In the app it can do whatever the page can do.** It reads your runs and everything in Saved, and changes your settings. So add only what you have read, or what comes from
someone you trust. A stricter room for plugins of strangers is planned (K4.1 in the [roadmap](../ROADMAP.md)).

The app refuses a plugin that
- was written for another plugin API (see below), or needs a function that is not there,
- wants a name that belongs to another plugin,
- stops with an error while it starts. What it had added until then is taken away again, and the version before goes on running.

It never starts half a plugin. The reason stands in "History & Health".

## What you can count on
The plugin API has one number, `FDIP.apiVersion`. Today it is 1. Your plugin says for which number it was written: `api: 1` in `meta`. Without it, it counts as 1.

- **New functions come at any time, and the number stays.** Put every function you use into `requires`. An older PlayCED then says what it lacks
  and does not start your plugin. You do not have to check anything yourself.
- **Nothing listed in [API_SURFACE.md](../API_SURFACE.md) is taken away, or comes to mean something else, while the number stays.** A test
  holds PlayCED to it.
- **What will go is named first.** It stands under "Leaving" in that list, with what to use instead. It still works, and a quiet note under the run
  history says which plugin uses it.
- **When the number goes up, plugins for the number before still run for at least one year** (decided by Zeflrur on 2026-12-28; counted from the day the number becomes 2). After that the app says in one sentence that the plugin needs a newer version.

What PlayCED's own pages use among themselves is not part of this. Those names stand at the end of the list.

## Which license

On your own computer a plugin may have any license, or none. PlayCED only passes on what stays open:

| `meta.license` | What it means here |
|---|---|
| `AGPL-3.0-or-later` | The license of PlayCED itself, and the one to take if you are not sure |
| `GPL-3.0-or-later` | Welcome too (decided 2026-12-27). While it works together with PlayCED, whoever runs a changed version for others has to show them the source of the whole, as with the AGPL. Used elsewhere without PlayCED, it follows only the GPL |
| Another one | Zeflrur decides. It has to keep the whole source open |

Whose work you use stands in `meta.credits`, whichever license you take. This is no legal advice.

## Write it with an AI
Any assistant will do. In the sandbox, press "Write it with an AI", say what the plugin should do, and copy the text. It holds your wish, the rules below, the
skeleton, the list of functions and the guide. Paste it into the assistant of your choice, and paste its answer into the editor. PlayCED itself sends nothing.

Then do not trust it. Test it, read it, and try it on a run you can lose. An assistant is good at the shape of a plugin and can still be wrong about the numbers.

By hand: copy the text here. In place of the words in braces, put your wish, the
[skeleton](plugin_skeleton_template.txt), the [list](../API_SURFACE.md) and the [guide](PLUGINS.md).

<!-- prompt:start (the sandbox copies this text) -->
```text
Write a plugin for PlayCED, an app that places, packs and cuts shapes. The app runs in a browser on the person's own computer.

What the plugin should do:
{WISH}

Answer with one JavaScript file in one code block. After it, say in at most five sentences what it does and what to try first. If the wish is not clear, or the functions below cannot do it, say so instead of guessing.

Rules:
1. Plain JavaScript in one file. No libraries, no imports, no requests to any address. PlayCED works without the internet.
2. Start from the skeleton and keep its form: one call of FDIP.registerSkeleton with meta, dryRun and mount. Leave api as it is.
3. Use only functions of FDIP that are in the list. Never make one up. Put each one you use into meta.requires, those of the kernel as "kernel.name".
4. meta needs a title, a summary and features in plain sentences. People read them before they switch the plugin on.
5. Buttons, formulas, stages and parts have one owner each. Give yours names of their own.
6. Text from a run, a file or a person goes on the page with textContent, never as HTML, and is never run as code.
7. Colors by name, such as var(--ink) and var(--sky), or FDIP.color("unit") for a canvas. Never a color as a number, because people choose the look.
8. Undo timers, observers and listeners on the page in api.onCleanup.
9. What decides a layout must come out the same every time: no Math.random, no date, no clock. A stage takes chance from ctx.rng().
10. Sizes are millimetres when FDIP.getUnit() is not null, else plain numbers. Show them with FDIP.kernel.lengthText.
11. Every button and field can be reached with the keyboard and has a label.
12. The second line of the file says who wrote it, for example: // Written with: the name and version of your model

The skeleton:
{SKELETON}

All functions of FDIP:
{NAMES}

The guide:
{GUIDE}
```
<!-- prompt:end -->

## When it is good
Share the file. The person who gets it reads your title and summary, and the sandbox tells them the rest. If it should become part of PlayCED,
[CONTRIBUTING.md](../CONTRIBUTING.md) says how.
