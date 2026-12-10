from odoo import api, fields, models


class StockLot(models.Model):
    _inherit = 'stock.lot'

    warranty_ids = fields.One2many('cybertech.warranty', 'lot_id', string='Phiếu bảo hành')
    warranty_count = fields.Integer(compute='_compute_warranty_count')
    coverage_id = fields.Many2one(
        'cybertech.warranty.coverage',
        string='Hồ sơ bảo hành',
        compute='_compute_coverage_id',
    )
    coverage_count = fields.Integer(compute='_compute_coverage_id')

    @api.depends('warranty_ids')
    def _compute_warranty_count(self):
        for lot in self:
            lot.warranty_count = len(lot.warranty_ids)

    @api.depends('name', 'product_id', 'company_id')
    def _compute_coverage_id(self):
        Coverage = self.env['cybertech.warranty.coverage']
        for lot in self:
            cov = Coverage.search([
                ('lot_id', '=', lot.id),
                ('company_id', '=', lot.company_id.id),
            ], limit=1)
            lot.coverage_id = cov
            lot.coverage_count = 1 if cov else 0

    def action_view_warranties(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lịch sử bảo hành theo Serial',
            'res_model': 'cybertech.warranty',
            'view_mode': 'list,kanban,form',
            'domain': [('lot_id', '=', self.id)],
            'context': {
                'default_lot_id': self.id,
                'default_product_id': self.product_id.id,
            },
        }

    def action_view_coverage(self):
        self.ensure_one()
        if self.coverage_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Hồ sơ bảo hành',
                'res_model': 'cybertech.warranty.coverage',
                'view_mode': 'form',
                'res_id': self.coverage_id.id,
                'target': 'current',
            }
        return {
            'type': 'ir.actions.act_window',
            'name': 'Hồ sơ bảo hành',
            'res_model': 'cybertech.warranty.coverage',
            'view_mode': 'list,form',
            'domain': [('lot_id', '=', self.id)],
            'context': {
                'default_lot_id': self.id,
                'default_product_id': self.product_id.id,
            },
        }