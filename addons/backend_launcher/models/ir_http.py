# -*- coding: utf-8 -*-
from odoo import models
import logging

_logger = logging.getLogger(__name__)

class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'
    
    def session_info(self):
        info = super().session_info()
        
        if 'user_companies' in info and 'allowed_companies' in info['user_companies']:
            for comp_id, comp_data in info['user_companies']['allowed_companies'].items():
                try:
                    company = self.env['res.company'].sudo().browse(int(comp_id))
                    
                    # 1. Background Image
                    comp_data['has_background_image'] = bool(company.background_image)
                    
                    # 2. CSS Content (Theme) - from backend_launcher
                    # Dùng savepoint để tránh lỗi 500 (Transaction Aborted) nếu chưa kịp upgrade module (thiếu cột DB)
                    with self.env.cr.savepoint():
                        active_theme = self.env['theme.config'].sudo().search([
                            ('is_active', '=', True),
                            ('company_ids', 'in', company.id)
                        ], limit=1)
                        comp_data['seasonal_theme_css'] = active_theme.css_content if active_theme else ""
                    
                    # 3. CSS Content (Layout) - from add_app_manager
                    if hasattr(company, 'layout_css_content'):
                        comp_data['layout_css'] = company.layout_css_content or ""
                    else:
                        comp_data['layout_css'] = ""
                    
                    # 4. Favicon URL
                    comp_data['favicon_url'] = f"/web/image/res.company/{company.id}/favicon" if company.favicon else ""

                    # 4.1 Page Title
                    comp_data['page_title'] = company.page_title or ""
                    
                    # 5. Particle Config
                    particles = company.particle_ids
                    if particles:
                        particle_configs = []
                        for particle in particles:
                            if not particle.symbol:
                                continue
                            colors = [c.strip() for c in (particle.color_palette or "#ffffff").split(',') if c.strip()] or ["#ffffff"]
                            particle_configs.append({
                                "char": particle.symbol,
                                "size": [particle.min_size or 15, particle.max_size or 25],
                                "speed": [particle.min_speed or 1, particle.max_speed or 3],
                                "opacity": [particle.min_opacity or 0.6, particle.max_opacity or 1],
                                "color": colors,
                                "swing": [1, 3],
                            })
                        
                        if particle_configs:
                            comp_data['particle_config'] = {
                                "enabled": True,
                                "particles": particle_configs
                            }
                        else:
                            comp_data['particle_config'] = {"enabled": False}
                    else:
                        comp_data['particle_config'] = {"enabled": False}
                        
                except Exception as e:
                    _logger.error(f"Error loading data for company {comp_id}: {e}")
                    comp_data['has_background_image'] = False
                    comp_data['seasonal_theme_css'] = ""
                    comp_data['layout_css'] = ""
                    comp_data['favicon_url'] = ""
                    comp_data['page_title'] = ""
                    comp_data['particle_config'] = {"enabled": False}
                    
        return info