# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = 'res.company'
    
    campaign_ids = fields.Many2many(
        'theme.campaign',
        'campaign_company_rel',
        'company_id',
        'campaign_id',
        string='Active Campaigns',
        domain="[('active', '=', True)]",
        help='Active campaigns for this company'
    )
    
    base_theme_id = fields.Many2one(
        'theme.config',
        string='Base Theme',
        help='Default theme activated when no campaign is running'
    )
        
    page_title = fields.Char(
        string="Page Title", 
        help="Set a custom title for the browser tab. If empty, Odoo's default will be used."
    )
    
    @api.onchange('base_theme_id')
    def _onchange_base_theme_id(self):
        """Trigger recompute is_base_theme cho tất cả themes khi thay đổi"""
        if self.base_theme_id:
            # Force recompute is_base_theme cho tất cả themes
            all_themes = self.env['theme.config'].search([])
            all_themes._compute_is_base_theme()
    
    def write(self, vals):
        """Override write để recompute is_base_theme và company_ids khi base_theme_id thay đổi"""
        # Lưu base_theme_id cũ trước khi update
        old_base_themes = {}
        if 'base_theme_id' in vals:
            for record in self:
                old_base_themes[record.id] = record.base_theme_id
        
        result = super().write(vals)
        
        if 'base_theme_id' in vals:
            # Recompute is_base_theme cho tất cả themes
            all_themes = self.env['theme.config'].search([])
            all_themes._compute_is_base_theme()
            
            # Cập nhật company_ids cho theme cũ và theme mới
            for record in self:
                # Theme cũ
                if record.id in old_base_themes and old_base_themes[record.id]:
                    # Gỡ công ty khỏi theme cũ
                    old_base_themes[record.id].write({'company_ids': [(3, record.id)]})
                
                # Theme mới
                if record.base_theme_id:
                    # Thêm công ty vào theme mới
                    record.base_theme_id.write({'company_ids': [(4, record.id)]})
        
        return result
    
    css_content = fields.Text(
        string='Custom CSS Content',
        help='Custom CSS content for this company'
    )
    background_image = fields.Binary(
        string='Apps Menu Background Image',
        attachment=True,
        help='Background image for Apps Menu, automatically updated from the active theme'
    )
    favicon = fields.Binary(
        string="Company Favicon",
        attachment=True,
        help="Favicon displayed on the browser tab"
    )
    particle_ids = fields.Many2many(
        'theme.particle',
        'company_particle_rel',
        'company_id',
        'particle_id',
        string="Active Particle Effects",
        help='Active particle effects for this company'
    )