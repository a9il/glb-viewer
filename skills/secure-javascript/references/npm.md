# npm supply chain

- Before adding a package, run `npm view <name>` and check its repository, age, maintainers and downloads. AI-suggested names may not exist, and attackers register them. Existence alone proves nothing.
- Commit the lockfile. Use `npm ci` in CI, or `yarn install --frozen-lockfile`.
- Set `ignore-scripts=true` in the root `.npmrc`; allowlist packages that need install scripts (for example with `@lavamoat/allow-scripts`). `npm run` and the app itself still execute code.
- Let new versions circulate before upgrading, unless they fix an urgent vulnerability. Read the changelog.
- Run `npm audit`; review fixes rather than using `--force`.
- Unfamiliar projects: inspect `package.json`, `.npmrc`, `.yarnrc.yml` and the lockfile first. Run them in a disposable VM without credentials.
- Internal packages: use a scope and bind it to the private registry, to prevent dependency confusion.
- Publishing: use the `files` allowlist, `npm publish --dry-run`, 2FA, and OIDC trusted publishing instead of long-lived tokens.

Source: https://cheatsheetseries.owasp.org/cheatsheets/NPM_Security_Cheat_Sheet.html
