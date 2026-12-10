import re
from copy import deepcopy

from odoo.exceptions import UserError

from .canvas_json import as_canvas, iter_nodes

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE = re.compile(r"^[0-9+().\-\s]{6,}$")
_URL = re.compile(r"^(https?://|mailto:)", re.I)
_COLOR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME = re.compile(r"^\d{2}:\d{2}$")
_DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")


def validate_field_values(field_records, raw_values):
    """Return a cleaned dict of technical_name to value. Unknown keys are rejected."""
    values = dict(raw_values or {})
    known = {field.technical_name: field for field in field_records}
    unknown = sorted(set(values) - set(known))
    if unknown:
        raise UserError("Unknown template fields: %s" % ", ".join(unknown))
    cleaned = {}
    for name, field in known.items():
        if not _visible(field, values, known):
            continue
        present = name in values and values[name] not in (None, "", False)
        if field.required and field.editable and not present and field.field_type != "boolean":
            raise UserError("%s is required." % field.name)
        if not present:
            cleaned[name] = False if field.field_type == "boolean" else (field.default_value or "")
            if field.field_type == "image":
                cleaned[name] = False
            continue
        cleaned[name] = _coerce(field, values[name])
    return cleaned


def copy_fitted_font_size(generated, preview_canvas):
    """Keep the fitted font size, and keep a logo or background placed in the preview."""
    sizes = {}
    families = {}
    opacities = {}
    for node in iter_nodes(as_canvas(preview_canvas)):
        key = _style_key(node)
        size = node.get("fontSize")
        family = node.get("fontFamily")
        opacity = node.get("opacity")
        if key and isinstance(size, (int, float)):
            sizes[key] = size
        if key and isinstance(family, str) and family:
            families[key] = family
        if key and isinstance(opacity, (int, float)) and node.get("type") in ("rect", "circle", "textbox", "text", "i-text", "polygon", "path", "image"):
            opacities[key] = opacity
    for node in iter_nodes(generated):
        key = _style_key(node)
        if key in sizes:
            node["fontSize"] = sizes[key]
        if key in families and node.get("type") in ("textbox", "text", "i-text"):
            node["fontFamily"] = families[key]
        if key in opacities and node.get("type") in ("rect", "circle", "textbox", "text", "i-text", "polygon", "path", "image"):
            node["opacity"] = opacities[key]
    _copy_uploaded_images(generated, preview_canvas)
    return generated


def _style_key(node):
    return node.get("mdsFieldKey") or node.get("mdsLockId") or node.get("mdsName")


def _copy_uploaded_images(generated, preview_canvas):
    preview = as_canvas(preview_canvas).get("fabric") or {}
    fabric = generated.setdefault("fabric", {})
    background = preview.get("backgroundImage")
    if isinstance(background, dict) and background.get("mdsMediaId"):
        copied = dict(background)
        copied["src"] = ""
        fabric["backgroundImage"] = copied
    objects = fabric.setdefault("objects", [])
    for node in preview.get("objects") or []:
        if not isinstance(node, dict):
            continue
        if node.get("type") != "image" or node.get("mdsFieldKey") != "logo" or not node.get("mdsMediaId"):
            continue
        copied = dict(node)
        copied["src"] = ""
        replaced = False
        for index, existing in enumerate(objects):
            if isinstance(existing, dict) and existing.get("mdsFieldKey") == "logo":
                objects[index] = copied
                replaced = True
                break
        if not replaced:
            objects.append(copied)


def apply_values_to_canvas(canvas, field_records, values):
    """Copy validated values onto objects that carry a matching mdsFieldKey."""
    document = deepcopy(as_canvas(canvas))
    warnings = []
    by_key = {}
    for field in field_records:
        if field.object_key:
            by_key.setdefault(field.object_key, []).append(field)
    for node in iter_nodes(document):
        key = node.get("mdsFieldKey")
        if not key or key not in by_key:
            continue
        for field in by_key[key]:
            value = values.get(field.technical_name)
            if field.field_type == "image":
                if value:
                    node["mdsMediaId"] = int(value)
                    node["src"] = ""
                    node["mdsType"] = node.get("mdsType") or "image"
            elif field.field_type == "color":
                continue
            elif field.field_type != "boolean":
                text = "" if value in (False, None) else str(value)
                node["text"] = text
                limit = field.char_limit or 0
                if limit and len(text) > limit:
                    warnings.append("%s is longer than the template allows." % field.name)
    colors = {
        field.object_key: str(values.get(field.technical_name)).lower()
        for field in field_records
        if field.field_type == "color" and field.object_key and values.get(field.technical_name)
    }
    if colors:
        if "poster" in colors:
            document.setdefault("fabric", {})["background"] = colors["poster"]
        for node in iter_nodes(document):
            key = node.get("mdsColorKey")
            if key in colors:
                node["fill"] = colors[key]
    return document, warnings


def _visible(field, values, known):
    parent = field.visibility_field_id
    if not parent:
        return True
    current = values.get(parent.technical_name, known.get(parent.technical_name) and parent.default_value)
    expected = field.visibility_value or ""
    return str(current if current is not None else "") == expected


def _coerce(field, value):
    kind = field.field_type
    if kind == "boolean":
        return bool(value)
    if kind == "image":
        try:
            return int(value)
        except (TypeError, ValueError) as error:
            raise UserError("%s needs an image from the media library." % field.name) from error
    if kind in ("number", "monetary"):
        try:
            return float(value)
        except (TypeError, ValueError) as error:
            raise UserError("%s must be a number." % field.name) from error
    text = str(value).strip()
    if field.char_limit and len(text) > field.char_limit:
        raise UserError("%s is limited to %s characters." % (field.name, field.char_limit))
    if field.validation_regex:
        try:
            pattern = re.compile(field.validation_regex)
        except re.error as error:
            raise UserError("The validation pattern for %s is not usable." % field.name) from error
        if not pattern.search(text):
            raise UserError("%s does not match the expected format." % field.name)
    checks = {
        "email": (_EMAIL, "%s must be an email address."),
        "phone": (_PHONE, "%s must be a telephone number."),
        "url": (_URL, "%s must start with http://, https://, or mailto:."),
        "color": (_COLOR, "%s must be a hex colour."),
        "date": (_DATE, "%s must be a date."),
        "time": (_TIME, "%s must be a time."),
        "datetime": (_DATETIME, "%s must be a date and time."),
    }
    if kind in checks:
        pattern, message = checks[kind]
        if not pattern.search(text):
            raise UserError(message % field.name)
    if kind == "selection":
        allowed = set(field.option_ids.mapped("value"))
        if allowed and text not in allowed:
            raise UserError("%s is not one of the listed choices." % field.name)
    if kind == "html":
        text = re.sub(r"(?is)<script.*?>.*?</script>", "", text)
        text = re.sub(r"(?i)javascript:", "", text)
    return text
