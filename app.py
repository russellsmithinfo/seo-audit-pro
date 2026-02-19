import streamlit as st
import requests
from bs4 import BeautifulSoup
import anthropic
import json
import re
from urllib.parse import urlparse, urljoin
import time

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SEO Audit Pro",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Mono', monospace;
    background-color: #07090f;
    color: #dde4f0;
}

.main { background: #07090f; }
.block-container { padding: 2rem 2rem 4rem; max-width: 1100px; }

h1, h2, h3, h4 { font-family: 'Syne', sans-serif !important; }

.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: 3rem;
    font-weight: 800;
    letter-spacing: -0.04em;
    line-height: 1.05;
    text-align: center;
    margin-bottom: 0.5rem;
}
.hero-title span { color: #4f8eff; }
.hero-sub { text-align: center; color: #8896aa; font-size: 14px; line-height: 1.8; margin-bottom: 2rem; }

/* Score card */
.score-card {
    background: #0c0f18;
    border: 1px solid #181e2e;
    border-radius: 16px;
    padding: 28px 32px;
    display: flex;
    align-items: center;
    gap: 28px;
    margin-bottom: 24px;
}

/* Category card */
.cat-card {
    background: #0f1420;
    border: 1px solid #181e2e;
    border-radius: 12px;
    padding: 0;
    margin-bottom: 16px;
    overflow: hidden;
}
.cat-header {
    background: #0c0f18;
    padding: 14px 20px;
    border-bottom: 1px solid #181e2e;
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 15px;
}

/* Check items */
.chk { display: flex; align-items: flex-start; gap: 12px; padding: 10px 20px; border-bottom: 1px solid #181e2e; }
.chk:last-child { border-bottom: none; }
.chk-pass { color: #34d399; font-size: 14px; flex-shrink: 0; margin-top: 1px; }
.chk-warn { color: #fbbf24; font-size: 14px; flex-shrink: 0; margin-top: 1px; }
.chk-fail { color: #f87171; font-size: 14px; flex-shrink: 0; margin-top: 1px; }
.chk-name { font-weight: 500; font-size: 13px; color: #dde4f0; }
.chk-detail { font-size: 11px; color: #8896aa; margin-top: 2px; }
.chk-value { margin-left: auto; font-size: 11px; color: #4a5568; text-align: right; max-width: 150px; }

/* Score badge */
.score-badge-green { background: rgba(52,211,153,0.1); color: #34d399; padding: 4px 12px; border-radius: 5px; font-size: 12px; font-weight: 600; }
.score-badge-yellow { background: rgba(251,191,36,0.1); color: #fbbf24; padding: 4px 12px; border-radius: 5px; font-size: 12px; font-weight: 600; }
.score-badge-red { background: rgba(248,113,113,0.1); color: #f87171; padding: 4px 12px; border-radius: 5px; font-size: 12px; font-weight: 600; }

/* Pills */
.pill-pass { display: inline-block; background: rgba(52,211,153,0.1); color: #34d399; padding: 4px 14px; border-radius: 20px; font-size: 12px; margin-right: 8px; }
.pill-warn { display: inline-block; background: rgba(251,191,36,0.1); color: #fbbf24; padding: 4px 14px; border-radius: 20px; font-size: 12px; margin-right: 8px; }
.pill-fail { display: inline-block; background: rgba(248,113,113,0.1); color: #f87171; padding: 4px 14px; border-radius: 20px; font-size: 12px; margin-right: 8px; }

/* AI Section */
.ai-card {
    background: #0f1420;
    border: 1px solid rgba(79,142,255,0.25);
    border-radius: 12px;
    padding: 24px;
    margin-top: 24px;
}
.ai-title { font-family: 'Syne', sans-serif; font-weight: 700; font-size: 16px; color: #4f8eff; margin-bottom: 16px; }

/* Big score number */
.big-score { font-family: 'Syne', sans-serif; font-size: 4rem; font-weight: 800; line-height: 1; }
.score-label { font-family: 'Syne', sans-serif; font-size: 1.4rem; font-weight: 700; margin-bottom: 6px; }

/* Input override */
.stTextInput > div > div > input {
    background: #0c0f18 !important;
    border: 1px solid #222d42 !important;
    color: #dde4f0 !important;
    font-family: 'DM Mono', monospace !important;
    border-radius: 8px !important;
    font-size: 14px !important;
}
.stButton > button {
    background: #4f8eff !important;
    color: white !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.6rem 2rem !important;
    font-size: 15px !important;
    letter-spacing: -0.01em !important;
}
.stButton > button:hover { background: #3a7aff !important; }

.divider { border: none; border-top: 1px solid #181e2e; margin: 20px 0; }
</style>
""", unsafe_allow_html=True)


# ── SEO Analysis Engine ───────────────────────────────────────────────────────

def fetch_page(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    resp = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
    return resp.text, resp.status_code, resp.url


def chk(name, value, status, detail):
    return {"name": name, "value": str(value), "status": status, "detail": detail}


def score_checks(checks):
    p = sum(1 for c in checks if c["status"] == "pass")
    w = sum(1 for c in checks if c["status"] == "warn")
    return round(((p + w * 0.5) / len(checks)) * 100)


def analyze(html, url):
    soup = BeautifulSoup(html, "html.parser")
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    categories = []

    # ── 1. META & HEAD ────────────────────────────────────────────────────────
    title_tag = soup.find("title")
    title = title_tag.get_text().strip() if title_tag else ""
    desc_tag = soup.find("meta", attrs={"name": "description"})
    desc = desc_tag.get("content", "").strip() if desc_tag else ""
    canonical_tag = soup.find("link", rel="canonical")
    canonical = canonical_tag.get("href", "") if canonical_tag else ""
    robots_tag = soup.find("meta", attrs={"name": "robots"})
    robots = robots_tag.get("content", "") if robots_tag else ""
    viewport_tag = soup.find("meta", attrs={"name": "viewport"})
    viewport = viewport_tag.get("content", "") if viewport_tag else ""
    lang = soup.find("html").get("lang", "") if soup.find("html") else ""
    hreflang_count = len(soup.find_all("link", rel="alternate", hreflang=True))
    charset_tag = soup.find("meta", charset=True)
    has_charset = bool(charset_tag)
    x_default = any(l.get("hreflang") == "x-default" for l in soup.find_all("link", rel="alternate"))

    meta_checks = [
        chk("Title Tag",
            f'"{title[:55]}"' if title else "Missing",
            "fail" if not title else "warn" if (len(title) < 30 or len(title) > 60) else "pass",
            "No title tag — critical." if not title else f"Too short ({len(title)} chars)." if len(title) < 30 else f"Too long ({len(title)} chars). Aim for 50–60." if len(title) > 60 else f"Good length ({len(title)} chars)."),
        chk("Meta Description",
            f"{len(desc)} chars" if desc else "Missing",
            "fail" if not desc else "warn" if (len(desc) < 70 or len(desc) > 160) else "pass",
            "No meta description." if not desc else "Too short — aim 120–160 chars." if len(desc) < 70 else "Too long — will be truncated in SERPs." if len(desc) > 160 else "Good."),
        chk("Canonical URL", canonical or "Missing", "pass" if canonical else "warn",
            "Canonical tag is set." if canonical else "No canonical — risk of duplicate content issues."),
        chk("Viewport / Mobile", "Set" if viewport else "Missing", "pass" if viewport else "fail",
            "Mobile viewport configured." if viewport else "Missing viewport — will hurt mobile rankings."),
        chk("Lang Attribute", f'lang="{lang}"' if lang else "Missing", "pass" if lang else "warn",
            f'lang="{lang}"' if lang else "No lang attribute on <html> tag."),
        chk("Robots Meta", robots or "Default (index, follow)",
            "warn" if "noindex" in robots else "pass",
            "⚠ Page set to NOINDEX!" if "noindex" in robots else "Nofollow set." if "nofollow" in robots else "Indexable."),
        chk("Charset Declaration", "Found" if has_charset else "Missing", "pass" if has_charset else "warn",
            "Charset declared." if has_charset else "No charset meta tag found."),
        chk("Hreflang Tags", f"{hreflang_count} tags" if hreflang_count else "None", "pass",
            f"{hreflang_count} hreflang tags with{'' if x_default else 'out'} x-default." if hreflang_count else "No hreflang (OK if single-language site)."),
    ]
    categories.append({"icon": "🏷️", "title": "Meta & Head", "checks": meta_checks, "score": score_checks(meta_checks)})

    # ── 2. CONTENT ────────────────────────────────────────────────────────────
    body_text = soup.get_text(separator=" ")
    words = [w for w in body_text.split() if len(w) > 2]
    word_count = len(words)

    h1_tags = soup.find_all("h1")
    h2_tags = soup.find_all("h2")
    h3_tags = soup.find_all("h3")
    p_tags = soup.find_all("p")
    has_lorem = "lorem ipsum" in body_text.lower()

    # Keyword density
    kw = title.split()[0].lower() if title else ""
    kw_count = body_text.lower().count(kw) if kw else 0
    kw_density = round((kw_count / max(word_count, 1)) * 100, 1)

    # Content freshness signals
    has_date = bool(re.search(r'\b(20\d\d|january|february|march|april|may|june|july|august|september|october|november|december)\b', body_text.lower()))

    content_checks = [
        chk("H1 Tag",
            f'"{h1_tags[0].get_text().strip()[:40]}"' if len(h1_tags) == 1 else f"{len(h1_tags)} H1s" if h1_tags else "Missing",
            "fail" if not h1_tags else "warn" if len(h1_tags) > 1 else "pass",
            "No H1 — critical." if not h1_tags else "Exactly one H1 — correct." if len(h1_tags) == 1 else f"Multiple H1s ({len(h1_tags)}). Use only one."),
        chk("H2 Tags", f"{len(h2_tags)} found" if h2_tags else "None", "pass" if h2_tags else "warn",
            f"{len(h2_tags)} H2 subheadings help structure content." if h2_tags else "No H2 tags — add section headings."),
        chk("H3 Tags", f"{len(h3_tags)} found", "pass", f"{len(h3_tags)} H3 tags."),
        chk("Word Count", f"~{word_count} words",
            "fail" if word_count < 300 else "warn" if word_count < 600 else "pass",
            "Very thin content. Aim for 600+ words." if word_count < 300 else "Borderline thin." if word_count < 600 else "Good content depth."),
        chk("Paragraph Tags", f"{len(p_tags)} <p> tags", "pass" if len(p_tags) > 2 else "warn",
            "Good paragraph structure." if len(p_tags) > 2 else "Very few <p> tags — poor structure."),
        chk("Primary Keyword Density", f"{kw_density}%",
            "pass" if 0.5 <= kw_density <= 3 else "warn",
            f'"{kw}" appears {kw_count}x — density {kw_density}%. Ideal: 0.5–3%.' if kw else "Could not detect primary keyword."),
        chk("Placeholder Content", "Found ⚠" if has_lorem else "Clean", "fail" if has_lorem else "pass",
            "Lorem ipsum placeholder text detected!" if has_lorem else "No placeholder text."),
        chk("Date/Freshness Signals", "Found" if has_date else "Not found", "pass" if has_date else "warn",
            "Date signals found — good for freshness." if has_date else "No date signals. Consider adding publish/update dates."),
    ]
    categories.append({"icon": "📝", "title": "Content Quality", "checks": content_checks, "score": score_checks(content_checks)})

    # ── 3. TECHNICAL ─────────────────────────────────────────────────────────
    all_links = soup.find_all("a", href=True)
    internal = [a for a in all_links if a["href"].startswith("/") or (hostname and hostname in a["href"])]
    external = [a for a in all_links if a["href"].startswith("http") and hostname and hostname not in a["href"]]
    empty_anchors = [a for a in all_links if a["href"] == "#"]
    nofollow_ext = [a for a in external if "nofollow" in (a.get("rel") or [])]

    imgs = soup.find_all("img")
    no_alt = [i for i in imgs if not i.get("alt")]
    empty_alt = [i for i in imgs if i.get("alt") == ""]

    https_ok = url.startswith("https://")
    has_sitemap = "sitemap" in html.lower()
    has_robots_txt = True  # Can't check cross-origin but mention it

    # Check for broken links signals
    nofollow_count = len(nofollow_ext)

    tech_checks = [
        chk("HTTPS / SSL", "✓ Secure" if https_ok else "✗ Not HTTPS", "pass" if https_ok else "fail",
            "Site uses HTTPS — confirmed." if https_ok else "Not HTTPS! Critical ranking & security issue."),
        chk("Internal Links", f"{len(internal)} links", "pass" if len(internal) >= 3 else "warn",
            f"{len(internal)} internal links support crawlability & PageRank distribution." if len(internal) >= 3 else "Too few internal links — add more for better crawlability."),
        chk("External Links", f"{len(external)} links", "pass",
            f"{len(external)} outbound links. {nofollow_count} with rel='nofollow'."),
        chk("Empty Anchor Tags", f"{len(empty_anchors)} found" if empty_anchors else "None",
            "warn" if empty_anchors else "pass",
            f"{len(empty_anchors)} links use href='#'. Fix or remove." if empty_anchors else "No empty anchor tags."),
        chk("Image Alt Text", f"{len(imgs)-len(no_alt)}/{len(imgs)} with alt",
            "pass" if not no_alt else "fail" if len(no_alt) > len(imgs)/2 else "warn",
            "All images have alt text." if not no_alt else f"{len(no_alt)} missing alt tags. {len(empty_alt)} have empty alt."),
        chk("Sitemap Reference", "Found" if has_sitemap else "Not detected", "pass",
            "Sitemap referenced in page." if has_sitemap else "No sitemap link — ensure sitemap.xml exists at root."),
    ]
    categories.append({"icon": "⚙️", "title": "Technical SEO", "checks": tech_checks, "score": score_checks(tech_checks)})

    # ── 4. CORE WEB VITALS ───────────────────────────────────────────────────
    has_lazy = any(img.get("loading") == "lazy" for img in imgs)
    scripts = soup.find_all("script")
    async_defer = [s for s in scripts if s.get("async") or s.get("defer")]
    preload_tags = soup.find_all("link", rel="preload")
    dns_prefetch = soup.find_all("link", rel="dns-prefetch")
    has_webp = any(re.search(r'\.webp|\.avif', img.get("src", ""), re.I) for img in imgs)
    has_font_display = "font-display" in html
    stylesheets = soup.find_all("link", rel="stylesheet")
    has_minified = any(".min.css" in (l.get("href") or "") for l in stylesheets)
    inline_styles = html.count('style="')
    has_responsive = bool(soup.find("meta", attrs={"name": "viewport"}))
    picture_tags = soup.find_all("picture")
    has_picture = len(picture_tags) > 0

    cwv_checks = [
        chk("Lazy Loading Images", "Found" if has_lazy else "Not found", "pass" if has_lazy else "warn",
            'loading="lazy" found on images — improves LCP score.' if has_lazy else 'Add loading="lazy" to below-fold images.'),
        chk("Async / Defer Scripts", f"{len(async_defer)}/{len(scripts)}",
            "pass" if async_defer else "warn",
            f"{len(async_defer)} scripts use async/defer — reduces render blocking." if async_defer else "No async/defer scripts — render-blocking JS can hurt TBT & FID."),
        chk("Preload Tags", f"{len(preload_tags)} found" if preload_tags else "None",
            "pass" if preload_tags else "warn",
            f"{len(preload_tags)} preload hints found — improves resource loading." if preload_tags else "No <link rel='preload'> — consider preloading key fonts & CSS."),
        chk("DNS Prefetch", f"{len(dns_prefetch)} found" if dns_prefetch else "None", "pass",
            f"{len(dns_prefetch)} dns-prefetch tags." if dns_prefetch else "No dns-prefetch (optional, but speeds up external resources)."),
        chk("Next-Gen Images (WebP/AVIF)", "Found" if has_webp else "Not detected",
            "pass" if has_webp else "warn",
            "WebP/AVIF formats found — smaller file sizes." if has_webp else "No WebP/AVIF detected. Convert images to save 25–35% file size."),
        chk("Responsive Images (<picture>)", f"{len(picture_tags)} found" if picture_tags else "None",
            "pass" if picture_tags else "warn",
            f"{len(picture_tags)} <picture> elements for responsive images." if picture_tags else "No <picture> elements. Consider srcset for responsive images."),
        chk("font-display CSS", "Found" if has_font_display else "Not found",
            "pass" if has_font_display else "warn",
            "font-display set — prevents invisible text during load." if has_font_display else "Add font-display: swap to avoid FOIT (invisible text)."),
        chk("CSS Minification", "Detected" if has_minified else "Not confirmed",
            "pass" if has_minified else "warn",
            "Minified CSS detected (.min.css)." if has_minified else "No .min.css found — ensure stylesheets are minified."),
    ]
    categories.append({"icon": "⚡", "title": "Core Web Vitals", "checks": cwv_checks, "score": score_checks(cwv_checks)})

    # ── 5. STRUCTURED DATA ────────────────────────────────────────────────────
    json_ld_scripts = soup.find_all("script", type="application/ld+json")
    schema_types = []
    schema_valid = True
    for s in json_ld_scripts:
        try:
            data = json.loads(s.string or "")
            if "@graph" in data:
                for item in data["@graph"]:
                    schema_types.append(item.get("@type", "?"))
            else:
                schema_types.append(data.get("@type", "?"))
        except:
            schema_valid = False

    has_org = any(re.search(r'organization|localbusiness|website', t, re.I) for t in schema_types)
    has_article = any(re.search(r'article|blogposting|newsarticle', t, re.I) for t in schema_types)
    has_breadcrumb = any(re.search(r'breadcrumb', t, re.I) for t in schema_types)
    has_faq = any(re.search(r'faq', t, re.I) for t in schema_types)
    has_product = any(re.search(r'product', t, re.I) for t in schema_types)
    has_review = any(re.search(r'review|aggregaterating', t, re.I) for t in schema_types)
    microdata_count = html.count("itemscope")

    schema_checks = [
        chk("JSON-LD Present", f"{len(json_ld_scripts)} block(s)" if json_ld_scripts else "None",
            "pass" if json_ld_scripts else "fail",
            f"Types: {', '.join(schema_types)}" if schema_types else "No JSON-LD schema found — add schema to unlock rich results."),
        chk("JSON-LD Valid", "Valid ✓" if schema_valid else "Parse Error ✗",
            "pass" if schema_valid else "fail",
            "All JSON-LD blocks parse correctly." if schema_valid else "Invalid JSON detected in schema block — Google will ignore it."),
        chk("Organization / Website Schema", "Found" if has_org else "Missing",
            "pass" if has_org else "warn",
            "Organization or WebSite schema found." if has_org else "Add Organization schema for brand knowledge graph signals."),
        chk("Article / BlogPosting Schema", "Found" if has_article else "Not found",
            "pass" if has_article else "pass",
            "Article schema enables date/author rich results." if has_article else "Add Article schema for blog/news pages."),
        chk("BreadcrumbList Schema", "Found" if has_breadcrumb else "Missing",
            "pass" if has_breadcrumb else "warn",
            "BreadcrumbList enables navigation rich results." if has_breadcrumb else "Add BreadcrumbList for navigation rich results in SERPs."),
        chk("FAQ Schema", "Found" if has_faq else "Not found", "pass",
            "FAQ schema enables expandable rich results." if has_faq else "Add FAQ schema if page has Q&A content."),
        chk("Product Schema", "Found" if has_product else "Not found", "pass",
            "Product schema enables star ratings & pricing in SERPs." if has_product else "Add Product schema for ecommerce pages."),
        chk("Review / Rating Schema", "Found" if has_review else "Not found", "pass",
            "Review/Rating schema found." if has_review else "Add AggregateRating schema to display stars in search results."),
    ]
    categories.append({"icon": "🗂️", "title": "Structured Data", "checks": schema_checks, "score": score_checks(schema_checks)})

    # ── 6. SOCIAL / OG ───────────────────────────────────────────────────────
    def og(prop): return (soup.find("meta", property=f"og:{prop}") or {}).get("content", "")
    def tw(name): return (soup.find("meta", attrs={"name": f"twitter:{name}"}) or {}).get("content", "")

    og_title, og_desc, og_image, og_url, og_type = og("title"), og("description"), og("image"), og("url"), og("type")
    tw_card, tw_title, tw_image, tw_site, tw_creator = tw("card"), tw("title"), tw("image"), tw("site"), tw("creator")

    social_checks = [
        chk("OG Title", f'"{og_title[:40]}"' if og_title else "Missing",
            "pass" if og_title else "fail",
            "og:title set — controls social preview headline." if og_title else "No og:title — links will show page URL when shared."),
        chk("OG Description", f"{len(og_desc)} chars" if og_desc else "Missing",
            "pass" if og_desc else "warn",
            "og:description set." if og_desc else "No og:description — add for better social engagement."),
        chk("OG Image", "Set ✓" if og_image else "Missing",
            "pass" if og_image else "fail",
            "og:image found — social shares will show visual preview." if og_image else "No og:image — shared links will look bare. Severely hurts CTR."),
        chk("OG URL", "Set" if og_url else "Missing", "pass" if og_url else "warn",
            "og:url set." if og_url else "No og:url."),
        chk("OG Type", og_type if og_type else "Missing", "pass" if og_type else "warn",
            f'og:type="{og_type}"' if og_type else "No og:type — add 'website' or 'article'."),
        chk("Twitter Card", tw_card if tw_card else "Missing", "pass" if tw_card else "warn",
            f'twitter:card="{tw_card}"' if tw_card else "No Twitter Card — add for better X/Twitter sharing."),
        chk("Twitter Image", "Set" if tw_image else "Missing", "pass" if tw_image else "warn",
            "twitter:image set." if tw_image else "No twitter:image — tweets will lack visual."),
        chk("Twitter Creator", tw_creator if tw_creator else "Not set", "pass",
            f"@{tw_creator}" if tw_creator else "No twitter:creator (optional — good for author attribution)."),
    ]
    categories.append({"icon": "📣", "title": "Social & Open Graph", "checks": social_checks, "score": score_checks(social_checks)})

    # ── 7. GEO / AI SEARCH (NEW) ─────────────────────────────────────────────
    has_faq_content = bool(soup.find_all(["details", "summary"])) or "faq" in html.lower()
    has_structured_qa = has_faq
    llm_mentions = sum(html.lower().count(t) for t in ["chatgpt", "claude", "gemini", "perplexity", "ai overview"])
    has_about_page = any("about" in (a.get("href", "")).lower() for a in all_links)
    has_author = bool(soup.find(class_=re.compile(r'author|byline', re.I))) or "author" in html.lower()
    has_citations = len(external) > 3
    has_expertise_signals = any(t in html.lower() for t in ["expert", "research", "study", "data", "according to"])

    geo_checks = [
        chk("FAQ / Q&A Content", "Found" if has_faq_content else "Not detected",
            "pass" if has_faq_content else "warn",
            "FAQ content found — good for AI Overview inclusion." if has_faq_content else "Add Q&A sections to improve AI Overview eligibility."),
        chk("Structured Q&A Schema", "Found" if has_structured_qa else "Missing",
            "pass" if has_structured_qa else "warn",
            "FAQ schema helps AI search engines extract answers." if has_structured_qa else "Add FAQ/QA schema for better GEO (Generative Engine Optimization)."),
        chk("Author / E-E-A-T Signals", "Found" if has_author else "Not detected",
            "pass" if has_author else "warn",
            "Author attribution found — signals expertise to Google & AI." if has_author else "Add visible author bylines to boost E-E-A-T signals."),
        chk("Expertise Language", "Found" if has_expertise_signals else "Not found",
            "pass" if has_expertise_signals else "warn",
            "Expertise signals present (data, research, expert)." if has_expertise_signals else "Add authoritative language: research, data, expert opinion."),
        chk("External Citations", f"{len(external)} outbound links",
            "pass" if has_citations else "warn",
            f"{len(external)} outbound links — citing sources builds authority." if has_citations else "Cite authoritative external sources to build trust signals."),
        chk("About Page Link", "Found" if has_about_page else "Not found",
            "pass" if has_about_page else "warn",
            "About page linked — important for brand knowledge graph." if has_about_page else "Add a clear About page for E-E-A-T and entity recognition."),
        chk("AI Tool Mentions", f"{llm_mentions} mentions" if llm_mentions else "None",
            "pass",
            f"{llm_mentions} AI tool references detected." if llm_mentions else "No AI tool mentions (neutral — not required but GEO-aware sites mention AI)."),
    ]
    categories.append({"icon": "🤖", "title": "GEO / AI Search Signals", "checks": geo_checks, "score": score_checks(geo_checks)})

    overall = round(sum(c["score"] for c in categories) / len(categories))
    return {"url": url, "categories": categories, "overall": overall}


# ── AI Recommendations ────────────────────────────────────────────────────────
def get_ai_recommendations(audit_data, api_key):
    summary = []
    for cat in audit_data["categories"]:
        issues = [f"- [{c['status'].upper()}] {c['name']}: {c['detail']}"
                  for c in cat["checks"] if c["status"] != "pass"]
        summary.append(f"## {cat['title']} ({cat['score']}/100)\n" + ("\n".join(issues) if issues else "All checks passed."))

    prompt = f"""You are a senior SEO expert with 10+ years experience auditing websites. 

SEO Audit for: {audit_data['url']}
Overall Score: {audit_data['overall']}/100

Findings:
{chr(10).join(summary)}

Provide expert SEO recommendations structured EXACTLY as:

**Overall Assessment**
[2 sentences on the site's SEO health]

**⚡ Quick Wins (Do This Week)**
- [specific actionable fix with exact steps]
- [specific actionable fix]
- [specific actionable fix]

**🔴 High Priority Fixes**
- [issue + why it matters + how to fix]
- [issue + why it matters + how to fix]

**📈 Strategic Improvements**
- [medium-term recommendation]
- [medium-term recommendation]

**🤖 AI/GEO Opportunity**
[One specific opportunity to appear in AI Overviews, ChatGPT, or Perplexity answers based on this site's content]

Be direct, specific, and actionable. No generic advice. Write for an experienced SEO PM."""

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


# ── Render Functions ──────────────────────────────────────────────────────────
def status_icon(status):
    return {"pass": "✅", "warn": "⚠️", "fail": "❌"}[status]

def score_color(score):
    if score >= 70: return "#34d399"
    if score >= 45: return "#fbbf24"
    return "#f87171"

def score_badge_class(score):
    if score >= 70: return "score-badge-green"
    if score >= 45: return "score-badge-yellow"
    return "score-badge-red"

def render_category(cat):
    badge = score_badge_class(cat["score"])
    color = score_color(cat["score"])
    
    st.markdown(f"""
    <div class="cat-card">
        <div class="cat-header">
            {cat['icon']} &nbsp; {cat['title']} &nbsp;
            <span class="{badge}">{cat['score']}/100</span>
        </div>
    """, unsafe_allow_html=True)
    
    for c in cat["checks"]:
        icon = status_icon(c["status"])
        st.markdown(f"""
        <div class="chk">
            <div>{icon}</div>
            <div style="flex:1">
                <div class="chk-name">{c['name']}</div>
                <div class="chk-detail">{c['detail']}</div>
            </div>
            <div class="chk-value">{c['value']}</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("</div>", unsafe_allow_html=True)


# ── Main UI ───────────────────────────────────────────────────────────────────
st.markdown('<div class="hero-title">Full Expert <span>SEO Audit</span></div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">35+ checks across Meta, Content, Technical, Core Web Vitals, Structured Data, Social & GEO/AI Signals<br>Powered by Claude AI recommendations</div>', unsafe_allow_html=True)

st.markdown("---")

col1, col2, col3 = st.columns([3, 2, 1])
with col1:
    url_input = st.text_input("", placeholder="https://yourwebsite.com", label_visibility="collapsed")
with col2:
    api_key_input = st.text_input("", placeholder="🔑 Anthropic API key (sk-ant-...)", type="password", label_visibility="collapsed")
with col3:
    run = st.button("Run Audit →", use_container_width=True)

st.markdown('<div style="text-align:center;font-size:11px;color:#4a5568;margin-top:8px;">Get your free API key at <a href="https://console.anthropic.com/settings/keys" target="_blank" style="color:#4f8eff;">console.anthropic.com/settings/keys</a></div>', unsafe_allow_html=True)

if run and url_input:
    url = url_input.strip()
    if not url.startswith("http"):
        url = "https://" + url

    with st.spinner("🔍 Fetching page..."):
        try:
            html, status, final_url = fetch_page(url)
            st.success(f"✓ Page fetched successfully (HTTP {status})")
        except Exception as e:
            st.error(f"❌ Could not fetch page: {e}")
            st.stop()

    with st.spinner("⚙️ Running 35+ SEO checks..."):
        try:
            audit = analyze(html, final_url)
        except Exception as e:
            st.error(f"❌ Analysis failed: {e}")
            st.stop()

    # ── Score Header ─────────────────────────────────────────────────────────
    score = audit["overall"]
    color = score_color(score)
    label = "Good SEO Health" if score >= 70 else "Needs Improvement" if score >= 45 else "Critical Issues Found"

    total_pass = sum(1 for cat in audit["categories"] for c in cat["checks"] if c["status"] == "pass")
    total_warn = sum(1 for cat in audit["categories"] for c in cat["checks"] if c["status"] == "warn")
    total_fail = sum(1 for cat in audit["categories"] for c in cat["checks"] if c["status"] == "fail")

    st.markdown(f"""
    <div style="background:#0c0f18;border:1px solid #181e2e;border-radius:16px;padding:28px 32px;margin:24px 0;">
        <div style="display:flex;align-items:center;gap:32px;flex-wrap:wrap;">
            <div style="text-align:center;min-width:100px;">
                <div style="font-family:'Syne',sans-serif;font-size:4rem;font-weight:800;color:{color};line-height:1;">{score}</div>
                <div style="color:#4a5568;font-size:12px;">/100</div>
            </div>
            <div>
                <div style="font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:800;margin-bottom:6px;">{label}</div>
                <div style="color:#8896aa;font-size:12px;margin-bottom:14px;">{final_url}</div>
                <span class="pill-pass">✓ {total_pass} Passed</span>
                <span class="pill-warn">⚠ {total_warn} Warnings</span>
                <span class="pill-fail">✗ {total_fail} Failed</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Categories Grid ───────────────────────────────────────────────────────
    col_a, col_b = st.columns(2)
    for i, cat in enumerate(audit["categories"]):
        with (col_a if i % 2 == 0 else col_b):
            render_category(cat)

    # ── AI Recommendations ────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🤖 Claude AI — Expert Recommendations")

    if not api_key_input:
        st.warning("⚠️ Enter your Anthropic API key above to get AI-powered recommendations. [Get a free key →](https://console.anthropic.com/settings/keys)")
    else:
        with st.spinner("🧠 Claude is analysing your audit and generating expert recommendations..."):
            try:
                ai_text = get_ai_recommendations(audit, api_key_input)
                st.markdown(f"""
                <div class="ai-card">
                    <div class="ai-title">🔵 Claude AI Expert Analysis</div>
                    {ai_text.replace(chr(10), '<br>')}
                </div>
                """, unsafe_allow_html=True)
            except Exception as e:
                st.error(f"AI error: {e}. Check your API key.")

elif run and not url_input:
    st.warning("Please enter a URL to audit.")
