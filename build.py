#!/usr/bin/env python3
"""Build the localized pages from the templates and the locale files.

Sources
    site.json             shared structure: links, badges, output paths
    locales/<code>.json   translated strings
    templates/*.html      shared HTML templates (classic, light, alt)

Outputs
    index.html, index_light.html, index_alt.html             English (entry)
    ko/index.html, ko/index_light.html, ko/index_alt.html    Korean
    ja/...                                                   Japanese
    zh-CN/...                                                Simplified Chinese

Usage
    python build.py
"""

import html
import json
import posixpath
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE_FILE = ROOT / "site.json"
LOCALE_DIR = ROOT / "locales"
RAW_BASE = "https://raw.githubusercontent.com/kirinonakar/"
GITHUB_BASE = "https://github.com/kirinonakar/"

TOKEN_PATTERN = re.compile(
    r"\{\{\s*(#[a-z]+\s+[A-Za-z0-9_.\-]+|/[a-z]+|[A-Za-z0-9_.\-]+)\s*\}\}"
)


class Raw(str):
    """Marks a string that is already safe HTML."""


def load_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def flatten(data, prefix=""):
    flat = {}
    for key, value in data.items():
        if isinstance(value, dict):
            flat.update(flatten(value, f"{prefix}{key}."))
        else:
            flat[f"{prefix}{key}"] = value
    return flat


def lookup(context, key):
    try:
        return context[key]
    except KeyError:
        raise SystemExit(f"missing template value: {key}") from None


def escape_value(value):
    if isinstance(value, Raw):
        return str(value)
    return html.escape("" if value is None else str(value), quote=True)


def tokenize(template):
    tokens = []
    position = 0
    for match in TOKEN_PATTERN.finditer(template):
        if match.start() > position:
            tokens.append(("text", template[position:match.start()]))
        tokens.append(("tag", match.group(1)))
        position = match.end()
    if position < len(template):
        tokens.append(("text", template[position:]))
    return tokens


def block_end(tokens, start, name):
    depth = 1
    index = start
    while index < len(tokens):
        kind, value = tokens[index]
        if kind == "tag":
            if value.startswith(f"#{name} "):
                depth += 1
            elif value == f"/{name}":
                depth -= 1
                if depth == 0:
                    return index
        index += 1
    raise SystemExit(f"unclosed block: {name}")


def render_tokens(tokens, context):
    output = []
    index = 0
    while index < len(tokens):
        kind, value = tokens[index]
        if kind == "text":
            output.append(value)
            index += 1
            continue
        if value.startswith("/"):
            raise SystemExit(f"unexpected closing tag: {value}")
        if value.startswith("#"):
            name, key = value[1:].split(" ", 1)
            end = block_end(tokens, index + 1, name)
            body = tokens[index + 1:end]
            item = lookup(context, key)
            if name == "if":
                if item:
                    output.append(render_tokens(body, context))
            elif name == "each":
                for entry in item or []:
                    merged = dict(context)
                    if isinstance(entry, dict):
                        merged.update(entry)
                    else:
                        merged["."] = entry
                    output.append(render_tokens(body, merged))
            else:
                raise SystemExit(f"unknown block: {name}")
            index = end + 1
            continue
        output.append(escape_value(lookup(context, value)))
        index += 1
    return "".join(output)


def render(template, context):
    return render_tokens(tokenize(template), context)


def style_attribute(style):
    return Raw(f' style="{style}"') if style else Raw("")


def page_path(lang, page):
    return f"{lang['dir']}/{page['file']}" if lang["dir"] else page["file"]


def page_url(site_url, lang, page):
    path = page_path(lang, page)
    if path == "index.html":
        return site_url
    if path.endswith("/index.html"):
        return f"{site_url}{path[: -len('index.html')]}"
    return f"{site_url}{path}"


def build_lang_links(site, lang, page):
    current_dir = lang["dir"] or "."
    links = []
    for target in site["languages"]:
        links.append(
            {
                "code": target["code"],
                "label": target["label"],
                "hreflang": target["html_lang"],
                "href": posixpath.relpath(page_path(target, page), start=current_dir),
                "current_attrs": Raw(' aria-current="true"')
                if target["code"] == lang["code"]
                else Raw(""),
            }
        )
    return links


def hreflang_links(site, page):
    entry = site.get("entry_language", site["languages"][0]["code"])
    entry_lang = next(lang for lang in site["languages"] if lang["code"] == entry)
    lines = [
        f'    <link rel="alternate" hreflang="{lang["html_lang"]}"'
        f' href="{page_url(site["site_url"], lang, page)}">'
        for lang in site["languages"]
    ]
    lines.append(
        f'    <link rel="alternate" hreflang="x-default"'
        f' href="{page_url(site["site_url"], entry_lang, page)}">'
    )
    return Raw("\n".join(lines))


def entry_locales_js(site, page):
    entry = site.get("entry_language", site["languages"][0]["code"])
    entries = [
        {
            "code": lang["code"],
            "href": page_path(lang, page),
            "matches": lang.get("match", [lang["code"].split("-")[0]]),
        }
        for lang in site["languages"]
        if lang["code"] != entry
    ]
    return Raw(json.dumps(entries, ensure_ascii=False))


def build_items(section, locale, ui, base, variant):
    group = section["text_group"]
    items = []
    for entry in section["items"]:
        item_id = entry["id"]
        href = entry["href"]
        if not href.startswith(("http://", "https://", "#")):
            href = f"{base}{href}"
        styles = dict(entry)
        if variant == "light" and isinstance(entry.get("light"), dict):
            styles.update(entry["light"])
        badge_key = entry.get("badge")
        cta_key = entry.get("cta")
        items.append(
            {
                "href": href,
                "tech": entry.get("tech", ""),
                "title": lookup(locale, f"{group}.{item_id}.title"),
                "desc": lookup(locale, f"{group}.{item_id}.desc"),
                "badge": lookup(ui, badge_key) if badge_key else "",
                "cta": lookup(ui, cta_key) if cta_key else "",
                "link_attrs": Raw(' target="_blank" rel="noopener"')
                if entry.get("external")
                else Raw(""),
                "card_attrs": style_attribute(styles.get("card_style")),
                "badge_attrs": style_attribute(styles.get("badge_style")),
                "tech_attrs": style_attribute(styles.get("tech_style")),
                "cta_attrs": style_attribute(styles.get("link_style")),
            }
        )
    return items


def build_flagship(site, locale):
    cards = []
    for entry in site["alt"]["flagship"]:
        name = lookup(locale, f"repos.{entry['id']}.title")
        repo = entry["repo"]
        repo_url = f"{GITHUB_BASE}{repo}"
        shot_url = f"{RAW_BASE}{repo}/main/{entry['shot']}"
        icon_url = f"{RAW_BASE}{repo}/main/{entry['icon']}" if entry.get("icon") else ""
        web = entry.get("web")
        if web:
            footer_url = web
            footer_label = lookup(locale, "alt.flagship.web_link")
        else:
            footer_url = entry.get("gallery") or shot_url
            footer_label = lookup(locale, "alt.flagship.shot_link")
        cards.append(
            {
                "name": name,
                "url": web or repo_url,
                "repo_url": repo_url,
                "shot_url": shot_url,
                "icon_url": icon_url,
                "shot_class": f" {entry['shot_class']}" if entry.get("shot_class") else "",
                "lang_icon": entry["lang_icon"],
                "top": entry["top"],
                "stars": entry["stars"],
                "badge": entry["badge"],
                "desc": lookup(locale, f"alt.flagship.items.{entry['id']}.desc"),
                "pills": lookup(locale, f"alt.flagship.items.{entry['id']}.pills"),
                "points": lookup(locale, f"alt.flagship.items.{entry['id']}.points"),
                "app_label": lookup(locale, "alt.flagship.app_label"),
                "alt_screenshot": lookup(locale, "alt.media.shot_alt"),
                "alt_icon": lookup(locale, "alt.media.icon_alt"),
                "footer_url": footer_url,
                "footer_label": footer_label,
            }
        )
    return cards


def build_gallery(site, locale):
    items = []
    for entry in site["alt"]["gallery"]:
        repo = entry["repo"]
        items.append(
            {
                "name": lookup(locale, f"repos.{entry['id']}.title"),
                "shot_url": f"{RAW_BASE}{repo}/main/{entry['shot']}",
                "icon_url": f"{RAW_BASE}{repo}/main/{entry['icon']}"
                if entry.get("icon")
                else "",
                "mono": entry.get("mono", ""),
                "alt_screenshot": lookup(locale, "alt.media.shot_alt"),
                "alt_icon": lookup(locale, "alt.media.icon_alt"),
                "open_label": lookup(locale, "alt.gallery.open"),
            }
        )
    return items


def build_alt_apps(site, locale, base):
    items = []
    for entry in site["alt"]["apps"]:
        item_id = entry["id"]
        href = entry["href"]
        if not href.startswith(("http://", "https://", "#")):
            href = f"{base}{href}"
        tag = lookup(locale, f"ui.{entry['badge']}")
        if entry.get("tag_suffix"):
            tag = f"{tag} · {lookup(locale, entry['tag_suffix'])}"
        items.append(
            {
                "href": href,
                "tag": tag,
                "tech": entry.get("tech", ""),
                "title": lookup(locale, f"alt.apps.{item_id}.title"),
                "desc": lookup(locale, f"alt.apps.{item_id}.desc"),
                "cta": lookup(locale, f"ui.{entry['cta']}"),
                "arrow": "↗" if entry.get("external") else "→",
                "wide_class": " app--wide" if entry.get("wide") else "",
                "link_attrs": Raw(' target="_blank" rel="noopener"')
                if entry.get("external")
                else Raw(""),
                "style_attrs": style_attribute(entry.get("style")),
            }
        )
    return items


def build_alt_client_js(site, locale):
    repos = []
    for entry in site["alt"]["repos"]:
        repos.append(
            {
                "cat": entry["cat"],
                "name": lookup(locale, f"repos.{entry['id']}.title"),
                "repo": entry["repo"],
                "lang": entry["lang"],
                "stars": entry["stars"],
                "shot": entry.get("shot"),
                "icon": entry.get("icon"),
                "portrait": bool(entry.get("portrait")),
                "home": entry.get("home"),
                "desc": lookup(locale, f"repos.{entry['id']}.desc"),
            }
        )
    client = {
        "cats": [
            {"id": cat, "label": lookup(locale, f"alt.repos.cat_{cat}")}
            for cat in site["alt"]["cat_order"]
        ],
        "repos": repos,
        "labels": {
            "chipAll": lookup(locale, "alt.repos.chip_all"),
            "note": lookup(locale, "alt.repos.note"),
            "badgeShot": lookup(locale, "alt.repos.badge_shot"),
            "badgeRepo": lookup(locale, "alt.repos.badge_repo"),
            "openWeb": lookup(locale, "alt.repos.open_web"),
            "shotAlt": lookup(locale, "alt.media.shot_alt"),
            "iconAlt": lookup(locale, "alt.media.icon_alt"),
        },
    }
    return Raw(json.dumps(client, ensure_ascii=False))


def main():
    site = load_json(SITE_FILE)
    languages = site["languages"]
    entry_code = site.get("entry_language", languages[0]["code"])
    site_url = site["site_url"]

    locales = {
        lang["code"]: flatten(load_json(LOCALE_DIR / f"{lang['code']}.json"))
        for lang in languages
    }

    # Every locale has to expose exactly the same keys.
    reference = locales[languages[0]["code"]]
    for code, strings in locales.items():
        missing = sorted(set(reference) - set(strings))
        extra = sorted(set(strings) - set(reference))
        if missing or extra:
            raise SystemExit(f"locale {code}: missing={missing} extra={extra}")

    written = []
    for page in site["pages"]:
        template = (ROOT / page["template"]).read_text(encoding="utf-8")
        alternates = hreflang_links(site, page)
        locales_js = entry_locales_js(site, page)

        for lang in languages:
            code = lang["code"]
            locale = locales[code]
            base = "../" if lang["dir"] else ""
            ui = {key[len("ui."):]: value for key, value in locale.items() if key.startswith("ui.")}

            context = dict(locale)
            context.update(
                {
                    "html_lang": lang["html_lang"],
                    "og_locale": lang["og_locale"],
                    "base": base,
                    "canonical_url": page_url(site_url, lang, page),
                    "hreflang_links": alternates,
                    "is_entry": code == entry_code,
                    "entry_locales_js": locales_js,
                    "lang_links": build_lang_links(site, lang, page),
                }
            )
            variant = page["variant"]
            if variant in ("dark", "light"):
                for name, section in site["sections"].items():
                    context[name] = build_items(section, locale, ui, base, variant)
            elif variant == "alt":
                context["flagship"] = build_flagship(site, locale)
                context["gallery"] = build_gallery(site, locale)
                context["alt_apps"] = build_alt_apps(site, locale, base)
                context["alt_client_js"] = build_alt_client_js(site, locale)
            else:
                raise SystemExit(f"unknown variant: {variant}")

            output = page_path(lang, page)
            page_html = render(template, context)
            if "{{" in page_html:
                raise SystemExit(f"{output}: unresolved template marker in output")

            target = ROOT / output
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(page_html)
            written.append(output)

    print("built: " + ", ".join(written))


if __name__ == "__main__":
    main()
