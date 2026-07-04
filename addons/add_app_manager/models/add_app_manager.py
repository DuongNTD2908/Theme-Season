# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
import logging

_logger = logging.getLogger(__name__)

class AddAppManager(models.Model):
    _name = 'add.app.manager'
    _description = 'App Manager Entry'
    _order = 'stt asc, id asc'

    stt = fields.Integer(string='STT', default=-1,
                         help='Slot number: 1..N for grid, -1 means unassigned')
    name = fields.Char(string='Name', required=True)
    menu_id = fields.Many2one('ir.ui.menu', string='Menu Item', help='Link to an existing menu item')
    active = fields.Boolean(string='Active', default=True)
    note = fields.Text(string='Note')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, required=True,
                                 help='The company this configuration belongs to')

    @api.onchange('menu_id')
    def _onchange_menu_id(self):
        if self.menu_id:
            self.name = self.menu_id.display_name
    
    
    @api.model
    def check_is_manager(self):
        """
        Hàm này được gọi từ JS (AppsPanel) để kiểm tra xem 
        User hiện tại có thuộc nhóm Manager không.
        """
        try:
            # Check the group membership for the current user
            # Note: We don't use sudo() here since we're checking the actual user's groups
            return self.env.user.has_group('add_app_manager.group_add_app_manager_designer')
        except Exception as e:
            _logger.error(f"Error checking manager status: {e}")
            return False
    
    # -------------------------------------------------------------------------
    # CONSTRAINT: KIỂM TRA TRÙNG LẶP HOẶC MENU CHA ĐÃ TỒN TẠI
    # -------------------------------------------------------------------------
    @api.constrains('menu_id', 'company_id')
    def _check_duplicate_or_parent_menu(self):
        for record in self:
            if not record.menu_id or not self.env.user.has_group('add_app_manager.group_add_app_manager_designer'):
                continue

            existing_records = self.search([
                ('company_id', '=', record.company_id.id),
                ('id', '!=', record.id),
                ('menu_id', '!=', False)
            ])
            existing_menus = existing_records.mapped('menu_id')

            # Vô hiệu hóa check này, vì logic đã được handle trong handle_sidebar_drop
            # if record.menu_id in existing_menus:
            #     raise ValidationError(_("Menu '%s' đã có trong danh sách của bạn!") % record.menu_id.display_name)

            parent = record.menu_id.parent_id
            while parent:
                if parent in existing_menus:
                    raise ValidationError(_("Cannot add menu '%s' because its parent menu '%s' already exists in the list.") % (record.menu_id.display_name, parent.display_name))
                parent = parent.parent_id
    
    # -------------------------------------------------------------------------
    # OVERRIDE CREATE/WRITE ĐỂ XỬ LÝ TRÁNH TRÙNG SLOT
    # -------------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'company_id' not in vals:
                vals['company_id'] = self.env.company.id
                
            if 'stt' in vals and vals['stt'] and int(vals['stt']) > 0:
                existing = self.search([
                    ('stt', '=', vals['stt']),
                    ('company_id', '=', vals.get('company_id', self.env.company.id))
                ], limit=1)
                if existing:
                    existing.write({'stt': -1})
        
        records = super(AddAppManager, self).create(vals_list)
        return records

    def write(self, vals):
        if 'stt' in vals and vals.get('stt') is not False:
            try:
                new_stt = int(vals.get('stt', -1))
            except Exception:
                new_stt = -1
            
            if new_stt > 0:
                for record in self:
                    existing = self.search([
                        ('stt', '=', new_stt), 
                        ('id', '!=', record.id),
                        ('company_id', '=', record.company_id.id)
                    ], limit=1)
                    if existing:
                        existing.write({'stt': -1})

        res = super(AddAppManager, self).write(vals)
        return res

    def _ensure_slot_active(self):
        slotted = self.filtered(lambda r: r.stt > 0 and not r.active)
        if slotted:
            slotted.write({'active': True})
            
    # -------------------------------------------------------------------------
    # REFACTORED LOGIC: XỬ LÝ DRAG-DROP TỪ SIDEBAR/GRID
    # -------------------------------------------------------------------------
    @api.model
    def handle_sidebar_drop(self, menu_id, target_stt, app_name):
        """
        Xử lý logic khi kéo 1 app từ sidebar hoặc từ một slot khác vào slot mới.
        - Nếu app đã có trên grid -> Di chuyển (Move).
        - Nếu app chưa có/bị ẩn -> Thêm mới/Hiển thị lại (Add/Unhide).
        - Nếu slot đích đã có app -> Đẩy app đó về khu vực ẩn (stt=-1).
        """
        if not self.check_is_manager():
            raise ValidationError(_('You do not have permission to perform this action.'))

        company_id = self.env.company.id
        app_manager = self.sudo()

        # 1. Tìm bản ghi của App đang được kéo (dragged_rec)
        dragged_rec = app_manager.search([
            ('company_id', '=', company_id),
            ('menu_id', '=', menu_id)
        ], limit=1)

        # 2. Tìm bản ghi đang ở slot đích (target_rec), và nó không phải là app đang kéo
        target_rec = app_manager.search([
            ('company_id', '=', company_id),
            ('stt', '=', target_stt),
            ('id', '!=', dragged_rec.id if dragged_rec else False)
        ], limit=1)
        
        # 3. Nếu có app ở slot đích, đẩy nó về khu vực ẩn
        if target_rec:
            if not target_rec.menu_id:
                target_rec.unlink()
            else:
                target_rec.write({'stt': -1})

        # 4. Xử lý app được kéo
        if dragged_rec:
            # Nếu đã có -> cập nhật vị trí và tên
            dragged_rec.write({
                'stt': target_stt,
                'active': True,
                'name': app_name 
            })
        else:
            # Nếu chưa có -> tạo mới
            app_manager.create({
                'company_id': company_id,
                'menu_id': menu_id,
                'stt': target_stt,
                'name': app_name,
                'active': True
            })
            
        return {'status': 'ok'}

    @api.model
    def swap_app_positions(self, source_stt, target_stt):
        """
        Hoán đổi vị trí (stt) của hai item trên grid.
        Đây là logic mới để xử lý kéo-thả giữa các slot.
        """
        if not self.check_is_manager():
            raise ValidationError(_('You do not have permission to perform this action.'))

        company_id = self.env.company.id
        app_manager = self.sudo()

        source_rec = app_manager.search([('company_id', '=', company_id), ('stt', '=', source_stt)], limit=1)
        target_rec = app_manager.search([('company_id', '=', company_id), ('stt', '=', target_stt)], limit=1)
        
        if source_rec and not target_rec:
            # Di chuyển từ source tới một slot trống
            source_rec.stt = target_stt
        elif not source_rec and target_rec:
            # Trường hợp này ít xảy ra, nhưng để an toàn: di chuyển target tới source
            target_rec.stt = source_stt
        elif source_rec and target_rec:
            # Hoán đổi vị trí cho nhau
            # Tạm thời gán một stt âm để tránh lỗi unique constraint nếu có
            if not target_rec.menu_id:
                target_rec.unlink()
                source_rec.stt = target_stt
            else:
                temp_stt = -9999
                source_rec.stt = temp_stt
                target_rec.stt = source_stt
                source_rec.stt = target_stt
        
        return {'status': 'ok'}

    @api.model
    def get_app_configs(self):
        """
        An alternative to search_read, prepares data safely on the server side.
        """
        company_id = self.env.company.id
        configs = self.sudo().search([
            ("active", "=", True),
            ("stt", "!=", -1),
            ("company_id", "=", company_id),
        ])
        
        result = []
        for config in configs:
            # Cho phép config không có menu_id (Slot Rỗng)
            menu_data = False
            if config.menu_id:
                menu_data = [config.menu_id.id, config.menu_id.display_name]

            result.append({
                'id': config.id,
                'stt': config.stt,
                'menu_id': menu_data,
                'name': config.name,
                'company_id': [config.company_id.id, config.company_id.display_name]
            })
        return result

    @api.model
    def toggle_sidebar_pin(self, menu_id):
        """Toggle trạng thái ghim của một menu trên sidebar"""
        menu_id = int(menu_id)
        user = self.env.user.sudo()
        if menu_id in user.sidebar_favorite_menu_ids.ids:
            user.write({'sidebar_favorite_menu_ids': [(3, menu_id)]})
            return False # Unpinned
        else:
            if len(user.sidebar_favorite_menu_ids) >= 4:
                raise UserError(_("You can only pin up to 4 apps!"))
            user.write({'sidebar_favorite_menu_ids': [(4, menu_id)]})
            return True # Pinned

    @api.model
    def get_sidebar_pinned_apps(self):
        return self.env.user.sidebar_favorite_menu_ids.ids
