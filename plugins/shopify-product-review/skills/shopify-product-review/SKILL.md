---
name: shopify-product-review
description: Review (audit / QA / check) Shopify product listings before or after staff upload them — product type, vendor, tags, collections, SEO title/description/handle, customer-facing description HTML (broken images and links, structure, accuracy), inventory per location against a stock sheet, and multi-part SKU metafields (custom.sku_parts) against a packing list or supplier invoice. Uses the Shopify CLI (`shopify store execute`) read-only, reports findings product by product with admin links, and only changes the store after explicit approval. Use this whenever someone asks to review, check, audit, QA, proofread, tidy up or "make sure it's right" for one or more Shopify products, new uploads, a supplier container/shipment just listed, messy tags/types/vendors, stock that doesn't match, or wants to enforce a product listing SOP — even if they don't say "review skill".
version: 1.0.0
---

# Shopify Product Review

Staff upload products by hand, and the same mistakes keep recurring: wrong stock, inconsistent product types, redundant tags, SEO fields that don't match the title, broken images in descriptions, and missing part lists for multi-box items. This skill reviews listings against a written SOP and reports what's wrong, why it matters, and the exact fix.

The SOP lives in `references/listing-sop.md`. **Read it before the first review in a session.** It is the standard you're checking against, and it explains the reasoning behind each rule, so you can make sensible calls on cases it doesn't cover.

Guiding principles:

- **Read-only by default.** Reviewing never changes the store. Write changes only after the user approves a specific list of fixes (Step 7).
- **Never assume stock or part lists.** Inventory and `sku_parts` drive what the warehouse picks and what customers can buy. If a number or part is unclear, ask. A wrong guess is worse than a question.
- **Learn the store's conventions; don't invent them.** Each store has its own vocabulary of types, tags and collections. Check against that (and the SOP), and propose new values only as suggestions.
- **Concise metadata, detailed descriptions.** Types, tags, vendor and SKUs should be minimal and consistent, which makes collections and menus easy to manage. The customer-facing description should be complete and accurate, not padded.

## Step 1 — Pick the store

Don't hard-code a store. Find what the CLI can reach and let the user choose:

```bash
shopify organization list --json --no-input
shopify store list --organization-id <ORG_ID> --json --no-input   # repeat per org with shopCount > 0
```

Show the stores (name, primary domain, myshopify domain) and ask which one to review. If the project has a `.claude/shopify-store` file, offer that store as the default.

Then check auth with a trivial query:

```bash
shopify store execute -s <STORE>.myshopify.com --no-input -j -q '{ shop { name } }'
```

If it says "No stored app authentication", ask the user to run (the `!` prefix runs it in their session; it opens a browser):

```
! shopify store auth --store <STORE>.myshopify.com --scopes read_products,read_inventory,read_orders,read_locations
```

Request write scopes (`write_products,write_inventory`) only later, if the user approves fixes. Keep review sessions read-only.

## Step 2 — Agree the scope and gather the source documents

Ask the user, in one message, for anything still unknown:

1. **Which products?** For example: titles, handles, SKUs, a vendor or series ("all Como"), "created in the last 7 days", "everything in draft", or a collection.
2. **Stock source.** Expected quantities per SKU (or title) and **per location**, typed in or as a CSV/XLSX file. If the store has more than one location (list them with the query in `references/graphql.md`), each quantity needs a location.
3. **Packing list / supplier invoice**, if any product ships as several boxes or parts. This is the source of truth for `sku_parts`, "What's Included" and dimensions.
4. **Reference store** (optional). The SOP treats GardenArt as the model for types, tags and collections. If the user has access to another store that should serve as the model, use that one instead.

If the user only wants part of the review (for example "just check the tags"), do just that part. Not every review needs every input.

## Step 3 — Fetch the data

Use the saved query files in `assets/`. Save output to the scratchpad or a temp directory, not the user's repo.

```bash
SKILL_DIR=<this skill's directory>
shopify store execute -s <STORE> --no-input -j \
  --query-file "$SKILL_DIR/assets/products.graphql" \
  -v '{"query":"<Shopify search syntax>","first":20}' \
  --output-file <tmp>/products.json
```

Search syntax examples: `title:Como*`, `sku:CAAS602*`, `created_at:>2026-12-01`, `status:draft`, `vendor:'Garden Art'`, `product_type:'Outdoor Chairs'`, or combinations joined with `OR`. If `pageInfo.hasNextPage` is true, run again with `"after": "<endCursor>"` and save each page to its own file. The audit script accepts several files.

Also fetch the store's **conventions snapshot** (all product types, vendors, tags, collections with their rules, and locations) with `assets/conventions.graphql`, no variables. The audit needs it to spot near-duplicates and orphan tags, and you need it in Step 5 to check collections.

## Step 4 — Run the automated audit

```bash
python3 "$SKILL_DIR/scripts/audit_products.py" <tmp>/products*.json \
  --conventions <tmp>/conventions.json \
  [--stock stock.csv|stock.xlsx] [--location "Gold Coast Store"] \
  [--check-links] [--base-url https://www.<storefront-domain>] \
  --store <STORE>.myshopify.com \
  --out <tmp>/audit.json [--csv <tmp>/review.csv]
```

The script runs the mechanical checks so you don't have to eyeball them. These cover required fields, vendor and type casing variants, tag hygiene, tags that duplicate the product type, handle vs. title, SEO lengths and truncation, broken images and links (`--check-links` makes HTTP requests), missing alt text, missing SKUs, `sku_parts` presence and format, and stock vs. the sheet. Run `--help` for all options. It prints findings per product (with an admin link when `--store` is given: use the same myshopify domain as `-s` in Step 3, not the admin URL's store name, which can differ), then a "Repeated across products" list of checks that hit several products, with the products named. `--out` writes the same as JSON, and `--csv` writes one row per finding.

Treat the script's output as leads, not verdicts. For example, a "tag duplicates type" finding may be a deliberate operational tag. Confirm each finding against the SOP before you report it.

## Step 5 — Review what a script can't judge

Work through each product with the SOP open:

- **Taxonomy fit.** Is the product type the product's *primary function*, from the store's existing vocabulary? Is every tag a secondary attribute (seats, series, material, colour, or an operational tag) that feeds a collection or filter? See SOP §1–2.
- **Collections.** Compare each product with the store's collection rules in the conventions snapshot. Rules can use type, tags, title or **metafields** (`custom.*`, fetched per product). Will the product land in the collections a customer would expect (function, material, seat range, series), and stay out of the wrong ones? Look for fields a rule needs that are empty or wrong (a sling chair with `material` = rope), and for manual series collections it's missing from. Say what the customer would see, e.g. "not in Outdoor Tables".
- **Bundles.** For a Shopify bundle, check the components (`productVariantComponents`): the description should mention every component, and stock lives on the components. Hidden component products can hold the "clean" handle, so check before suggesting a handle change.
- **Description accuracy.** Cross-check the title, description, dimensions, materials, colour and "What's Included" against each other and against the packing list or invoice. Mismatches between title and body (e.g. title says Charcoal, body says Grey; title says 3 Seater, dimensions are for a 2 seater) are the most damaging errors because customers act on them.
- **Description quality.** Does it follow the section structure in SOP §4, and is it concise? Flag filler ("elevate your outdoor living experience…"), repeated sentences, and intros longer than about 120 words.
- **sku_parts.** If the packing list shows several cartons or part SKUs and the item isn't a Shopify bundle, every variant needs `custom.sku_parts` listing them as `qty * SKU`. Compare line by line with the packing list. If you have no packing list and the product looks multi-part (a set, a modular sofa with cushions, a table plus glass top), ask for one rather than guessing. See SOP §5.
- **Reading supplier documents.** Formats vary by supplier, so read them rather than assume a layout. Things that commonly trip people up: the same SKU can appear on several lines (split across containers), so add them up. A row with packages but no item number usually belongs to the SKU above it (an extra carton, such as a table base). An inner quantity above 1 means one carton holds several units, so the carton size isn't the size of one product.
- **Inventory reconciliation.** If the variant has orders, the stock the user gives you is usually the *initial* stock. Reconcile it with sales before calling it a mismatch (Step 5a).

### Step 5a — Stock vs. orders

When the stock sheet and Shopify disagree, or the product has sold, fetch orders for the SKU with `assets/orders.graphql` (variables: `{"query":"sku:<SKU>"}`). Then compute:

```
expected_on_hand = initial_stock − units sold (not cancelled) + units refunded with restockType RETURN/CANCEL
```

Compare `expected_on_hand` with Shopify's `on_hand` for that location. Without the `read_all_orders` scope, Shopify only returns the last 60 days of orders. If the product is older than that, say so. The Admin API has no inventory adjustment history, so for an unexplained gap send the user to **Admin → Products → (variant) → Inventory → "View adjustment history"** to check who changed it and when. Don't "fix" stock to match the sheet while the gap is unexplained. Ask first.

## Step 6 — Report

The report is a work list for the person who will fix the listings, usually staff working in Shopify admin one product at a time. Shape it around that job. There's no fixed template: a 2-product stock check, a 40-product container upload and a store-wide tag clean-up need different reports. These rules always apply:

1. **Every finding names its product and links to it.** Use the admin link (`admin_url` from the audit) as the product name's link. Add the SKU when several products have similar names (colour or size variants). Never report a count without names, like "SEO title empty (9/9)". Write "all 9 products", or list them.
2. **Someone fixing one product should find everything for it in one place.** Usually that means one section per product with blockers first. A long-tail product with nothing urgent can be a single line.
3. **Show repeated problems once, with the products listed.** If the same issue affects several products ("all 4 Lisbon tables use type `Outdoor Dining Table`"), say it once, explain why it matters, and list or link the products. Staff can then fix it in bulk (Admin → Products → filter → bulk edit). The audit's "Repeated across products" output is a starting point. Merge or split those groups where that reads better.
4. **Lead with what matters.** Start with a 2–3 line summary: how many products, how many must be fixed before going live, and the main pattern. Then blockers. Then everything else. Suggestions can be brief or moved to the CSV.
5. **Problems are specific; fixes are exact.** Quote the bad value and give the new value (`Outdoor Tables`, not "fix the type"). Say what goes wrong for the customer or the store if it isn't fixed ("drops out of the Outdoor Tables collection"), because that's how staff decide what to do first.
6. **Questions are separate.** Put anything you need from the user (stock, packing list, which spelling to standardise on) in its own short list, each item linked to its product.
7. **End with the proposed changes**: numbered and grouped by product, so the user can approve them by number ("do 1–5, skip 6").

For larger reviews (more than about 10 products, or when staff will tick items off), also save the audit's `--csv` file next to the report. It has one row per finding with the product, admin link, SKUs, severity and fix. Mention it in chat, and keep the chat summary to the top issues.

An example shape for a typical batch review. Adapt it, don't fill it in:

```markdown
# Product review — <Store> — <date>
6 drafts uploaded <date> · checked against invoice <no.> and its packing list

**2 blockers, 1 question, 11 should-fix.** All 6 have empty SEO fields. The 3 tables use a type that keeps them out of the Outdoor Tables collection.

## Fix in bulk
- **Type `Outdoor Dining Table` → `Outdoor Tables`** (the collection rule is type = Outdoor Tables): [Example Ceramic Table 200](…), [Example Teak Table 180](…), [Example Round Table 120](…)
- **SEO title and description empty**: all 6. Suggested values are in each product's section below.

## By product
### [Example Ceramic Dining Table 200 cm](admin link) · EX-T200
- 🔴 Height says 75 cm; invoice says 74 cm → change to `74 cm`
- 🟠 Tags `dining-table`, `outdoor-table` restate the type → remove
…
### [Example Sling Dining Chair](admin link) · EX-C10
…

## Questions for you
- [Example Footrest](…) · EX-F1: not on the invoice. How many are in stock?

## Proposed changes
1. Example Ceramic Table 200: description height 75 → 74 cm
2. …
```

Severity guide:
- **Blocker**: wrong stock, missing or wrong `sku_parts` on a multi-part item, broken description image, title and description contradicting each other, missing product type or vendor, an active product with no image.
- **Should fix**: tag hygiene, inconsistent vendor or type casing, product missing from the collections it belongs in, handle or SEO mismatch, dead links, missing alt text, description not following the template.
- **Suggestion**: copy polish, verbosity, nice-to-have metadata (barcode, standard category).

The script rates by what's live. When the user is about to publish drafts, judge them as if they were live: a draft with no images is then a blocker.

## Step 7 — Apply fixes (only with approval)

Only after the user approves specific items:

1. Confirm write scopes. Re-run `shopify store auth` with `write_products,write_inventory` added if needed.
2. Use the mutations in `references/graphql.md` (`productUpdate`, `metafieldsSet`, `inventorySetQuantities`, `urlRedirectCreate`). Run them with `--allow-mutations`, one product at a time.
3. **Changing a handle on a live product breaks existing links and SEO.** Create a URL redirect from the old path in the same step (`productUpdate` with `redirectNewHandle: true`, or `urlRedirectCreate`).
4. For inventory, use `inventorySetQuantities` with `name: "on_hand"`, an explicit location, and a `reason` (`correction`, or `received` for new stock). Echo the before and after values.
5. Re-fetch the product and re-run the audit to confirm the fix. Report what changed.

Never bulk-rewrite tags or types across the whole store without the user explicitly asking. Renaming a type or tag can silently empty a smart collection or a menu link. Check `references/graphql.md` → "Collections that depend on a tag/type" first.

## Reference files

- `references/listing-sop.md`: the product listing SOP (types, tags, vendor, SEO, description, `sku_parts`, inventory). Read it first.
- `references/description-template.html`: the standard customer-facing description layout (based on Overstock Furniture's current format).
- `references/graphql.md`: conventions snapshot, locations, collection rules, and fix mutations.
- `references/store-notes.md`: what's known about the current stores (GardenArt, Overstock Furniture, Jardin de Chloé). These are examples, not limits.
- `scripts/audit_products.py`: the automated checks.
- `assets/products.graphql`, `assets/conventions.graphql`, `assets/orders.graphql`: saved query files.
