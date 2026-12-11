# GraphQL for product review

All calls go through the Shopify CLI. Reads need no extra flag. Writes need `--allow-mutations` and write scopes.

```bash
shopify store execute -s <store>.myshopify.com --no-input -j \
  --query-file <file>.graphql -v '<json variables>' --output-file <out>.json
```

The CLI writes the `data` object directly (e.g. `{"products": {...}}`), without a `data` wrapper. It prints progress lines to stderr. Use `--output-file` so they don't mix with the JSON.

## Contents
- Saved queries (`assets/`)
- Collections that depend on a tag or type
- Fix mutations: productUpdate, metafieldsSet (sku_parts), inventorySetQuantities, urlRedirectCreate
- Gotchas

## Saved queries (`assets/`)

| File | Use | Variables |
|---|---|---|
| `products.graphql` | Products under review, with variants, inventory per location, `sku_parts`, `custom.*` metafields, bundle components, media, SEO, collections | `{"query": "title:Como*", "first": 20, "after": null}` (20 keeps it under the 1000 query-cost limit) |
| `conventions.graphql` | Store-wide types, vendors, tags, collections and their smart rules, locations | none |
| `orders.graphql` | Orders containing a SKU, for stock reconciliation | `{"query": "sku:CAAS602.3L-R"}` |

Bundle component stock isn't in `products.graphql` (it would exceed the cost limit). To check it, query the component SKUs directly:

```graphql
{ productVariants(first: 10, query: "sku:CAAS715.1 OR sku:CUSS715.1S*") { nodes { sku
  inventoryItem { inventoryLevels(first: 5) { nodes { location { name } quantities(names: ["on_hand"]) { name quantity } } } } } } }
```

`productTypes`, `productVendors` and `productTags` return at most 250 values. That's fine for these stores. If a list comes back with exactly 250, mention it and paginate.

## Collections that depend on a tag, type or metafield value

Before you propose renaming or removing a tag, type or metafield value, find the smart collections whose rules reference it (from the conventions snapshot). Rules on metafields show the field in `conditionObject.metafieldDefinition`.

```python
uses = [c["handle"] for c in conv["collections"]["nodes"]
        if c["ruleSet"] and any(r["condition"].lower() == value.lower() for r in c["ruleSet"]["rules"])]
```

Renaming a value that a rule depends on empties that collection, and any menu item that links to it. The safe order is: add the new value to the products → update the collection rule (`collectionUpdate` with a new `ruleSet`) → check the product count is unchanged → remove the old value.

## Fix mutations

Run these only after explicit approval, one product at a time, and re-fetch afterwards.

### Product fields (type, vendor, tags, SEO, handle, description, category)

```graphql
mutation FixProduct($product: ProductUpdateInput!) {
  productUpdate(product: $product) {
    product { id handle productType vendor tags seo { title description } }
    userErrors { field message }
  }
}
```
```json
{"product": {
  "id": "gid://shopify/Product/123",
  "productType": "Outdoor Lounge Sets",
  "vendor": "Overstock Furniture",
  "tags": ["como", "aluminium", "2-4-seater"],
  "handle": "lisbon-sedona-2-seater-outdoor-lounge-set-in-silver-grey-and-white",
  "redirectNewHandle": true,
  "seo": {"title": "…", "description": "…"}
}}
```
- `tags` **replaces** the whole tag list. Always send the complete final list. (Use `tagsAdd` / `tagsRemove` with `id` + `tags` for incremental changes.)
- `redirectNewHandle: true` creates the 301 from the old handle. Always set it when changing the handle of a product that has ever been live.

### `sku_parts` (variant metafield)

```graphql
mutation SetSkuParts($metafields: [MetafieldsSetInput!]!) {
  metafieldsSet(metafields: $metafields) {
    metafields { key value }
    userErrors { field message }
  }
}
```
```json
{"metafields": [{
  "ownerId": "gid://shopify/ProductVariant/456",
  "namespace": "custom", "key": "sku_parts", "type": "multi_line_text_field",
  "value": "1 * CAAS602.3L-R\n3 * CUSS602S(Agora)-WP\n3 * CUSS602BL(Agora)-WP\n1 * CUSS602BS(Agora)-WP"
}]}
```

### Inventory (absolute on-hand per location)

```graphql
mutation SetStock($input: InventorySetQuantitiesInput!) {
  inventorySetQuantities(input: $input) {
    inventoryAdjustmentGroup { reason changes { name delta quantityAfterChange location { name } } }
    userErrors { field message }
  }
}
```
```json
{"input": {
  "name": "on_hand",
  "reason": "correction",
  "quantities": [{
    "inventoryItemId": "gid://shopify/InventoryItem/789",
    "locationId": "gid://shopify/Location/116925301021",
    "quantity": 5,
    "changeFromQuantity": 3
  }]
}}
```
`changeFromQuantity` is the on-hand value you just read. If someone changed stock in the meantime, the mutation fails instead of overwriting their change. Use `reason: "received"` when it is new stock arriving rather than a correction. To turn on tracking, use `inventoryItemUpdate(id:, input: {tracked: true})`.

### Redirect (if a handle was changed without `redirectNewHandle`)

```graphql
mutation { urlRedirectCreate(urlRedirect: {path: "/products/old-handle", target: "/products/new-handle"}) {
  urlRedirect { id } userErrors { field message } } }
```

## Gotchas

- **Orders older than 60 days** are hidden unless the app has `read_all_orders`. If reconciliation looks wrong for an older product, this is the likely cause.
- **No inventory history API.** Adjustment history is only in Admin (variant → Inventory → *View adjustment history*).
- `inventoryLevels.quantities(names: [...])`: `available` = on_hand − committed − reserved. Compare the user's physical count with `on_hand`, not `available`.
- `search query` syntax: wrap multi-word values in single quotes (`product_type:'Outdoor Chairs'`). `title:` is a prefix/word match, so use `*` for prefixes.
- Smart collection rule sets are all-AND or all-OR (`appliedDisjunctively`). A collection can't express "type X AND (tag A OR tag B)". This is why tag-based stores need range tags like `2-4-seater`; number metafields with less-than / greater-than avoid it.
