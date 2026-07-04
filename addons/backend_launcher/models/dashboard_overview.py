# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from datetime import datetime, date
import logging

_logger = logging.getLogger(__name__)


class DashboardOverview(models.Model):
    _name = 'dashboard.overview'
    _description = 'Dashboard Overview - Campaign/Season/Theme Timeline'
    _order = 'start_date desc, id desc'
    _rec_name = 'display_name'

    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name',
        store=True
    )
    
    campaign_id = fields.Many2one(
        'theme.campaign',
        string='Campaign',
        readonly=True
    )
    
    season_id = fields.Many2one(
        'theme.season',
        string='Season',
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        readonly=True
    )
    
    theme_id = fields.Many2one(
        'theme.config',
        string='Active Theme',
        readonly=True
    )
    
    start_date = fields.Date(
        string='Start Date',
        readonly=True
    )
    
    end_date = fields.Date(
        string='End Date',
        readonly=True
    )
    
    is_active = fields.Boolean(
        string='Currently Active',
        compute='_compute_is_active',
        store=False,
        help='Whether this campaign/season is currently running'
    )
    
    status = fields.Selection([
        ('upcoming', 'Upcoming'),
        ('active', 'Active'),
        ('expired', 'Expired'),
    ], string='Status', compute='_compute_status', store=True)
    
    campaign_name = fields.Char(
        string='Campaign Name',
        related='campaign_id.name',
        store=True
    )
    
    season_name = fields.Char(
        string='Season Name',
        related='season_id.name',
        store=True
    )
    
    company_name = fields.Char(
        string='Company Name',
        related='company_id.name',
        store=True
    )
    
    theme_name = fields.Char(
        string='Theme Name',
        related='theme_id.name',
        store=True
    )
    
    theme_color = fields.Char(
        string='Theme Color',
        compute='_compute_theme_color',
        store=False
    )
    
    particle_count = fields.Integer(
        string='Particle Effects',
        compute='_compute_particle_count',
        store=False
    )
    
    calendar_color = fields.Integer(
        string='Calendar Color',
        compute='_compute_calendar_color',
        store=True
    )

    @api.depends('status')
    def _compute_calendar_color(self):
        """Màu sắc hiển thị trên Calendar View: 1=Red (Expired), 4=Blue (Upcoming), 10=Green (Active)"""
        for record in self:
            if record.status == 'expired':
                record.calendar_color = 1  # Red
            elif record.status in ['upcoming']:
                record.calendar_color = 4  # Blue
            else:
                record.calendar_color = 10  # Green

    @api.depends('campaign_name', 'season_name', 'company_name')
    def _compute_display_name(self):
        """Tạo tên hiển thị cho record"""
        for record in self:
            parts = []
            if record.campaign_name:
                parts.append(record.campaign_name)
            if record.season_name:
                parts.append(f"[{record.season_name}]")
            if record.company_name:
                parts.append(f"- {record.company_name}")
            record.display_name = ' '.join(parts) if parts else 'Dashboard Item'
    
    @api.depends('start_date', 'end_date')
    def _compute_is_active(self):
        """Kiểm tra xem campaign/season có đang active không"""
        today = fields.Date.today()
        for record in self:
            if record.start_date and record.end_date:
                record.is_active = record.start_date <= today <= record.end_date
            else:
                record.is_active = False
    
    @api.depends('start_date', 'end_date')
    def _compute_status(self):
        """Tính toán trạng thái của campaign/season"""
        today = fields.Date.today()
        for record in self:
            if not record.start_date or not record.end_date:
                record.status = 'upcoming'
            elif today < record.start_date:
                record.status = 'upcoming'
            elif record.start_date <= today <= record.end_date:
                record.status = 'active'
            else:
                record.status = 'expired'
    
    @api.depends('theme_id')
    def _compute_theme_color(self):
        """Lấy màu từ theme để hiển thị"""
        for record in self:
            # Bạn có thể thêm field color vào theme.config nếu chưa có
            # Tạm thời assign màu dựa trên status
            if record.status == 'active':
                record.theme_color = '#4CAF50'  # Green
            elif record.status == 'upcoming':
                record.theme_color = '#2196F3'  # Blue
            else:
                record.theme_color = '#9E9E9E'  # Grey
    
    @api.depends('company_id')
    def _compute_particle_count(self):
        """Đếm số lượng particle effects active cho company"""
        for record in self:
            if record.company_id:
                record.particle_count = len(record.company_id.particle_ids)
            else:
                record.particle_count = 0
    
    @api.model
    def refresh_dashboard_data(self):
        """
        Làm mới dữ liệu dashboard từ campaigns, seasons, và companies.
        Method này có thể được gọi bởi cron job hoặc button click.
        """
        _logger.info("Refreshing dashboard overview data...")
        
        # Xóa tất cả records cũ
        self.search([]).unlink()
        
        # Lấy tất cả campaigns active
        campaigns = self.env['theme.campaign'].search([
            ('active', '=', True)
        ])
        
        records_to_create = []
        
        for campaign in campaigns:
            season = campaign.season_id
            
            if not season:
                # Campaign chưa có season
                for company in campaign.company_ids:
                    records_to_create.append({
                        'campaign_id': campaign.id,
                        'company_id': company.id,
                        'start_date': campaign.start_date,
                        'end_date': campaign.end_date,
                    })
            else:
                # Campaign có season
                for company in season.company_ids:
                    # Tìm theme đang active cho company này trong season
                    active_theme = self.env['theme.config'].search([
                        ('id', 'in', season.theme_ids.ids),
                        ('is_active', '=', True),
                        ('company_ids', 'in', company.id)
                    ], limit=1)
                    
                    records_to_create.append({
                        'campaign_id': campaign.id,
                        'season_id': season.id,
                        'company_id': company.id,
                        'theme_id': active_theme.id if active_theme else False,
                        'start_date': campaign.start_date,
                        'end_date': campaign.end_date,
                    })
        
        # Tạo tất cả records cùng lúc
        if records_to_create:
            self.create(records_to_create)
            _logger.info(f"Created {len(records_to_create)} dashboard overview records")
        else:
            _logger.info("No dashboard records to create")
        
        return True
    
    @api.model
    def action_refresh_dashboard(self):
        """Action để refresh dashboard từ UI button"""
        self.refresh_dashboard_data()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def action_open_campaign(self):
        """Mở campaign detail"""
        self.ensure_one()
        return {
            'name': _('Campaign'),
            'type': 'ir.actions.act_window',
            'res_model': 'theme.campaign',
            'view_mode': 'form',
            'res_id': self.campaign_id.id,
            'target': 'current',
        }
    
    def action_open_season(self):
        """Mở season detail"""
        self.ensure_one()
        if not self.season_id:
            return
        return {
            'name': _('Season'),
            'type': 'ir.actions.act_window',
            'res_model': 'theme.season',
            'view_mode': 'form',
            'res_id': self.season_id.id,
            'target': 'current',
        }
    
    def action_open_theme(self):
        """Mở theme detail"""
        self.ensure_one()
        if not self.theme_id:
            return
        return {
            'name': _('Theme'),
            'type': 'ir.actions.act_window',
            'res_model': 'theme.config',
            'view_mode': 'form',
            'res_id': self.theme_id.id,
            'target': 'current',
        }
