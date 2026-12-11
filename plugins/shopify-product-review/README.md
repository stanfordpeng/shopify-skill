# shopify-product-review

Claude Code plugin that reviews Shopify product listings before (or after) they go live, so upload mistakes get caught before customers or the warehouse see them.

## What it checks

| Area | Checks |
|---|---|
| Product type & vendor | Present, from the store's controlled list, one spelling (no `Overstock Furniture` / `overstock furniture`) |
| Tags | Secondary info only (seats, series, material, colour, operational); lowercase-hyphenated; no prefixed duplicates; nothing that restates the type; aware of which tags drive smart collections |
| Description | Standard structure (intro, What's Included, Key Features, Materials & Care, Dimensions); no broken images or links; facts match the title and packing list; not verbose |
| SEO | Handle matches the title; SEO title and description present, within length, not truncated |
| SKU & `sku_parts` | Every variant has a unique SKU; a product shipping as several cartons has `custom.sku_parts` matching the packing list; sets of sellable products are Shopify bundles |
| Inventory | Matches the stock sheet **per location**; reconciled with orders when the product has sold; never assumed |
| Media | At least one image, all ready, with alt text |

The standard is written down in [`references/listing-sop.md`](skills/shopify-product-review/references/listing-sop.md). It doubles as the team's product listing SOP.

## Install

```
/plugin install shopify-product-review --marketplace stanfordpeng/shopify-skill
```

## Usage

Ask Claude something like:

- "Review the products my staff uploaded today on Overstock Furniture"
- "Check the Como listings: here's the stock sheet and the supplier packing list"
- "Audit tags and product types on GardenArt"

The skill will:
1. List the stores the Shopify CLI can access and ask which one to review
2. Ask which products to review, and for the stock sheet and packing list if needed
3. Fetch the data read-only (`shopify store execute`) and run `scripts/audit_products.py`
4. Review what a script can't judge (accuracy, taxonomy fit, `sku_parts` vs. packing list)
5. Report findings with exact fixes, making clear which products each issue affects (by product, by issue, or both), with admin links
6. Apply fixes **only after you approve them**, with redirects for handle changes and compare-and-set for stock

## Requirements

- A recent Shopify CLI with `shopify store` commands (tested with 4.9.4) (`npm install -g @shopify/cli@latest`)
- One-time auth per store:
  `shopify store auth --store <store>.myshopify.com --scopes read_products,read_inventory,read_orders,read_locations`
- Python 3 (`openpyxl` only if you pass `.xlsx` stock sheets; supplier `.xls` files need `xlrd` to read)

## Tests

`skills/shopify-product-review/evals/` contains offline test cases (fixture exports, synthetic stock numbers). Run them with `claude plugin eval skills/shopify-product-review --scaffold --allow-tools Write,Edit,Bash`.
