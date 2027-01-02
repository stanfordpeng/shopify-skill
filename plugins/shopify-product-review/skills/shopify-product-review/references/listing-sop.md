# Product Listing SOP

The standard every product listing is reviewed against. Each rule says *why* it exists, so you can apply the intent to cases the rule doesn't spell out.

**The core idea:** metadata (type, tags, vendor, SKU, metafields) is for *us*. It should be minimal, consistent and predictable, so collections, menus, filters, reports and the warehouse all work without manual upkeep. The description is for *customers*. It should be complete, accurate and easy to scan, without padding.

## Contents
1. Product type
2. Tags
3. Vendor
4. Customer-facing description
5. SKUs and `sku_parts`
6. Inventory
7. SEO and URL handle
8. Media
9. Other fields
10. Pre-publish checklist

---

## 1. Product type: the primary function

**Rule:** Product type is the product's *primary function*. It is the main axis for building collections. Each product has exactly one type, chosen from the store's controlled list.

Typical types for outdoor furniture: Lounge Sets, Sofas, Chairs, Tables, Coffee Tables, Sun Loungers. Follow the *reference store's* exact wording. GardenArt uses `Outdoor Lounge Sets`, `Outdoor Chairs`, `Outdoor Tables`, `Sunloungers`. If a store sells both indoor and outdoor items, keep the `Outdoor` / `Indoor` prefix so the two ranges never share a type.

- Title Case, plural, one spelling. `Outdoor Chairs`, never also `Outdoor Chair` or `outdoor chairs`.
- Use a type for function, not for material, series, seat count or room. "Aluminium", "Como", "3 Seater" and "Indoor Furniture" are not functions. A catch-all type like `Indoor Furniture` hides the real function and makes it impossible to build an "Indoor Dining Chairs" collection from the type.
- Avoid near-synonyms that split one function across two types (`Outdoor Lounge` vs `Outdoor Lounge Sets`, `Outdoor Armchair` vs `Outdoor Chairs`). If a finer split is genuinely needed for menus (e.g. dining chairs vs armchairs), agree it once with the owner and add it to the controlled list.
- A set (sofa + chairs + table) is typed by what the customer is buying, which is the set: `Outdoor Lounge Sets` or a dining set type, not `Outdoor Sofas`.
- Separately, set Shopify's **standard product category** (e.g. `Furniture > Outdoor Furniture > Outdoor Seating`). It drives tax and Google/Meta feeds, and it doesn't replace the type.

**Why:** a smart collection like "product type = Outdoor Chairs" stays correct forever, with no tagging effort. Every extra spelling silently drops products out of it.

## 2. Tags and metafields: secondary attributes only

**Rule:** Secondary facts (seats, series, material, colour, campaign flags) are useful for collections and filters. A store can keep them in **tags** or in **product metafields** (e.g. `custom.material`, `custom.table_seating_num`). Either is fine: follow what the store's collection rules use, and don't record the same fact both ways unless something uses both. The rules below apply to both: one small vocabulary, one spelling, nothing that restates the type. Each value belongs to one of these classes:

| Class | Examples | Notes |
|---|---|---|
| Seat capacity | tags `2-4-seater`, `5-6-seater`; or a number metafield (`custom.table_seating_num` = `8`) | Match how the store's seat collections are built (see the note below). |
| Series / collection | `como`, `latour`, `spade`, `lisbon` | The product line name, lowercase. Sets that combine two series get both tags. |
| Material | `aluminium`, `rope`, `teak`, `ceramic`, `textilene` | Main visible materials only, usually 1–2, not every component. |
| Colour (optional) | `charcoal`, `white` | Only if the store filters or builds collections by colour. |
| Operational | `clearance`, `vic-clearance`, `qld-clearance`, `presale` | Campaign and location flags that drive a live collection or page. Remove them when the campaign ends. |

Format (Shopify recommends letters, numbers and hyphens only):
- lowercase, words joined with hyphens, no spaces, commas or line breaks. GardenArt currently has a tag literally containing a newline (`aluminium\nteak`). That is two tags pasted into one, and it matches nothing.
- **No prefixes** like `collection-`, `material-` or `colour-` (GardenArt style). One fact gets one tag. Overstock currently carries both `como` and `collection-como`, and both `aluminium` and `material-aluminium`, so half of them are dead weight.
- Australian spelling (`aluminium`, `colour`), consistent with titles.

**Don't tag:**
- **The product type again** (`outdoor-lounge`, `garden-sofa`, `outdoor-chair`, `chair`, `table`, `dining-set`, `sun-lounger` when the type already says it). The type already does this job.
- **Generic marketing words** (`outdoor-furniture`, `garden-furniture`, `weather-resistant`). They drive no collection, and Shopify says tags are not used by search engines. Put keywords in the SEO fields instead.
- **One-off tags** that no collection, filter or automation uses. If a tag appears on one product and nothing references it, it is almost certainly a typo or noise.

**Which duplicate is "live"?** Before you call a tag redundant, check the store's smart-collection rules. The tag a rule references is the one doing work. At Overstock Furniture, for example, the *material* collections are built on `material-aluminium`, so it's the plain `aluminium` that is dead weight today. Report the target standard, but recommend the safe migration order: add the new tag → repoint the collection rule → check the counts → remove the old tag. Never just delete a tag a rule uses.

**Seat-capacity note:** a smart collection's conditions are either *all* AND or *all* OR. "Type = Lounge Sets AND (1 OR 2 OR 3 seater)" is impossible with tags, so tag-based seat collections need one range tag (`1-3-seater`) that mirrors the store's ranges. A number metafield avoids this, because rules can use less-than / greater-than (GardenArt: `sofa_seating_num` < 4). Either way, an empty value means the product is missing from every seat collection.

**Why:** the owner wants tags to be a small, predictable vocabulary, so that building a collection or menu item is "pick type + one tag", and so the tag list in admin stays readable.

## 3. Vendor

**Rule:** exactly one spelling per vendor, matching the brand name as customers should see it (e.g. `Garden Art`, `Overstock Furniture`). Never `overstock furniture`, `Overstock furniture` or a trailing space. Shopify treats each spelling as a different vendor in filters and reports.

If a vendor value is an internal supplier code (e.g. `LM`), flag it and ask the owner whether the vendor should be the store brand or the manufacturer. Don't change it unilaterally.

## 4. Customer-facing description

**Rule:** detailed, accurate and scannable, without padding. Use the standard structure in `description-template.html` (Overstock Furniture's current format):

1. **Intro**: 1–2 short paragraphs (≈120 words max). What it is, the look, where it suits. Lead with the product name, series, configuration and colour.
2. **What's Included**: *required for sets and multi-piece items.* One row per component with its quantity (`2 × Armchairs`). It must agree with `sku_parts` and the packing list.
3. **Key Features**: 4–7 items, each a bold heading plus one or two sentences of concrete fact. "Water-repellent covers with a waterproof inner" is concrete. "Elevates your outdoor living experience" is not.
4. **Materials & Care**: frame, finish, cushions/fabric, top, colour, care instructions.
5. **Dimensions**: L × W/D × H in cm for each component, plus seat height where relevant. Optionally a dimension diagram image.

Accuracy checks (the most important part, because customers act on these):
- Title, intro, materials, colour, configuration (left/right arm, seat count) and dimensions must all agree with each other and with the supplier packing list or invoice.
- No contradictory facts across sections (e.g. "rope" in Features, "wicker" in Materials).
- No supplier copy in another language, no internal codes, no placeholder text (`TBC`, `xxx`, `lorem`).

HTML hygiene:
- **Every `<img>` must load.** Use Shopify CDN URLs (`cdn.shopify.com/...`), never a local path, Google Drive link or the old website domain.
- **Every `<a>` must resolve.** Internal links should be relative (`/pages/contact`) or on the store's own domain. Links to a retired site (e.g. the old WordPress host `stanp23.sg-host.com`) are broken and must be removed or repointed.
- Use `<h3>` for section headings (the theme styles them), with no inline `font-family` or font sizes pasted from Word, and no empty `<p>`, `<strong></strong>` or `<span>` wrappers.
- Images inside the description need `alt` text.

**Verbosity:** cut sentences that repeat the title or another section, stacked adjectives, and generic claims. If the intro says it and Key Features says it again, keep the Key Features version.

## 5. SKUs and `sku_parts`

**The model:** `sku_parts` splits **one smallest sellable product** into the cartons or part SKUs it ships as. A **Shopify bundle** groups **several sellable products** into a set. They nest: a bundle's components can each have their own `sku_parts`.

**Rules:**
- Every variant has a SKU. A missing SKU breaks stock sheets, order exports and pick slips.
- **Never modify a supplier's SKU.** Copy it exactly as it appears on the supplier document. Don't add a colour suffix, shorten it or reformat it, and don't suggest doing so: a changed SKU no longer matches the packing list, so every later stock check fails.
- **Two colours of one product may share a SKU.** Suppliers often give one SKU to every colour (`CARS648.3U` is both the brown and the grey Canyon 3 Seater). That's not an error. The colour in the product title tells them apart, so the title must name it.
- A SKU shared by products that *don't* differ only by colour is still a problem: a wrong SKU, a duplicate listing, or a title missing its colour. Check the supplier document, then correct the listing.
- If one sellable item ships as **several cartons or part SKUs** (e.g. a sofa frame plus seat, back and bolster cushions, or a table base plus glass top) **and it is not a Shopify bundle**, the variant metafield `custom.sku_parts` (multi-line text) must list every part, one line per part, as `qty * SKU`:

  ```
  1 * CAAS602.3L-R
  3 * CUSS602S(Agora)-WP
  3 * CUSS602BL(Agora)-WP
  1 * CUSS602BS(Agora)-WP
  ```
  (Example: *Como 3 Seater with Right Armrest Outdoor Aluminium Lounge in Charcoal*.)

- The source of truth is the **packing list or supplier invoice**. Ask for it. Don't infer parts from the description.
- Shopify bundles (variant `requiresComponents = true`) define components natively, so `sku_parts` is not needed there. A bundle's own SKU is optional, because its components carry SKUs.
- Sets built from separately sold products (e.g. Lisbon armchairs + Sedona table) should be a **Shopify bundle**, not a plain product with `sku_parts`, so stock comes off each component. Flag a set listed as a plain product. The bundle itself has no `sku_parts`; a component that ships as several cartons (e.g. the Lisbon armchair: frame + cushions) carries its own `sku_parts` on its own variant.
- **One supplier SKU that ships as several cartons** (the packing list shows a second row with packages but no item number, e.g. a table top and its base) still needs `sku_parts`. Give each carton a part SKU the warehouse can recognise, by adding a suffix to the supplier SKU. These labels exist only inside `sku_parts`; the product's own SKU stays as the supplier wrote it:

  ```
  1 * TAGC202.T24-DBB-TOP
  1 * TAGC202.T24-DBB-BASE
  ```
- If the store has no `custom.sku_parts` metafield definition yet, say so and recommend creating it (variant metafield, multi-line text) rather than leaving multi-carton items unrecorded.

**Why:** the warehouse picks from `sku_parts`. An empty or wrong list means a customer receives a sofa without its cushions.

## 6. Inventory

**Rules:**
- `Track quantity` is on for every stocked variant.
- Quantities are set **per location** (e.g. Gold Coast Store, Melbourne Store Location). A total is meaningless if it's in the wrong store.
- Stock comes from the user (typed, or a CSV/XLSX of SKU or title + quantity + location). **Never assume.** If a row is ambiguous (title matches two variants, no location, quantity "2+1"), ask.
- If the product has already sold, the user's number is usually the *initial* stock. Reconcile: `initial − sold + restocked returns = expected on hand`. The Admin API doesn't expose adjustment history, so for unexplained gaps check Admin → product → variant → Inventory → *View adjustment history*.
- Multi-part items: stock is counted in sellable units (complete sets), not cartons.

## 7. SEO and URL handle

**Rules:**
- **Handle** = the slug of the product title: lowercase, hyphens, no symbols (`*`, `&`, `×` become words or are dropped). `Lisbon & Sedona 2 Seater Outdoor Lounge Set in Silver Grey and White` should not live at `/products/sedona-2-seater-outdoor-lounge-set`. When the handle of a *live* product changes, always create a 301 redirect from the old URL.
- **SEO title** (`seo.title`): required. Product name plus brand, ≤ 70 characters (Google truncates around 60). Shorten words sensibly rather than cutting mid-word. Use "Aluminium", not "Alu".
- **SEO description** (`seo.description`): required. 120–160 characters, unique, one or two complete sentences with the key attributes (series, seats, material, colour) and a reason to buy. No truncated endings (`…Designed fo.`), no repeated phrases (`in Charcoal in charcoal`).
- Image alt text on every product image: describe the image (product + colour + angle).

## 8. Media

- At least one image. Active products without images are a blocker.
- The first image is the clean hero shot. Include a dimension diagram if one exists.
- No failed or processing media (`status != READY`).

## 9. Other fields

- **Ceramic, not stone**: sintered-stone tops are called *ceramic*, in titles, tags and `custom.material`. The description may add "sintered stone" as detail. `stone` is a legacy value.
- **Title**: Title Case, including series names (`La Tour`, not `LA TOUR`), in the same order as similar products in the store (series, seats, function, material, size, colour).
- **Metafield values** used by collections or filters (e.g. `custom.material`): same format as tags, lowercase and one spelling, using the values the collection rules expect (`["aluminium","ceramic"]`, never `["Aluminium","Ceramic"]`, and not a synonym such as `stone` for ceramic). Rule matching may ignore case, but filters and badges show each spelling separately.
- **Status**: keep `DRAFT` until the review passes.
- **Price / compare-at**: compare-at, if set, must be higher than price.
- **Barcode / GTIN, weight**: nice to have (feeds and shipping). Mention them as suggestions only.

## 10. Pre-publish checklist

- [ ] Product type from the controlled list; vendor spelled correctly
- [ ] Tags / metafields: only seats / series / material / (colour) / operational, lowercase, nothing restating the type; every field a collection rule uses is filled in
- [ ] Standard product category set
- [ ] Description follows the template; facts match the title and packing list; all images and links load
- [ ] Every variant has the supplier's exact SKU; colours sharing a SKU are named in their titles; multi-part items have `custom.sku_parts` matching the packing list
- [ ] Inventory tracked and correct per location
- [ ] Handle matches the title; SEO title and description present, within length, complete
- [ ] Images present, with alt text
