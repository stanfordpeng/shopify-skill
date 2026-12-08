# shopify-skill

Claude Code plugin marketplace for Shopify theme development and store operations.

## Plugins

| Plugin | Description |
|---|---|
| [shopify-theme-dev](plugins/shopify-theme-dev) | Launch a local theme preview with `shopify theme dev` |
| [shopify-product-review](plugins/shopify-product-review) | Review product listings (type, tags, SEO, description, stock, `sku_parts`) against the listing SOP |

## Adding a new plugin

1. Create `plugins/<plugin-name>/` with `.claude-plugin/plugin.json`, `skills/`, and `README.md`
2. Add an entry to `.claude-plugin/marketplace.json`
