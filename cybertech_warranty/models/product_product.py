from odoo import fields, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    warranty_months = fields.Integer(related='product_tmpl_id.warranty_months', readonly=False)
    is_warranty_extension = fields.Boolean(related='product_tmpl_id.is_warranty_extension')
    warranty_extension_months = fields.Integer(related='product_tmpl_id.warranty_extension_months')