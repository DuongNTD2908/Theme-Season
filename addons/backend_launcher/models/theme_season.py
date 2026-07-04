# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
import logging

_logger = logging.getLogger(__name__)

class ThemeSeason(models.Model):
    _name = 'theme.season'
    _description = 'Season Management'
    _order = 'start_date desc, id desc'

    name = fields.Char(
        string='Season Name',
        required=True,
        help='Season name, e.g.: "Spring 2024", "Summer 2024"'
    )
    
    campaign_id = fields.Many2one(
        'theme.campaign',
        string='Campaign',
        readonly=True,
        help='Campaign this season belongs to'
    )
    
    company_ids = fields.Many2many(
        'res.company',
        'season_company_rel',
        'season_id',
        'company_id',
        related='campaign_id.company_ids',
        string='Companies',
        store=True,
        readonly=True,
        help='Companies from the related campaign'
    )
    
    start_date = fields.Date(
        string='Start Date',
        required=False,
        readonly=True,
        related='campaign_id.start_date',
        store=True,
        help='Start date from the campaign (read-only)'
    )
    
    end_date = fields.Date(
        string='End Date',
        required=False,
        readonly=True,
        related='campaign_id.end_date',
        store=True,
        help='End date from the campaign (read-only)'
    )
    
    active = fields.Boolean(
        string='Active',
        default=False,
        help='Season activation status'
    )
    
    is_active = fields.Boolean(
        string='Is Active',
        default=False,
        help='Whether this season is currently applied to companies'
    )
    
    particle_ids = fields.One2many(
        'season.particle',
        'season_id',
        string='Particle Effects',
        help='List of particle effects for this season'
    )
    
    theme_ids = fields.Many2many(
        'theme.config',
        'theme_season_rel',
        'season_id',
        'theme_id',
        string='Themes',
        domain="[('active', '=', True), ('is_base_theme', '=', False)]",
        help='List of themes belonging to this season (only active themes can be selected)'
    )
    
    theme_count = fields.Integer(
        string='Theme Count',
        compute='_compute_theme_count',
        store=False
    )
    # ,'particle_ids'
    @api.depends('theme_ids') 
    def _compute_theme_count(self):
        """Đếm số lượng theme trong mùa"""
        for record in self:
            record.theme_count = len(record.theme_ids)

    @api.constrains('theme_ids')
    def _check_theme_active(self):
        """Kiểm tra rằng chỉ có theme đã kích hoạt mới được gán vào season"""
        for record in self:
            inactive_themes = record.theme_ids.filtered(lambda t: not t.active)
            if inactive_themes:
                raise ValidationError(
                    _("Cannot assign inactive themes to season!\n"
                      "The following themes are inactive: %s\n"
                      "Please activate themes before assigning to season.") 
                    % ', '.join(inactive_themes.mapped('name'))
                )
            
    @api.constrains('theme_ids')
    def _check_themes_active_status(self):
        for season in self:
            inactive_themes = season.theme_ids.filtered(lambda t: not t.active)
            if inactive_themes:
                raise ValidationError(_("Cannot add archived themes to season: %s") % ', '.join(inactive_themes.mapped('name')))

    # ---------------------------------------------------------

    def write(self, vals):
        """Override write để xử lý khi tắt season"""
        # Block Marketing from changing is_active status
        if 'is_active' in vals and self.env.user.has_group('backend_launcher.group_theme_season_marketing') and not self.env.user.has_group('backend_launcher.group_theme_season_marketing_manager'):
            raise UserError(_("You do not have permission to change the 'Is Active' status. Please contact the Marketing Manager."))

        res = super().write(vals)
        
        # Xử lý khi field 'active' bị tắt (archive season)
        if 'active' in vals and not vals['active']:
            for season in self:
                _logger.info(f"Season '{season.name}' has been archived. Cleaning up themes and particles...")
                # Tự động tắt is_active nếu đang bật
                if season.is_active:
                    season.write({'is_active': False})
                
                for company in season.company_ids:
                    # 1. Tắt các theme thuộc season này đang active cho công ty
                    season_themes = season.theme_ids.filtered(lambda t: t.is_active and company in t.company_ids)
                    if season_themes:
                        season_themes.write({'company_ids': [(3, company.id)]})
                        _logger.info(f"[{company.name}] Disabled seasonal themes: {season_themes.mapped('name')}")
                    
                    # 2. Clear particles (Xóa hiệu ứng rơi)
                    company.sudo().write({'particle_ids': [(5, 0, 0)]})
        
        # Xử lý khi field 'is_active' bị tắt
        elif 'is_active' in vals and not vals['is_active']:
            for season in self:
                _logger.info(f"Season '{season.name}' is_active turned off. Cleaning up themes and particles...")
                for company in season.company_ids:
                    # 1. Tắt các theme thuộc season này đang active cho công ty
                    season_themes = season.theme_ids.filtered(lambda t: t.is_active and company in t.company_ids)
                    if season_themes:
                        season_themes.write({'company_ids': [(3, company.id)]})
                        _logger.info(f"[{company.name}] Disabled seasonal themes: {season_themes.mapped('name')}")
                    
                    # 2. Clear particles (Xóa hiệu ứng rơi)
                    company.sudo().write({'particle_ids': [(5, 0, 0)]})
        return res


    def action_select_themes(self):
        """Mở wizard để chọn và gán themes vào season này"""
        self.ensure_one()
        return {
            'name': _('Select Themes for %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'assign.themes.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_season_id': self.id,
                'active_id': self.id,
                'active_model': 'theme.season',
            },
        }
    
    @api.model
    def get_current_season(self):
        """Lấy season hiện tại dựa trên ngày hôm nay"""
        today = fields.Date.today()
        return self.search([
            ('start_date', '<=', today),
            ('end_date', '>=', today),
            ('active', '=', True)
        ], limit=1, order='start_date desc, id desc')

    def action_activate_season(self):
        """Kích hoạt season này ngay lập tức"""
        self.ensure_one()
        
        if not self.active:
            raise UserError(_("Cannot activate a disabled season!"))
        
        # Đánh dấu season đang active
        self.write({'is_active': True})
        
        # Gọi method kích hoạt
        self._activate_season_for_companies(target_companies=self.company_ids)
        
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def action_deactivate_season(self):
        """Hủy kích hoạt season - tắt theme và clear particle"""
        self.ensure_one()
        import logging
        _logger = logging.getLogger(__name__)
        
        # Đánh dấu season không còn active
        self.write({'is_active': False})
        
        for company in self.company_ids:
            # Tắt tất cả theme của season này cho company
            active_themes = self.theme_ids.filtered(lambda t: t.is_active and company in t.company_ids)
            if active_themes:
                active_themes.write({'company_ids': [(3, company.id)]})
                _logger.info(f"[{company.name}] Disabled {len(active_themes)} theme(s)")
            
            # Clear all particles
            company.sudo().write({'particle_ids': [(5, 0, 0)]})
            _logger.info(f"[{company.name}] Cleared all particle effects")
        
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def action_trigger_season_cron(self):
        """Kích hoạt ngay lập tức cron job season activation"""
        try:
            self.sudo()._cron_auto_activate_season()
            return {
                'type': 'ir.actions.client',
                'tag': 'reload',
            }
        except Exception as e:
            import logging
            _logger = logging.getLogger(__name__)
            _logger.error(f"Cron activation error: {e}")
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Error'),
                    'message': _('Error: %s') % str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }
    
    def _activate_season_for_companies(self, target_companies=None):
        """Logic áp dụng theme và particle cho các công ty"""
        self.ensure_one()
        _logger.info(f"Activating Season: {self.name}")
        
        companies_to_process = target_companies if target_companies else self.company_ids
        for company in companies_to_process:
            # 1. Xử lý Theme Config
            # Lấy danh sách theme active trong season
            available_themes = self.theme_ids.filtered('active')
            selected_theme = None
            
            if available_themes:
                # Sắp xếp: Priority giảm dần -> ID giảm dần (Tạo danh sách vòng lặp cố định)
                # Việc dùng ID để sort phụ giúp danh sách ổn định, đảm bảo xoay vòng lần lượt qua tất cả theme
                sorted_themes = available_themes.sorted(key=lambda t: (t.priority, t.id), reverse=True)
                theme_list = list(sorted_themes)
                theme_ids_list = sorted_themes.ids
                
                # Tìm theme đang active của season này cho công ty
                current_active = self.env['theme.config'].search([
                    ('id', 'in', sorted_themes.ids),
                    ('is_active', '=', True),
                    ('company_ids', 'in', company.id)
                ])
                
                if not current_active:
                    # Case 1: Chưa có theme nào active -> Chọn theme đầu tiên (Priority cao nhất)
                    selected_theme = theme_list[0]
                else:
                    # Case 2: Đang có theme active -> Chọn theme KẾ TIẾP trong danh sách
                    # Lấy theme active có priority cao nhất (nếu lỡ có nhiều cái)
                    current_theme = current_active.sorted(key=lambda t: (t.priority, t.id), reverse=True)[0]
                    try:
                        current_index = theme_ids_list.index(current_theme.id)
                        # Tính index tiếp theo (vòng tròn: cuối danh sách -> về đầu)
                        next_index = (current_index + 1) % len(theme_list)
                        selected_theme = theme_list[next_index]
                    except ValueError:
                        # Fallback: Nếu theme hiện tại không còn trong list (vd bị archive) -> Chọn cái đầu
                        selected_theme = theme_list[0]
                
            if selected_theme:
                # Tắt các theme cũ đang chạy của công ty này (trừ theme sắp bật)
                old_themes = self.env['theme.config'].search([
                    ('is_active', '=', True),
                    ('company_ids', 'in', company.id),
                    ('id', '!=', selected_theme.id)
                ])
                if old_themes:
                    old_themes.write({'company_ids': [(3, company.id)]})
                
                # Bật theme mới
                if not selected_theme.is_active:
                    # Dùng skip_update_background để tránh loop vô hạn nếu có logic nào đó
                    selected_theme.with_context(skip_update_background=True).write({'is_active': True})
                
                # QUAN TRỌNG: Thêm công ty vào danh sách sử dụng theme này
                selected_theme.write({'company_ids': [(4, company.id)]})
                
                # Luôn sync theme cho công ty hiện tại (kể cả khi theme đã active từ trước)
                # Quan trọng: Truyền limit_companies để chỉ áp dụng cho công ty này, không ghi đè công ty khác
                selected_theme._sync_theme_to_company(limit_companies=company)
                _logger.info(f"[{company.name}] Applied Theme: {selected_theme.name}")
            
            # 2. Xử lý Particle Effects 
            self._sync_particles_to_companies(target_companies=companies_to_process)
            
    
    
    def _sync_particles_to_companies(self, target_companies=None):
        """Sync tất cả particles được bật đến companies"""
        self.ensure_one()
        import logging
        _logger = logging.getLogger(__name__)
        
        # Lấy danh sách particles được bật
        enabled_particles = self.particle_ids.filtered(lambda p: p.is_enabled and p.particle_id.active)
        particle_ids_to_sync = enabled_particles.mapped('particle_id').ids
        
        companies_to_process = target_companies if target_companies else self.company_ids
        for company in companies_to_process:
            company.sudo().write({
                'particle_ids': [(6, 0, particle_ids_to_sync)]
            })
            if particle_ids_to_sync:
                _logger.info(f"[{company.name}] Synced {len(particle_ids_to_sync)} particle(s): {', '.join(enabled_particles.mapped('particle_id.name'))}")
            else:
                _logger.info(f"[{company.name}] No particles enabled")
    
    @api.model
    def _cron_auto_activate_season(self):
        """Cron job tự động kích hoạt season theo ngày"""
        import logging
        _logger = logging.getLogger(__name__)
        _logger.info("Starting automatic season activation cron job...")
        
        today = fields.Date.today()
        companies = self.env['res.company'].search([])
        
        for company in companies:
            # Tìm season đang active cho company này
            active_season = self.search([
                ('company_ids', 'in', company.id),
                ('active', '=', True),
                ('start_date', '<=', today),
                ('end_date', '>=', today)
            ], limit=1, order='start_date desc, id desc')
            
            # Nếu season tìm được không có theme nào active -> Coi như không có season để fallback về base theme
            if active_season and not active_season.theme_ids.filtered('active'):
                _logger.info(f"[{company.name}] Season '{active_season.name}' valid but no active themes. Skipping.")
                active_season = None
            
            # ---  Tắt các season không còn hợp lệ ---
            # Tìm các season đang active cho công ty này nhưng KHÔNG PHẢI là active_season vừa tìm được
            domain_off = [
                ('company_ids', 'in', company.id),
                ('is_active', '=', True)
            ]
            if active_season:
                domain_off.append(('id', '!=', active_season.id))
            
            seasons_to_off = self.search(domain_off)
            if seasons_to_off:
                _logger.info(f"[{company.name}] Disabling old/conflicting seasons: {seasons_to_off.mapped('name')}")
                #  Không tắt season global (vì có thể cty khác đang dùng), chỉ gỡ company khỏi theme của season đó
                for s in seasons_to_off:
                    # Tìm theme của season này đang active cho company
                    themes_in_season = s.theme_ids.filtered(lambda t: t.is_active and company in t.company_ids)
                    if themes_in_season:
                        themes_in_season.write({'company_ids': [(3, company.id)]})
            # --------------------------------------------------
            
            if active_season:
                _logger.info(f"[{company.name}] Found season: {active_season.name}")
                # Đánh dấu season đang active
                if not active_season.is_active:
                    active_season.write({'is_active': True})
                active_season._activate_season_for_companies(target_companies=company)
            else:
                # Fallback: Kích hoạt base theme của company
                base_theme = company.base_theme_id
                
                if base_theme and base_theme.active:
                    _logger.info(f"[{company.name}] Fallback to Base Theme: {base_theme.name}")
                    
                    # Tắt theme cũ
                    old_themes = self.env['theme.config'].search([
                        ('is_active', '=', True),
                        ('company_ids', 'in', company.id),
                        ('id', '!=', base_theme.id)
                    ])
                    if old_themes:
                        old_themes.write({'company_ids': [(3, company.id)]})
                    
                    # Bật base theme
                    if not base_theme.is_active:
                        base_theme.with_context(skip_update_background=True).write({'is_active': True})
                    
                    # Đảm bảo base theme có công ty này trong danh sách
                    base_theme.write({'company_ids': [(4, company.id)]})
                    
                    base_theme._sync_theme_to_company(limit_companies=company)
                    
                    # Clear particles
                    company.sudo().write({'particle_ids': [(5, 0, 0)]})
                else:
                    _logger.warning(f"[{company.name}] No season or base theme found!")

    def unlink(self):
        for record in self:
            if record.is_active:
                # Clear theme và particles
                record.write({'is_active': False})
        return super().unlink()



    
