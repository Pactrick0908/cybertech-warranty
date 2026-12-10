from odoo import fields, models


class WarrantyExtension(models.Model):
    _name = 'cybertech.warranty.extension'
    _description = 'Gia hạn bảo hành đã thanh toán'
    _order = 'payment_date desc, id desc'

    coverage_id = fields.Many2one(
        'cybertech.warranty.coverage',
        string='Hồ sơ bảo hành',
        required=True,
        ondelete='cascade',
    )
    lot_id = fields.Many2one(
        related='coverage_id.lot_id',
        store=True,
        string='Serial',
    )
    sale_order_id = fields.Many2one('sale.order', string='Đơn bán hàng', required=True)
    sale_line_id = fields.Many2one('sale.order.line', string='Dòng đơn hàng', required=True)
    invoice_id = fields.Many2one('account.move', string='Hóa đơn')
    product_id = fields.Many2one('product.product', string='Dịch vụ gia hạn', required=True)
    extension_months = fields.Integer(string='Số tháng cộng thêm', required=True)
    payment_date = fields.Date(string='Ngày thanh toán', required=True)
    state = fields.Selection(
        [('done', 'Đã áp dụng'), ('cancelled', 'Đã hủy')],
        default='done',
        required=True,
    )
    note = fields.Char(string='Ghi chú')