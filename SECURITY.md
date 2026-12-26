# Security

PlayCED runs local web servers bound to `127.0.0.1` and executes plugin JavaScript in your browser.

- A page may talk to its own server only; the browser enforces it. Built-in parts cannot be replaced from a page. Neither makes a harmful plugin safe.
- Only install plugins you trust. While the sandbox tests a plugin, the browser keeps it away from files, network and storage. That is no judgement about the code: once added, it runs inside PlayCED.
- If you find a vulnerability (for example a way for a web page to reach the local servers, or a path-traversal in plugin install), please open a **private security advisory** on the GitHub repository, or an issue marked "security" if advisories are unavailable, rather than posting exploit details publicly.
- Supported version: the latest commit on `main`.
