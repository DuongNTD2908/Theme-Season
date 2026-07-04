import logging
from odoo import models, fields, api, _

_logger = logging.getLogger(__name__)

class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        info = super().session_info()

        if 'user_companies' in info and 'allowed_companies' in info['user_companies']:
            for comp_id, comp_data in info['user_companies']['allowed_companies'].items():
                try:
                    company = self.env['res.company'].sudo().browse(int(comp_id))

                    # ... (existing theme code) ...

                    # Layout Info - SPECIFIC TO COMPANY
                    active_layout = self.env['add.customize'].sudo().search([
                        ('is_active', '=', True),
                        ('company_ids', 'in', company.id)
                    ], limit=1)

                    if active_layout:
                        comp_data['layout_info'] = {
                            'title': active_layout.title if active_layout.show_title else "",
                            'title_color': active_layout.title_color or "#FFFFFF",
                            'slot_count': active_layout.slot_count or 30,
                            'layout_css': company.layout_css_content or ""
                        }
                    else:
                        # Fallback: Use base layout if exists
                        if company.base_layout_id and company.base_layout_id.is_active:
                            comp_data['layout_info'] = {
                                'title': company.base_layout_id.title if company.base_layout_id.show_title else "",
                                'title_color': company.base_layout_id.title_color or "#FFFFFF",
                                'slot_count': company.base_layout_id.slot_count or 30,
                                'layout_css': company.layout_css_content or ""
                            }
                        else:
                            # Default
                            comp_data['layout_info'] = {
                                'title': "OneBIZ SMART" if company.show_navbar_title else "",
                                'title_color': "#FFFFFF",
                                'slot_count': 30,
                                'layout_css': company.layout_css_content or ""
                            }

                except Exception as e:
                    _logger.error(f"Error loading layout data for company {comp_id}: {e}")
                    comp_data['layout_info'] = {
                        'title': "OneBIZ SMART",
                        'title_color': "#FFFFFF",
                        'slot_count': 30,
                        'layout_css': ""
                    }

        return info