# -*- coding: utf-8 -*-
import base64
import logging
import re
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError

# Import CSS sanitization utility from backend_launcher
try:
    from odoo.addons.backend_launcher.utils.css_sanitizer import sanitize_css, minify_css
except ImportError:
    # Fallback if backend_launcher not installed or utils not yet loaded
    sanitize_css = lambda x, **kwargs: x
    minify_css = lambda x: x

_logger = logging.getLogger(__name__)

class AddCustomize(models.Model):
    _name = 'add.customize'
    _rec_name = 'title'
    _description = 'Customizations (SCSS/CSS/XML)'
    _order = 'id desc'
    _check_company_auto = True

    title = fields.Char(string='Title', required=True)
    slot_count = fields.Integer(string='Slot Count', default=6, help='Number of slots used in the navbar hex grid')
    layout_css_content = fields.Text(string='CSS Content', compute='_compute_layout_css_content', store=True, readonly=False)
    layout_file_scss = fields.Binary(string='File SCSS')
    layout_filename_scss = fields.Char(string='SCSS File Name')
    title_color = fields.Char(string='Title Color', default='#FFFFFF', help="Hex Color (Ex: #ffffff)")
    show_title = fields.Boolean(string='Show Title', default=True)
    
    is_active = fields.Boolean(string='Active', default=False)
    
    can_edit_active = fields.Boolean(compute='_compute_can_edit_active')
    
    css_editor_mode = fields.Selection([
        ('collapsed', 'Collapsed'),
        ('view', 'View'),
        ('edit', 'Edit')
    ], string='CSS Editor Mode', default='collapsed')

    css_template = fields.Selection([
        ('original', 'Original (Blue/Purple)'),
        ('spring', 'Spring (Cherry Blossom)'),
        ('summer', 'Summer (Ocean & Sun)'),
        ('autumn', 'Autumn (Golden Leaves)'),
        ('winter', 'Winter (Ice Blue)'),
    ], string='CSS Template', help='Choose a pre-made CSS template to load')

    company_ids = fields.Many2many(
        'res.company',
        'add_customize_company_rel',      # ← Relation table name
        'layout_id',                      # ← Column for add.customize
        'company_id',                     # ← Column for res.company
        string='Companies',
        help='Companies using this layout. Leave empty to apply to all companies.'
    )

    # ============= COMPUTED FIELD: BASE LAYOUT INDICATOR =============
    is_base_layout = fields.Boolean(
        string='Base Layout',
        compute='_compute_is_base_layout',
        readonly=True,
        help='Is this the base layout for any company'
    )
    def action_set_css_mode_view(self):
        self.css_editor_mode = 'view'

    def action_set_css_mode_edit(self):
        self.css_editor_mode = 'edit'

    def action_set_css_mode_collapsed(self):
        self.css_editor_mode = 'collapsed'

    def action_view_companies(self):
        self.ensure_one()
        return {
            'name': _('Companies using this layout'),
            'type': 'ir.actions.act_window',
            'res_model': 'res.company',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.company_ids.ids)],
            'target': 'current',
        }

    def action_save_css_content(self):
        self.css_editor_mode = 'collapsed'
        
    def action_load_template(self):
        """Load CSS content from selected template"""
        self.ensure_one()
        
        if not self.css_template:
            raise UserError(_("Please select a template first!"))
        
        import os
        
        # Map template names to file names
        template_files = {
            'original': 'grid6.scss',
            'spring': 'grid6_spring.scss',
            'summer': 'grid6_summer.scss',
            'autumn': 'grid6_autumn.scss',
            'winter': 'grid6_winter.scss',
        }
        
        template_file = template_files.get(self.css_template)
        if not template_file:
            raise UserError(_("Invalid template!"))
        
        # Get addon path and build template path
        addon_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        template_path = os.path.join(addon_path, 'data', 'css_templates', template_file)
        template_path = os.path.normpath(template_path)
        
        _logger.info(f"Loading template from: {template_path}")
        
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                css_content = f.read()
            
            # Compile SCSS to CSS if needed
            try:
                import sass
                compiled_css = sass.compile(string=css_content, output_style='expanded')
                self.layout_css_content = f"/* --- LOADED FROM TEMPLATE: {self.css_template.upper()} --- */\n{compiled_css}"
                _logger.info(f"Loaded and compiled template: {template_file}")
            except Exception as compile_error:
                # If compilation fails, just load the raw content
                self.layout_css_content = f"/* --- RAW SCSS FROM TEMPLATE: {self.css_template.upper()} --- */\n{css_content}"
                _logger.warning(f"Could not compile SCSS, loaded raw: {compile_error}")
            
            return {
                'type': 'ir.actions.client',
                'tag': 'reload',
            }
            
        except FileNotFoundError:
            raise UserError(_("Template file not found: %s") % template_file)
        except Exception as e:
            raise UserError(_("Error loading template: %s") % str(e))
        
    def _compute_is_base_layout(self):
        """Kiểm tra xem layout này có phải base layout của công ty nào không"""
        for record in self:
            is_base = self.env['res.company'].sudo().search_count([
                ('base_layout_id', '=', record.id)
            ]) > 0
            record.is_base_layout = is_base

    @api.depends_context('uid')
    def _compute_can_edit_active(self):
        """Kiểm tra quyền Manager để cho phép sửa is_active"""
        is_manager = self.env.user.has_group('add_app_manager.group_add_app_manager_manager')
        for rec in self:
            rec.can_edit_active = is_manager

    @api.depends('layout_file_scss')
    def _compute_layout_css_content(self):
        """
        Biên dịch file SCSS được tải lên thành CSS và lưu vào trường layout_css_content.
        """
        for rec in self:
            rec.layout_css_content = rec._compile_scss_layout()
            
    def _compile_scss_layout(self):
        """
        Helper function to compile SCSS for a single record.
        This contains the core logic for decoding and compiling.
        """
        self.ensure_one()
        # [FIX] Đảm bảo đọc nội dung file thực tế (base64) thay vì chuỗi kích thước (vd: 14.91 Kb)
        # Khi context có bin_size=True, Odoo sẽ trả về kích thước file thay vì nội dung.
        record = self.with_context(bin_size=False)
        if not record.layout_file_scss:
            return ""

        raw_scss = ""
        try:
            # 1. Kiểm tra thư viện sass
            try:
                import sass
            except ImportError:
                raise UserError(_("The 'libsass' library is not installed on the server. Please run: pip install libsass"))

            # 2. Giải mã dữ liệu base64
            file_data = record.layout_file_scss
            if isinstance(file_data, bytes):
                file_data = file_data.decode('utf-8')

            if file_data and ',' in file_data and file_data.startswith('data:'):
                file_data = file_data.split(',')[1]

            # 2. Heuristic: Kiểm tra xem dữ liệu có phải là Raw SCSS không
            # Base64 chỉ chứa: A-Z, a-z, 0-9, +, /, =, -, _ và khoảng trắng.
            # Nếu dữ liệu chứa BẤT KỲ ký tự nào khác (như * { } : ; . # @), thì chắc chắn là Raw Text.
            # Cách này bao quát và chính xác hơn việc tìm ký tự cụ thể.
            if file_data and re.search(r'[^a-zA-Z0-9+/=\-_ \t\n\r]', file_data):
                raw_scss = file_data
            elif file_data:
                # Nếu chỉ chứa ký tự hợp lệ của Base64, tiến hành giải mã
                file_data_clean = file_data.replace('-', '+').replace('_', '/')
                file_data_clean = re.sub(r'[^a-zA-Z0-9+/]', '', file_data_clean)
                
                padding = len(file_data_clean) % 4
                if padding:
                    file_data_clean += '=' * (4 - padding)

                try:
                    decoded_bytes = base64.b64decode(file_data_clean)
                    # Cố gắng decode UTF-8, nếu lỗi thì fallback về raw text
                    raw_scss = decoded_bytes.decode('utf-8')
                except Exception:
                    raw_scss = file_data  # Fallback

            # 3. Biên dịch SCSS
            try:
                compiled_scss = sass.compile(string=raw_scss, output_style='expanded')
                return f"/* --- SCSS FROM FILE START --- */\n{compiled_scss}\n/* --- SCSS FROM FILE END --- */\n"
            except Exception as compile_error:
                error_msg = f"/* [SCSS SYNTAX ERROR]\nDetail: {str(compile_error)}\n*/"
                _logger.error(f"SCSS Syntax Error in layout '{self.title}': {compile_error}")
                return f"{error_msg}\n\n/* --- RAW SCSS FOR DEBUGGING --- */\n{raw_scss}"

        except Exception as e:
            _logger.error(f"System Error processing SCSS for layout '{self.title}': {e}")
            if isinstance(e, UserError):
                raise
            return f"/* [SYSTEM ERROR] {str(e)} */"
        
    def _sync_layout_to_companies(self, limit_companies=None):
        """
        Đồng bộ layout CSS tới các công ty được chỉ định.

        Args:
            limit_companies: recordset of res.company. Nếu None, sync cho tất cả company_ids.
        """
        self.ensure_one()

        # Xác định target companies
        if limit_companies:
            targets = limit_companies
        else:
            targets = self.company_ids

        if not targets:
            return False

        # Sync CSS content
        for company in targets:
            company.sudo().write({
                'layout_css_content': self.layout_css_content or ''
            })
            _logger.info(f"Đã đồng bộ Layout '{self.title}' sang Company '{company.name}'")

        return True

    # ========== CLEAR LAYOUT FROM COMPANIES ==========
    def _clear_layout_from_companies(self):
        """Xóa CSS layout khỏi các công ty trong company_ids"""
        self.ensure_one()
        targets = self.company_ids
        if not targets:
            return False
            
        targets.sudo().write({
            'layout_css_content': ''
        })

        _logger.info(f"Đã clear layout '{self.title}' khỏi companies: {targets.mapped('name')}")

    @api.model_create_multi
    def create(self, vals_list):
        """Override create để handle company_ids và activate logic"""
        is_manager = self.env.user.has_group('add_app_manager.group_add_app_manager_manager')

        for vals in vals_list:
            if not is_manager:
                vals['is_active'] = False

        # Tắt layouts cũ đang active cho các công ty trong vals
        active_indices = [i for i, v in enumerate(vals_list) if v.get('is_active', False)]
        if active_indices:
            # Thu thập tất cả company_ids sẽ bị ảnh hưởng
            affected_company_ids = set()
            for i in active_indices:
                company_ids_commands = vals_list[i].get('company_ids', [])
                for cmd in company_ids_commands:
                    if cmd[0] == 4:  # (4, id)
                        affected_company_ids.add(cmd[1])
                    elif cmd[0] == 6:  # (6, 0, [ids])
                        affected_company_ids.update(cmd[2])

            # Tắt layouts cũ cho các công ty này
            if affected_company_ids:
                old_layouts = self.search([
                    ('is_active', '=', True),
                    ('company_ids', 'in', list(affected_company_ids))
                ])
                if old_layouts:
                    for layout in old_layouts:
                        # Gỡ các công ty bị ảnh hưởng khỏi layout cũ
                        layout.write({
                            'company_ids': [(3, cid) for cid in affected_company_ids if cid in layout.company_ids.ids]
                        })
                        # Nếu không còn company nào, tắt is_active
                        if not layout.company_ids:
                            layout.write({'is_active': False})

        records = super().create(vals_list)

        # Sync layout mới lên companies
        active_layout = records.filtered('is_active')
        if active_layout:
            for layout in active_layout:
                layout._sync_layout_to_companies()

        return records

    def write(self, vals):
        """Override write để handle company changes và activation"""
        # Permission check
        if 'is_active' in vals and not self.env.user.has_group('add_app_manager.group_add_app_manager_manager'):
            del vals['is_active']

        # CSS Sanitization - validate CSS content before saving
        if 'layout_css_content' in vals and vals['layout_css_content']:
            try:
                vals['layout_css_content'] = sanitize_css(vals['layout_css_content'], strict=True)
                _logger.info(f"CSS sanitization passed for layout: {self.title if self else 'new'}")
            except ValidationError as e:
                _logger.warning(f"CSS Sanitization blocked content for layout: {e}")
                raise

        # Audit logging for activation changes (use backend_launcher audit if available)
        old_values = {}
        if 'is_active' in vals:
            try:
                AuditLog = self.env['theme.audit.log']
                for rec in self:
                    old_values[rec.id] = {'is_active': rec.is_active, 'title': rec.title}
            except KeyError:
                # theme.audit.log not available - skip logging
                _logger.debug("Audit log model not available, skipping")

        # Lưu company_ids cũ để so sánh
        companies_before = {}
        if 'company_ids' in vals:
            for rec in self:
                companies_before[rec.id] = rec.company_ids

        # Xử lý activation
        if vals.get('is_active'):
            # Thu thập companies từ vals hoặc từ record hiện tại
            if 'company_ids' in vals:
                # Parse company_ids commands
                affected_companies = set()
                for cmd in vals['company_ids']:
                    if cmd[0] == 4:
                        affected_companies.add(cmd[1])
                    elif cmd[0] == 6:
                        affected_companies.update(cmd[2])
            else:
                affected_companies = set(self.company_ids.ids)

            # Tắt layouts cũ cho các công ty này
            if affected_companies:
                old_layouts = self.search([
                    ('is_active', '=', True),
                    ('company_ids', 'in', list(affected_companies)),
                    ('id', 'not in', self.ids)
                ])
                for layout in old_layouts:
                    companies_to_remove = affected_companies & set(layout.company_ids.ids)
                    if companies_to_remove:
                        layout.write({
                            'company_ids': [(3, cid) for cid in companies_to_remove]
                        })
                        if not layout.company_ids:
                            layout.write({'is_active': False})

        result = super().write(vals)

        # Create audit log entries for activation changes
        if 'is_active' in vals and old_values:
            try:
                AuditLog = self.env['theme.audit.log']
                for rec in self:
                    old_val = old_values.get(rec.id, {})
                    if old_val.get('is_active') != rec.is_active:
                        action = 'layout_activate' if rec.is_active else 'layout_deactivate'
                        AuditLog.log_action(
                            action=action,
                            resource_model='add.customize',
                            resource_id=rec.id,
                            resource_name=rec.title,
                            old_value=old_val.get('is_active'),
                            new_value=rec.is_active,
                        )
            except Exception as e:
                _logger.debug(f"Could not create audit log: {e}")

        # Xử lý sau khi write
        if 'company_ids' in vals:
            for rec in self:
                # Tìm companies bị gỡ bỏ
                pre_companies = companies_before.get(rec.id, self.env['res.company'])
                removed_companies = pre_companies - rec.company_ids

                if removed_companies:
                    # Clear CSS khỏi các công ty bị gỡ
                    removed_companies.sudo().write({
                        'layout_css_content': ''
                    })
                    _logger.info(f"Layout '{rec.title}': Đã clear CSS khỏi companies: {removed_companies.mapped('name')}")

                # Tự động tắt nếu không còn công ty nào
                if rec.is_active and not rec.company_ids:
                    rec.write({'is_active': False})

        # Sync CSS khi cần
        sync_triggers = [
            'layout_file_scss', 'layout_css_content', 'is_active', 'company_ids',
            'title', 'title_color', 'show_title', 'slot_count'
        ]
        if any(key in vals for key in sync_triggers):
            for rec in self:
                if rec.is_active:
                    rec._sync_layout_to_companies()
                elif 'is_active' in vals and not vals['is_active']:
                    # Chỉ xóa CSS khỏi công ty khi layout này bị hủy kích hoạt
                    rec._clear_layout_from_companies()

        # Reorganize slots nếu slot_count thay đổi
        if 'slot_count' in vals:
            for rec in self.filtered('is_active'):
                rec._reorganize_app_slots(vals['slot_count'])

        return result
    
    def action_activate_layout(self):
        """Activate layout for selected companies"""
        self.ensure_one()

        if not self.company_ids:
            raise UserError(_("Please select at least one company to apply this layout!"))

        # Tắt layouts cũ cho các công ty này
        old_layouts = self.search([
            ('is_active', '=', True),
            ('company_ids', 'in', self.company_ids.ids),
            ('id', '!=', self.id)
        ])

        if old_layouts:
            for layout in old_layouts:
                # Gỡ các công ty overlap
                companies_to_remove = self.company_ids & layout.company_ids
                if companies_to_remove:
                    layout.write({
                        'company_ids': [(3, cid) for cid in companies_to_remove.ids]
                    })
                    if not layout.company_ids:
                        layout.write({'is_active': False})

        # Bật layout này
        self.write({'is_active': True})
        self._sync_layout_to_companies()

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_deactivate_layout(self):
        """Tắt layout - clear CSS khỏi companies"""
        self.ensure_one()

        if not self.is_active:
            raise UserError(_("This layout is not activated!"))

        self.write({'is_active': False})
        self._clear_layout_from_companies()

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    def _reorganize_app_slots(self, new_limit):
        """
        Hàm xử lý logic dời app khi giảm slot_count
        """
        self.ensure_one()
        AppManager = self.env['add.app.manager'].sudo()
        
        # Chỉ xử lý các công ty được gán cho layout này
        targets = self.company_ids
        if not targets:
            return

        for company in targets:
            # 1. Lấy tất cả app đang có chỗ ngồi của RIÊNG CÔNG TY NÀY
            all_assigned_apps = AppManager.search([
                ('stt', '>', 0),
                ('company_id', '=', company.id)
            ], order='stt asc, id asc')

            # 2. Phân loại App
            safe_apps = all_assigned_apps.filtered(lambda r: r.stt <= new_limit)
            overflow_apps = all_assigned_apps.filtered(lambda r: r.stt > new_limit)

            if not overflow_apps:
                continue

            # 3. Tìm ghế trống trong vùng an toàn (1 -> new_limit) cho công ty này
            occupied_slots = safe_apps.mapped('stt')
            all_possible_slots = set(range(1, new_limit + 1))
            available_slots = sorted(list(all_possible_slots - set(occupied_slots)))

            # 4. Di dời App
            for app in overflow_apps:
                if available_slots:
                    # Nếu còn ghế trống, lấy ghế đầu tiên (nhỏ nhất)
                    new_slot = available_slots.pop(0)
                    app.write({'stt': new_slot})
                    _logger.info(f"Company {company.name}: Chuyển App '{app.name}' sang slot {new_slot}")
                else:
                    # Nếu hết ghế trống, đuổi ra ngoài (-1)
                    app.write({'stt': -1})
                    _logger.info(f"Company {company.name}: Hết chỗ, App '{app.name}' bị đẩy ra danh sách chờ")

    @api.model
    def get_active_layout_info(self):
        """API cho Javascript gọi để lấy thông tin layout settings"""
        try:
            company = self.env.company
            # Tìm layout active của công ty hiện tại
            rec = self.sudo().search([
                ('is_active', '=', True),
                ('company_ids', 'in', company.id)
            ], limit=1)
            
            if rec:
                return {
                    'slot_count': rec.slot_count if rec.slot_count > 0 else 30,
                    'title': rec.title if rec.show_title else "",
                    'title_color': rec.title_color or '#FFFFFF',
                }
            else:
                # Fallback: Kiểm tra base layout hoặc mặc định
                if company.base_layout_id and company.base_layout_id.is_active:
                     return {
                        'slot_count': company.base_layout_id.slot_count or 30,
                        'title': company.base_layout_id.title if company.base_layout_id.show_title else "",
                        'title_color': company.base_layout_id.title_color or '#FFFFFF',
                     }
                return {
                    'slot_count': 30,
                    'title': "OneBIZ SMART" if company.show_navbar_title else "",
                    'title_color': '#FFFFFF',
                }
        except Exception as e:
            _logger.error(f"Error in get_active_layout_info: {e}")
            return {
                'slot_count': 30,
                'title': "OneBIZ SMART",
                'title_color': '#FFFFFF',
            }

    @api.model
    def toggle_show_title(self):
        """Toggle show_title for the active layout of the current company"""
        if not self.env.user.has_group('add_app_manager.group_add_app_manager_designer'):
             return False

        company = self.env.company
        layout = self.search([
            ('is_active', '=', True),
            ('company_ids', 'in', company.id)
        ], limit=1)
        
        new_title = ""
        if layout:
            layout.show_title = not layout.show_title
            layout.write({'show_title': layout.show_title})
            new_title = layout.title if layout.show_title else ""
            payload = {
                'title': new_title,
                'title_color': layout.title_color,
                'slot_count': layout.slot_count
            }
        else:
            company.sudo().write({'show_navbar_title': not company.show_navbar_title})
            new_title = "OneBIZ SMART" if company.show_navbar_title else ""
        
        return new_title
    