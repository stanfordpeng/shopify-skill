---
name: shopify-theme-dev
description: Launch a local Shopify theme preview with `shopify theme dev`. Use when the user wants to test, preview, or verify a Shopify theme change locally before pushing or merging.
version: 1.0.0
---

# Shopify Theme Dev

Start a local preview of the Shopify theme against a development store so the user can verify changes in the browser.

## Step 1 — Resolve the store name

**Priority order:**

1. If the user passed a store name as an argument to this skill, use it.
2. Check for a `.claude/shopify-store` file in the project root. If it exists, read the first line and use it.
3. Otherwise, ask the user:
   > Which Shopify store should I preview against? (e.g. `my-store` or `my-store.myshopify.com`)

**Normalise:** if the value does not end in `.myshopify.com`, append it. So `garden-art-2` becomes `garden-art-2.myshopify.com`.

**Persist for next time:** if the store name came from the user (step 3), write it to `.claude/shopify-store` (one line, no trailing newline) and tell the user you've saved it so they won't be asked again.

## Step 2 — Check prerequisites

```bash
which shopify || echo "NOT FOUND"
shopify version
```

If `shopify` is not found, tell the user to install it:
```
npm install -g @shopify/cli@latest
```
and stop.

## Step 3 — Start the dev server

Run in the background and pipe output to a temp log so you can read the preview URL:

```bash
shopify theme dev --store <STORE> 2>&1 | tee /tmp/shopify-theme-dev.log &
echo "BGPID:$!"
```

Wait 15 seconds for the server to start, then read the log:

```bash
sleep 15 && cat /tmp/shopify-theme-dev.log
```

## Step 4 — Report to the user

Parse the log output for the preview URL. It will appear as a line like:
```
Preview your theme:  http://127.0.0.1:9292
```
or
```
┃ preview  http://127.0.0.1:9292
```

Report the URL clearly, e.g.:

> Theme dev server is running.
> **Preview URL:** http://127.0.0.1:9292
>
> Open that link in your browser. Changes you save to theme files will hot-reload automatically.
> The server keeps running in the background — to stop it, run `kill <PID>` (PID was printed above).

If no URL is found in the log after 15 seconds, show the raw log output and ask the user to check for authentication errors (they may need to run `shopify auth login` first).

## Notes

- `shopify theme dev` uploads the local theme to a draft theme on the store and serves a live-reload proxy. It does **not** affect the live published theme.
- If the user sees an auth error, instruct them to run `! shopify auth login` in the terminal (the `!` prefix runs it interactively in the Claude Code session).
- If the user is testing a specific page (e.g. `/pages/contact`), remind them to append it to the preview URL.
