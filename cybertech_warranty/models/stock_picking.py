from odoo import models


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def _action_done(self):
        res = super()._action_done()
        Coverage = self.env['cybertech.warranty.coverage']
        for picking in self.filtered(lambda p: p.picking_type_code == 'outgoing' and p.sale_id):
            for line in picking.move_line_ids.filtered(lambda ml: ml.lot_id):
                Coverage.ensure_from_sale_order(line.lot_id, picking.sale_id)
        return res