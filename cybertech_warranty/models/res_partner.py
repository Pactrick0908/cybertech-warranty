from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    warranty_ids = fields.One2many('cybertech.warranty', 'partner_id', string='Phiếu bảo hành')
    warranty_count = fields.Integer(compute='_compute_warranty_count')

    @api.depends('warranty_ids')
    def _compute_warranty_count(self):
        for partner in self:
            partner.warranty_count = len(partner.warranty_ids)

    def action_view_warranties(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lịch sử bảo hành',
            'res_model': 'cybertech.warranty',
            'view_mode': 'list,kanban,form',
            'domain': [('partner_id', '=', self.id)],
            'context': {'default_partner_id': self.id},
        }
