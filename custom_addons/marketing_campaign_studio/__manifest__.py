{
    "name": "Marketing Campaign Studio",
    "version": "19.0.1.0.0",
    "category": "Marketing",
    "summary": "Form-based HTML emails on Odoo Email Marketing",
    "license": "LGPL-3",
    "author": "Marketing Studio",
    "application": True,
    "depends": [
        "marketing_design_studio",
        "mass_mailing",
        "mail",
        "web",
        "website",
    ],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/rules.xml",
        "data/template_data.xml",
        "views/communication_views.xml",
        "views/menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "marketing_campaign_studio/static/src/builder/builder.xml",
            "marketing_campaign_studio/static/src/builder/builder.js",
            "marketing_campaign_studio/static/src/dashboard/dashboard.xml",
            "marketing_campaign_studio/static/src/dashboard/dashboard.js",
            "marketing_campaign_studio/static/src/scss/campaign.scss",
        ],
    },
    "installable": True,
}
