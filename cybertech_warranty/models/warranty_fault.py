from odoo import fields, models


class WarrantyFault(models.Model):
    _name = 'cybertech.warranty.fault'
    _description = 'Loại lỗi phần cứng'
    _order = 'name'

    name = fields.Char(string='Loại lỗi', required=True)
    code = fields.Char(string='Mã')
    active = fields.Boolean(default=True)
