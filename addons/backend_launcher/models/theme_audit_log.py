# -*- coding: utf-8 -*-
"""
Theme Audit Log Model
Records all sensitive operations for theme management.
"""
from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class ThemeAuditLog(models.Model):
    _name = 'theme.audit.log'
    _description = 'Theme Management Audit Log'
    _order = 'create_date desc'
    _rec_name = 'display_name'

    display_name = fields.Char(
        string='Display Name',
        compute='_compute_display_name',
        store=True
    )
    
    user_id = fields.Many2one(
        'res.users',
        string='User',
        default=lambda self: self.env.user,
        required=True,
        readonly=True
    )
    
    action = fields.Selection([
        ('theme_create', 'Created Theme'),
        ('theme_update', 'Updated Theme'),
        ('theme_activate', 'Activated Theme'),
        ('theme_deactivate', 'Deactivated Theme'),
        ('season_activate', 'Activated Season'),
        ('season_deactivate', 'Deactivated Season'),
        ('css_modify', 'Modified CSS'),
        ('layout_activate', 'Activated Layout'),
        ('layout_deactivate', 'Deactivated Layout'),
        ('particle_activate', 'Activated Particle'),
        ('particle_deactivate', 'Deactivated Particle'),
    ], string='Action', required=True, readonly=True)
    
    resource_model = fields.Char(
        string='Model',
        readonly=True
    )
    
    resource_id = fields.Integer(
        string='Record ID',
        readonly=True
    )
    
    resource_name = fields.Char(
        string='Record Name',
        readonly=True
    )
    
    old_value = fields.Text(
        string='Old Value',
        readonly=True
    )
    
    new_value = fields.Text(
        string='New Value',
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        readonly=True
    )
    
    details = fields.Json(
        string='Additional Details',
        readonly=True
    )
    
    ip_address = fields.Char(
        string='IP Address',
        readonly=True
    )
    
    affected_resources = fields.Json(
        string='Affected Resources',
        readonly=True,
        help="List of resources affected by this action (Batch Log)"
    )

    @api.depends('action', 'resource_name', 'user_id')
    def _compute_display_name(self):
        action_labels = dict(self._fields['action'].selection)
        for rec in self:
            action_label = action_labels.get(rec.action, rec.action)
            rec.display_name = f"{action_label}: {rec.resource_name or 'N/A'}"

    @api.model
    def log_action(self, action, resource_model, resource_id, resource_name,
                   old_value=None, new_value=None, details=None):
        """
        Create an audit log entry.
        
        Args:
            action: One of the selection values (e.g., 'theme_activate')
            resource_model: The model name (e.g., 'theme.config')
            resource_id: The record ID
            resource_name: Human-readable name of the record
            old_value: Previous value (optional)
            new_value: New value (optional)
            details: Additional context (optional)
        """
        try:
            # Get IP address from request if available
            ip_address = None
            try:
                from odoo.http import request
                if request and hasattr(request, 'httprequest'):
                    ip_address = request.httprequest.remote_addr
            except Exception:
                pass
            
            log_vals = {
                'action': action,
                'resource_model': resource_model,
                'resource_id': resource_id,
                'resource_name': resource_name,
                'old_value': str(old_value) if old_value is not None else None,
                'new_value': str(new_value) if new_value is not None else None,
                'details': details,
                'ip_address': ip_address,
            }
            
            self.sudo().create(log_vals)
            _logger.info(f"Audit log: {action} on {resource_model}({resource_id}) by user {self.env.user.name}")
            
        except Exception as e:
            # Don't let audit logging break the main operation
            _logger.error(f"Failed to create audit log: {e}")

    @api.model
    def log_batch_action(self, action, resource_model, summary, affected_list, details=None):
        """
        Ghi log cho hành động hàng loạt (Batch Action).
        Giúp gom nhóm nhiều record vào 1 log duy nhất để tránh spam log.
        
        Args:
            action: Loại hành động (vd: 'theme_update')
            resource_model: Model chính (vd: 'theme.config')
            summary: Tóm tắt hiển thị ở tiêu đề (vd: 'Updated 5 themes')
            affected_list: List chứa thông tin chi tiết (vd: [{'id': 1, 'name': 'A'}, ...])
        """
        try:
            ip_address = None
            try:
                from odoo.http import request
                if request and hasattr(request, 'httprequest'):
                    ip_address = request.httprequest.remote_addr
            except Exception:
                pass
            
            log_vals = {
                'action': action,
                'resource_model': resource_model,
                'resource_id': 0, # 0 đại diện cho batch/nhiều record
                'resource_name': summary,
                'affected_resources': affected_list,
                'details': details,
                'ip_address': ip_address,
            }
            self.sudo().create(log_vals)
            _logger.info(f"Batch Audit log: {action} - {summary}")
        except Exception as e:
            _logger.error(f"Failed to create batch audit log: {e}")
