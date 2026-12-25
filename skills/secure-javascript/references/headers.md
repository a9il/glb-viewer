# Security headers and browser support

## Strict CSP

Prefer nonces or hashes over domain allowlists, which are easier to bypass.

```
Content-Security-Policy: script-src 'nonce-{RANDOM}' 'strict-dynamic'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'
```

- Generate an unpredictable nonce per response. Static sites: use `'sha256-...'` hashes.
- Add nonces in templates. Middleware that stamps every `<script>` also blesses injected ones.
- `'strict-dynamic'` lets trusted scripts load others. For outdated browsers append `https: 'unsafe-inline'`; supporting browsers ignore both.
- Inline `onclick=` stops working; use `addEventListener`.
- A `<meta>` CSP cannot use `frame-ancestors`, `sandbox` or reporting. Use a header where possible.

Roll out with `Content-Security-Policy-Report-Only`, fix violations, then enforce. Specify both `report-to` (current) and `report-uri` (deprecated fallback).

## Trusted Types

```
Content-Security-Policy: require-trusted-types-for 'script'; trusted-types app-html dompurify
```

```js
const policy = globalThis.trustedTypes?.createPolicy("app-html", {
  createHTML: (s) => DOMPurify.sanitize(s),
});
const clean = (s) => (policy ? policy.createHTML(s) : DOMPurify.sanitize(s));
```

Plain strings passed to injection sinks then throw `TypeError`. Start report-only, because libraries may break. A policy that returns its input unchanged gives no protection.

## Third-party scripts

Self-host where possible. Otherwise pin the exact version with SRI; the host must support CORS:

```html
<script src="https://cdn.example/lib@1.2.3.js" integrity="sha384-..." crossorigin="anonymous"></script>
```

## Cross-origin isolation

`Cross-Origin-Opener-Policy: same-origin` plus `Cross-Origin-Embedder-Policy: require-corp` enables `SharedArrayBuffer` and finer timers. It breaks cross-origin resources without CORS/CORP and some popup logins, so test first.

## Browser support (MDN compat data, checked 2026-12-25)

| Feature | Chromium | Firefox | Safari |
|---|---|---|---|
| Trusted Types | 83 | 148 | 26 |
| `setHTML()` / Sanitizer | 146 | 148 | No |

Custom `setHTML()` allowlists: do not allow `<base>`. Chromium before 153, and Firefox as of this check, do not strip it. Recheck support on MDN before relying on this table.

Sources: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html, https://web.dev/articles/strict-csp, https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API, https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Javascript_Management_Cheat_Sheet.html
