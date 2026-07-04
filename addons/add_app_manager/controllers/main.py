# -*- coding: utf-8 -*-
from odoo import http


class AddAppManagerController(http.Controller):
    @http.route('/add_app_manager/active_apps', type='json', auth='user')
    def active_apps(self):
        """Return up to 6 active app entries for the navbar.

        Response: list of dicts with keys: id, label, href, xmlid, menu_id
        """
        env = http.request.env
        recs = env['add.app.manager'].sudo().search([('active', '=', True)], order='priority asc, id asc', limit=6)
        res = []
        for r in recs:
            menu = r.menu_id
            if menu and menu.id:
                href = '/web#menu_id=%d' % menu.id
            else:
                href = '/web'
            res.append({
                'id': r.id,
                'label': r.name,
                'href': href,
                'xmlid': r.menu_xmlid or False,
                'menu_id': menu.id if menu else False,
            })
        return res
