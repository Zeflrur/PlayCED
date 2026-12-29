# Security

PlayCED runs local web servers bound to `127.0.0.1` and executes plugin JavaScript in your browser.

- A page may talk to its own server only; the browser enforces it. Built-in parts cannot be replaced from a page. Neither makes a harmful plugin safe.
- Only install plugins you trust. While the sandbox tests a plugin, the browser keeps it away from files, network and storage. That is no judgement about the code: once added, it runs inside PlayCED.
- "Saved" writes only below its own folder: names with dots, links or more than three parts are refused, and a file is never written over unless you say so. Throwing away moves a file into the bin. A plugin runs with the same rights as the page, so it can reach these files too.
- If you find a vulnerability (for example a way for a web page to reach the local servers, or a path-traversal in plugin install), please open a **private security advisory** on the GitHub repository or email **PlayCED-Engine@gmail.com**, or open an issue marked "security" if private channels are unavailable, rather than posting exploit details publicly.
- Supported version: the latest commit on `main`.
