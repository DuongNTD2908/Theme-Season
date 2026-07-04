# -*- coding: utf-8 -*-
from odoo import models, fields, api


class SeasonParticle(models.Model):
    _name = 'season.particle'
    _description = 'Season Particle Relation'
    _order = 'sequence, id'

    season_id = fields.Many2one(
        'theme.season',
        string='Season',
        required=True,
        ondelete='cascade'
    )
    
    particle_id = fields.Many2one(
        'theme.particle',
        string='Particle',
        required=True,
        ondelete='cascade',
        domain=[('active', '=', True)]
    )
    
    is_enabled = fields.Boolean(
        string='Enabled',
        default=True,
        help='Enable/Disable this effect'
    )
    
    sequence = fields.Integer(
        string='Sequence',
        default=10,
        help='Display order of the effect'
    )
    
    # Related fields for easy access
    particle_name = fields.Char(
        related='particle_id.name',
        string='Particle Name',
        readonly=True
    )
    
    particle_symbol = fields.Char(
        related='particle_id.symbol',
        string='Symbol',
        readonly=True
    )
    
    _sql_constraints = [
           ('season_particle_unique', 'unique(season_id, particle_id)', 
            'Each particle can be added only once per season!')
    ]
    
    def write(self, vals):
        """Override write để tự động sync particle khi thay đổi is_enabled"""
        res = super().write(vals)
        
        # Nếu thay đổi is_enabled và season đang active, sync lại particles
        if 'is_enabled' in vals:
            for record in self:
                if record.season_id.is_active:
                    record.season_id._sync_particles_to_companies()
        
        return res
    
    @api.model_create_multi
    def create(self, vals_list):
        """Override create để tự động sync particle khi thêm mới"""
        records = super().create(vals_list)
        
        # Sync particles cho các season đang active
        active_seasons = records.mapped('season_id').filtered('is_active')
        for season in active_seasons:
            season._sync_particles_to_companies()
        
        return records
    
    def unlink(self):
        """Override unlink để tự động sync particle khi xóa"""
        active_seasons = self.mapped('season_id').filtered('is_active')
        res = super().unlink()
        
        # Sync lại particles sau khi xóa
        for season in active_seasons:
            season._sync_particles_to_companies()
        
        return res
