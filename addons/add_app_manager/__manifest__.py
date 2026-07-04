{
    "name": "App Manager",
    "version": "18.0.1.1.0",
    "summary": "Manage app entries shown in the navbar apps menu",
    "description": "Allows creating app placeholders linked to existing menu items and controls which apps show in the navbar (max 6 active)",
    "category": "Tools",
    "sequence": 3,
    "author": "Khiem & Duong",
    "depends": ["base", "web", "backend_launcher"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "views/add_app_manager_views.xml",
        "views/add_customize_views.xml",
        "views/res_company_views.xml",
        "views/menus.xml",
    ],
    'assets': {
        'web.assets_backend': [
            'add_app_manager/static/src/js/theme_live_update.js',
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": True,
    "license": "LGPL-3",
}
