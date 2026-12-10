import base64
import io

from PIL import Image, ImageDraw, ImageFont

STARTER_TEMPLATES = [
    {"code": "corporate_announcement", "name": "Corporate Announcement", "category": "corporate_announcements", "size": "linkedin_post", "design_type": "linkedin_post", "layout": "band", "heading": "Company update", "sub": "Share the news with one clear message", "body": "Replace this line with the announcement, the date, and the action you want people to take.", "palette": {"bg": "#F4F7F8", "band": "#12343B", "accent": "#1F6F8B", "text": "#102226", "muted": "#3D555C", "on_dark": "#F7FBFC", "footer": "#12343B", "footer_text": "#E7F2F5"}},
    {"code": "event_conference", "name": "Conference Invitation", "category": "events_conferences", "size": "instagram_post", "design_type": "instagram_post", "layout": "center", "heading": "Annual conference", "sub": "Ideas, people, and practical sessions", "body": "Add the venue, the date, and how to register. Keep the headline short.", "palette": {"bg": "#10243E", "band": "#1B4F72", "accent": "#F0C14A", "text": "#F8F4EA", "muted": "#D5E2EE", "on_dark": "#F8F4EA", "footer": "#0B1728", "footer_text": "#F0C14A"}},
    {"code": "recruitment_vacancy", "name": "We Are Hiring", "category": "recruitment_vacancies", "size": "a4_poster", "design_type": "poster", "layout": "left", "heading": "We are hiring", "sub": "Join a team that builds in public", "body": "Name the role, the location, and the closing date. Add a short line about the work.", "palette": {"bg": "#FFF8F2", "band": "#C2410C", "accent": "#9A3412", "text": "#3F1D0B", "muted": "#7C4A32", "on_dark": "#FFF7ED", "footer": "#7C2D12", "footer_text": "#FFEDD5"}},
    {"code": "public_holiday", "name": "Office Closure", "category": "public_holidays", "size": "facebook_post", "design_type": "facebook_post", "layout": "band", "heading": "Office closure", "sub": "We will be back on the next working day", "body": "Add the holiday dates and the emergency contact for urgent work.", "palette": {"bg": "#F8FAFC", "band": "#1E3A8A", "accent": "#2563EB", "text": "#0F172A", "muted": "#334155", "on_dark": "#EFF6FF", "footer": "#1E3A8A", "footer_text": "#DBEAFE"}},
    {"code": "employee_birthday", "name": "Birthday Greeting", "category": "employee_birthdays", "size": "instagram_post", "design_type": "instagram_post", "layout": "center", "heading": "Happy birthday", "sub": "Today we celebrate a colleague", "body": "Add the name and a short wish from the team.", "palette": {"bg": "#3B0764", "band": "#6D28D9", "accent": "#F9A8D4", "text": "#FAF5FF", "muted": "#E9D5FF", "on_dark": "#FAF5FF", "footer": "#2E1065", "footer_text": "#F9A8D4"}},
    {"code": "employee_achievement", "name": "Team Achievement", "category": "employee_achievements", "size": "linkedin_post", "design_type": "linkedin_post", "layout": "left", "heading": "Well done", "sub": "A result worth sharing", "body": "Name the person or team and the outcome. Keep the praise specific.", "palette": {"bg": "#ECFDF5", "band": "#047857", "accent": "#10B981", "text": "#064E3B", "muted": "#065F46", "on_dark": "#ECFDF5", "footer": "#065F46", "footer_text": "#D1FAE5"}},
    {"code": "product_promotion", "name": "Product Promotion", "category": "product_promotions", "size": "instagram_post", "design_type": "instagram_post", "layout": "left", "heading": "Now available", "sub": "A clear offer, without the clutter", "body": "Describe the product in one sentence and add the price or the next step.", "palette": {"bg": "#111827", "band": "#F59E0B", "accent": "#FBBF24", "text": "#F9FAFB", "muted": "#E5E7EB", "on_dark": "#111827", "footer": "#030712", "footer_text": "#FBBF24"}},
    {"code": "service_advertisement", "name": "Service Advertisement", "category": "service_advertisements", "size": "facebook_post", "design_type": "facebook_post", "layout": "band", "heading": "How we can help", "sub": "Practical support for growing teams", "body": "List the service, who it is for, and how to start a conversation.", "palette": {"bg": "#F0FDFA", "band": "#0F766E", "accent": "#14B8A6", "text": "#134E4A", "muted": "#115E59", "on_dark": "#F0FDFA", "footer": "#115E59", "footer_text": "#CCFBF1"}},
    {"code": "business_marketing", "name": "Business Introduction", "category": "business_marketing", "size": "presentation", "design_type": "presentation", "layout": "banner", "heading": "Work worth showing", "sub": "A short introduction to the business", "body": "Add the offer, the audience, and one proof point.", "palette": {"bg": "#0F172A", "band": "#334155", "accent": "#38BDF8", "text": "#F8FAFC", "muted": "#CBD5E1", "on_dark": "#F8FAFC", "footer": "#020617", "footer_text": "#7DD3FC"}},
    {"code": "awareness_campaign", "name": "Awareness Campaign", "category": "awareness_campaigns", "size": "instagram_story", "design_type": "instagram_story", "layout": "story", "heading": "Pause and read", "sub": "A message for the whole organisation", "body": "State the fact, the ask, and where people can learn more.", "palette": {"bg": "#451A03", "band": "#B45309", "accent": "#FDE68A", "text": "#FFFBEB", "muted": "#FDE68A", "on_dark": "#FFFBEB", "footer": "#292524", "footer_text": "#FDE68A"}},
    {"code": "training_workshop", "name": "Workshop Dates", "category": "training_workshops", "size": "a4_poster", "design_type": "flyer", "layout": "left", "heading": "Training day", "sub": "A practical session for the team", "body": "Add the topic, the facilitator, the time, and how to reserve a seat.", "palette": {"bg": "#F8FAFC", "band": "#1D4ED8", "accent": "#60A5FA", "text": "#1E3A8A", "muted": "#1E40AF", "on_dark": "#EFF6FF", "footer": "#1E3A8A", "footer_text": "#DBEAFE"}},
    {"code": "invitation", "name": "You Are Invited", "category": "invitations", "size": "a4_poster", "design_type": "flyer", "layout": "center", "heading": "You are invited", "sub": "Save the date and bring a colleague", "body": "Add the host, the place, and the time. Leave room for a short personal note.", "palette": {"bg": "#1C1917", "band": "#44403C", "accent": "#E7C8A0", "text": "#FAFAF9", "muted": "#E7E5E4", "on_dark": "#FAFAF9", "footer": "#0C0A09", "footer_text": "#E7C8A0"}},
    {"code": "website_banner_welcome", "name": "Website Welcome Banner", "category": "website_banners", "size": "website_banner", "design_type": "website_banner", "layout": "banner", "heading": "Welcome", "sub": "A banner for the top of the site", "body": "Write one sentence and a short call to action.", "palette": {"bg": "#082F49", "band": "#0369A1", "accent": "#7DD3FC", "text": "#F0F9FF", "muted": "#E0F2FE", "on_dark": "#F0F9FF", "footer": "#082F49", "footer_text": "#BAE6FD"}},
    {"code": "social_square_post", "name": "Social Media Post", "category": "social_media_posts", "size": "facebook_post", "design_type": "facebook_post", "layout": "center", "heading": "Say it simply", "sub": "One idea, large enough to read", "body": "Replace this with the post. Then adjust the colours to match the brand kit.", "palette": {"bg": "#FAFAF9", "band": "#18181B", "accent": "#E11D48", "text": "#18181B", "muted": "#3F3F46", "on_dark": "#FAFAF9", "footer": "#18181B", "footer_text": "#F4F4F5"}},
    {"code": "heritage_day", "name": "Heritage Day", "category": "public_holidays", "size": "instagram_post", "design_type": "instagram_post", "layout": "story_card", "heading": "Heritage Day", "sub": "24 September", "body": "Celebrate the languages, food, and stories that make the team. Add your own greeting.", "palette": {"bg": "#14532D", "band": "#CA8A04", "accent": "#B91C1C", "text": "#FEFCE8", "muted": "#FDE68A", "on_dark": "#FEFCE8", "footer": "#052E16", "footer_text": "#FDE68A"}},
    {"code": "youth_day", "name": "Youth Day", "category": "public_holidays", "size": "instagram_story", "design_type": "instagram_story", "layout": "story", "heading": "Youth Day", "sub": "16 June", "body": "Honour young people who make space for change. Add a message from your organisation.", "palette": {"bg": "#082F49", "band": "#0EA5E9", "accent": "#FACC15", "text": "#F0F9FF", "muted": "#E0F2FE", "on_dark": "#F0F9FF", "footer": "#0C4A6E", "footer_text": "#FACC15"}},
    {"code": "freedom_day", "name": "Freedom Day", "category": "public_holidays", "size": "facebook_post", "design_type": "facebook_post", "layout": "band", "heading": "Freedom Day", "sub": "27 April", "body": "Mark the day with a message about dignity, voice, and the work still ahead.", "palette": {"bg": "#0F172A", "band": "#1D4ED8", "accent": "#DC2626", "text": "#F8FAFC", "muted": "#E2E8F0", "on_dark": "#F8FAFC", "footer": "#020617", "footer_text": "#FECACA"}},
    {"code": "womens_day", "name": "Women's Day", "category": "public_holidays", "size": "instagram_post", "design_type": "instagram_post", "layout": "center", "heading": "Women's Day", "sub": "9 August", "body": "Recognise the women who lead, build, and mentor. Add their names or a team note.", "palette": {"bg": "#3B0764", "band": "#7E22CE", "accent": "#F0ABFC", "text": "#FAF5FF", "muted": "#F5D0FE", "on_dark": "#FAF5FF", "footer": "#2E1065", "footer_text": "#F5D0FE"}},
    {"code": "human_rights_day", "name": "Human Rights Day", "category": "public_holidays", "size": "linkedin_post", "design_type": "linkedin_post", "layout": "left", "heading": "Human Rights Day", "sub": "21 March", "body": "A reminder that fair treatment is everyday work. Add the commitment your organisation will keep.", "palette": {"bg": "#EFF6FF", "band": "#1E3A8A", "accent": "#DC2626", "text": "#1E3A8A", "muted": "#1E40AF", "on_dark": "#EFF6FF", "footer": "#172554", "footer_text": "#DBEAFE"}},
    {"code": "workers_day", "name": "Workers' Day", "category": "public_holidays", "size": "facebook_post", "design_type": "facebook_post", "layout": "band", "heading": "Workers' Day", "sub": "1 May", "body": "Thank the people who keep the organisation moving. Add a note about rest and respect.", "palette": {"bg": "#1C1917", "band": "#B91C1C", "accent": "#F59E0B", "text": "#FAFAF9", "muted": "#E7E5E4", "on_dark": "#FAFAF9", "footer": "#7F1D1D", "footer_text": "#FEE2E2"}},
    {"code": "mandela_day", "name": "Mandela Day", "category": "awareness_campaigns", "size": "instagram_post", "design_type": "instagram_post", "layout": "center", "heading": "Mandela Day", "sub": "67 minutes of service", "body": "Invite people to give time. Add the project, the meeting point, and what to bring.", "palette": {"bg": "#052E16", "band": "#15803D", "accent": "#EAB308", "text": "#F0FDF4", "muted": "#DCFCE7", "on_dark": "#F0FDF4", "footer": "#022C22", "footer_text": "#FDE68A"}},
    {"code": "christmas_greeting", "name": "Year-end Greeting", "category": "public_holidays", "size": "facebook_post", "design_type": "facebook_post", "layout": "center", "heading": "Season's greetings", "sub": "Thank you for the year we shared", "body": "Add office closure dates and a warm note. Leave the design free of borrowed artwork.", "palette": {"bg": "#052E16", "band": "#166534", "accent": "#F5F5F4", "text": "#F0FDF4", "muted": "#DCFCE7", "on_dark": "#F0FDF4", "footer": "#022C22", "footer_text": "#ECFCCB"}},
    {"code": "new_year", "name": "New Year", "category": "public_holidays", "size": "instagram_story", "design_type": "instagram_story", "layout": "story", "heading": "New year", "sub": "A fresh page for the work ahead", "body": "Write one intention for the year. Keep it short enough to read on a phone.", "palette": {"bg": "#020617", "band": "#1E293B", "accent": "#FBBF24", "text": "#F8FAFC", "muted": "#CBD5E1", "on_dark": "#F8FAFC", "footer": "#020617", "footer_text": "#FBBF24"}},
    {"code": "whatsapp_status_note", "name": "Status Update", "category": "social_media_posts", "size": "whatsapp_status", "design_type": "whatsapp_status", "layout": "story", "heading": "Quick update", "sub": "Made for a phone screen", "body": "Use a short line and a clear next step. This frame is sized for a status post.", "palette": {"bg": "#022C22", "band": "#059669", "accent": "#A7F3D0", "text": "#ECFDF5", "muted": "#D1FAE5", "on_dark": "#ECFDF5", "footer": "#022C22", "footer_text": "#A7F3D0"}},
]


def render_template(spec, width, height):
    palette = spec["palette"]
    layout = spec["layout"]
    objects = []
    if layout == "banner":
        objects.append(_rect(0, 0, max(width * 0.012, 12), height, palette["accent"], "Accent bar"))
        objects.append(_text(spec["heading"], width * 0.06, height * 0.22, width * 0.62, height * 0.28, palette["text"], "Playfair Display", _font(height, 0.18, 64), "bold", "Heading"))
        objects.append(_text(spec["body"], width * 0.06, height * 0.56, width * 0.7, height * 0.22, palette["muted"], "Inter", _font(height, 0.07, 28), "normal", "Body"))
    elif layout == "story":
        objects.append(_rect(width * 0.08, height * 0.08, width * 0.18, 10, palette["accent"], "Rule", radius=6))
        objects.append(_circle(width * 0.72, height * 0.16, min(width, height) * 0.16, palette["band"], "Shape"))
        objects.append(_text(spec["heading"], width * 0.08, height * 0.28, width * 0.84, height * 0.16, palette["text"], "Playfair Display", _font(width, 0.09, 72), "bold", "Heading"))
        objects.append(_text(spec["sub"], width * 0.08, height * 0.46, width * 0.8, height * 0.08, palette["accent"], "Montserrat", _font(width, 0.045, 32), "bold", "Subheading"))
        objects.append(_text(spec["body"], width * 0.08, height * 0.58, width * 0.84, height * 0.18, palette["muted"], "Inter", _font(width, 0.04, 28), "normal", "Body"))
    elif layout == "center":
        objects.append(_circle(width * 0.08, height * 0.08, min(width, height) * 0.18, palette["band"], "Corner shape"))
        objects.append(_rect(width * 0.18, height * 0.22, width * 0.64, 8, palette["accent"], "Rule", radius=4))
        objects.append(_text(spec["heading"], width * 0.1, height * 0.3, width * 0.8, height * 0.18, palette["text"], "Playfair Display", _font(width, 0.07, 64), "bold", "Heading", align="center"))
        objects.append(_text(spec["sub"], width * 0.14, height * 0.5, width * 0.72, height * 0.08, palette["accent"], "Montserrat", _font(width, 0.035, 28), "bold", "Subheading", align="center"))
        objects.append(_text(spec["body"], width * 0.12, height * 0.6, width * 0.76, height * 0.16, palette["muted"], "Inter", _font(width, 0.03, 24), "normal", "Body", align="center"))
    elif layout == "story_card":
        objects.append(_rect(width * 0.08, height * 0.1, width * 0.84, height * 0.62, palette["band"], "Card", radius=28))
        objects.append(_rect(width * 0.14, height * 0.16, 72, 8, palette["accent"], "Card rule", radius=4))
        objects.append(_text(spec["heading"], width * 0.14, height * 0.22, width * 0.7, height * 0.16, palette["on_dark"], "Playfair Display", _font(width, 0.07, 60), "bold", "Heading"))
        objects.append(_text(spec["sub"], width * 0.14, height * 0.4, width * 0.6, height * 0.08, palette["accent"], "Montserrat", _font(width, 0.04, 28), "bold", "Subheading"))
        objects.append(_text(spec["body"], width * 0.14, height * 0.5, width * 0.68, height * 0.16, palette["on_dark"], "Inter", _font(width, 0.03, 22), "normal", "Body"))
    else:
        objects.append(_rect(0, 0, width, height * 0.22, palette["band"], "Header band"))
        objects.append(_rect(0, height * 0.22, 14, height * 0.5, palette["accent"], "Side bar"))
        objects.append(_text(spec["heading"], width * 0.06, height * 0.05, width * 0.8, height * 0.12, palette["on_dark"], "Playfair Display", _font(width, 0.06, 56), "bold", "Heading"))
        objects.append(_text(spec["sub"], 48, height * 0.3, width * 0.75, height * 0.1, palette["text"], "Montserrat", _font(width, 0.035, 30), "bold", "Subheading"))
        objects.append(_text(spec["body"], 48, height * 0.42, width * 0.78, height * 0.22, palette["muted"], "Inter", _font(width, 0.028, 24), "normal", "Body"))
    footer_top = height - max(56, height * 0.07)
    objects.append(_rect(0, footer_top, width, height - footer_top, palette["footer"], "Brand footer", lock_id="brand-footer"))
    objects.append(_text(
        "Company footer  ·  replace this with the brand kit",
        28,
        footer_top + 16,
        width - 56,
        32,
        palette["footer_text"],
        "Inter",
        16,
        "normal",
        "Footer",
        lock_id="brand-footer-text",
    ))
    return {
        "version": 1,
        "meta": {"transparent": False},
        "fabric": {
            "version": "5.3.1",
            "objects": objects,
            "background": palette["bg"],
        },
    }


def thumbnail_png(spec, width, height):
    scale = 480 / float(width or 1)
    thumb_w = max(int(width * scale), 1)
    thumb_h = max(int(height * scale), 1)
    palette = spec["palette"]
    image = Image.new("RGB", (thumb_w, thumb_h), palette["bg"])
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, thumb_w, max(int(thumb_h * 0.12), 8)], fill=palette["band"])
    draw.rectangle([0, thumb_h - max(int(thumb_h * 0.08), 8), thumb_w, thumb_h], fill=palette["footer"])
    font = _pil_font(max(int(thumb_w * 0.07), 16))
    small = _pil_font(max(int(thumb_w * 0.035), 12))
    draw.text((18, int(thumb_h * 0.28)), spec["heading"], fill=palette["text"], font=font)
    draw.text((18, int(thumb_h * 0.48)), spec["sub"], fill=palette["accent"], font=small)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue())


def _font(base, ratio, cap):
    return max(16, min(int(base * ratio), cap))


def _base(kind, left, top, width, height, fill, name, lock_id=None):
    data = {
        "type": kind,
        "version": "5.3.1",
        "originX": "left",
        "originY": "top",
        "left": left,
        "top": top,
        "width": width,
        "height": height,
        "fill": fill,
        "stroke": None,
        "strokeWidth": 0,
        "strokeDashArray": None,
        "strokeLineCap": "butt",
        "strokeDashOffset": 0,
        "strokeLineJoin": "miter",
        "strokeUniform": False,
        "strokeMiterLimit": 4,
        "scaleX": 1,
        "scaleY": 1,
        "angle": 0,
        "flipX": False,
        "flipY": False,
        "opacity": 1,
        "shadow": None,
        "visible": True,
        "backgroundColor": "",
        "fillRule": "nonzero",
        "paintFirst": "fill",
        "globalCompositeOperation": "source-over",
        "skewX": 0,
        "skewY": 0,
        "rx": 0,
        "ry": 0,
        "mdsType": "shape",
        "mdsName": name,
        "selectable": True,
        "evented": True,
    }
    if lock_id:
        data.update({
            "mdsBrandLock": True,
            "mdsLockId": lock_id,
            "lockMovementX": True,
            "lockMovementY": True,
            "lockScalingX": True,
            "lockScalingY": True,
            "lockRotation": True,
            "hasControls": False,
        })
    return data


def _rect(left, top, width, height, fill, name, radius=0, lock_id=None):
    data = _base("rect", left, top, width, height, fill, name, lock_id)
    data["rx"] = radius
    data["ry"] = radius
    return data


def _circle(left, top, radius, fill, name):
    data = _base("circle", left, top, radius * 2, radius * 2, fill, name)
    data["radius"] = radius
    return data


def _text(text, left, top, width, height, fill, family, size, weight, name, align="left", lock_id=None):
    data = _base("textbox", left, top, width, height, fill, name, lock_id)
    field_key = {"Heading": "heading", "Subheading": "subheading", "Body": "body"}.get(name)
    data.update({
        "mdsType": "text",
        "text": text,
        "fontFamily": family,
        "fontWeight": weight,
        "fontSize": size,
        "fontStyle": "normal",
        "underline": False,
        "overline": False,
        "linethrough": False,
        "textAlign": align,
        "lineHeight": 1.16,
        "charSpacing": 0,
        "styles": {},
        "direction": "ltr",
        "path": None,
        "pathStartOffset": 0,
        "pathSide": "left",
        "pathAlign": "baseline",
        "minWidth": 20,
        "splitByGrapheme": False,
        "editable": not bool(lock_id),
    })
    if field_key:
        data["mdsFieldKey"] = field_key
    return data


def _pil_font(size):
    for path in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()
