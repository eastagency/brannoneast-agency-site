#!/usr/bin/env python3
"""East Agency Auto Blog Post Generator — runs weekly via GitHub Actions."""

import anthropic, os, re, json, base64, time
from datetime import date, datetime
from zoneinfo import ZoneInfo
import requests as _requests
_HAS_REQUESTS = True

BLOG_IMAGE_DIR = "assets/blog"
SITE = "https://brannoneast.agency"

# 44 topics — weekly rotation, one full cycle = ~10 months, then repeats with fresh content
TOPICS = [
    {"keyword": "auto insurance rates Georgia 2026",                                       "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",        "quote": "/auto-insurance-quote.html"},
    {"keyword": "life insurance for young families in Georgia",                            "cat": "Life Insurance",    "img": "/assets/categories/life.jpg",         "quote": "/life-insurance-quote.html"},
    {"keyword": "small business insurance Georgia what you need",                          "cat": "Business",          "img": "/assets/categories/business.jpg",     "quote": "/business-insurance-quote.html"},
    {"keyword": "motorcycle insurance Georgia tips and coverage",                          "cat": "Motorcycle",        "img": "/assets/categories/motorcycle.jpg",   "quote": "/motorcycle-insurance-quote.html"},
    {"keyword": "boat insurance Lake Allatoona Georgia",                                   "cat": "Boat Insurance",    "img": "/assets/categories/boat.jpg",         "quote": "/boat-insurance-quote.html"},
    {"keyword": "renters insurance Georgia what does it cover",                            "cat": "Renters Insurance", "img": "/assets/categories/renters.jpg",      "quote": "/renters-insurance-quote.html"},
    {"keyword": "farm and agricultural insurance Bartow County Georgia",                   "cat": "Farm & Ag",         "img": "/assets/categories/business.jpg",     "quote": "/business-insurance-quote.html"},
    {"keyword": "classic car insurance Georgia collector vehicles",                        "cat": "Classic Car",       "img": "/assets/categories/classic-car.jpg",  "quote": "/classic-car-insurance-quote.html"},
    {"keyword": "flood insurance Georgia do I need it",                                    "cat": "Flood Insurance",   "img": "/assets/categories/flood.jpg",        "quote": "/flood-insurance-quote.html"},
    {"keyword": "landlord insurance Georgia rental property coverage",                     "cat": "Landlord",          "img": "/assets/categories/landlord.jpg",     "quote": "/landlord-insurance-quote.html"},
    {"keyword": "health insurance self employed Georgia options",                          "cat": "Health Insurance",  "img": "/assets/categories/health.jpg",       "quote": "/health-insurance-quote.html"},
    {"keyword": "RV insurance Georgia full timer seasonal coverage",                       "cat": "RV Insurance",      "img": "/assets/categories/rv.jpg",           "quote": "/rv-insurance-quote.html"},
    {"keyword": "teen driver car insurance Georgia how to save money",                     "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",         "quote": "/auto-insurance-quote.html"},
    {"keyword": "home and auto insurance bundle Georgia savings",                          "cat": "Home Insurance",    "img": "/assets/categories/home.jpg",         "quote": "/home-insurance-quote.html"},
    {"keyword": "commercial property insurance Cartersville GA data centers manufacturers","cat": "Business",          "img": "/assets/categories/business.jpg",     "quote": "/business-insurance-quote.html"},
    {"keyword": "SR-22 insurance Georgia how to get it",                                  "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",         "quote": "/auto-insurance-quote.html"},
    {"keyword": "term life vs whole life insurance Georgia",                               "cat": "Life Insurance",    "img": "/assets/categories/life.jpg",         "quote": "/life-insurance-quote.html"},
    {"keyword": "whole life insurance Georgia how it works",                               "cat": "Life Insurance",    "img": "/assets/categories/life.jpg",         "quote": "/life-insurance-quote.html"},
    {"keyword": "indexed universal life insurance IUL Georgia explained",                  "cat": "Life Insurance",    "img": "/assets/categories/life.jpg",         "quote": "/life-insurance-quote.html"},
    {"keyword": "mortgage protection insurance Georgia",                                   "cat": "Life Insurance",    "img": "/assets/categories/life.jpg",         "quote": "/life-insurance-quote.html"},
    {"keyword": "collectibles insurance Georgia what to insure",                          "cat": "Collectibles",      "img": "/assets/categories/collectible.jpg",  "quote": "/collectible-insurance-quote.html"},
    {"keyword": "wedding and event insurance Georgia what it covers",                      "cat": "Special Event",     "img": "/assets/categories/event.jpg",        "quote": "/special-event-insurance-quote.html"},
    {"keyword": "Georgia homeowners insurance roof age and rates",                         "cat": "Home Insurance",    "img": "/assets/categories/home.jpg",         "quote": "/home-insurance-quote.html"},
    {"keyword": "gap insurance Georgia car loan coverage",                                 "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",         "quote": "/auto-insurance-quote.html"},
    {"keyword": "Lake Allatoona vacation home and cabin insurance Georgia",                "cat": "Home Insurance",    "img": "/assets/categories/home.jpg",         "quote": "/home-insurance-quote.html"},
    {"keyword": "umbrella insurance Georgia extra liability coverage",                     "cat": "Home Insurance",    "img": "/assets/categories/home.jpg",         "quote": "/home-insurance-quote.html"},
    {"keyword": "car insurance after accident Georgia rates go up",                        "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",         "quote": "/auto-insurance-quote.html"},
    {"keyword": "independent insurance agent Georgia vs direct",                           "cat": "Insurance Tips",    "img": "/assets/categories/home.jpg",         "quote": "/quotes.html"},
    {"keyword": "Georgia minimum car insurance requirements 2026",                         "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",         "quote": "/auto-insurance-quote.html"},
    {"keyword": "business liability insurance Cartersville GA",                            "cat": "Business",          "img": "/assets/categories/business.jpg",     "quote": "/business-insurance-quote.html"},
    {"keyword": "home insurance Canton Cherokee County GA",                                "cat": "Home Insurance",    "img": "/assets/categories/home.jpg",         "quote": "/home-insurance-quote.html"},
    {"keyword": "motorcycle insurance Georgia seasonal riders save",                       "cat": "Motorcycle",        "img": "/assets/categories/motorcycle.jpg",   "quote": "/motorcycle-insurance-quote.html"},
    {"keyword": "collector car vs regular auto insurance Georgia",                         "cat": "Classic Car",       "img": "/assets/categories/classic-car.jpg",  "quote": "/classic-car-insurance-quote.html"},
    {"keyword": "pet insurance Georgia dogs and cats coverage cost",                       "cat": "Pet Insurance",     "img": "/assets/categories/pet.jpg",          "quote": "/pet-insurance-quote.html"},
    {"keyword": "contractor license bond Georgia how it works",                             "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "https://headwatersurety.com/bonds/georgia/performance-and-payment-bond/"},
    {"keyword": "Georgia lottery retailer bond convenience store requirements",              "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "/georgia-lottery-bond.html"},
    # "notes" feeds scripts/notes/<name>.md to the blog AND Facebook writers. "slug" pins the
    # URL so this can't overwrite the older, similar teen-driver post.
    {"keyword": "car insurance for young drivers Georgia",                                   "cat": "Auto Insurance",    "img": "/assets/categories/auto.jpg",         "quote": "/auto-insurance-quote.html", "notes": "young-drivers", "slug": "car-insurance-young-drivers-georgia-5-ways-to-save"},
    {"keyword": "notary bond Georgia how to get bonded",                                     "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "/commercial-bonds.html"},
    {"keyword": "auto dealer bond Georgia motor vehicle dealer license",                      "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "/commercial-bonds.html"},
    {"keyword": "court bonds Georgia civil litigation appeal injunction",                     "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "https://headwatersurety.com/bonds/georgia/administrator-of-estate-bond/"},
    {"keyword": "business service bond Georgia cleaning moving company employee theft",        "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "/commercial-bonds.html"},
    {"keyword": "ERISA bond Georgia business 401k retirement plan requirement",                "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "/commercial-bonds.html"},
    {"keyword": "fiduciary bond Georgia executor administrator guardian probate",              "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "https://headwatersurety.com/bonds/georgia/administrator-of-estate-bond/"},
    {"keyword": "surety bonds Cartersville Bartow County Georgia businesses",                  "cat": "Surety Bonds",      "img": "/assets/categories/bond.jpg",         "quote": "/surety-bond-quote.html"},
]


TOPIC_HISTORY_PATH = "scripts/topic_history.json"
PHONE = "(678) 562-6905"

# One hand-picked, manually verified outbound link per category -- real authority
# sources (mostly .gov, plus the Insurance Information Institute), never an
# auto-selected black box. A category with no entry here simply gets no outbound
# link -- there is no generic catch-all, because a link bolted on just to have
# one is worse than no link. Add a topic's "tone": "personal" to skip linking
# for that post entirely (a personal story/opinion post from Brannon, not a
# keyword-driven explainer) unless a genuinely relevant related post exists.
EXTERNAL_LINKS = {
    "Auto Insurance":    {"url": "https://www.iii.org/article/auto-insurance-basics", "label": "Insurance Information Institute"},
    "Life Insurance":    {"url": "https://www.iii.org/article/life-insurance-basics", "label": "Insurance Information Institute"},
    "Business":          {"url": "https://www.iii.org/business", "label": "Insurance Information Institute"},
    "Motorcycle":        {"url": "https://www.iii.org/article/motorcycle-insurance", "label": "Insurance Information Institute"},
    "Home Insurance":    {"url": "https://www.iii.org/home", "label": "Insurance Information Institute"},
    "Renters Insurance": {"url": "https://www.iii.org/article/renters-insurance", "label": "Insurance Information Institute"},
    "Flood Insurance":   {"url": "https://www.floodsmart.gov/", "label": "FEMA FloodSmart"},
    "Health Insurance":  {"url": "https://www.healthcare.gov/", "label": "HealthCare.gov"},
    "Farm & Ag":         {"url": "https://www.rma.usda.gov/", "label": "USDA Risk Management Agency"},
    "Surety Bonds":      {"url": "https://www.sba.gov/business-guide/launch-your-business/apply-licenses-permits", "label": "U.S. Small Business Administration"},
}

_TOPIC_CAT_BY_KEYWORD = {t["keyword"]: t["cat"] for t in TOPICS}


def abs_url(path):
    """Quote links are usually site paths (/auto-insurance-quote.html) but surety
    topics point at full Headwater URLs. Only prefix the domain onto a path."""
    return path if path.startswith("http") else f"{SITE}{path}"


def _cap_first(s):
    return s[0:1].upper() + s[1:] if s else s


def get_related_internal_links(topic, max_links=2):
    """Find up to max_links previously published posts in the same category."""
    history = _load_topic_history()
    related = []
    for h in reversed(history):  # most recent first
        if h["keyword"] == topic["keyword"]:
            continue
        cat = _TOPIC_CAT_BY_KEYWORD.get(h["keyword"])
        if cat == topic["cat"]:
            related.append(h)
        if len(related) >= max_links:
            break
    return related


def build_links_block(topic, related):
    """Render a 'related reading' + verified outbound authority link section --
    but only the parts that actually apply. No related post and no matching
    external source means this returns an empty string; a post is never padded
    with a link just to have one.
    """
    is_personal = topic.get("tone") == "personal"
    parts = []

    # A genuinely related past post is worth surfacing even on a personal post.
    if related:
        anchors = [f'<a href="/blog/{r["slug"]}.html">{_cap_first(r["keyword"])}</a>' for r in related]
        joined = anchors[0] if len(anchors) == 1 else " and ".join(anchors)
        parts.append(f'<p><strong>Related reading:</strong> {joined}.</p>')

    # Outbound authority links are for keyword-driven explainers, not personal posts.
    ext = EXTERNAL_LINKS.get(topic["cat"])
    if ext and not is_personal:
        parts.append(
            f'<p>For more background from an outside source, see the '
            f'<a href="{ext["url"]}" target="_blank" rel="noopener">{ext["label"]}</a>.</p>'
        )
    return "\n    ".join(parts)

CTA_EXAMPLES = (
    "- Low-friction: \"Takes about 2 minutes -- get your free quote: {{LINK}}\"\n"
    "- Personal/real person: \"Skip the hold music, text me directly: {{PHONE}}\"\n"
    "- Curiosity: \"Not sure which option actually fits your situation? Let's figure it out: {{LINK}}\"\n"
    "- No-pressure: \"See what it actually costs, no sales pitch: {{LINK}}\"\n"
    "- Relationship: \"Questions? That's literally what I'm here for. Call or text: {{PHONE}}\"\n"
    "- Value/protection: \"Protect the people who depend on you. Start here: {{LINK}}\"\n"
    "- Direct but warm: \"Ready when you are. Grab a quote: {{LINK}} (or just call, I actually answer)\""
)


def load_notes(name):
    """Brannon's own talking points for a topic (scripts/notes/<name>.md), so a
    detailed idea reaches the writer instead of just its one-line title."""
    if not name:
        return ""
    with open(f"scripts/notes/{name}.md", "r", encoding="utf-8") as f:
        return (
            "\n--- BRANNON'S NOTES (build the piece around these; they override the general rules "
            "where they conflict) ---\n" + f.read().strip() + "\n--- END NOTES ---\n"
        )


def _load_topic_history():
    try:
        with open(TOPIC_HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save_topic_history(history):
    with open(TOPIC_HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def record_topic_used(topic, slug, date_iso):
    history = _load_topic_history()
    entry = {"keyword": topic["keyword"], "slug": slug, "date": date_iso}
    if topic.get("notes"):
        entry["notes"] = topic["notes"]  # generate-facebook-post.py reads this
    history.append(entry)
    _save_topic_history(history)


def pick_topic():
    # NOTE: index-by-week-number alone isn't safe -- editing TOPICS (adding,
    # removing, or reordering entries, as happens whenever a new topic is added)
    # shifts every future week's index, and can silently collide with a topic
    # published only a week or two prior (this happened 2026-08-03: adding one
    # topic on 2026-07-30 caused the very next run to re-pick and overwrite the
    # 2026-07-27 post). The week number is kept only as a starting point for
    # variety; recorded history is the actual source of truth for what's used.
    forced = os.environ.get("FORCE_TOPIC_KEYWORD", "").strip()
    if forced:
        for t in TOPICS:
            if t["keyword"] == forced:
                print(f"Using forced topic: {forced}")
                return t
        raise RuntimeError(f"FORCE_TOPIC_KEYWORD '{forced}' not found in TOPICS")

    history = _load_topic_history()
    used_keywords = {h["keyword"] for h in history}

    today = date.today()
    iso = today.isocalendar()
    start_index = ((iso[0] - 2026) * 52 + iso[1]) % len(TOPICS)

    for offset in range(len(TOPICS)):
        candidate = TOPICS[(start_index + offset) % len(TOPICS)]
        if candidate["keyword"] not in used_keywords:
            return candidate

    # Every topic has been used at least once -- start a fresh cycle instead
    # of refusing to publish.
    print("Full topic rotation complete -- starting a new cycle.")
    _save_topic_history([])
    return TOPICS[start_index]


def get_keyword_data(keyword):
    """Pull related keywords + search volume from DataForSEO. Returns a dict or None on failure."""
    if not _HAS_REQUESTS:
        print("requests not installed — skipping DataForSEO lookup")
        return None

    login    = os.environ.get("DATAFORSEO_LOGIN", "")
    password = os.environ.get("DATAFORSEO_PASSWORD", "")
    if not login or not password:
        print("DataForSEO credentials not set — skipping keyword lookup")
        return None

    creds = base64.b64encode(f"{login}:{password}".encode()).decode()
    headers = {
        "Authorization": f"Basic {creds}",
        "Content-Type": "application/json",
    }

    # 1. Search volume for the primary keyword (United States scope)
    volume = None
    competition = None
    try:
        r = _requests.post(
            "https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live",
            headers=headers,
            json=[{"keywords": [keyword], "language_name": "English", "location_name": "United States"}],
            timeout=15,
        )
        data = r.json()
        items = (data.get("tasks") or [{}])[0].get("result") or []
        if items:
            kd = items[0]
            volume      = kd.get("search_volume")
            competition = kd.get("competition_level", "").lower()
    except Exception as e:
        print(f"DataForSEO volume lookup failed: {e}")

    # 2. Related / long-tail keywords
    related = []
    try:
        r = _requests.post(
            "https://api.dataforseo.com/v3/keywords_data/google_ads/keywords_for_keywords/live",
            headers=headers,
            json=[{
                "keywords": [keyword],
                "language_name": "English",
                "location_name": "United States",
                "sort_by": "search_volume",
            }],
            timeout=20,
        )
        data = r.json()
        items = (data.get("tasks") or [{}])[0].get("result") or []
        for item in items[:10]:
            kw   = item.get("keyword", "")
            vol  = item.get("search_volume") or 0
            # Filter out low-volume and exact duplicates
            if kw and kw.lower() != keyword.lower() and vol >= 50:
                related.append({"keyword": kw, "volume": vol})
        # Keep top 6 by volume
        related = sorted(related, key=lambda x: x["volume"], reverse=True)[:6]
    except Exception as e:
        print(f"DataForSEO related-keywords lookup failed: {e}")

    result = {"primary_volume": volume, "competition": competition, "related": related}
    print(f"DataForSEO: volume={volume}, competition={competition}, related_count={len(related)}")
    return result


def _build_keyword_block(kw_data):
    """Format keyword research data into a prompt block."""
    if not kw_data:
        return ""

    lines = ["\n--- KEYWORD RESEARCH DATA (DataForSEO) ---"]
    vol = kw_data.get("primary_volume")
    comp = kw_data.get("competition")
    if vol is not None:
        lines.append(f"Primary keyword monthly search volume (US): {vol:,}")
    if comp:
        lines.append(f"Competition level: {comp}")

    related = kw_data.get("related") or []
    if related:
        lines.append("Related keywords to weave naturally into the article:")
        for r in related:
            lines.append(f"  - {r['keyword']}  ({r['volume']:,}/mo)")

    lines.append(
        "SEO instructions: Use the primary keyword in the H1, first paragraph, one H2 subheading, "
        "and meta description. Use the related keywords naturally in the body — never force them. "
        "Do not list keywords; incorporate them into real sentences."
    )
    lines.append("--- END KEYWORD RESEARCH ---\n")
    return "\n".join(lines)


def generate_content(topic, kw_data=None):
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    kw_block = _build_keyword_block(kw_data)
    prompt = (
        f'You are the content writer for The East Agency — an independent insurance agency in Cartersville, GA run by Brannon East.\n'
        f'Write a blog post targeting the search keyword: "{topic["keyword"]}"\n'
        f'{kw_block}'
        f'{load_notes(topic.get("notes"))}'
        f'\nRules:\n'
        f'- Warm, conversational tone. Not corporate. Brannon speaks like a trusted neighbor.\n'
        f'- Mention Cartersville, GA or Bartow County at least once naturally.\n'
        f'- Mention that The East Agency shops 20+ carriers to find the best rate.\n'
        f'- 700-900 words of article body content.\n'
        f'- html_body must start directly with a <p> or <h2>. The page already renders the title as its own '
        f'<h1> above html_body, so never open html_body with an <h1> (that would duplicate the title on the page).\n'
        f'- End with a <p> containing a real, specific call to action -- not a generic "get a quote today" line. '
        f'Write it in whatever style genuinely fits this topic/tone (a few examples of the range, write your own in a similar spirit, don\'t just pick one verbatim):\n'
        f'{CTA_EXAMPLES}\n'
        f'Your closing CTA sentence MUST include the literal tokens {{{{LINK}}}} and {{{{PHONE}}}} exactly '
        f'(they get replaced with the real URL and phone number afterward) -- do not write out an actual URL or number yourself.\n\n'
        f'Write like a real person, not an AI assistant. Specifically avoid:\n'
        f'- Em dashes (use a comma, period, or "and"/"but" instead).\n'
        f'- Inflated claims about significance ("stands as a testament," "plays a vital role," "in the ever-evolving landscape of").\n'
        f'- Vague attributions ("industry experts agree," "many homeowners find") — say something concrete instead, or nothing.\n'
        f'- Formulaic transitions ("it is important to note that," "when it comes to," "at the end of the day").\n'
        f'- Rule-of-three lists and manufactured punchlines ("It is not just X, it is Y").\n'
        f'- Excessive hedging ("can potentially," "may sometimes") and false ranges ("whether X or Y").\n'
        f'- Title Case Headings — use normal sentence case.\n'
        f'- Chatbot sign-offs or closing summaries that restate the whole post.\n'
        f'Just write the way Brannon would actually talk to someone in his office.\n\n'
        f'Also write an IMAGE_PROMPT: a detailed prompt for an AI photo generator to create ONE photorealistic, warm, '
        f'on-brand hero image for this specific post (widescreen/16:9, blog header format). Describe subject, setting, '
        f'and lighting concretely, matching the actual topic (not a generic stock-photo scene) -- this must be a fresh, '
        f'specific image, never a generic placeholder. Do NOT ask for any text, words, signage, or logos to be rendered '
        f'in the image -- AI image models render text unreliably, so the image should be a clean scene with no readable text.\n\n'
        f'Return ONLY a raw JSON object — no markdown fences, no commentary:\n'
        f'{{\n'
        f'  "title": "Engaging title, 60 chars max, keyword included naturally",\n'
        f'  "slug": "url-friendly-slug-no-extension",\n'
        f'  "excerpt": "2-sentence card teaser under 160 characters",\n'
        f'  "html_body": "Article HTML using only <h2><p><ul><li><strong> tags. 3-4 h2 sections. Real numbers where helpful.",\n'
        f'  "image_prompt": "the AI image generator prompt described above"\n'
        f'}}'
    )
    for attempt in range(3):
        try:
            msg = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}]
            )
            raw = msg.content[0].text.strip()
            raw = re.sub(r'^```(?:json)?\s*', '', raw)
            raw = re.sub(r'\s*```$', '', raw.strip())
            parsed = json.loads(raw)
            if topic.get("slug"):
                parsed["slug"] = topic["slug"]
            link = abs_url(topic['quote'])
            parsed["html_body"] = parsed["html_body"].replace("{{LINK}}", link).replace("{{PHONE}}", PHONE)
            return parsed
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Attempt {attempt + 1} failed ({type(e).__name__}): {e}")
            if attempt == 2:
                raise


def generate_image(image_prompt, out_path, max_attempts=4):
    key = os.environ["GEMINI_API_KEY"]
    result = None
    for attempt in range(1, max_attempts + 1):
        try:
            resp = _requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={key}",
                json={"contents": [{"parts": [{"text": image_prompt}]}]},
                timeout=120,
            )
            result = resp.json()
        except _requests.exceptions.RequestException as e:
            if attempt < max_attempts:
                wait = 15 * attempt
                print(f"Image gen attempt {attempt} network error ({e.__class__.__name__}), retrying in {wait}s...")
                time.sleep(wait)
                continue
            raise RuntimeError(f"Nano Banana generation failed after {max_attempts} attempts: {e}")

        if "error" not in result:
            break
        code = result["error"].get("code")
        if code in (500, 503, 429) and attempt < max_attempts:
            wait = 15 * attempt
            print(f"Image gen attempt {attempt} failed ({code}), retrying in {wait}s...")
            time.sleep(wait)
            continue
        raise RuntimeError(f"Nano Banana generation failed: {result['error']}")

    for part in result["candidates"][0]["content"]["parts"]:
        if "inlineData" in part:
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            # Save as a compressed JPEG (max 1600px wide). Raw PNGs from the image
            # model run 1.5-2 MB, which flags "Image file size too large" in site audits.
            from io import BytesIO
            from PIL import Image
            img = Image.open(BytesIO(base64.b64decode(part["inlineData"]["data"]))).convert("RGB")
            if img.width > 1600:
                img = img.resize((1600, round(img.height * 1600 / img.width)), Image.LANCZOS)
            img.save(out_path, "JPEG", quality=80, optimize=True, progressive=True)
            return
    raise RuntimeError("Nano Banana response had no image data")


def build_post(topic, data, date_iso, date_display, image_path, related_links=None):
    with open("blog/home-insurance-cost-cartersville-ga.html", "r", encoding="utf-8") as f:
        html = f.read()

    # The template file's own <header class="post-header">...</header> plus the
    # <img class="post-feat-img"> right after it are leftover boilerplate for THAT
    # post specifically (title, date, and image never get replaced by anything
    # below). Strip them so every generated post doesn't carry a stale duplicate
    # title/date/image above its real header inside <article class="post-body">.
    html = re.sub(
        r'<header class="post-header">.*?</header>\s*\n\s*<img[^>]*class="post-feat-img"[^>]*>\s*\n',
        '',
        html, count=1, flags=re.DOTALL
    )

    # head
    # NOTE: replacements use functions, not f-strings, because re.sub() interprets
    # backslashes in a string replacement as regex escapes (\1, \g<1>, etc). LLM-generated
    # title/excerpt text can contain characters that trip this (see build_post schema below
    # for the concrete failure mode); a function replacement is used verbatim instead.
    html = re.sub(r"<title>.*?</title>", lambda m: f"<title>{data['title']} | The East Agency</title>", html)
    html = re.sub(r'(<meta name="description" content=")[^"]*"', lambda m: f'{m.group(1)}{data["excerpt"]}"', html)
    html = re.sub(r'(<link rel="canonical" href=")[^"]*"', lambda m: f'{m.group(1)}https://brannoneast.agency/blog/{data["slug"]}.html"', html)
    html = re.sub(r'(<meta property="og:title" content=")[^"]*"', lambda m: f'{m.group(1)}{data["title"]}"', html)
    html = re.sub(r'(<meta property="og:description" content=")[^"]*"', lambda m: f'{m.group(1)}{data["excerpt"]}"', html)
    html = re.sub(r'(<meta property="og:image" content=")[^"]*"', lambda m: f'{m.group(1)}{SITE}{image_path}"', html)
    # The template post's own og:url and twitter:* tags must not leak into new posts.
    html = re.sub(r'(<meta property="og:url" content=")[^"]*"', lambda m: f'{m.group(1)}https://brannoneast.agency/blog/{data["slug"]}.html"', html)
    html = re.sub(r'(<meta name="twitter:title" content=")[^"]*"', lambda m: f'{m.group(1)}{data["title"]}"', html)
    html = re.sub(r'(<meta name="twitter:description" content=")[^"]*"', lambda m: f'{m.group(1)}{data["excerpt"]}"', html)
    html = re.sub(r'(<meta name="twitter:image" content=")[^"]*"', lambda m: f'{m.group(1)}{SITE}{image_path}"', html)

    schema = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": data["title"],
        "description": data["excerpt"],
        "datePublished": datetime.fromisoformat(date_iso).replace(hour=9, tzinfo=ZoneInfo("America/New_York")).isoformat(),
        "image": f"{SITE}{image_path}",
        "author": {"@type": "Person", "name": "Brannon East", "url": f"{SITE}/about.html"},
        "publisher": {"@type": "Organization", "name": "The East Agency", "url": "https://brannoneast.agency"},
        "url": f"https://brannoneast.agency/blog/{data['slug']}.html",
        "quoteUrl": abs_url(topic['quote'])
    }
    html = re.sub(
        r'<script type="application/ld\+json">.*?</script>',
        lambda m: f'<script type="application/ld+json">\n{json.dumps(schema, indent=2, ensure_ascii=False)}\n</script>',
        html, flags=re.DOTALL
    )

    # article body — replace everything between <article class="post-body"> and <div class="post-share">
    article_open = '<article class="post-body">'
    share_open = '<div class="post-share">'
    i1 = html.index(article_open) + len(article_open)
    i2 = html.index(share_open)

    new_body = (
        f'\n    <header class="post-header">\n'
        f'      <span class="blog-cat-badge" style="position:static;display:inline-block;margin-bottom:12px">{topic["cat"]}</span>\n'
        f'      <h1 class="post-title">{data["title"]}</h1>\n'
        f'      <div class="post-meta">\n'
        f'        <time datetime="{date_iso}">{date_display}</time>\n'
        f'        <span>·</span>\n'
        f'        <span>By Brannon East</span>\n'
        f'      </div>\n'
        f'      <img src="{image_path}" alt="{data["title"]}" style="width:100%;border-radius:12px;margin:24px 0;max-height:400px;object-fit:cover">\n'
        f'    </header>\n'
        f'    {data["html_body"]}\n'
        f'    {build_links_block(topic, related_links or [])}\n'
        f'    '
    )
    html = html[:i1] + new_body + html[i2:]

    # share URL
    html = re.sub(
        r'sharer\.php\?u=https%3A%2F%2F[^"]+',
        lambda m: f"sharer.php?u=https%3A%2F%2Fbrannoneast.agency%2Fblog%2F{data['slug']}.html",
        html
    )

    # sidebar — update CTA text and quote link
    html = html.replace(
        "We shop 20+ carriers to find the best home insurance rate in Georgia.",
        f"We shop 20+ carriers to find the best {topic['cat'].lower()} rate in Georgia."
    )
    html = html.replace('href="/home-insurance-quote.html"', f'href="{topic["quote"]}"')

    out_path = f"blog/{data['slug']}.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path


def update_blog_index(topic, data, date_display, image_path):
    with open("blog.html", "r", encoding="utf-8") as f:
        html = f.read()

    card = (
        f'<article class="blog-card">\n'
        f'      <div class="blog-card-img" style="background-image:url(\'{image_path}\')">\n'
        f'        <span class="blog-cat-badge">{topic["cat"]}</span>\n'
        f'      </div>\n'
        f'      <div class="blog-card-body">\n'
        f'        <time>{date_display}</time>\n'
        f'        <h2>{data["title"]}</h2>\n'
        f'        <p>{data["excerpt"]}</p>\n'
        f'        <a href="/blog/{data["slug"]}.html" class="card-read-more">Read Article &rarr;</a>\n'
        f'      </div>\n'
        f'    </article>\n    '
    )

    marker = '<div class="blog-grid">'
    i = html.index(marker) + len(marker)
    html = html[:i] + "\n    " + card + html[i:]

    with open("blog.html", "w", encoding="utf-8") as f:
        f.write(html)


def update_sitemap(slug, date_iso):
    with open("sitemap.xml", "r", encoding="utf-8") as f:
        xml = f.read()

    url = f"https://brannoneast.agency/blog/{slug}.html"
    if url in xml:
        print(f"Sitemap: already contains {slug}, skipping")
        return

    entry = (
        f'\n  <url>\n'
        f'    <loc>{url}</loc>\n'
        f'    <lastmod>{date_iso}</lastmod>\n'
        f'    <changefreq>yearly</changefreq>\n'
        f'    <priority>0.6</priority>\n'
        f'  </url>'
    )
    xml = xml.replace("</urlset>", entry + "\n</urlset>")

    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"Sitemap updated: added {slug}")


def main():
    topic = pick_topic()
    print(f"Topic: {topic['keyword']}")

    # Pull keyword data from DataForSEO before writing
    kw_data = get_keyword_data(topic["keyword"])

    data = generate_content(topic, kw_data)
    # Keep the meta description under ~155 characters so audits don't flag it as too long.
    if len(data["excerpt"]) > 155:
        cut = data["excerpt"][:152].rsplit(" ", 1)[0].rstrip(",;:-")
        data["excerpt"] = cut + "..."
    print(f"Title: {data['title']}")
    print(f"Slug:  {data['slug']}")

    today = date.today()
    date_iso = today.isoformat()
    date_display = f"{today.strftime('%B')} {today.day}, {today.year}"

    local_image_path = f"{BLOG_IMAGE_DIR}/{date_iso}-{data['slug']}.jpg"
    generate_image(data["image_prompt"], local_image_path)
    image_path = f"/{local_image_path}"
    print(f"Image generated: {local_image_path}")

    related_links = get_related_internal_links(topic)
    post_path = build_post(topic, data, date_iso, date_display, image_path, related_links)
    update_blog_index(topic, data, date_display, image_path)
    update_sitemap(data["slug"], date_iso)
    record_topic_used(topic, data["slug"], date_iso)
    print(f"Written:  {post_path}")
    print(f"Index updated: blog.html")

    env_file = os.environ.get("GITHUB_ENV", "")
    if env_file:
        with open(env_file, "a") as f:
            f.write(f"POST_TITLE={data['title']}\n")
            f.write(f"POST_IMAGE_URL={SITE}{image_path}\n")


if __name__ == "__main__":
    main()
