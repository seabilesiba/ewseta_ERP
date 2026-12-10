from lxml import etree

from .errors import StudioCheckError

_FORBIDDEN_TAGS = {
    "script",
    "foreignobject",
    "iframe",
    "embed",
    "object",
    "audio",
    "video",
    "link",
    "handler",
    "set",
    "animate",
    "animatetransform",
    "animatemotion",
    "feimage",
}


def validate_svg(raw):
    """Reject SVG files that can execute script or load remote content."""
    if not raw:
        raise StudioCheckError("svg_empty")
    lowered = raw.lower()
    if b"<!doctype" in lowered or b"<!entity" in lowered:
        raise StudioCheckError("svg_doctype")
    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=False,
        remove_comments=True,
    )
    try:
        root = etree.fromstring(raw, parser)
    except etree.XMLSyntaxError as error:
        raise StudioCheckError("svg_unreadable") from error
    if etree.QName(root).localname.lower() != "svg":
        raise StudioCheckError("svg_root")
    for element in root.iter():
        name = etree.QName(element).localname.lower()
        if name in _FORBIDDEN_TAGS:
            raise StudioCheckError("svg_unsafe", name)
        for attr, value in element.attrib.items():
            attr_name = etree.QName(attr).localname.lower()
            if attr_name.startswith("on"):
                raise StudioCheckError("svg_handler")
            if attr_name in {"href", "src"}:
                target = (value or "").strip().lower()
                if target.startswith(("http:", "https:", "javascript:", "data:", "//")):
                    raise StudioCheckError("svg_external")
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8")
