from odoo import fields, models


class WarrantyLine(models.Model):
    _name = 'cybertech.warranty.line'
    _description = 'Linh kiện thay thế'
    _order = 'id'

    warranty_id = fields.Many2one(
        'cybertech.warranty',
        string='Phiếu bảo hành',
        required=True,
        ondelete='cascade',
    )
    product_id = fields.Many2one(
        'product.product',
        string='Linh kiện thay thế',
        required=True,
    )
    quantity = fields.Float(string='Số lượng', default=1.0, required=True)
    lot_id = fields.Many2one(
        'stock.lot',
        string='Serial linh kiện',
        domain="[('product_id', '=', product_id)]",
    )
    note = fields.Char(string='Ghi chú')
