from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    warranty_months = fields.Integer(
        string='Số tháng bảo hành',
        default=12,
        help='Thời hạn bảo hành tính từ ngày đặt hàng (SO). Dùng để xác định máy còn hay hết hạn.',
    )
    is_warranty_extension = fields.Boolean(
        string='Dịch vụ gia hạn bảo hành',
        help='Sản phẩm dịch vụ: cộng thêm thời hạn sau khi hóa đơn được thanh toán.',
    )
    warranty_extension_months = fields.Integer(
        string='Số tháng gia hạn',
        help='Số tháng cộng thêm khi khách thanh toán dịch vụ (ví dụ 12 hoặc 24).',
    )
