# shopify-skill

Claude Code plugin with skills for Shopify theme development.

## Skills

### `shopify-theme-dev`

Launches a local Shopify theme preview using `shopify theme dev`.

**Trigger:** ask Claude to "test locally", "preview the theme", or "run shopify theme dev".

**What it does:**
1. Resolves the target store (from args, `.claude/shopify-store` config, or prompts you)
2. Saves the store name to `.claude/shopify-store` so you're not asked again
3. Starts `shopify theme dev --store <store>` in the background
4. Reports the preview URL once the server is ready

**Usage:**
```
/shopify-theme-dev
/shopify-theme-dev garden-art-2
```

## Installation

Add this plugin to a project via the Claude Code plugin system, or clone this repo and reference it locally.
