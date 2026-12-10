from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    warranty_coverage_id = fields.Many2one(
        'cybertech.warranty.coverage',
        string='Hồ sơ bảo hành liên quan',
        help='Dùng khi tạo báo giá gia hạn từ Serial.',
    )


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    warranty_lot_id = fields.Many2one(
        'stock.lot',
        string='Serial máy gia hạn',
        help='Bắt buộc với dòng dịch vụ gia hạn: chọn Serial PC cần cộng thêm thời hạn.',
    )
    is_warranty_extension_line = fields.Boolean(
        related='product_id.is_warranty_extension',
        string='Là dòng gia hạn',
    )

    def _cybertech_get_warranty_lot(self):
        self.ensure_one()
        if self.warranty_lot_id:
            return self.warranty_lot_id
        order = self.order_id
        if order.warranty_coverage_id:
            return order.warranty_coverage_id.lot_id
        if 'warranty_lot_id' in self.env.context and self.env.context.get('default_warranty_lot_id'):
            return self.env['stock.lot'].browse(self.env.context['default_warranty_lot_id'])
        return self.env['stock.lot']