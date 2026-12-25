# Security policy

## Reporting a vulnerability

Please keep vulnerability details private. Contact [nvrdiyor](https://github.com/nvrdiyor) through a private channel listed on the profile. If none is available, open a [request for a private contact](https://github.com/nvrdiyor/fragforge/issues/new) without disclosing the vulnerability.

In a private report, include the FragForge version, operating system, reproduction steps and impact. Remove access tokens, personal data and private media.

Only the latest version is supported. Please don't test against other people's computers or
accounts, and don't access or keep data that isn't yours.

## What FragForge exposes, and how it's protected

FragForge is a local app: the Windows desktop window uses WebView2 to connect to a server on your own computer.

- **Listens on `127.0.0.1` only** by default. Nothing outside your computer can reach it.
- **Other websites in your browser can't use it** (since 1.2.52): requests whose `Host` isn't
  localhost / an IP address / this computer's name are refused (DNS rebinding); writes from
  another origin are refused (Origin + Fetch Metadata checks); every write needs the per-install
  API token that only the FragForge page itself can read; other sites can't embed or read its
  videos, images or JSON; no CORS headers are ever sent. A strict Content-Security-Policy,
  `frame-ancestors 'none'`, `nosniff` and `Referrer-Policy: no-referrer` protect the UI.
- **`--lan` mode** (`python cli.py serve --lan`) lets a phone on your network open the UI. Other
  devices get nothing until you set an **access PIN or password** (Settings → Other devices). It is
  stored only as a salted scrypt hash, logins are rate-limited with a growing lockout, sessions
  are `HttpOnly` + `SameSite=Strict` cookies. Some actions never work from another device
  (local file paths, connecting accounts, the Google client, quitting, shutdown). LAN mode is plain
  HTTP: use it only on networks you trust.
- **Your accounts' tokens** (YouTube, Instagram, TikTok, Telegram bot) live only in your settings
  folder (`~/.sharkyclips`), encrypted with Windows DPAPI / the macOS Keychain. They are never sent
  to the UI, never logged (a redaction filter masks anything token-like in logs and error
  messages) and only ever sent to the platform they belong to.
- **YouTube** uses *your own* Google project (FragForge ships no Google client); see
  [docs/youtube-own-project.md](docs/youtube-own-project.md). Sign-in: OAuth with PKCE + `state`,
  redirect to `127.0.0.1` only.
- **Imports** ("paste a link") only fetch public internet addresses: links to this computer, your
  local network or cloud metadata addresses are refused (SSRF).
- **Windows desktop updates** are available from [Releases](https://github.com/nvrdiyor/fragforge/releases). Git-based updates come only from this repository's `main` branch, and only a tagged release commit is
  installed (`git merge --ff-only` to exactly that commit).
- **Automatic TikTok posting** stops at any CAPTCHA, verification or login screen and hands over
  to you; it never tries to solve or bypass them.

The full audit (findings, severities, fixes): [docs/SECURITY_AUDIT.md](docs/SECURITY_AUDIT.md).

## Out of scope

Anything that needs an attacker to already run code on your computer, control your user account
or your settings folder, or to be on a LAN where you run `--lan` with a weak PIN you shared.
