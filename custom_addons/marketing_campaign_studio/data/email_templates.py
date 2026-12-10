def _field(label, technical, kind="text", required=False, limit=180):
    return {
        "name": label,
        "technical_name": technical,
        "field_type": kind,
        "required": required,
        "char_limit": limit,
        "object_key": technical,
        "editable": True,
        "placeholder": label,
    }


GENERIC = [
    _field("Title", "title", required=True, limit=120),
    _field("Introduction", "intro", "textarea", required=True, limit=600),
    _field("Contact email", "contact_email", "email"),
]

EVENT = [
    _field("Event title", "event_title", required=True, limit=140),
    _field("Start date", "event_date", "date", required=True),
    _field("Start time", "event_time", "time"),
    _field("End time", "event_end", "time"),
    _field("Venue", "event_venue", required=True, limit=180),
    _field("Introduction", "intro", "textarea", limit=600),
    _field("RSVP link", "rsvp_url", "url"),
    _field("Contact email", "contact_email", "email"),
    _field("Contact phone", "contact_phone", "phone"),
]

NEWSLETTER = [
    _field("Title", "title", required=True, limit=140),
    _field("Edition", "edition", limit=80),
    _field("Publication date", "publication_date", "date"),
    _field("Introduction", "intro", "textarea", required=True, limit=800),
    _field("Contact email", "contact_email", "email"),
]


FIELD_SETS = {"generic": GENERIC, "event": EVENT, "newsletter": NEWSLETTER}


def _shell(accent, kicker, rows):
    body = "".join(rows)
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" data-header="{accent}" data-kicker="{kicker}" style="background-color:{{{{page_color}}}};background-image:{{{{background_image}}}};background-size:cover;background-position:center;margin:0;padding:32px 0;">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:600px;max-width:600px;background-color:{{{{card_color}}}};font-family:Arial, Helvetica, sans-serif;color:{{{{text_color}}}};">
<tr><td style="background-color:{{{{header_color}}}};padding:28px 32px;color:{{{{header_text_color}}}};">
{{{{logo_image}}}}
<p style="margin:0;font-size:12px;letter-spacing:1px;text-transform:uppercase;">{{{{header_text}}}}</p>
</td></tr>
<tr><td style="padding:0;line-height:0;font-size:0;background-color:{{{{card_color}}}};">{{{{background_banner}}}}</td></tr>
<tr><td style="padding:20px 32px 0;background-color:{{{{card_color}}}};color:{{{{text_color}}}};">
<h1 style="margin:8px 0;font-size:28px;line-height:1.3;color:{{{{text_color}}}};">{{{{heading}}}}</h1>
<p style="margin:0 0 8px;font-size:18px;line-height:1.4;">{{{{subheading}}}}</p>
<p style="margin:0;font-size:15px;line-height:1.5;">{{{{body_text}}}}</p>
</td></tr>
{body}
<tr><td style="padding:20px 32px;background-color:{{{{footer_color}}}};font-size:13px;line-height:1.5;color:{{{{footer_text_color}}}};">
<p style="margin:0 0 8px;">{{{{footer_text}}}}</p>
<p style="margin:0;">{{{{brand_website}}}} · {{{{brand_email}}}} · {{{{brand_phone}}}}</p>
<p style="margin:12px 0 0;"><a href="{{{{view_in_browser}}}}">View in browser</a> · <a href="/unsubscribe_from_list">Unsubscribe</a></p>
</td></tr>
</table>
</td></tr>
</table>"""


def _block(html):
    return f'<tr><td style="padding:8px 32px;font-size:15px;line-height:1.5;">{html}</td></tr>'


def _event_rows():
    return [
        _block('<h1 style="margin:16px 0 8px;font-size:28px;line-height:1.3;">{{event_title}}</h1>'),
        _block("<p>{{intro}}</p>"),
        _block("<p><strong>When</strong><br/>{{event_date}} {{event_time}} – {{event_end}}</p>"),
        _block("<p><strong>Where</strong><br/>{{event_venue}}</p>"),
        _block('<p style="margin:16px 0;"><a href="{{rsvp_url}}" style="background:#12343b;color:#ffffff;padding:12px 18px;text-decoration:none;">RSVP</a></p>'),
        _block("<p>{{contact_email}} · {{contact_phone}}</p>"),
        _block("{{design_image}}"),
    ]


def _news_rows(heading):
    return [
        _block(f'<h1 style="margin:16px 0 8px;font-size:28px;line-height:1.3;">{{{{{heading}}}}}</h1>'),
        _block("<p>{{edition}} · {{publication_date}}</p>"),
        _block("<p>{{intro}}</p>"),
        _block("{{sections}}"),
        _block("{{design_image}}"),
        _block("<p>{{contact_email}}</p>"),
    ]


def _generic_rows():
    return [
        _block('<h1 style="margin:16px 0 8px;font-size:28px;line-height:1.3;">{{title}}</h1>'),
        _block("<p>{{intro}}</p>"),
        _block("{{sections}}"),
        _block("{{design_image}}"),
        _block("<p>{{contact_email}}</p>"),
    ]


SPECS = [
    ("corporate_newsletter", "Corporate newsletter", "newsletter", "newsletter", "#12343B", "Newsletter", "news"),
    ("industrial_conference", "Industrial conference", "event_invitation", "event", "#1F3A4C", "Conference", "event"),
    ("stakeholder_engagement", "Stakeholder engagement", "stakeholder", "generic", "#245C4A", "Stakeholders", "generic"),
    ("training_workshop", "Training workshop", "workshop", "event", "#6B3E26", "Workshop", "event"),
    ("webinar_invitation", "Webinar invitation", "event_invitation", "event", "#1F6F8B", "Webinar", "event"),
    ("save_the_date", "Save the date", "save_the_date", "event", "#7A2E2E", "Save the date", "event"),
    ("agm_notice", "AGM notice", "announcement", "event", "#102226", "AGM", "event"),
    ("employee_newsletter", "Employee newsletter", "internal", "newsletter", "#3D555C", "Internal", "news"),
    ("company_announcement", "Company announcement", "announcement", "generic", "#12343B", "Announcement", "generic"),
    ("recruitment_drive", "Recruitment drive", "recruitment", "generic", "#1F6F8B", "Careers", "generic"),
    ("product_promotion", "Product promotion", "promotion", "generic", "#8A5A00", "Promotion", "generic"),
    ("awareness_campaign", "Awareness campaign", "awareness", "generic", "#245C4A", "Awareness", "generic"),
    ("public_holiday", "Public holiday", "holiday", "generic", "#7A2E2E", "Holiday", "generic"),
    ("event_reminder", "Event reminder", "event_invitation", "event", "#1F3A4C", "Reminder", "event"),
    ("thank_you", "Thank you", "announcement", "generic", "#245C4A", "Thank you", "generic"),
]

EMAIL_TEMPLATES = []
for code, name, type_code, field_set, accent, kicker, kind in SPECS:
    if kind == "event":
        rows = _event_rows()
    elif kind == "news":
        rows = _news_rows("title")
    else:
        rows = _generic_rows()
    EMAIL_TEMPLATES.append({
        "code": code,
        "name": name,
        "type": type_code,
        "fields": field_set,
        "description": f"{name} for corporate and public-sector email. Table layout, inline styles, and system fonts.",
        "html": _shell(accent, kicker, rows),
        "sequence": 10 + len(EMAIL_TEMPLATES),
    })
