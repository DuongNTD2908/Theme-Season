# -*- coding: utf-8 -*-
import base64
import logging
import re
import os
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

# Import CSS sanitization utility
try:
    from ..utils.css_sanitizer import sanitize_css, minify_css
except ImportError:
    # Fallback if utils not yet loaded
    sanitize_css = lambda x, **kwargs: x
    minify_css = lambda x: x

_logger = logging.getLogger(__name__)

# --- UPDATE: Default colors with 0.4 opacity (40%) ---
DEFAULT_COLORS = {
    'navbar_start': 'var(--theme-navbar-start)',
    'navbar_end': 'var(--theme-navbar-end)',
    'sidebar_start': 'var(--theme-sidebar-start)',
    'sidebar_end': 'var(--theme-sidebar-end)',
    'btn_text': 'var(--theme-btn-text)',
    'btn_bg': 'var(--theme-btn-bg)',
    'btn_hover_text': 'var(--theme-btn-hover-color)',
    'btn_hover_bg': 'var(--theme-btn-hover-bg)',
    # Màu mặc định cho Search & Button (Trắng mờ 40%)
    'rearrange_text': '#ffffff',
    'rearrange_bg': 'rgba(255, 255, 255, 0.4)', 
    'search_text': '#ffffff',
    'search_bg': 'rgba(255, 255, 255, 0.4)',
    'search_placeholder': 'rgba(255, 255, 255, 0.7)',
    'menu_text': '#ffffff',
    'sidebar_text': '#ffffff',
}

# --- SEASONAL COLOR TEMPLATES ---
SEASONAL_TEMPLATES = {
    'spring': {
        'name': 'Spring (Fresh Mint & Sakura)',
        'navbar_start': '#84fab0',
        'navbar_end': '#8fd3f4',
        'menu_text': '#2c3e50',
        'sidebar_start': '#a18cd1',
        'sidebar_end': '#fbc2eb',
        'sidebar_text': '#ffffff',
        'btn_text': '#2c3e50',
        'btn_bg': '#84fab0',
        'btn_hover_text': '#ffffff',
        'btn_hover_bg': '#8fd3f4',
        'rearrange_text': "#ffffff",
        'rearrange_bg': 'rgba(132, 250, 176, 0.5)',
        'search_text': "#ffffff",
        'search_bg': 'rgba(255, 255, 255, 0.4)',
        'search_placeholder': 'rgba(44, 62, 80, 0.6)',
    },
    'summer': {
        'name': 'Summer (Ocean Blue & Sunset)',
        'navbar_start': '#00c6ff',
        'navbar_end': '#0072ff',
        'menu_text': '#ffffff',
        'sidebar_start': '#fce38a',
        'sidebar_end': '#f38181',
        'sidebar_text': '#2c3e50',
        'btn_text': '#ffffff',
        'btn_bg': '#0072ff',
        'btn_hover_text': '#ffffff',
        'btn_hover_bg': '#00c6ff',
        'rearrange_text': '#ffffff',
        'rearrange_bg': 'rgba(0, 198, 255, 0.5)',
        'search_text': '#ffffff',
        'search_bg': 'rgba(255, 255, 255, 0.2)',
        'search_placeholder': 'rgba(255, 255, 255, 0.7)',
    },
    'autumn': {
        'name': 'Autumn (Red Maple & Warmth)',
        'navbar_start': '#f857a6',
        'navbar_end': '#ff5858',
        'menu_text': '#ffffff',
        'sidebar_start': '#da4453',
        'sidebar_end': '#89216b',
        'sidebar_text': '#ffffff',
        'btn_text': '#ffffff',
        'btn_bg': '#ff5858',
        'btn_hover_text': '#ffffff',
        'btn_hover_bg': '#f857a6',
        'rearrange_text': '#ffffff',
        'rearrange_bg': 'rgba(255, 88, 88, 0.5)',
        'search_text': '#ffffff',
        'search_bg': 'rgba(255, 255, 255, 0.2)',
        'search_placeholder': 'rgba(255, 255, 255, 0.7)',
    },
    'winter': {
        'name': 'Winter (Frozen Ice & Night)',
        'navbar_start': '#a1c4fd',
        'navbar_end': '#c2e9fb',
        'menu_text': '#2c3e50',
        'sidebar_start': '#2980b9',
        'sidebar_end': '#2c3e50',
        'sidebar_text': '#ffffff',
        'btn_text': '#ffffff',
        'btn_bg': '#2980b9',
        'btn_hover_text': '#ffffff',
        'btn_hover_bg': '#6dd5fa',
        'rearrange_text': "#ffffff",
        'rearrange_bg': 'rgba(161, 196, 253, 0.5)',
        'search_text': "#ffffff",
        'search_bg': 'rgba(255, 255, 255, 0.4)',
        'search_placeholder': 'rgba(44, 62, 80, 0.7)',
    },
}

class ThemeConfig(models.Model):
    _name = 'theme.config'
    _description = 'Theme Configuration'
    _order = 'priority desc, id desc'
    _check_company_auto = True

    # --- Basic fields ---
    name = fields.Char(string='Theme Name', required=True)
    season_ids = fields.Many2many('theme.season', 'theme_season_rel', 'theme_id', 'season_id', string='Seasons', ondelete='cascade')
    is_base_theme = fields.Boolean(string='Base Theme', compute='_compute_is_base_theme', store=True, readonly=True)
    is_active = fields.Boolean(string='Is Active', default=False)
    active = fields.Boolean(string='Active', default=False)
    priority = fields.Integer(string='Priority', default=0)
    
    can_edit_active = fields.Boolean(
        string="Can Edit Active",
        compute='_compute_can_edit_active'
    )
    
    company_ids = fields.Many2many(
        'res.company',
        'theme_config_company_rel',
        'theme_id',
        'company_id',
        string='Companies',
        store=True,
        help='Companies (from seasons)'
    )
    
    # --- Fields hệ thống (CSS Content now editable) ---
    css_content = fields.Text(
        string='CSS Content', 
        compute='_compute_css_content', 
        store=True, 
        readonly=False,
        help='CSS content generated from color configuration. Can be edited directly.'
    )
    background_image = fields.Binary(string='Background Image')
    
    # --- CSS Editor Mode (like add_customize) ---
    css_editor_mode = fields.Selection([
        ('collapsed', 'Collapsed'),
        ('view', 'View'),
        ('edit', 'Edit')
    ], string='CSS Mode', default='collapsed')
    
    # --- CSS Template Selection ---
    css_template = fields.Selection([
        ('spring', 'Spring (Fresh Mint & Sakura)'),
        ('summer', 'Summer (Ocean Blue & Sunset)'),
        ('autumn', 'Autumn (Red Maple & Warmth)'),
        ('winter', 'Winter (Frozen Ice & Night)'),
    ], string='Seasonal Color Template', help='Select a seasonal color template to load quickly')
    # --- Color fields ---
    navbar_color_start = fields.Char(string='Navbar Color (Start)', default=DEFAULT_COLORS['navbar_start'])
    navbar_color_end = fields.Char(string='Navbar Color (End)', default=DEFAULT_COLORS['navbar_end'])
    menu_text_color = fields.Char(string='Menu Text Color', default=DEFAULT_COLORS['menu_text'])
    sidebar_color_start = fields.Char(string='Sidebar Color (Start)', default=DEFAULT_COLORS['sidebar_start'])
    sidebar_color_end = fields.Char(string='Sidebar Color (End)', default=DEFAULT_COLORS['sidebar_end'])
    sidebar_text_color = fields.Char(string='Sidebar Text Color', default=DEFAULT_COLORS['sidebar_text'])
    
    btn_primary_text = fields.Char(string='Button Text', default=DEFAULT_COLORS['btn_text'])
    btn_primary_bg = fields.Char(string='Button Bg', default=DEFAULT_COLORS['btn_bg'])
    btn_primary_hover_text = fields.Char(string='Button Hover Text', default=DEFAULT_COLORS['btn_hover_text'])
    btn_primary_hover_bg = fields.Char(string='Button Hover Bg', default=DEFAULT_COLORS['btn_hover_bg'])

    # --- New fields (Input & Button) ---
    rearrange_btn_text = fields.Char(string='Rearrange Button Text Color', default=DEFAULT_COLORS['rearrange_text'])
    rearrange_btn_bg = fields.Char(string='Rearrange Button Background Color', default=DEFAULT_COLORS['rearrange_bg'])
    
    search_input_text = fields.Char(string='Search Input Text Color', default=DEFAULT_COLORS['search_text'])
    search_input_bg = fields.Char(string='Search Input Background Color', default=DEFAULT_COLORS['search_bg'])
    search_input_placeholder = fields.Char(string='Search Input Placeholder Color', default=DEFAULT_COLORS['search_placeholder'])

    # ========== CSS EDITOR MODE ACTIONS ==========
    def action_set_css_mode_view(self):
        """Chuyển sang chế độ xem CSS"""
        self.css_editor_mode = 'view'
        
    def action_set_css_mode_edit(self):
        """Chuyển sang chế độ chỉnh sửa CSS"""
        self.css_editor_mode = 'edit'
        
    def action_set_css_mode_collapsed(self):
        """Thu gọn CSS"""
        self.css_editor_mode = 'collapsed'
        
    def action_save_css_content(self):
        """Lưu CSS và đóng editor, đồng thời parse màu từ CSS về fields"""
        self.ensure_one()
        # Parse CSS content để update color fields
        self._parse_css_to_color_fields()
        self.css_editor_mode = 'collapsed'
        
    def action_regenerate_css(self):
        """Tái tạo CSS từ các color fields hiện tại"""
        self.ensure_one()
        self.css_content = self._compile_full_css()

    # ========== TEMPLATE LOADING ==========
    def action_load_template(self):
        """Load màu từ seasonal template đã chọn"""
        self.ensure_one()
        
        if not self.css_template:
            raise UserError(_("Please select a template first!"))
        
        template = SEASONAL_TEMPLATES.get(self.css_template)
        if not template:
            raise UserError(_("Invalid template!"))
        
        # Update all color fields from template
        self.write({
            'navbar_color_start': template['navbar_start'],
            'navbar_color_end': template['navbar_end'],
            'menu_text_color': template.get('menu_text', '#ffffff'),
            'sidebar_color_start': template['sidebar_start'],
            'sidebar_color_end': template['sidebar_end'],
            'sidebar_text_color': template.get('sidebar_text', '#ffffff'),
            'btn_primary_text': template['btn_text'],
            'btn_primary_bg': template['btn_bg'],
            'btn_primary_hover_text': template['btn_hover_text'],
            'btn_primary_hover_bg': template['btn_hover_bg'],
            'rearrange_btn_text': template['rearrange_text'],
            'rearrange_btn_bg': template['rearrange_bg'],
            'search_input_text': template['search_text'],
            'search_input_bg': template['search_bg'],
            'search_input_placeholder': template['search_placeholder'],
        })
        
        _logger.info(f"Loaded template '{self.css_template}' for theme '{self.name}'")
        
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    @api.depends_context('uid')
    def _compute_can_edit_active(self):
        """Check if the current user can edit the active field."""
        # Only Designer Manager (and Admin via implied groups) can toggle the 'active' field.
        user_can_edit = self.env.user.has_group('backend_launcher.group_theme_season_designer_manager')
        for rec in self:
            rec.can_edit_active = user_can_edit

    def _compute_is_base_theme(self):
        """Check whether this theme is set as a base theme for any company"""
        for record in self:
            # Tìm xem có company nào đang chọn theme này làm base theme không
            is_base = self.env['res.company'].search_count([
                ('base_theme_id', '=', record.id)
            ]) > 0
            record.is_base_theme = is_base


    @api.constrains('is_base_theme', 'season_ids')
    def _check_base_theme_logic(self):
        for record in self.sudo():
            if record.is_base_theme and record.season_ids:
                raise ValidationError(_('A base theme cannot belong to a specific season!'))

    # --- Compute CSS (REFACTORED: Only add CSS when color differs from default) ---
    @api.depends('navbar_color_start', 'navbar_color_end', 'menu_text_color',
                 'sidebar_color_start', 'sidebar_color_end', 'sidebar_text_color',
                 'btn_primary_text', 'btn_primary_bg', 
                 'btn_primary_hover_text', 'btn_primary_hover_bg',
                 'rearrange_btn_text', 'rearrange_btn_bg',
                 'search_input_text', 'search_input_bg', 'search_input_placeholder')
    def _compute_css_content(self):
        for rec in self:
            rec.css_content = rec._compile_full_css()

    def _is_color_customized(self, field_value, default_key):
        """Check if a color field has been customized (different from default)"""
        if not field_value:
            return False
        default_value = DEFAULT_COLORS.get(default_key, '')
        return field_value != default_value

    def _compile_full_css(self):
        """Compile CSS only for customized color fields (not default values)"""
        self.ensure_one()
        css_parts = []
        
        # NAVBAR - Only add if customized
        navbar_customized = (
            self._is_color_customized(self.navbar_color_start, 'navbar_start') or
            self._is_color_customized(self.navbar_color_end, 'navbar_end')
        )
        if navbar_customized and self.navbar_color_start and self.navbar_color_end:
            css_parts.append(f"/* === NAVBAR === */\n.o_main_navbar {{ background: linear-gradient(135deg, {self.navbar_color_start} 0%, {self.navbar_color_end} 100%) !important; border-bottom: none !important; }}")
        
        # MENU TEXT COLOR - Only add if customized
        menu_text_customized = self._is_color_customized(self.menu_text_color, 'menu_text')
        if menu_text_customized and self.menu_text_color:
            css_parts.append(f"""/* === MENU TEXT === */
.o_main_navbar .o_menu_brand,
.o_main_navbar .o_menu_sections .o_nav_entry,
.o_main_navbar .o_menu_sections .dropdown-toggle,
.o_main_navbar .o_menu_systray .dropdown-toggle,
.o_main_navbar .o_user_menu .dropdown-toggle span,
.o_main_navbar .fa,
.o_main_navbar .oi {{
    color: {self.menu_text_color} !important;
}}""")
        
        # SIDEBAR - Only add if customized
        sidebar_customized = (
            self._is_color_customized(self.sidebar_color_start, 'sidebar_start') or
            self._is_color_customized(self.sidebar_color_end, 'sidebar_end')
        )
        if sidebar_customized and self.sidebar_color_start and self.sidebar_color_end:
            css_parts.append(f"/* === SIDEBAR === */\n.mk_sidebar {{ background: linear-gradient(180deg, {self.sidebar_color_start} 0%, {self.sidebar_color_end} 100%) !important; }}")
        
        # SIDEBAR TEXT COLOR - Only add if customized
        sidebar_text_customized = self._is_color_customized(self.sidebar_text_color, 'sidebar_text')
        if sidebar_text_customized and self.sidebar_text_color:
            css_parts.append(f"""/* === SIDEBAR TEXT === */
.mk_sidebar_app_name,
.mk_sidebar_title {{
    color: {self.sidebar_text_color} !important;
}}""")
        
        # BUTTON PRIMARY - Only add if customized
        btn_customized = (
            self._is_color_customized(self.btn_primary_text, 'btn_text') or
            self._is_color_customized(self.btn_primary_bg, 'btn_bg')
        )
        if btn_customized and self.btn_primary_text and self.btn_primary_bg:
            css_parts.append(f"/* === BUTTON PRIMARY === */\n.btn-primary {{ --btn-color: {self.btn_primary_text} !important; --btn-bg: {self.btn_primary_bg} !important; }}\n.o_form_button_create {{ --btn-color: {self.btn_primary_text} !important; --btn-bg: {self.btn_primary_bg} !important; }}")
        
        # BUTTON HOVER - Only add if customized
        btn_hover_customized = (
            self._is_color_customized(self.btn_primary_hover_text, 'btn_hover_text') or
            self._is_color_customized(self.btn_primary_hover_bg, 'btn_hover_bg')
        )
        if btn_hover_customized and self.btn_primary_hover_text and self.btn_primary_hover_bg:
            css_parts.append(f"/* === BUTTON HOVER === */\n.btn-primary:hover {{ --btn-hover-color: {self.btn_primary_hover_text} !important; --btn-hover-bg: {self.btn_primary_hover_bg} !important; }}\n.o_form_button_create:hover {{ --btn-hover-color: {self.btn_primary_hover_text} !important; --btn-hover-bg: {self.btn_primary_hover_bg} !important; }}")

        # REARRANGE BUTTON - Always add to ensure config controls it
        r_txt = self.rearrange_btn_text or DEFAULT_COLORS['rearrange_text']
        r_bg = self.rearrange_btn_bg or DEFAULT_COLORS['rearrange_bg']
        r_border = f"{r_txt}40" if r_txt.startswith('#') and len(r_txt) == 7 else r_txt
        css_parts.append(f"""/* === REARRANGE BUTTON === */
button.mk_rearrange_btn {{
    color: {r_txt} !important;
    background: {r_bg} !important;
    border: 1px solid {r_border} !important;
    box-shadow: none !important;
}}
button.mk_rearrange_btn i {{ color: {r_txt} !important; }}
button.mk_rearrange_btn:hover {{ opacity: 0.8 !important; }}""")

        # SEARCH INPUT - Always add
        s_txt = self.search_input_text or DEFAULT_COLORS['search_text']
        s_bg = self.search_input_bg or DEFAULT_COLORS['search_bg']
        s_ph = self.search_input_placeholder or DEFAULT_COLORS['search_placeholder']
        s_border = f"{s_txt}40" if s_txt.startswith('#') and len(s_txt) == 7 else s_txt
        css_parts.append(f"""/* === SEARCH INPUT === */
input.mk_apps_search_input {{
    color: {s_txt} !important;
    background: {s_bg} !important;
    border: 1px solid {s_border} !important;
}}
.mk_search_icon, .mk_search_clear {{ color: {s_txt} !important; }}
input.mk_apps_search_input::placeholder {{ color: {s_ph} !important; opacity: 1 !important; }}
input.mk_apps_search_input::-webkit-input-placeholder {{ color: {s_ph} !important; }}
input.mk_apps_search_input::-moz-placeholder {{ color: {s_ph} !important; opacity: 1 !important; }}""")
        
        return "\n\n".join(css_parts)

    def _parse_css_to_color_fields(self):
        """Parse CSS content and update color fields accordingly"""
        self.ensure_one()
        if not self.css_content:
            return
        
        css = self.css_content
        updates = {}
        
        # Parse NAVBAR gradient
        navbar_match = re.search(
            r'\.o_main_navbar\s*\{[^}]*background:\s*linear-gradient\s*\(\s*135deg\s*,\s*([^0-9]+?)\s*0%\s*,\s*([^0-9]+?)\s*100%\s*\)',
            css, re.IGNORECASE | re.DOTALL
        )
        if navbar_match:
            updates['navbar_color_start'] = navbar_match.group(1).strip()
            updates['navbar_color_end'] = navbar_match.group(2).strip()
        
        # Parse SIDEBAR gradient  
        sidebar_match = re.search(
            r'\.mk_sidebar\s*\{[^}]*background:\s*linear-gradient\s*\(\s*180deg\s*,\s*([^0-9]+?)\s*0%\s*,\s*([^0-9]+?)\s*100%\s*\)',
            css, re.IGNORECASE | re.DOTALL
        )
        if sidebar_match:
            updates['sidebar_color_start'] = sidebar_match.group(1).strip()
            updates['sidebar_color_end'] = sidebar_match.group(2).strip()
            
        # Parse BUTTON PRIMARY colors
        btn_match = re.search(
            r'\.btn-primary\s*\{[^}]*--btn-color:\s*([^!;]+?)\s*!important[^}]*--btn-bg:\s*([^!;]+?)\s*!important',
            css, re.IGNORECASE | re.DOTALL
        )
        if btn_match:
            updates['btn_primary_text'] = btn_match.group(1).strip()
            updates['btn_primary_bg'] = btn_match.group(2).strip()
            
        # Parse BUTTON HOVER colors
        btn_hover_match = re.search(
            r'\.btn-primary:hover\s*\{[^}]*--btn-hover-color:\s*([^!;]+?)\s*!important[^}]*--btn-hover-bg:\s*([^!;]+?)\s*!important',
            css, re.IGNORECASE | re.DOTALL
        )
        if btn_hover_match:
            updates['btn_primary_hover_text'] = btn_hover_match.group(1).strip()
            updates['btn_primary_hover_bg'] = btn_hover_match.group(2).strip()
            
        # Parse REARRANGE BUTTON colors
        rearrange_match = re.search(
            r'button\.mk_rearrange_btn\s*\{[^}]*color:\s*([^!;]+?)\s*!important[^}]*background:\s*([^!;]+?)\s*!important',
            css, re.IGNORECASE | re.DOTALL
        )
        if rearrange_match:
            updates['rearrange_btn_text'] = rearrange_match.group(1).strip()
            updates['rearrange_btn_bg'] = rearrange_match.group(2).strip()
            
        # Parse SEARCH INPUT colors
        search_match = re.search(
            r'input\.mk_apps_search_input\s*\{[^}]*color:\s*([^!;]+?)\s*!important[^}]*background:\s*([^!;]+?)\s*!important',
            css, re.IGNORECASE | re.DOTALL
        )
        if search_match:
            updates['search_input_text'] = search_match.group(1).strip()
            updates['search_input_bg'] = search_match.group(2).strip()
            
        # Parse SEARCH PLACEHOLDER color
        placeholder_match = re.search(
            r'input\.mk_apps_search_input::placeholder\s*\{[^}]*color:\s*([^!;]+?)\s*!important',
            css, re.IGNORECASE | re.DOTALL
        )
        if placeholder_match:
            updates['search_input_placeholder'] = placeholder_match.group(1).strip()
        
        # Apply updates without triggering compute (to avoid infinite loop)
        if updates:
            _logger.info(f"Parsed colors from CSS for theme '{self.name}': {updates}")
            self.with_context(skip_css_compute=True).write(updates)

    # --- Override Create/Write & Sync ---
    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            if rec.is_active:
                rec._sync_theme_to_company()
        return records

    def write(self, vals):
        # Block Designer from changing is_active status
        if 'is_active' in vals and self.env.user.has_group('backend_launcher.group_theme_season_designer') and not self.env.user.has_group('backend_launcher.group_theme_season_designer_manager'):
            raise UserError(_("You do not have permission to change the 'Is Active' status. Please contact the Designer Manager."))

        # CSS Sanitization - validate CSS content before saving
        if 'css_content' in vals and vals['css_content']:
            try:
                vals['css_content'] = sanitize_css(vals['css_content'], strict=True)
            except ValidationError as e:
                _logger.warning(f"CSS Sanitization blocked content for theme: {e}")
                raise

        self._check_permission_on_write(vals)
        
        # 1. Store old values for audit log
        old_values = {}
        for rec in self:
            if 'is_active' in vals:
                old_values[rec.id] = {'is_active': rec.is_active, 'name': rec.name}
        
        # 2. Lưu danh sách company trước khi thay đổi để so sánh
        companies_before = {}
        if 'company_ids' in vals:
            for rec in self:
                companies_before[rec.id] = rec.company_ids

        res = super().write(vals)

        # 3. Audit logging for is_active changes
        if 'is_active' in vals:
            AuditLog = self.env['theme.audit.log']
            for rec in self:
                old_val = old_values.get(rec.id, {})
                if old_val.get('is_active') != rec.is_active:
                    action = 'theme_activate' if rec.is_active else 'theme_deactivate'
                    AuditLog.log_action(
                        action=action,
                        resource_model='theme.config',
                        resource_id=rec.id,
                        resource_name=rec.name,
                        old_value=old_val.get('is_active'),
                        new_value=rec.is_active,
                    )

        # 4. Xử lý logic sau khi thay đổi company_ids
        if 'company_ids' in vals:
            for rec in self:
                # Tìm các company vừa bị gỡ bỏ
                pre_companies = companies_before.get(rec.id, self.env['res.company'])
                removed_companies = pre_companies - rec.company_ids
                
                if removed_companies:
                    # Xóa background/css của các company bị gỡ
                    removed_companies.sudo().write({
                        'background_image': False,
                        'css_content': '',
                    })
                    _logger.info(f"Theme '{rec.name}': Cleared data from companies: {removed_companies.mapped('name')}")

                # Cơ chế tự động tắt theme nếu không còn công ty nào sử dụng
                if rec.is_active and not rec.company_ids:
                    rec.write({'is_active': False})

        if not self.env.context.get('skip_update_background'):
            self._handle_sync_on_write(vals)
        return res

    def _sync_theme_to_company(self, limit_companies=None):
        self.ensure_one()
        # Nếu có limit_companies, chỉ sync cho các công ty đó. Nếu không, sync cho tất cả company_ids của theme
        targets = limit_companies if limit_companies else self.company_ids
        if targets:
            for company in targets:
                company.sudo().write({
                    'background_image': self.background_image,
                    'css_content': self.css_content,
                })
                _logger.info(f"Synchronized Theme '{self.name}' to Company '{company.name}'")
            return True
        return False

    def _check_permission_on_write(self, vals):
        if ('active' in vals or 'is_active' in vals) and not self.env.is_superuser():
            for rec in self:
                for company in rec.company_ids:
                    if company != self.env.company and not self.env.user.has_group('backend_launcher.group_theme_season_admin'):
                        raise UserError(_("You do not have permission to change the theme for company '%s'.") % company.name)

    def _handle_sync_on_write(self, vals):
        trigger_fields = [
            'is_active', 'background_image', 'css_content',
            'navbar_color_start', 'navbar_color_end', 'menu_text_color',
            'sidebar_color_start', 'sidebar_color_end', 'sidebar_text_color',
            'btn_primary_text', 'btn_primary_bg', 'btn_primary_hover_text', 'btn_primary_hover_bg',
            'rearrange_btn_text', 'rearrange_btn_bg', 'search_input_text', 'search_input_bg', 'search_input_placeholder'
        ]
        if not any(f in vals for f in trigger_fields):
            return
        for rec in self:
            if rec.is_active:
                rec._sync_theme_to_company()
            elif 'is_active' in vals and not vals['is_active']:
                rec._clear_company_theme()

    def _clear_company_theme(self):
        self.ensure_one()
        if self.company_ids:
            for company in self.company_ids:
                company.sudo().write({
                    'background_image': False,
                    'css_content': '',
                })

    # --- API (Giữ lại để tương thích) ---
    @api.model
    def get_active_theme_css(self):
        theme = self.search([
            ('is_active', '=', True),
            ('company_ids', 'in', self.env.company.id)
        ], limit=1)
        return theme.css_content or ""

    # ========== RESET COLOR ACTIONS (Now removes CSS section) ==========
    def action_reset_navbar_colors(self):
        """Reset navbar colors to default - removes CSS section"""
        self.write({
            'navbar_color_start': DEFAULT_COLORS['navbar_start'], 
            'navbar_color_end': DEFAULT_COLORS['navbar_end'],
            'menu_text_color': DEFAULT_COLORS['menu_text']
        })
    
    def action_reset_menu_text_color(self):
        """Reset menu text color to default"""
        self.write({
            'menu_text_color': DEFAULT_COLORS['menu_text']
        })
        
    def action_reset_sidebar_colors(self):
        """Reset sidebar colors to default - removes CSS section"""
        self.write({
            'sidebar_color_start': DEFAULT_COLORS['sidebar_start'], 
            'sidebar_color_end': DEFAULT_COLORS['sidebar_end']
        })

    def action_reset_sidebar_text_color(self):
        self.write({
            'sidebar_text_color': DEFAULT_COLORS['sidebar_text']
        })

    def action_reset_button_colors(self):
        """Reset button colors to default - removes CSS section"""
        self.write({
            'btn_primary_text': DEFAULT_COLORS['btn_text'], 
            'btn_primary_bg': DEFAULT_COLORS['btn_bg']
        })
        
    def action_reset_button_hover_colors(self):
        """Reset button hover colors to default - removes CSS section"""
        self.write({
            'btn_primary_hover_text': DEFAULT_COLORS['btn_hover_text'], 
            'btn_primary_hover_bg': DEFAULT_COLORS['btn_hover_bg']
        })

    def action_reset_rearrange_colors(self):
        """Reset rearrange button colors to default - removes CSS section"""
        self.write({
            'rearrange_btn_text': DEFAULT_COLORS['rearrange_text'], 
            'rearrange_btn_bg': DEFAULT_COLORS['rearrange_bg']
        })
        
    def action_reset_search_colors(self):
        """Reset search input colors to default - removes CSS section"""
        self.write({
            'search_input_text': DEFAULT_COLORS['search_text'], 
            'search_input_bg': DEFAULT_COLORS['search_bg'],
            'search_input_placeholder': DEFAULT_COLORS['search_placeholder']
        })
    
    def action_reset_all_colors(self):
        """Reset ALL colors to defaults"""
        self.write({
            'navbar_color_start': DEFAULT_COLORS['navbar_start'], 
            'navbar_color_end': DEFAULT_COLORS['navbar_end'],
            'menu_text_color': DEFAULT_COLORS['menu_text'],
            'sidebar_color_start': DEFAULT_COLORS['sidebar_start'], 
            'sidebar_color_end': DEFAULT_COLORS['sidebar_end'],
            'sidebar_text_color': DEFAULT_COLORS['sidebar_text'],
            'btn_primary_text': DEFAULT_COLORS['btn_text'], 
            'btn_primary_bg': DEFAULT_COLORS['btn_bg'],
            'btn_primary_hover_text': DEFAULT_COLORS['btn_hover_text'], 
            'btn_primary_hover_bg': DEFAULT_COLORS['btn_hover_bg'],
            'rearrange_btn_text': DEFAULT_COLORS['rearrange_text'], 
            'rearrange_btn_bg': DEFAULT_COLORS['rearrange_bg'],
            'search_input_text': DEFAULT_COLORS['search_text'], 
            'search_input_bg': DEFAULT_COLORS['search_bg'],
            'search_input_placeholder': DEFAULT_COLORS['search_placeholder'],
        })
    
    # --- Actions Active/Inactive ---
    def action_activate_theme(self):
        """Activate theme and deactivate previous themes for the company"""
        self.ensure_one()
        if not self.active:
            raise UserError(_("Cannot activate a theme that is deactivated!"))
        
        old_themes = self.search([
            ('is_active', '=', True),
            ('company_ids', 'in', self.company_ids.ids),
            ('id', '!=', self.id)
        ])
        if old_themes:
            # Logic trong hàm write sẽ tự động xóa background của theme cũ
            old_themes.write({'is_active': False})
        
        # Kích hoạt theme mới
        self.with_context(skip_update_background=True).write({'is_active': True})
        
        # Update background
        self._sync_theme_to_company()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def action_deactivate_theme(self):
        """Deactivate the current theme"""
        self.ensure_one()
        if not self.is_active:
            raise UserError(_("This theme is not active!"))
        
        self.write({'is_active': False})

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def unlink(self):
        for record in self:
            if record.is_active:
                # Clear khỏi companies trước khi xóa
                record._clear_company_theme()
            # Nếu là base theme, warning hoặc prevent deletion
            if record.is_base_theme:
                raise UserError(_("Cannot delete a theme that is set as base theme for a company!"))
        return super().unlink()