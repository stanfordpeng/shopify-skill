#!/usr/bin/env python3
"""Mechanical checks for Shopify product listings against the listing SOP.

Input: one or more JSON files written by
    shopify store execute --query-file assets/products.graphql --output-file <file>
Optional: a conventions snapshot (assets/conventions.graphql) and a stock sheet.

Findings are leads for the reviewer, not verdicts. Severities:
    blocker | should-fix | suggestion | needs-input

Stdlib only. Reading .xlsx stock sheets needs openpyxl (pip install openpyxl);
otherwise export the sheet to CSV.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

TAG_PREFIXES = ("collection-", "material-", "colour-", "color-", "series-", "seat-", "type-")
GENERIC_TAGS = {
    "outdoor-furniture", "garden-furniture", "weather-resistant", "furniture",
    "outdoor", "garden", "patio", "new", "sale-item",
}
# Tags that typically restate a product type / function.
TYPE_WORDS = {
    "lounge", "lounges", "sofa", "sofas", "chair", "chairs", "table", "tables",
    "armchair", "armchairs", "sunlounger", "sunloungers", "lounger", "loungers",
    "set", "sets", "dining", "coffee", "stool", "stools", "bench", "daybed",
}
TYPE_QUALIFIERS = {"outdoor", "indoor", "garden", "sun", "dining", "lounge", "coffee"}
# Product type is function only (SOP §1). Materials and seat counts belong in tags/metafields.
MATERIAL_WORDS = {
    "wicker", "rattan", "aluminium", "aluminum", "alu", "teak", "rope", "ceramic", "stone",
    "glass", "sling", "textilene", "olefin", "fabric", "leather", "timber", "wood", "wooden",
    "steel", "metal", "marble", "concrete",
}
SEAT_COUNT_RE = re.compile(r"\b\d+(?:\s*-\s*\d+)?[\s-]*seat(?:er|ers|s)?\b", re.I)
# Colours can share one supplier SKU; the title tells them apart (SOP §5).
COLOUR_WORDS = {
    "white", "black", "grey", "charcoal", "silver", "brown", "beige", "champagne", "coffee",
    "cream", "ivory", "natural", "sand", "dune", "taupe", "blue", "navy", "green", "olive",
    "red", "orange", "yellow", "pink", "gold", "golden", "crown", "bronze", "driftwood",
    "dark", "light",
}
PLACEHOLDER_RE = re.compile(r"\b(lorem|ipsum|tbc|tbd|xxx+|placeholder|todo)\b", re.I)
# Template sections (SOP §4). A section counts if it's a heading or a "Label:" line.
SECTIONS = {
    "Key Features": r"key\s+features|features",
    "Materials & Care": r"materials?(?:\s*(?:&|and)\s*care)?|care",
    "Dimensions": r"dimensions?",
}
INCLUDED = r"what.?s\s+included|in\s+the\s+box|includes"
SET_HINT_RE = re.compile(r"\bset\b|\s&\s|\bwith\b.*\b(table|chairs?|ottoman)\b|\bpiece\b|\bpcs?\b", re.I)
SKU_PART_LINE = re.compile(r"^\s*(\d+)\s*[*x×]\s*(\S.*?)\s*$", re.I)
SEO_TITLE_MAX = 70
SEO_DESC_MIN, SEO_DESC_MAX = 120, 160
INTRO_WORDS_MAX = 150


# ---------------------------------------------------------------- helpers
def title_words(text: str) -> list[str]:
    return ["grey" if w == "gray" else w for w in re.findall(r"[a-z0-9]+", (text or "").lower())]


def colours(text: str) -> frozenset:
    return frozenset(w for w in title_words(text) if w in COLOUR_WORDS)


def without_colours(text: str) -> tuple:
    return tuple(w for w in title_words(text) if w not in COLOUR_WORDS)


def full_title(p: dict, v: dict) -> str:
    return p["title"] if v["title"] == "Default Title" else f"{p['title']} - {v['title']}"


def differ_only_by_colour(titles: list[str]) -> bool:
    """Same product in different colours: every title names its own colour and is otherwise equal."""
    cols = [colours(t) for t in titles]
    return all(cols) and len(set(cols)) == len(cols) and len({without_colours(t) for t in titles}) == 1


def slugify(title: str) -> str:
    s = title.lower().replace("&", " ").replace("×", " x ")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def norm_word(s: str) -> str:
    s = re.sub(r"\s+", " ", s.strip().lower())
    return re.sub(r"s\b", "", s)  # crude singularisation for variant detection


def load_products(paths: list[str]) -> list[dict]:
    out = []
    for p in paths:
        d = json.loads(Path(p).read_text())
        d = d.get("data", d)
        if "products" in d:
            out.extend(d["products"]["nodes"])
        elif "product" in d and d["product"]:
            out.append(d["product"])
        else:
            sys.exit(f"{p}: no 'products' or 'product' key found")
    return out


class DescParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images, self.links, self.headings = [], [], []
        self.text_chunks, self.intro_chunks = [], []
        self.empty_inline = 0
        self.inline_fonts = 0
        self._in_heading = None
        self._seen_heading = False
        self._open_inline = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        style = (a.get("style") or "").lower()
        if "font-family" in style or "font-size" in style:
            self.inline_fonts += 1
        if tag == "img":
            self.images.append({"src": a.get("src") or "", "alt": a.get("alt")})
        elif tag == "a":
            self.links.append(a.get("href") or "")
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._in_heading = tag
            self.headings.append("")
            self._seen_heading = True
        if tag in ("strong", "span", "b", "em", "p"):
            self._open_inline.append([tag, ""])

    def handle_endtag(self, tag):
        if tag == self._in_heading:
            self._in_heading = None
        if self._open_inline and self._open_inline[-1][0] == tag:
            _, txt = self._open_inline.pop()
            if not txt.strip():
                self.empty_inline += 1

    def handle_data(self, data):
        if self._in_heading:
            self.headings[-1] += data
        for item in self._open_inline:
            item[1] += data
        self.text_chunks.append(data)
        if not self._seen_heading:
            self.intro_chunks.append(data)


def check_url(url: str, timeout: float = 10.0) -> str | None:
    """Return None if reachable, else a short reason."""
    req_headers = {"User-Agent": "Mozilla/5.0 (product-review link check)"}
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers=req_headers)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status < 400:
                    return None
                reason = f"HTTP {r.status}"
        except urllib.error.HTTPError as e:
            reason = f"HTTP {e.code}"
            if method == "HEAD" and e.code in (403, 405, 501):
                continue
        except Exception as e:  # DNS failure, timeout, TLS…
            reason = type(e).__name__ + (f": {e.reason}" if hasattr(e, "reason") else "")
        if method == "GET" or not reason.startswith("HTTP 4"):
            return reason
    return reason


def read_stock(path: str) -> list[dict]:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            import openpyxl  # type: ignore
        except ImportError:
            sys.exit("Reading .xlsx needs openpyxl (pip install openpyxl) or export to CSV.")
        ws = openpyxl.load_workbook(p, read_only=True, data_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        header = [str(h or "").strip().lower() for h in rows[0]]
        records = [dict(zip(header, r)) for r in rows[1:] if any(c is not None for c in r)]
    else:
        with p.open(newline="", encoding="utf-8-sig") as f:
            records = [{(k or "").strip().lower(): v for k, v in r.items()} for r in csv.DictReader(f)]

    def pick(r, *names):
        for n in names:
            for k, v in r.items():
                if k == n or k.replace(" ", "_") == n:
                    if v not in (None, ""):
                        return str(v).strip()
        return None

    out = []
    for i, r in enumerate(records, start=2):
        out.append({
            "row": i,
            "sku": pick(r, "sku", "variant sku", "variant_sku", "code"),
            "title": pick(r, "title", "name", "product", "product name", "product_name"),
            "location": pick(r, "location", "store", "warehouse"),
            "colour": pick(r, "colour", "color"),
            "quantity": pick(r, "quantity", "qty", "stock", "on hand", "on_hand"),
        })
    return out


# ---------------------------------------------------------------- audit
class Auditor:
    def __init__(self, args):
        self.args = args
        self.conv = json.loads(Path(args.conventions).read_text()) if args.conventions else None
        if self.conv:
            self.conv = self.conv.get("data", self.conv)
        self.rule_values = defaultdict(list)  # (column, value_lower) -> [collection handles]
        if self.conv:
            for c in self.conv.get("collections", {}).get("nodes", []):
                for r in (c.get("ruleSet") or {}).get("rules", []):
                    self.rule_values[(r["column"], r["condition"].lower())].append(c["handle"])
        self.link_cache: dict[str, str | None] = {}

    # helpers
    def tag_rules(self, tag):
        return self.rule_values.get(("TAG", tag.lower()), [])

    def find(self, sev, field, problem, fix=""):
        return {"severity": sev, "field": field, "problem": problem, "fix": fix}

    def reachable(self, url):
        if url not in self.link_cache:
            self.link_cache[url] = check_url(url)
        return self.link_cache[url]

    def admin_url(self, gid):
        store = (self.args.store or "").strip().lower()
        store = re.sub(r"^https?://", "", store).split("/")[0]
        if not store:
            return None
        if "." not in store:
            store += ".myshopify.com"
        # <shop>.myshopify.com/admin/... redirects to the right admin.shopify.com/store/<handle>,
        # which can differ from the myshopify subdomain.
        return f"https://{store}/admin/products/{gid.rsplit('/', 1)[-1]}"

    def audit(self, products):
        results = []
        sku_titles = defaultdict(list)
        for p in products:
            for v in p["variants"]["nodes"]:
                if (v.get("sku") or "").strip():
                    sku_titles[v["sku"].strip()].append(full_title(p, v))
        for p in products:
            f = []
            f += self.check_core(p)
            f += self.check_tags(p)
            f += self.check_seo(p)
            f += self.check_description(p)
            f += self.check_media(p)
            f += self.check_variants(p, sku_titles)
            results.append({
                "id": p["id"], "title": p["title"], "handle": p["handle"], "status": p.get("status"),
                "admin_url": self.admin_url(p["id"]), "storefront_url": p.get("onlineStoreUrl"),
                "skus": [v["sku"] for v in p["variants"]["nodes"] if v.get("sku")],
                "productType": p.get("productType"), "vendor": p.get("vendor"), "tags": p.get("tags", []),
                "findings": f,
            })
        return results

    def check_core(self, p):
        f = []
        ptype, vendor = (p.get("productType") or "").strip(), (p.get("vendor") or "")
        if not ptype:
            f.append(self.find("blocker", "productType", "Product type is empty",
                               "Set the primary-function type from the store's controlled list"))
        not_function = [w for w in re.findall(r"[A-Za-z]+", ptype) if w.lower() in MATERIAL_WORDS]
        not_function += SEAT_COUNT_RE.findall(ptype)
        if not_function:
            f.append(self.find("should-fix", "productType",
                               f"Type '{ptype}' contains a material or seat count: {not_function}",
                               "Type is function only: use the store's existing function type, and keep the "
                               "material/seats in a tag or metafield"))
        if not vendor.strip():
            f.append(self.find("blocker", "vendor", "Vendor is empty", "Set the brand vendor"))
        elif vendor != vendor.strip() or "  " in vendor:
            f.append(self.find("should-fix", "vendor", f"Vendor has stray whitespace: {vendor!r}", vendor.strip()))
        if self.conv:
            vendors = self.conv.get("productVendors", {}).get("nodes", [])
            twins = [v for v in vendors if v != vendor and norm_word(v) == norm_word(vendor)]
            if twins:
                f.append(self.find("should-fix", "vendor",
                                   f"Vendor '{vendor}' has spelling variants in the store: {twins}",
                                   "Pick one spelling and use it everywhere"))
            types = self.conv.get("productTypes", {}).get("nodes", [])
            if ptype:
                ttwins = [t for t in types if t != ptype and norm_word(t) == norm_word(ptype)]
                if ttwins:
                    f.append(self.find("should-fix", "productType",
                                       f"Type '{ptype}' has spelling/plural variants: {ttwins}",
                                       "Standardise on one value from the controlled list"))
                if not self.rule_values.get(("TYPE", ptype.lower())):
                    f.append(self.find("suggestion", "productType",
                                       f"No smart collection is built on type '{ptype}'",
                                       "Check the type is from the controlled list; menus may not reach this product"))
        if not p.get("category"):
            f.append(self.find("suggestion", "category", "Standard product category not set",
                               "Set the most specific Shopify category (tax + Google/Meta feeds)"))
        return f

    def check_tags(self, p):
        f = []
        tags = p.get("tags", [])
        tagset = {t.lower() for t in tags}
        ptype_words = set(re.findall(r"[a-z]+", (p.get("productType") or "").lower()))
        for t in tags:
            if re.search(r"[\n\r,]", t):
                parts = [x.strip() for x in re.split(r"[\n\r,]+", t) if x.strip()]
                f.append(self.find("should-fix", "tags", f"Tag contains a line break/comma: {t!r}",
                                   f"Split into separate tags: {parts}"))
                continue
            if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", t):
                f.append(self.find("should-fix", "tags", f"Tag not lowercase-hyphenated: '{t}'",
                                   f"Use '{slugify(t)}'"))
            used_by = self.tag_rules(t)
            note = f" (but collection rules use it: {used_by} — migrate rule first)" if used_by else ""
            for pre in TAG_PREFIXES:
                if t.lower().startswith(pre):
                    bare = t.lower()[len(pre):]
                    if bare in tagset:
                        f.append(self.find("should-fix", "tags",
                                           f"Duplicate tag pair '{t}' + '{bare}'{note}",
                                           "Keep one unprefixed tag (SOP §2)"))
                    break
            if t.lower() in GENERIC_TAGS:
                f.append(self.find("should-fix", "tags", f"Generic tag '{t}' adds nothing{note}",
                                   "Remove; put keywords in SEO fields instead"))
                continue
            words = set(t.lower().split("-"))
            if words and words <= (TYPE_WORDS | TYPE_QUALIFIERS) and words & TYPE_WORDS and (
                    words & ptype_words or words <= TYPE_WORDS | {"outdoor", "garden", "indoor"}):
                f.append(self.find("should-fix", "tags",
                                   f"Tag '{t}' describes a function — that's the product type's job (type: '{p.get('productType')}'){note}",
                                   "Remove; build function collections from product type"))
        if len(tags) > 8:
            f.append(self.find("suggestion", "tags", f"{len(tags)} tags — likely redundant",
                               "Aim for seats + series + material (+ colour/operational)"))
        return f

    def check_seo(self, p):
        f = []
        title, handle = p["title"], p["handle"]
        want = slugify(title)
        if handle != want:
            f.append(self.find("should-fix", "handle",
                               f"Handle '{handle}' doesn't match title",
                               f"'{want}' (set redirectNewHandle so the old URL 301s)"))
        seo = p.get("seo") or {}
        st, sd = (seo.get("title") or "").strip(), (seo.get("description") or "").strip()
        if not st:
            f.append(self.find("should-fix", "seo.title", "SEO title empty (Shopify falls back to product title)",
                               f"'{title}' + ' | <brand>' within {SEO_TITLE_MAX} chars"))
        elif len(st) > SEO_TITLE_MAX:
            f.append(self.find("should-fix", "seo.title", f"SEO title {len(st)} chars (> {SEO_TITLE_MAX})", "Shorten"))
        if st and re.search(r"\bAlu\b", st):
            f.append(self.find("suggestion", "seo.title", "SEO title abbreviates 'Aluminium' to 'Alu'",
                               "Spell out; shorten elsewhere"))
        if not sd:
            f.append(self.find("should-fix", "seo.description", "SEO description empty",
                               f"Write {SEO_DESC_MIN}-{SEO_DESC_MAX} chars, complete sentence(s)"))
        else:
            if not (SEO_DESC_MIN <= len(sd) <= SEO_DESC_MAX):
                f.append(self.find("should-fix" if len(sd) < 70 else "suggestion", "seo.description",
                                   f"SEO description {len(sd)} chars (target {SEO_DESC_MIN}-{SEO_DESC_MAX})",
                                   "Rewrite to length"))
            last = re.findall(r"(\w+)\W*$", sd)
            if not re.search(r"[.!?]$", sd) or (last and len(last[0]) <= 3 and last[0].lower() not in
                                               {"set", "you", "day", "use", "sun", "now", "all", "two"}):
                f.append(self.find("should-fix", "seo.description",
                                   f"SEO description looks truncated: '…{sd[-30:]}'", "Rewrite as complete sentence(s)"))
            m = re.search(r"\b(\w+(?:\s+\w+)+)\b.*\b\1\b", sd, re.I)
            if m and len(m.group(1)) > 6:
                f.append(self.find("suggestion", "seo.description", f"Repeated phrase '{m.group(1)}'", "Remove repetition"))
        return f

    def check_description(self, p):
        f = []
        html = p.get("descriptionHtml") or ""
        if not html.strip():
            return [self.find("blocker", "description", "Description is empty", "Write from template (SOP §4)")]
        dp = DescParser()
        dp.feed(html)
        text = " ".join(dp.text_chunks)
        if PLACEHOLDER_RE.search(text):
            f.append(self.find("blocker", "description",
                               f"Placeholder text: '{PLACEHOLDER_RE.search(text).group(0)}'", "Replace with real content"))
        heads = " | ".join(dp.headings)

        def has(rx):
            return re.search(rx, heads, re.I) or re.search(rf"(?:^|\s)(?:{rx})\s*:", text, re.I)
        missing = [name for name, rx in SECTIONS.items() if not has(rx)]
        is_set = bool(SET_HINT_RE.search(p["title"])) or any(
            v.get("requiresComponents") for v in p["variants"]["nodes"])
        if is_set and not has(INCLUDED):
            missing.insert(0, "What's Included")
        if missing:
            f.append(self.find("should-fix", "description",
                               f"Doesn't follow the description template (SOP §4): no {', '.join(missing)}",
                               "Rewrite using references/description-template.html"))
        intro_words = len(" ".join(dp.intro_chunks).split())
        if dp.headings and intro_words > INTRO_WORDS_MAX:
            f.append(self.find("suggestion", "description", f"Intro is {intro_words} words (aim ≤ ~120)",
                               "Trim repetition and generic claims"))
        if dp.inline_fonts:
            f.append(self.find("suggestion", "description", f"{dp.inline_fonts} inline font styles (pasted from Word?)",
                               "Strip font-family/font-size"))
        if dp.empty_inline:
            f.append(self.find("suggestion", "description", f"{dp.empty_inline} empty <p>/<strong>/<span> tags", "Remove"))

        own_hosts = {h.lower() for h in (self.args.own_domain or [])}
        if p.get("onlineStoreUrl"):
            own_hosts.add(urllib.parse.urlparse(p["onlineStoreUrl"]).hostname or "")
        base = self.args.base_url or (p.get("onlineStoreUrl") or "")
        bad_hosts = {h.lower() for h in (self.args.dead_domain or [])}

        for img in dp.images:
            src = img["src"].strip()
            if src.startswith("//"):
                src = "https:" + src
            if not src:
                f.append(self.find("blocker", "description", "<img> with empty src", "Remove or fix"))
                continue
            host = (urllib.parse.urlparse(src).hostname or "").lower()
            if not src.startswith("http"):
                f.append(self.find("blocker", "description", f"Image uses a non-URL path: '{src[:80]}'",
                                   "Upload to Shopify Files and use the CDN URL"))
                continue
            if host in bad_hosts:
                f.append(self.find("blocker", "description", f"Image on retired domain: {src[:100]}", "Re-host on Shopify CDN"))
            elif "cdn.shopify.com" not in host and not host.endswith("shopify.com"):
                f.append(self.find("should-fix", "description", f"Image hosted off Shopify: {host}",
                                   "Upload to Shopify Files and use the CDN URL"))
            if img["alt"] is None or not img["alt"].strip():
                f.append(self.find("suggestion", "description", f"Image without alt text: …{src[-50:]}",
                                   "Add descriptive alt"))
            if self.args.check_links:
                err = self.reachable(src)
                if err:
                    f.append(self.find("blocker", "description", f"Broken image ({err}): {src[:120]}", "Replace image"))

        for href in dp.links:
            href = href.strip().replace("&amp;", "&")
            if not href or href.startswith(("mailto:", "tel:", "#")):
                continue
            absu = urllib.parse.urljoin(base, href) if base else href
            host = (urllib.parse.urlparse(absu).hostname or "").lower()
            if host in bad_hosts:
                f.append(self.find("should-fix", "description", f"Link to retired domain: {href[:100]}",
                                   "Remove or point to the current page"))
                continue
            if self.args.check_links and absu.startswith("http"):
                err = self.reachable(absu)
                if err:
                    f.append(self.find("should-fix", "description", f"Broken link ({err}): {href[:120]}",
                                       "Remove or fix"))
            elif own_hosts and host and host not in own_hosts and not host.endswith("shopify.com"):
                f.append(self.find("suggestion", "description", f"External link: {href[:100]}",
                                   "Confirm it's intentional (run with --check-links to verify)"))
        return f

    def check_media(self, p):
        f = []
        media = (p.get("media") or {}).get("nodes", [])
        if not media:
            sev = "blocker" if p.get("status") == "ACTIVE" else "should-fix"
            f.append(self.find(sev, "media", "No product images", "Upload at least a hero image"))
        bad = [m for m in media if m.get("status") not in (None, "READY")]
        if bad:
            f.append(self.find("should-fix", "media", f"{len(bad)} media not READY ({bad[0].get('status')})",
                               "Re-upload"))
        no_alt = [m for m in media if not (m.get("alt") or "").strip()]
        if no_alt:
            f.append(self.find("suggestion", "media", f"{len(no_alt)}/{len(media)} images without alt text",
                               "Alt = product + colour + view"))
        return f

    def check_variants(self, p, sku_titles):
        f = []
        for v in p["variants"]["nodes"]:
            label = "" if v["title"] == "Default Title" else f" [{v['title']}]"
            sku = (v.get("sku") or "").strip()
            if not sku and v.get("requiresComponents"):
                f.append(self.find("suggestion", "sku", f"Bundle variant{label} has no SKU of its own",
                                   "Optional for bundles (components carry SKUs); add one if order exports/stock sheets use it"))
            elif not sku:
                f.append(self.find("blocker", "sku", f"Variant{label} has no SKU",
                                   "Add the supplier SKU (needed for stock sheets & picking)"))
            elif len(sku_titles[sku]) > 1 and not differ_only_by_colour(sku_titles[sku]):
                f.append(self.find("blocker", "sku",
                                   f"SKU '{sku}' used by {len(sku_titles[sku])} variants that don't differ only by colour",
                                   "Check the supplier document for a wrong SKU, a duplicate listing or a title missing "
                                   "its colour. Never alter the supplier's SKU to make it unique"))
            inv = v.get("inventoryItem") or {}
            if inv and not inv.get("tracked"):
                f.append(self.find("should-fix", "inventory", f"Variant{label} inventory not tracked",
                                   "Turn on Track quantity"))
            try:
                if v.get("compareAtPrice") and float(v["compareAtPrice"]) <= float(v["price"]):
                    f.append(self.find("should-fix", "price",
                                       f"Compare-at {v['compareAtPrice']} ≤ price {v['price']}{label}",
                                       "Raise compare-at or clear it"))
            except (TypeError, ValueError):
                pass
            if v.get("requiresComponents"):
                continue  # native bundle: components handled by Shopify
            raw = ((v.get("skuParts") or {}).get("value") or "").strip()
            if raw:
                bad = [l for l in raw.splitlines() if l.strip() and not SKU_PART_LINE.match(l)]
                if bad:
                    f.append(self.find("should-fix", "sku_parts", f"Unparseable sku_parts line(s){label}: {bad}",
                                       "One part per line as 'qty * SKU'"))
            else:
                looks_multi = bool(SET_HINT_RE.search(p["title"])) or "set" in (p.get("productType") or "").lower()
                if looks_multi:
                    f.append(self.find("needs-input", "sku_parts",
                                       f"Looks multi-part but custom.sku_parts is empty{label}",
                                       "Ask for the packing list / invoice and fill sku_parts"))
        return f

    # ------------------------------------------------------------ stock
    def pick_by_colour(self, row, cands):
        """One supplier SKU can cover several colours: match the row on SKU + colour. Returns (hit, reason)."""
        def title(c):
            p, v = c
            # A bundle component only carries its product handle, which includes the colour.
            return full_title(p, v) if "inventoryItem" in v else v["product"]["handle"]
        want = colours(row["colour"]) or colours(row["title"])
        if len(cands) == 1:
            have = colours(title(cands[0]))
            if want and have and not want & have:
                return None, f"in {'/'.join(sorted(want))}: only found in {'/'.join(sorted(have))}"
            return cands[0], ""
        if want:
            exact = [c for c in cands if colours(title(c)) == want]
            close = exact or [c for c in cands if colours(title(c)) & want]
            if len(close) == 1:
                return close[0], ""
        return None, (f"is shared by {len(cands)} products: {[title(c) for c in cands]} — "
                      "add a colour column to the stock sheet, or ask which colour this row is")

    def audit_stock(self, products, rows, results):
        by_id = {r["id"]: r for r in results}
        locations = sorted({lvl["location"]["name"] for p in products for v in p["variants"]["nodes"]
                            for lvl in ((v.get("inventoryItem") or {}).get("inventoryLevels") or {}).get("nodes", [])})
        by_sku, by_title = defaultdict(dict), defaultdict(list)  # sku -> {variant id: (p, v)}
        stocked = []  # (product, variant-like) pairs that should have a stock row
        for p in products:
            for v in p["variants"]["nodes"]:
                comps = (v.get("productVariantComponents") or {}).get("nodes", [])
                if v.get("requiresComponents"):
                    # A bundle's stock is its components' stock: match sheet rows to those.
                    for c in comps:
                        cv = dict(c["productVariant"], title=f"component of {v.get('sku') or p['title']}")
                        if cv.get("sku"):
                            by_sku[cv["sku"].strip().lower()].setdefault(cv["id"], (p, cv))
                            stocked.append((p, cv))
                    continue
                stocked.append((p, v))
                if v.get("sku"):
                    by_sku[v["sku"].strip().lower()][v["id"]] = (p, v)
                name = p["title"] if v["title"] == "Default Title" else f"{p['title']} - {v['title']}"
                by_title[name.strip().lower()].append((p, v))
                by_title[p["title"].strip().lower()].append((p, v))
        unmatched, matched_ids, component_rows = [], set(), []
        for r in rows:
            hit = None
            if r["sku"] and r["sku"].lower() in by_sku:
                cands = list(by_sku[r["sku"].lower()].values())
                hit, why = self.pick_by_colour(r, cands)
                if not hit:
                    unmatched.append(f"row {r['row']}: {r['sku']} {why}")
                    if len(cands) > 1:  # already asked about these; don't also report "no stock row"
                        matched_ids.update(v["id"] for _, v in cands)
                    continue
            elif r["title"]:
                cands = by_title.get(r["title"].lower(), [])
                uniq = {v["id"]: (p, v) for p, v in cands}
                if len(uniq) == 1:
                    hit = next(iter(uniq.values()))
                elif len(uniq) > 1:
                    unmatched.append(f"row {r['row']}: title '{r['title']}' matches {len(uniq)} variants — need SKU")
                    continue
            if not hit:
                unmatched.append(f"row {r['row']}: {r['sku'] or r['title']} not found in reviewed products")
                continue
            p, v = hit
            matched_ids.add(v["id"])
            if "inventoryItem" not in v:  # bundle component: its stock isn't in this export
                component_rows.append(f"row {r['row']}: {r['sku']} ({v['title']}, product '{v['product']['handle']}')")
                continue
            loc = r["location"] or self.args.location
            if not loc and len(locations) > 1:
                by_id[p["id"]]["findings"].append(self.find(
                    "needs-input", "inventory",
                    f"Stock row {r['row']} has no location; store has {locations}", "Ask which location"))
                continue
            loc = loc or (locations[0] if locations else None)
            try:
                want = int(float(r["quantity"]))
            except (TypeError, ValueError):
                by_id[p["id"]]["findings"].append(self.find(
                    "needs-input", "inventory", f"Stock row {r['row']} quantity unclear: {r['quantity']!r}",
                    "Ask for a number"))
                continue
            levels = ((v.get("inventoryItem") or {}).get("inventoryLevels") or {}).get("nodes", [])
            lvl = next((l for l in levels if l["location"]["name"].lower() == (loc or "").lower()), None)
            if not lvl:
                by_id[p["id"]]["findings"].append(self.find(
                    "blocker", "inventory", f"{v.get('sku') or v['title']}: not stocked at '{loc}' (sheet says {want})",
                    "Activate the location and set on_hand"))
                continue
            q = {x["name"]: x["quantity"] for x in lvl["quantities"]}
            if q.get("on_hand") != want:
                by_id[p["id"]]["findings"].append(self.find(
                    "blocker", "inventory",
                    f"{v.get('sku') or v['title']} @ {loc}: Shopify on_hand {q.get('on_hand')} "
                    f"(committed {q.get('committed')}), sheet {want}",
                    "Reconcile with orders (SKILL Step 5a) before changing"))
        missing = [(p, v) for p, v in stocked if v["id"] not in matched_ids]
        for p, v in missing:
            by_id[p["id"]]["findings"].append(self.find(
                "needs-input", "inventory", f"No stock row for {v.get('sku') or p['title']}",
                "Ask the user for the quantity"))
        if component_rows:
            unmatched.append("bundle component rows, not compared (check stock on the component products): "
                             + "; ".join(component_rows))
        return unmatched


SEV_ORDER = {"blocker": 0, "needs-input": 1, "should-fix": 2, "suggestion": 3}


def issue_kind(fi):
    """Rough grouping key: the finding with its product-specific values blanked out."""
    s = re.sub(r"\s*\([^)]*\)", "", fi["problem"])
    s = re.sub(r"(?<!\w)'[^']*'(?!\w)|\"[^\"]*\"|\[[^\]]*\]", "…", s)
    s = re.sub(r"https?://\S+|\d+", "#", s.split(":")[0] if ": " in s else s)
    return (fi["severity"], fi["field"], s.strip())


def repeated_issues(results, min_products=2):
    groups = defaultdict(list)
    for r in results:
        for fi in r["findings"]:
            key = issue_kind(fi)
            if r not in groups[key]:
                groups[key].append(r)
    rows = [{"severity": k[0], "field": k[1], "issue": k[2],
             "products": [{"title": r["title"], "admin_url": r["admin_url"]} for r in rs]}
            for k, rs in groups.items() if len(rs) >= min_products]
    return sorted(rows, key=lambda x: (SEV_ORDER[x["severity"]], -len(x["products"])))


def write_csv(path, results):
    cols = ["product", "admin_url", "storefront_url", "handle", "status", "skus",
            "severity", "field", "problem", "fix"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in results:
            for fi in sorted(r["findings"], key=lambda x: SEV_ORDER[x["severity"]]):
                w.writerow({"product": r["title"], "admin_url": r["admin_url"] or "",
                            "storefront_url": r["storefront_url"] or "", "handle": r["handle"],
                            "status": r["status"], "skus": " ".join(r["skus"]),
                            "severity": fi["severity"], "field": fi["field"],
                            "problem": fi["problem"], "fix": fi["fix"]})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("products", nargs="+", help="JSON output(s) of assets/products.graphql")
    ap.add_argument("--conventions", help="JSON output of assets/conventions.graphql")
    ap.add_argument("--stock", help="CSV/XLSX with sku or title, quantity, optional location")
    ap.add_argument("--location", help="Default location name for stock rows without one")
    ap.add_argument("--check-links", action="store_true", help="HTTP-check every image and link in descriptions")
    ap.add_argument("--base-url", help="Storefront base URL for resolving relative links, e.g. https://www.example.com")
    ap.add_argument("--own-domain", action="append", help="Storefront host(s) treated as internal (repeatable)")
    ap.add_argument("--dead-domain", action="append", default=["www.stanp23.sg-host.com", "stanp23.sg-host.com"],
                    help="Known retired hosts (repeatable)")
    ap.add_argument("--store", help="The myshopify domain used with -s (e.g. wchqq3-rr.myshopify.com) "
                                    "so findings carry an admin link to each product")
    ap.add_argument("--out", help="Write findings JSON here")
    ap.add_argument("--csv", help="Write one row per finding (product, admin link, SKUs, severity, fix) here")
    args = ap.parse_args()

    products = load_products(args.products)
    aud = Auditor(args)
    results = aud.audit(products)
    unmatched = aud.audit_stock(products, read_stock(args.stock), results) if args.stock else []

    totals = Counter(fi["severity"] for r in results for fi in r["findings"])
    repeated = repeated_issues(results)
    report = {"products_reviewed": len(results), "totals": dict(totals),
              "unmatched_stock_rows": unmatched, "repeated_issues": repeated, "products": results}
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False))
    if args.csv:
        write_csv(args.csv, results)

    print(f"Reviewed {len(results)} products: " +
          ", ".join(f"{totals.get(s, 0)} {s}" for s in SEV_ORDER))
    for r in results:
        if not r["findings"]:
            print(f"\n✓ {r['title']}")
            continue
        print(f"\n■ {r['title']}  [{r['status']}] type='{r['productType']}' vendor='{r['vendor']}'"
              f" skus={','.join(r['skus']) or '-'}")
        if r["admin_url"]:
            print(f"  {r['admin_url']}")
        for fi in sorted(r["findings"], key=lambda x: SEV_ORDER[x["severity"]]):
            print(f"  - {fi['severity']:<11} {fi['field']:<16} {fi['problem']}" + (f"  → {fi['fix']}" if fi["fix"] else ""))
    if repeated:
        print("\nRepeated across products (same check, values blanked):")
        for g in repeated:
            names = ("all " + str(len(results))) if len(g["products"]) == len(results) else \
                "; ".join(x["title"] for x in g["products"])
            print(f"  - {g['severity']:<11} {g['field']:<16} {g['issue']}  ← {names}")
    if not args.store:
        print("\n(no --store given: findings have no admin links)")
    if unmatched:
        print("\nStock rows not matched:")
        for u in unmatched:
            print("  -", u)


if __name__ == "__main__":
    main()
