# Store notes

These are snapshots of the stores this skill was built around (December 2026). They are **examples, not a whitelist**: the skill works on any store the CLI can reach. Always re-read the live conventions snapshot, because these notes go stale.

## GardenArt (reference store for taxonomy)

- Domain: `www.gardenart.com.au` · myshopify: `wchqq3-rr.myshopify.com` · org "Garden Art"
- **Types (4):** `Outdoor Lounge Sets`, `Outdoor Chairs`, `Outdoor Tables`, `Sunloungers`. This is the model: few types, each one a primary function.
- **Vendor:** `Garden Art` only.
- **Collections:** by function (`outdoor-lounge-sets`, `outdoor-chairs`, `outdoor-tables`, `sunloungers`), seat range (`1-3-seater-lounge-sets`, `4-5-seater-lounge-sets`, `6-seater-lounge-sets`, `dining-table-for-2-6`, …), series (`alma`, `bossa`, `fano`, `la-tour`, `marine`, `orbit`) and material (`aluminium`, `rope`, `ceramic`, `teak`, `textilene`), plus `presale` and `feature`.
- **What drives them:** function collections use **product type**. Material and seat-range collections use **product metafields**, not tags: `custom.material` (a list; matching ignores case; values outside the rules, like `olefin`, drive nothing). The `ceramic` collection (renamed from `stone` on 8 Dec 2026) matches `Stone` OR `Ceramic` while products migrate: `ceramic` is the standard, and 11 older products still say `Stone`, `custom.sofa_seating_num` and `custom.table_seating_num` (numbers; e.g. `dining-table-for-8` is 7–8). Series collections such as `la-tour` are **manual**, so new products must be added by hand. `custom.badge_text` drives product badges.
- **`custom.sku_parts`** is in use (late December 2026) on sets and multi-carton items, as lines like `2 * CAAS337.1`. Shorthand: `FRAME(fabric)-WP` means the frame plus its cushions. Sets whose parts are also sold separately (e.g. a dining set's chairs) should be Shopify bundles instead, or the shared part oversells.
- **Locations:** Gold Coast Store, Melbourne Nunawanding, Melbourne Warehouse.
- **Containers.** Each shipment is a container number, such as `26V206`. Melbourne containers (e.g. 26V206 and 26V216) go into **Melbourne Nunawanding**. Brisbane containers (e.g. 26V207 and 26V217) go into **Gold Coast Store**. Quantities in the containers' INV+PL files are the expected stock, minus fulfilled sales. Supplier colour codes: V110 beige, V033 charcoal, V124 dark brown, V037 white, V123 light brown, V119 dune. In a PI, cushion rows (`CUS…`/`CUW…`/`TUS…`) belong to the frame row above them, and `45#`/`50#`/`60#` rows are loose scatter cushions.
- **Tag format:** unprefixed, lowercase-hyphenated (`aluminium`, `fano`, `2-4-seater`). This is the target format. Tags currently drive few collections, so wrong tags hurt less here than wrong metafields.
- **Its own issues** (it's a model, not perfect):
  - Tags containing line breaks: `aluminium\nteak`, `aluminiu\nolefin` (also misspelt), `aluminium\nteak\nolefin`. Each should be split into separate tags.
  - Generic tags on ~30 products: `outdoor-furniture`, `garden-furniture`, `weather-resistant`, plus type-restating tags (`outdoor-table`, `outdoor-chair`, `chair`, `table`, `dining-set`, `sunlounger`, `lounge-set`). Remove them unless a collection rule uses them.
  - Descriptions are bullet lists with dimensions and package dimensions. They're accurate, but shorter and less structured than Overstock's template.

## Overstock Furniture (reference for descriptions)

- Domain: `overstockfurniture.com.au` · myshopify: `zapir9-mf.myshopify.com`
- Locations: **Gold Coast Store**, **Melbourne Store Location**. Stock must be given per location.
- **Types (9):** `Indoor Furniture`, `Outdoor Armchair`, `Outdoor Chairs`, `Outdoor Coffee Table`, `Outdoor Dining Chair`, `Outdoor Dining Set`, `Outdoor Dining Table`, `Outdoor Lounge`, `Sunloungers`. Mixed singular/plural, near-synonyms (`Outdoor Chairs` / `Outdoor Dining Chair` / `Outdoor Armchair`), and a catch-all `Indoor Furniture` with the real function pushed into tags (`indoor-dining-chairs`, `indoor-mirrors`, …). Two products had an empty type.
- **Vendors:** `Overstock Furniture`, `LM` (55 indoor products; probably a supplier code, so ask the owner).
- **Tags (~90):** prefixed and unprefixed duplicates side by side (`collection-como` + `como`, `material-aluminium` + `aluminium`, `colour-white` + `white`), plus type-restating tags (`outdoor-lounge`, `garden-sofa`, `outdoor-chair`, `dining-table`).
- **Which tags are live:** material collections use `material-*` tags. Series collections use **title contains** (`Como`, `Lisbon`, …), so `como` / `collection-como` tags drive nothing. Seat collections (`1-seater`, `2-seater`, `3-seater`) use type `Outdoor Lounge` + title contains. Indoor collections use `indoor-*` tags. The `allure` collection matches title contains `Glamour`, which looks like a mistake worth flagging.
- **Descriptions:** the standard template (`description-template.html`) comes from here: intro, What's Included, Key Features, Materials & Care, Dimensions plus a diagram. Older products still link to the retired site `www.stanp23.sg-host.com`, so those links are broken.
- **SEO:** some `seo.description` values are machine-generated and truncated (e.g. "…Designed fo."). Some `seo.title` values abbreviate to "Alu".
- **Example products:**
  - *Como 3 Seater with Right Armrest Outdoor Aluminium Lounge in Charcoal*: a good `custom.sku_parts` example (frame + three cushion SKUs).
  - *Lisbon & Sedona 2 Seater Outdoor Lounge Set in Silver Grey and White*: a Shopify bundle (`requiresComponents`), so it needs no `sku_parts`. It's still a bad example: handle `sedona-2-seater-outdoor-lounge-set` doesn't match the title, the SEO fields are empty, and the tag `outdoor-lounge` restates the type.
  - *Como Outdoor Lounge Set*: the description contains two `<img>` tags with no `src`, which render as broken images.

## Jardin de Chloé

- Org "Jardin de Chloé" (1 store). Not yet profiled. Run the conventions snapshot on first use and add a section here.

## Decisions still open (ask the owner; don't decide in a review)

1. Final controlled list of product types for Overstock (adopt GardenArt's four, plus `Outdoor Sofas` / `Outdoor Coffee Tables`? Split indoor by function?).
2. Whether `LM` stays as a vendor.
3. Seat-range tags vs. title-contains rules for seat collections.
