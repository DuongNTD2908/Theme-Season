# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import logging

_logger = logging.getLogger(__name__)


class Campaign(models.Model):
    _name = 'theme.campaign'
    _description = 'Campaign'
    _order = 'start_date desc, name'

    name = fields.Char(
        string='Campaign Name',
        required=True,
        help='E.g.: Spring 2024, Summer 2024, Autumn 2024, Winter 2024'
    )
    
    company_ids = fields.Many2many(
        'res.company',
        'campaign_company_rel',
        'campaign_id',
        'company_id',
        string='Companies',
        readonly=True,
        help='Companies that can use this campaign'
    )
    
    start_date = fields.Date(
        string='Start Date',
        required=True,
        help='Start date of this campaign'
    )
    
    end_date = fields.Date(
        string='End Date',
        required=True,
        help='End date of this campaign'
    )
    
    active = fields.Boolean(
        string='Active',
        default=False,
        help='Only active campaigns are shown when creating a new season'
    )
    
    season_id = fields.Many2one(
        'theme.season',
        string='Season',
        help='Season applied to this campaign (Each campaign runs only one season)'
    )
    
    season_count = fields.Integer(
        string='Seasons',
        compute='_compute_season_count',
        store=False
    )
    
    @api.depends('season_id')
    def _compute_season_count(self):
        """Compute the number of seasons using this campaign"""
        for record in self:
            record.season_count = 1 if record.season_id else 0
    
    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        """Ensure start date is earlier than end date"""
        for record in self:
            if record.start_date and record.end_date:
                if record.start_date >= record.end_date:
                    raise ValidationError(_('Start date must be earlier than end date!'))
    
    @api.constrains('season_id')
    def _check_season_active(self):
        """Check that the assigned season is active (active=True)"""
        for record in self:
            if record.season_id and not record.season_id.active:
                raise ValidationError(_(
                    "Cannot select Season '%s' because it is not active (active=False). "
                    "Please activate the Season before assigning it to the Campaign."
                ) % record.season_id.name)
    
    @api.constrains('season_id')
    def _check_season_unique(self):
        """Ensure a season is not assigned to multiple campaigns"""
        for record in self:
            if record.season_id:
                # Tìm các campaign khác đang sử dụng cùng season
                other_campaigns = self.search([
                    ('season_id', '=', record.season_id.id),
                    ('id', '!=', record.id)
                ])
                if other_campaigns:
                    raise ValidationError(_(
                        "Season '%s' is already assigned to Campaign '%s'.\n"
                        "A season can only belong to one campaign at a time."
                    ) % (record.season_id.name, other_campaigns[0].name))

    @api.model
    def create(self, vals):
        record = super().create(vals)
        if record.season_id:
            record.season_id.campaign_id = record.id
        return record

    def write(self, vals):
        # Block Marketing from changing active status
        if 'active' in vals and self.env.user.has_group('backend_launcher.group_theme_season_marketing') and not self.env.user.has_group('backend_launcher.group_theme_season_marketing_manager'):
            raise UserError(_("You do not have permission to change the 'Active' status. Please contact the Marketing Manager."))

        # Kiểm tra season_id trước khi write
        if 'season_id' in vals and vals['season_id']:
            season = self.env['theme.season'].browse(vals['season_id'])
            if not season.active:
                raise UserError(_("Cannot select Season '%s' because it is not active (active=False). Please activate the Season before assigning it to the Campaign.") % season.name)

        res = super().write(vals)
        if 'season_id' in vals and vals['season_id']:
            # Cập nhật season được chọn để trỏ về campaign này
            season = self.env['theme.season'].browse(vals['season_id'])
            if season.campaign_id != self:
                season.campaign_id = self.id
        return res
