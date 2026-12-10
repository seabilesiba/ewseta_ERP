WORKING_DPI = 96

DESIGN_TYPES = [
    ("facebook_post", "Facebook Post"),
    ("instagram_post", "Instagram Post"),
    ("instagram_story", "Instagram Story"),
    ("whatsapp_status", "WhatsApp Status"),
    ("linkedin_post", "LinkedIn Post"),
    ("website_banner", "Website Banner"),
    ("facebook_cover", "Facebook Cover"),
    ("presentation", "Presentation"),
    ("poster", "Poster"),
    ("flyer", "Flyer"),
    ("banner", "Banner"),
    ("custom", "Custom"),
]

DESIGN_STATES = [
    ("draft", "Draft"),
    ("pending", "Pending Approval"),
    ("approved", "Approved"),
    ("published", "Published"),
]

ORIENTATIONS = [
    ("portrait", "Portrait"),
    ("landscape", "Landscape"),
    ("square", "Square"),
]

UNITS = [
    ("px", "Pixels"),
    ("mm", "Millimetres"),
]

GROUP_USER = "marketing_design_studio.group_marketing_user"
GROUP_MANAGER = "marketing_design_studio.group_marketing_manager"
GROUP_ADMIN = "marketing_design_studio.group_marketing_administrator"

PARAM_APPROVAL_MODE = "marketing_design_studio.approval_mode"
PARAM_BLOCK_DOWNLOAD = "marketing_design_studio.block_download"
PARAM_MAX_UPLOAD_MB = "marketing_design_studio.max_upload_mb"
PARAM_EXPORT_DPI = "marketing_design_studio.default_export_dpi"
PARAM_VERSION_LIMIT = "marketing_design_studio.version_limit"

QUICK_ACTIONS = [
    ("poster", "Posters", "a4_poster", "poster"),
    ("banner", "Banners", "website_banner", "banner"),
    ("flyer", "Flyers", "a4_poster", "flyer"),
    ("facebook_post", "Facebook posts", "facebook_post", "facebook_post"),
    ("instagram_post", "Instagram posts", "instagram_post", "instagram_post"),
    ("instagram_story", "Instagram stories", "instagram_story", "instagram_story"),
    ("linkedin_post", "LinkedIn posts", "linkedin_post", "linkedin_post"),
    ("website_banner", "Website banners", "website_banner", "website_banner"),
    ("custom", "Custom designs", "custom", "custom"),
]
