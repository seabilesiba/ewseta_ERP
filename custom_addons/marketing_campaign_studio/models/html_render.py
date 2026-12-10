import re

from markupsafe import Markup, escape

from odoo.exceptions import UserError

_TOKEN = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_OBJECT = re.compile(r"^object\.[A-Za-z_][A-Za-z0-9_]*$")
_URL = re.compile(r"^(https?://|mailto:|/)", re.I)
_TAG = re.compile(r"(?is)<(script|iframe|object|embed|link|meta).*?>.*?</\1>")
_EVENT_HANDLER = re.compile(r"""(?i)\son[a-z]+\s*=\s*(['"]).*?\1""")
_JS_URL = re.compile(r"(?i)javascript:")

SPECIAL = {
    "sections",
    "event_block",
    "brand_name",
    "brand_slogan",
    "brand_footer",
    "brand_website",
    "brand_email",
    "brand_phone",
    "view_in_browser",
    "design_image",
    "page_color",
    "card_color",
    "text_color",
    "header_color",
    "header_text_color",
    "header_text",
    "footer_color",
    "footer_text_color",
    "footer_text",
    "heading",
    "subheading",
    "body_text",
    "logo_image",
    "background_image",
    "background_banner",
}

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_HEADER = re.compile(r'data-header="(#[0-9A-Fa-f]{3,8})"')
_KICKER = re.compile(r'data-kicker="([^"]*)"')


def _hex(value, default):
    text = str(value or "").strip()
    return text if _HEX.match(text) else default


def appearance_values(look, brand, template_html, logo_url="", background_url=""):
    """Colours and wording the reader can change on the email builder."""
    look = look or {}
    header_default = "#12343b"
    found = _HEADER.search(template_html or "")
    if found:
        header_default = found.group(1)
    kicker = ""
    found = _KICKER.search(template_html or "")
    if found:
        kicker = found.group(1)
    brand_name = brand.name if brand else ""
    header_text = " · ".join(part for part in (brand_name, kicker) if part)
    footer_text = (brand.footer_text or "") if brand else ""
    logo_html = ""
    if logo_url:
        logo_html = (
            f'<img src="{escape(logo_url)}" alt="" width="160" '
            'style="display:block;width:160px;max-width:160px;height:auto;margin:0 0 12px;border:0;"/>'
        )
    background_image = "none"
    background_banner = ""
    safe_url = _safe_image_url(background_url)
    if safe_url:
        background_image = "url('%s')" % safe_url
        background_banner = (
            f'<img src="{escape(safe_url)}" alt="" width="600" '
            'style="display:block;width:600px;max-width:100%;height:220px;object-fit:cover;border:0;"/>'
        )
    return {
        "page_color": _hex(look.get("page_color"), "#e8eef0"),
        "card_color": _hex(look.get("card_color"), "#ffffff"),
        "text_color": _hex(look.get("text_color"), "#102226"),
        "header_color": _hex(look.get("header_color"), header_default),
        "header_text_color": _hex(look.get("header_text_color"), "#f7fbfc"),
        "footer_color": _hex(look.get("footer_color"), "#f4f7f8"),
        "footer_text_color": _hex(look.get("footer_text_color"), "#3d555c"),
        "header_text": look.get("header_text") or header_text,
        "footer_text": look.get("footer_text") or footer_text,
        "heading": look.get("heading") or "",
        "subheading": look.get("subheading") or "",
        "body_text": look.get("body_text") or "",
        "logo_image": logo_html,
        "background_image": background_image,
        "background_banner": background_banner,
    }


def _safe_image_url(url):
    text = str(url or "").strip().replace("'", "").replace("(", "").replace(")", "").replace("\n", "").replace("\r", "")
    if text.startswith("data:image/") or text.startswith("/") or _URL.match(text):
        return text
    return ""


def render_communication(template_html, values, sections_html, brand, extras=None):
    """Replace design placeholders. Recipient {{ object.field }} tokens stay for QWeb."""
    extras = extras or {}
    mapping = {key: "" if value in (False, None) else str(value) for key, value in (values or {}).items()}
    mapping.update({
        "sections": sections_html or "",
        "event_block": extras.get("event_block") or "",
        "brand_name": brand.name if brand else "",
        "brand_slogan": (brand.slogan or "") if brand else "",
        "brand_footer": (brand.footer_text or "") if brand else "",
        "brand_website": (brand.website or "") if brand else "",
        "brand_email": (brand.email or "") if brand else "",
        "brand_phone": (brand.phone or "") if brand else "",
        "view_in_browser": extras.get("view_in_browser") or "",
        "design_image": extras.get("design_image") or "",
    })
    mapping.update(appearance_values(
        extras.get("look"),
        brand,
        template_html,
        extras.get("logo_url") or "",
        extras.get("background_url") or "",
    ))
    html_keys = set(extras.get("html_keys") or [])
    html_keys.update({"logo_image", "background_image", "background_banner", "design_image", "sections", "event_block"})

    def replace(match):
        token = match.group(1).strip()
        if _OBJECT.match(token):
            return match.group(0)
        if not _IDENT.match(token):
            raise UserError("The placeholder {{%s}} is not allowed." % token)
        if token not in mapping and token not in SPECIAL:
            raise UserError("The placeholder {{%s}} is not a field on this template." % token)
        raw = mapping.get(token, "")
        if token in html_keys or token in ("sections", "event_block", "design_image"):
            return str(_sanitize(raw))
        return str(escape(raw))

    rendered = _TOKEN.sub(replace, template_html or "")
    return str(_sanitize(rendered))


def render_sections(sections, image_urls):
    blocks = []
    for section in sections:
        if not any([section.title, section.text, section.link_url, section.image_media_id]):
            continue
        image = ""
        url = image_urls.get(section.id)
        if url:
            image = (
                f'<img src="{escape(url)}" alt="{escape(section.title or "")}" '
                'width="536" style="display:block;width:100%;max-width:536px;height:auto;border:0;"/>'
            )
        link = ""
        if section.link_url:
            if not _URL.match(section.link_url):
                raise UserError("Article links must start with http://, https://, or mailto:.")
            label = section.link_label or "Read more"
            link = f'<p style="margin:12px 0 0;"><a href="{escape(section.link_url)}">{escape(label)}</a></p>'
        blocks.append(
            "<table role=\"presentation\" width=\"100%\" cellpadding=\"0\" cellspacing=\"0\" "
            "style=\"margin:0 0 20px;\">"
            f"<tr><td style=\"padding:0 0 8px;font-size:18px;font-weight:700;\">{escape(section.title or '')}</td></tr>"
            f"<tr><td>{image}</td></tr>"
            f"<tr><td style=\"padding-top:8px;font-size:15px;line-height:1.5;\">{escape(section.text or '')}{link}</td></tr>"
            "</table>"
        )
    return "".join(blocks)


def _sanitize(value):
    text = _TAG.sub("", str(value or ""))
    text = _EVENT_HANDLER.sub("", text)
    text = _JS_URL.sub("", text)
    return Markup(text)
