# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ResCompany(models.Model):
    _inherit = 'res.company'

    # Trường chứa CSS layout đã compile để áp dụng cho toàn bộ user
    layout_css_content = fields.Text(string='Custom Layout CSS')
    
    base_layout_id = fields.Many2one(
        'add.customize',
        string='Base Layout',
        help='Default layout for this company. Activated when no other layout is active.'
    )
    show_navbar_title = fields.Boolean(string='Show Navbar Title', default=True)

    @api.onchange('base_layout_id')
    def _onchange_base_layout_id(self):
        """Trigger recompute of is_base_layout for all layouts"""
        if self.base_layout_id:
            all_layouts = self.env['add.customize'].search([])
            all_layouts._compute_is_base_layout()

    def write(self, vals):
        """Override write to update company_ids when base_layout_id changes"""
        # Check permission
        if any(f in vals for f in ['base_layout_id', 'layout_css_content', 'show_navbar_title']):
            if not self.env.user.has_group('add_app_manager.group_add_app_manager_manager'):
                raise UserError(_("You do not have permission to edit Layout Settings."))

        old_base_layouts = {}
        if 'base_layout_id' in vals:
            for record in self:
                old_base_layouts[record.id] = record.base_layout_id

        result = super().write(vals)

        if 'base_layout_id' in vals:
            for record in self:
                # Gỡ công ty khỏi layout cũ
                if record.id in old_base_layouts and old_base_layouts[record.id]:
                    old_base_layouts[record.id].write({
                        'company_ids': [(3, record.id)]
                    })

                # Thêm công ty vào layout mới
                if record.base_layout_id:
                    record.base_layout_id.write({
                        'company_ids': [(4, record.id)]
                    })

        return result
