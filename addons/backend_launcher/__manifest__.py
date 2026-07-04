{
    'name': 'Theme Season Manager',
    'version': '18.0.1.1.0',
    'uninstall_hook': 'uninstall_hook',
    'category': 'Extra Tools',
    'summary': 'Manage and auto-activate seasonal themes with security',
    'sequence': 2,
    'description': """
        Seasonal theme manager module for Odoo 18
        ==========================================
        
        Features:
        * Create and manage seasons with specific date ranges
        * Manage multiple themes per season
        * Automatically activate themes based on current dates
        * Default base theme when no seasonal theme is active
        * Support priority to handle theme overlaps
        * CSS sanitization for security
        * Audit logging for all sensitive operations
        * Mobile-optimized App Menu
        * Performance-optimized particle effects
    """,
    'author': 'Khiem & Duong',
    'website': 'https://www.yourcompany.com',
    'depends': ['base', 'web'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/background_template_wizard_views.xml',
        'views/theme_config_views.xml',
        'views/theme_season_views.xml',
        'views/theme_particle_views.xml',
        'views/icon_picker_wizard_views.xml',
        'views/campaign_views.xml',
        'views/res_company_views.xml',
        'views/theme_audit_log_views.xml',
        'views/dashboard_overview_views.xml',
        'views/templates.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'backend_launcher/static/src/js/website_home_menu.js',
        ],
        'web.assets_backend': [
            'backend_launcher/static/src/js/season_loader.js',
            'backend_launcher/static/src/js/theme_loader.js',
            'backend_launcher/static/src/js/title_service.js',
            'backend_launcher/static/src/js/particle_effect.js',
            'backend_launcher/static/src/js/icon_picker_widget.js',
            'backend_launcher/static/src/js/icon_picker_widget.xml',
            'backend_launcher/static/src/scss/theme_variables.scss',
            'backend_launcher/static/src/scss/icon_picker.scss',
            'backend_launcher/static/src/webclient/**/*.js',
            'backend_launcher/static/src/webclient/**/*.xml',
            'backend_launcher/static/src/webclient/**/*.scss',
            'backend_launcher/static/src/webclient/webclient.js',
            'backend_launcher/static/src/webclient/webclient.xml',
            'backend_launcher/static/src/webclient/webclient.scss',
        ],
    },
    
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'post_init_hook': 'post_init_hook',
}
