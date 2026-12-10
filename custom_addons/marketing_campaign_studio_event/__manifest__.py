{
    "name": "Marketing Campaign Studio Events",
    "version": "19.0.1.0.0",
    "category": "Marketing",
    "summary": "Link email communications to Odoo Events and RSVP",
    "license": "LGPL-3",
    "author": "Marketing Studio",
    "depends": [
        "marketing_campaign_studio",
        "event",
        "website_event",
    ],
    "data": [
        "security/groups.xml",
        "views/communication_views.xml",
        "views/menus.xml",
    ],
    "installable": True,
}
