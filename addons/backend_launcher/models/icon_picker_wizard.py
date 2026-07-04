# -*- coding: utf-8 -*-
from odoo import models, fields, api

# Default icons collection - each icon separated by space or comma
DEFAULT_ICONS = """
❄️ ⛄ 🌨️ 🎄 🎅 🎁 🦌 🔔 ⭐ 🌟 ✨ 💫 
🌸 🌺 🌹 🌷 🌻 🌼 💐 🦋 🐝 🐞 🌿 🍃 
🍂 🍁 🎃 👻 🦇 🕷️ 🕸️ 🌙 🎑 🍄 
☀️ 🌊 🏖️ 🌴 🍦 🍹 🐚 🦀 🏄 🌅 
💕 ❤️ 💖 💗 💘 💝 💞 💟 🌹 💋 
🎉 🎊 🎈 🎆 🎇 🪅 🎶 🎵 🎤 🎸 
💰 💵 💸 🤑 💲 🧧 🏮 🎋 🧨
🪻 🌳 🪴 🍀 ☘️ 🌱 🐸 🐢 🦎
🌕 🌙 ⭐ 🌠 ✨ 🔮 🦄 🐰 🥚
🎓 📚 ✏️ 🖊️ 📖 🎒 🏆 🥇 
🌈 🦋 🎠 🪁 🧸 🍭 🍬 🧁 🍩
🔥 🧡 🎃 🍁 🍂 🌻 🦃
⚡ 🌩️ 🌧️ ☔ 💧 🌊 🐋 🐬 🐟 🦈
🎭 🎨 🖼️ 📸 🎬 🎪 🎡 🎢 🎠
🐾 🐕 🐈 🐇 🐦 🦜 🦢 🦩 🦚
🍕 🍔 🍟 🌮 🍣 🍜 🍰 🧁 🍪 🍫
🚀 🛸 🌍 🌎 🌏 🪐 🌌 👽 🤖 🛰️
🏀 ⚽ 🏈 ⚾ 🎾 🏐 🏓 🎳 ⛳ 🎯
π Ω α β © 1 2 3 4 5 $ % @ # & = + - * /
"""


class IconPickerWizard(models.TransientModel):
    _name = 'icon.picker.wizard'
    _description = 'Icon Picker Wizard for Particles'

    particle_id = fields.Many2one('theme.particle', string='Particle', required=False)
    selected_icon = fields.Char('Selected Icon')
    
    # Computed field to show available icons as a list
    available_icons = fields.Text(
        string='Available Icons',
        compute='_compute_available_icons'
    )
    
    # Store icons as selection options
    icon_ids = fields.One2many(
        'icon.picker.wizard.line', 
        'wizard_id', 
        string='Icons',
        compute='_compute_icon_ids',
        store=False
    )

    @api.model
    def default_get(self, fields_list):
        """Get particle_id from context or active_id"""
        res = super().default_get(fields_list)
        # Try to get particle_id from context first
        particle_id = self._context.get('default_particle_id') or self._context.get('active_id')
        if 'particle_id' in fields_list and particle_id:
            res['particle_id'] = particle_id
        return res

    @api.depends_context('uid')
    def _compute_available_icons(self):
        """Parse default icons into displayable text"""
        for record in self:
            record.available_icons = DEFAULT_ICONS

    @api.depends_context('uid')
    def _compute_icon_ids(self):
        """Create virtual icon lines for display"""
        for record in self:
            record.icon_ids = []  # This is handled by the view

    @api.model
    def get_available_icons(self):
        """Return list of available icons for JS widget"""
        icons = []
        for char in DEFAULT_ICONS:
            if char.strip() and char not in ['\n', ',', ' ']:
                icons.append(char)
        # Remove duplicates while preserving order
        seen = set()
        unique_icons = []
        for icon in icons:
            if icon not in seen:
                seen.add(icon)
                unique_icons.append(icon)
        return unique_icons

    def action_select_icon(self):
        """Called when user selects an icon
        Works both for saved and unsaved records
        """
        self.ensure_one()
        
        # Get icon from context
        selected_icon = self._context.get('default_selected_icon', self.selected_icon)
        
        if not selected_icon:
            return {'type': 'ir.actions.act_window_close'}
        
        # If particle_id exists (record already saved), update directly
        if self.particle_id:
            self.particle_id.write({'symbol': selected_icon})
            return {'type': 'ir.actions.act_window_close'}
        
        # If no particle_id (new record not saved yet), return the icon value
        # This will trigger an onchange-like behavior
        return {
            'type': 'ir.actions.act_window_close',
            'infos': {
                'selected_icon': selected_icon,
            }
        }


class IconPickerWizardLine(models.TransientModel):
    """Virtual model for icon display - used for UI only"""
    _name = 'icon.picker.wizard.line'
    _description = 'Icon Picker Line'
    
    wizard_id = fields.Many2one('icon.picker.wizard', string='Wizard')
    icon = fields.Char('Icon', required=True)
    display_name = fields.Char('Display Name', compute='_compute_display_name')
    
    @api.depends('icon')
    def _compute_display_name(self):
        for record in self:
            record.display_name = record.icon or ''
