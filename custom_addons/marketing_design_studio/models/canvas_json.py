import json

from .errors import StudioCheckError


def empty_canvas(width=1080, height=1080, background="#ffffff"):
    return {
        "version": 1,
        "meta": {"transparent": False},
        "fabric": {
            "version": "5.3.1",
            "objects": [],
            "background": background,
        },
    }


def as_canvas(value):
    if not value:
        return empty_canvas()
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict):
        raise StudioCheckError("invalid")
    if "fabric" not in value and "objects" in value:
        return {"version": 1, "meta": {"transparent": False}, "fabric": value}
    if "fabric" not in value:
        value = empty_canvas()
    value.setdefault("version", 1)
    value.setdefault("meta", {"transparent": False})
    return value


def iter_nodes(node):
    if isinstance(node, dict):
        yield node
        for child in node.values():
            yield from iter_nodes(child)
    elif isinstance(node, list):
        for child in node:
            yield from iter_nodes(child)


def stamp_color_keys(source, target):
    """Copy colour slots from the template onto a design that was saved earlier."""
    lookup = {}
    for node in iter_nodes(as_canvas(source)):
        key = node.get("mdsColorKey")
        identity = node.get("mdsLockId") or node.get("mdsName")
        if key and identity:
            lookup[identity] = key
    for node in iter_nodes(target):
        if node.get("mdsColorKey"):
            continue
        identity = node.get("mdsLockId") or node.get("mdsName")
        if identity in lookup:
            node["mdsColorKey"] = lookup[identity]
    return target


def locked_signature(canvas):
    found = {}
    for node in iter_nodes(as_canvas(canvas)):
        if node.get("mdsBrandLock") and node.get("mdsLockId"):
            text = node.get("text")
            found[str(node["mdsLockId"])] = {
                "text": text.strip() if isinstance(text, str) else None,
            }
    return found


def assert_brand_locks(previous, new_canvas, is_manager):
    if is_manager:
        return
    previous_locks = locked_signature(previous)
    new_locks = locked_signature(new_canvas)
    for key, signature in previous_locks.items():
        if new_locks.get(key) != signature:
            raise StudioCheckError("brand_lock")


def assert_no_embedded_images(canvas):
    for node in iter_nodes(as_canvas(canvas)):
        src = node.get("src")
        if not isinstance(src, str) or not src.startswith("data:"):
            continue
        if node.get("mdsType") == "qr" and node.get("mdsQrText") and len(src) <= 30000:
            node["src"] = ""
            continue
        raise StudioCheckError("embedded_image")
