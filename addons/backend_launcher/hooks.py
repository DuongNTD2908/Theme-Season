# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Tạo cron job sau khi install module"""
    
    # ====== CRON 1: Auto Activate Season ======
    cron = env['ir.cron'].search([
        ('name', '=', 'Auto Activate Season (Theme + Particle)')
    ], limit=1)
    
    if not cron:
        model = env['ir.model'].search([
            ('model', '=', 'theme.season')
        ], limit=1)
        
        if model:
            env['ir.cron'].create({
                'name': 'Auto Activate Season (Theme + Particle)',
                'model_id': model.id,
                'state': 'code',
                'code': "model._cron_auto_activate_season()",
                'interval_number': 1,
                'interval_type': 'days',
                'active': True,
            })
            _logger.info("Đã tạo cron job 'Auto Activate Season (Theme + Particle)'")
        else:
            _logger.warning("Không tìm thấy model 'theme.season' để tạo cron job")
    
    # ====== CRON 2: Dashboard Overview Auto Refresh ======
    dashboard_cron = env['ir.cron'].search([
        ('name', '=', 'Dashboard Overview: Auto Refresh')
    ], limit=1)
    
    if not dashboard_cron:
        dashboard_model = env['ir.model'].search([
            ('model', '=', 'dashboard.overview')
        ], limit=1)
        
        if dashboard_model:
            env['ir.cron'].create({
                'name': 'Dashboard Overview: Auto Refresh',
                'model_id': dashboard_model.id,
                'state': 'code',
                'code': "model.refresh_dashboard_data()",
                'interval_number': 6,
                'interval_type': 'hours',
                'active': True,
            })
            _logger.info("Đã tạo cron job 'Dashboard Overview: Auto Refresh'")
        else:
            _logger.warning("Không tìm thấy model 'dashboard.overview' để tạo cron job")


def uninstall_hook(env):
    """Cleanup khi uninstall module"""
    _logger.info("Running uninstall hook for theme_season_manager")
    
    # Xóa cron job Auto Activate Season
    cron = env['ir.cron'].search([
        ('name', '=', 'Auto Activate Season (Theme + Particle)')
    ])
    if cron:
        cron.unlink()
        _logger.info("Đã xóa cron job 'Auto Activate Season (Theme + Particle)'")
    
    # Xóa cron job Dashboard Overview
    dashboard_cron = env['ir.cron'].search([
        ('name', '=', 'Dashboard Overview: Auto Refresh')
    ])
    if dashboard_cron:
        dashboard_cron.unlink()
        _logger.info("Đã xóa cron job 'Dashboard Overview: Auto Refresh'")
    
    # Clear theme data từ res.company
    companies = env['res.company'].search([])
    companies.write({
        'css_content': '',
        'background_image': False,
        'particle_ids': [(5, 0, 0)]
    })
    _logger.info("Đã clear theme data từ companies")

