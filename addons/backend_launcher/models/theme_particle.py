# theme_particle.py
# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class ThemeParticle(models.Model):
    _name = 'theme.particle'
    _description = 'Particle Effect Configuration'
    _order = 'sequence, id'

    name = fields.Char(string='Effect Name', required=True, translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    
    # Display configuration
    symbol = fields.Char(string='Symbol/Icon', required=True, help="E.g.: ❄️, 🌸, 🍂, ❤, 💩")
    
    # Detailed configuration (for JS consumption)
    min_size = fields.Integer(string='Min Size (px)', default=15)
    max_size = fields.Integer(string='Max Size (px)', default=25)
    
    min_speed = fields.Float(string='Min Speed', default=0.5)
    max_speed = fields.Float(string='Max Speed', default=1.0)
    
    min_opacity = fields.Float(string='Min Opacity (0.1-1.0)', default=0.6)
    max_opacity = fields.Float(string='Max Opacity (0.1-1.0)', default=1.0)
    
    # Colors: stored as comma-separated string
    color_palette = fields.Char(string='Color Palette', default='#ffffff', help="Enter hex codes or color names separated by commas. E.g.: #ff0000, #00ff00, blue")

    active = fields.Boolean(string='Active', default=False)

    can_edit_active = fields.Boolean(
        string="Can Edit Active",
        compute='_compute_can_edit_active'
    )

    @api.depends_context('uid')
    def _compute_can_edit_active(self):
        """Check if the current user can edit the active field."""
        user_can_edit = self.env.user.has_group('backend_launcher.group_theme_season_designer_manager')
        for rec in self:
            rec.can_edit_active = user_can_edit

    def write(self, vals):
        """Override write to handle deactivating particles that are in use"""
        # Block Designer from changing active status
        if 'active' in vals and self.env.user.has_group('backend_launcher.group_theme_season_designer') and not self.env.user.has_group('backend_launcher.group_theme_season_designer_manager'):
            raise UserError(_("You do not have permission to change the 'Active' status. Please contact the Designer Manager."))

        res = super().write(vals)
        
        # If particle was set to inactive
        if 'active' in vals and not vals['active']:
            for particle in self:
                # 1. Remove season.particle records using this particle
                affected_season_particles = self.env['season.particle'].search([
                    ('particle_id', '=', particle.id)
                ])
                if affected_season_particles:
                    affected_season_particles.unlink()
                    _logger.info(f"Removed particle '{particle.name}' from {len(affected_season_particles)} season.particle record(s)")
                
                # 2. Remove particle from company.particle_ids for companies using it
                affected_companies = self.env['res.company'].search([
                    ('particle_ids', 'in', particle.id)
                ])
                if affected_companies:
                    affected_companies.sudo().write({'particle_ids': [(3, particle.id)]})
                    _logger.info(f"Removed particle '{particle.name}' from {len(affected_companies)} company/companies")
        
        return res

    def action_open_icon_picker(self):
        """Open the icon picker wizard"""
        self.ensure_one()
        return {
            'name': '🎨 Chọn Icon',
            'type': 'ir.actions.act_window',
            'res_model': 'icon.picker.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_particle_id': self.id,
            },
        }
