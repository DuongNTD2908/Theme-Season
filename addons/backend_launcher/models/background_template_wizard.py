# -*- coding: utf-8 -*-
from odoo import models, fields, api
import base64
import os
import logging

_logger = logging.getLogger(__name__)


class BackgroundTemplateWizard(models.TransientModel):
    _name = 'background.template.wizard'
    _description = 'Background Template Selection Wizard'
    
    theme_id = fields.Many2one('theme.config', string='Theme', required=True)
    selected_template = fields.Char('Selected Template')
    
    @api.model
    def default_get(self, fields_list):
        """Get theme_id from context"""
        res = super().default_get(fields_list)
        if 'theme_id' in fields_list and self._context.get('default_theme_id'):
            res['theme_id'] = self._context.get('default_theme_id')
        return res
    
    def action_select_template(self):
        """Called when user clicks on a template"""
        self.ensure_one()
        
        # Get template name from context
        template_name = self._context.get('default_selected_template', self.selected_template)
        
        if not template_name or not self.theme_id:
            return {'type': 'ir.actions.act_window_close'}
        
        # Load image from static folder
        module_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        bg_path = os.path.join(module_path, 'static', 'img', 'backgrounds', f'{template_name}.png')
        
        if os.path.exists(bg_path):
            with open(bg_path, 'rb') as f:
                image_data = base64.b64encode(f.read())
                self.theme_id.write({'background_image': image_data})
                _logger.info(f"Applied template '{template_name}' to theme '{self.theme_id.name}'")
        else:
            _logger.warning(f"Template image not found: {bg_path}")
        
        return {'type': 'ir.actions.act_window_close'}
