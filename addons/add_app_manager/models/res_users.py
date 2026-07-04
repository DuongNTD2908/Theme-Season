# -*- coding: utf-8 -*-
from odoo import api, models, fields

class ResUsers(models.Model):
    _inherit = 'res.users'
    
    sidebar_favorite_menu_ids = fields.Many2many(
        'ir.ui.menu', 'res_users_sidebar_favorite_rel', 'user_id', 'menu_id', 
        string='Sidebar Favorites'
    )

    @api.model_create_multi
    def create(self, vals_list):
        """
        Override create để tự động gán User mới vào nhóm 'User' 
        của module add_app_manager, thay vì mặc định là 'Manager'.
        """
        records = super().create(vals_list)
        
        # Lấy nhóm 'Designer' từ module
        # try:
        #     user_group = self.env.ref('add_app_manager.group_add_app_manager_designer')
        #     if user_group:
        #         # Gán tất cả user mới vào nhóm User
        #         for record in records:
        #             record.groups_id += user_group
        # except Exception as e:
        #     # Nếu nhóm không tồn tại hoặc có lỗi khác, log và tiếp tục
        #     self.env['ir.logging'].create({
        #         'name': 'add_app_manager.res_users.create',
        #         'type': 'server',
        #         'dbname': self.env.cr.dbname,
        #         'level': 'WARNING',
        #         'message': f'Không thể gán nhóm User cho user mới: {str(e)}'
        #     })
        
        return records
