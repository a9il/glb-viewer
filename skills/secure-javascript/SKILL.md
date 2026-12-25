---
name: secure-javascript
description: Write, review and harden browser JavaScript/TypeScript against XSS, prototype pollution, unsafe messaging, token leaks and npm supply-chain attacks, with Firefox, Chromium and WebKit differences. Use whenever writing or reviewing frontend code that handles user input, URLs, HTML strings, innerHTML, postMessage, iframes, localStorage, auth tokens, third-party scripts, CSP headers or new npm dependencies, even if the user doesn't say "security".
---

# Secure JavaScript for browsers

Treat everything from outside the code as untrusted: URL parts, API responses, `postMessage` data, storage contents, filenames, WebSocket messages. Remove dangerous sinks first, then add CSP and Trusted Types as a second layer; CSP alone does not fix vulnerable code.

## Workflow

1. Trace untrusted sources to sinks. A starting search:
   `grep -rnE "innerHTML|outerHTML|insertAdjacentHTML|document\.write|setHTMLUnsafe|eval\(|new Function|dangerouslySetInnerHTML|v-html|postMessage|addEventListener\(['\"]message|localStorage" src/`
2. Fix each with the patterns below. A hit is only a bug if untrusted data can reach it.
3. Add headers (read `references/headers.md` when touching CSP, Trusted Types, SRI or isolation).
4. For dependency changes, read `references/npm.md`.
5. Report findings with file:line, the source-to-sink path, impact and fix. Say what was not checked.

## DOM output

| Need | Use |
|---|---|
| Text | `el.textContent = value` |
| Structure | `document.createElement` + `append` |
| Untrusted rich HTML | `setHTML()` where supported, otherwise DOMPurify |
| Never with untrusted data | `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `new Function`, string `setTimeout`, `on*` attributes |

`setHTML()` is not in Safari, so a fallback is required:

```js
import DOMPurify from "dompurify";

export function renderUntrustedHTML(el, html) {
  if (typeof el.setHTML === "function") el.setHTML(html);
  else el.replaceChildren(DOMPurify.sanitize(html, { RETURN_DOM_FRAGMENT: true }));
}
```

The two sanitizers have different default allowlists. If output must match across browsers, use DOMPurify everywhere. Do not modify sanitized HTML as a string afterwards; that can undo the sanitizing.

## URLs

`textContent` does not protect `href` or `src`: `javascript:` URLs execute. Parse, then allowlist the scheme:

```js
export function safeURL(input, base = location.origin) {
  try {
    const url = new URL(input, base);
    return ["https:", "http:"].includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}
```

This checks the scheme only. For redirects, also require `url.origin === location.origin`. For `fetch` to configurable hosts, allowlist origins. Use `rel="noopener noreferrer"` on links to untrusted sites.

## Objects and prototype pollution

Attacker-controlled keys such as `__proto__`, `constructor` or `prototype` can alter every object. Use `Map`/`Set` for dynamic keys, or `Object.create(null)`. Avoid hand-written recursive merges; if one is necessary, skip those three keys at every level and test with `JSON.parse('{"__proto__":{"polluted":true}}')`. Check `Object.hasOwn(obj, key)` before `obj[key]` with external keys. Parse with `JSON.parse`, then validate the shape.

## postMessage

```js
window.addEventListener("message", (event) => {
  if (event.origin !== "https://trusted.example") return;
  if (event.source !== frame.contentWindow) return;
  if (event.data?.type !== "resize" || !Number.isFinite(event.data.height)) return;
  frame.style.height = `${Math.min(Math.max(event.data.height, 0), 2000)}px`;
});
frame.contentWindow.postMessage({ type: "init" }, "https://trusted.example");
```

- Compare the full origin exactly. `includes`, `indexOf` and `endsWith` match attacker domains.
- Do not use `"*"` as the target for private data.
- Sandboxed frames without `allow-same-origin` have origin `"null"`, which any site can produce. Identify those by `event.source`.

## Secrets, storage and randomness

- Session identifiers belong in `HttpOnly; Secure; SameSite` cookies. One XSS can read all of localStorage, sessionStorage and IndexedDB. Cookie auth still needs CSRF protection.
- Anything in the frontend bundle is public, including "hidden" API keys.
- Treat data read back from storage as untrusted input.
- Use `crypto.randomUUID()` or `crypto.getRandomValues()` for security values, never `Math.random()`.
- Client-side validation is for usability. Enforce authorization and validation on the server too.

## Frames, workers and service workers

- Give untrusted iframes `sandbox` with the fewest permissions. For same-origin content, `allow-scripts` plus `allow-same-origin` lets the frame remove its own sandbox.
- Never build worker scripts from user input; validate worker messages.
- Keep service worker scope narrow, and do not put sensitive responses in the Cache API: entries do not expire by themselves.

## Sources

- https://cheatsheetseries.owasp.org/cheatsheets/DOM_based_XSS_Prevention_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html
- https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html
- https://developer.mozilla.org/en-US/docs/Web/API/Element/setHTML
