from dateutil.relativedelta import relativedelta

from odoo import Command, api, fields, models, _
from odoo.exceptions import UserError

SLA_MAX_DAYS = 3
REPEAT_FAULT_THRESHOLD = 2


class Warranty(models.Model):
    _name = 'cybertech.warranty'
    _description = 'Phiếu bảo hành PC'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Mã phiếu', required=True, copy=False, default='Mới', tracking=True)
    partner_id = fields.Many2one('res.partner', string='Khách hàng', required=True, tracking=True)
    product_id = fields.Many2one('product.product', string='Sản phẩm', required=True, tracking=True)
    lot_id = fields.Many2one(
        'stock.lot',
        string='Số Serial',
        tracking=True,
    )
    coverage_id = fields.Many2one(
        'cybertech.warranty.coverage',
        string='Hồ sơ bảo hành',
        compute='_compute_coverage_link',
        store=True,
        readonly=False,
    )
    sale_order_id = fields.Many2one('sale.order', string='Đơn bán hàng', tracking=True)
    sale_date = fields.Date(
        string='Ngày vào hành (SO)',
        tracking=True,
        help='Ngày đặt hàng trên SO gốc.',
    )
    warranty_months = fields.Integer(
        string='Số tháng bảo hành',
        related='product_id.warranty_months',
        readonly=True,
    )
    warranty_end = fields.Date(string='Hạn bảo hành', compute='_compute_warranty', store=True)
    days_remaining = fields.Integer(string='Còn (ngày)', compute='_compute_warranty', store=True)
    warranty_state = fields.Selection(
        [
            ('unknown', 'Chưa đủ dữ liệu'),
            ('valid', 'Còn bảo hành'),
            ('expiring_soon', 'Sắp hết hạn'),
            ('expired', 'Hết bảo hành'),
        ],
        string='Tình trạng hạn',
        compute='_compute_warranty',
        store=True,
    )
    fault_id = fields.Many2one('cybertech.warranty.fault', string='Loại lỗi', tracking=True)
    fault_note = fields.Text(string='Mô tả lỗi')
    user_id = fields.Many2one('res.users', string='Kỹ thuật viên', tracking=True)
    reception_date = fields.Date(
        string='Ngày tiếp nhận',
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )
    state = fields.Selection(
        [
            ('new', 'Mới tiếp nhận'),
            ('checking', 'Đang kiểm tra'),
            ('done', 'Hoàn thành'),
            ('rejected', 'Từ chối'),
        ],
        string='Trạng thái',
        default='new',
        required=True,
        tracking=True,
        group_expand='_expand_states',
    )
    result_note = fields.Text(string='Kết quả xử lý')
    line_ids = fields.One2many('cybertech.warranty.line', 'warranty_id', string='Linh kiện thay thế')
    picking_id = fields.Many2one('stock.picking', string='Phiếu xuất linh kiện', readonly=True, copy=False)
    repair_sale_order_id = fields.Many2one('sale.order', string='Báo giá sửa chữa', readonly=True, copy=False)
    done_date = fields.Date(string='Ngày hoàn thành', readonly=True, copy=False, tracking=True)
    processing_days = fields.Integer(
        string='Thời gian xử lý (ngày)',
        compute='_compute_sla',
        store=True,
    )
    is_sla_overdue = fields.Boolean(
        string='Quá hạn SLA (>3 ngày)',
        compute='_compute_sla',
        store=True,
    )
    serial_repair_count = fields.Integer(
        string='Số lần BH của Serial',
        compute='_compute_repeat_fault',
    )
    is_repeat_fault = fields.Boolean(
        string='Lỗi lặp lại',
        compute='_compute_repeat_fault',
    )
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        required=True,
    )

    @api.model
    def _expand_states(self, states, domain):
        return ['new', 'checking', 'done', 'rejected']

    @api.depends('lot_id', 'company_id')
    def _compute_coverage_link(self):
        Coverage = self.env['cybertech.warranty.coverage']
        for ticket in self:
            if not ticket.lot_id:
                ticket.coverage_id = False
                continue
            ticket.coverage_id = Coverage.search([
                ('lot_id', '=', ticket.lot_id.id),
                ('company_id', '=', ticket.company_id.id),
            ], limit=1)

    @api.depends(
        'coverage_id',
        'coverage_id.warranty_end',
        'coverage_id.warranty_alert',
        'coverage_id.days_remaining',
        'sale_date',
        'product_id.warranty_months',
    )
    def _compute_warranty(self):
        today = fields.Date.context_today(self)
        alert_map = {
            'unknown': 'unknown',
            'valid': 'valid',
            'expiring_soon': 'expiring_soon',
            'expired': 'expired',
        }
        for ticket in self:
            cov = ticket.coverage_id
            if cov:
                ticket.warranty_end = cov.warranty_end
                ticket.days_remaining = cov.days_remaining
                ticket.warranty_state = alert_map.get(cov.warranty_alert, 'unknown')
                continue
            months = ticket.product_id.warranty_months or 0
            if ticket.sale_date and months:
                end = ticket.sale_date + relativedelta(months=months)
                ticket.warranty_end = end
                days = (end - today).days
                ticket.days_remaining = days if days > 0 else 0
                if end < today:
                    ticket.warranty_state = 'expired'
                elif days <= 30:
                    ticket.warranty_state = 'expiring_soon'
                else:
                    ticket.warranty_state = 'valid'
            else:
                ticket.warranty_end = False
                ticket.days_remaining = 0
                ticket.warranty_state = 'unknown'

    @api.onchange('lot_id')
    def _onchange_lot_id(self):
        Coverage = self.env['cybertech.warranty.coverage']
        for ticket in self:
            lot = ticket.lot_id
            if not lot:
                continue
            ticket.product_id = lot.product_id
            move_line = self.env['stock.move.line'].search([
                ('lot_id', '=', lot.id),
                ('state', '=', 'done'),
                ('picking_id.picking_type_code', '=', 'outgoing'),
            ], order='date desc', limit=1)
            picking = move_line.picking_id
            if picking:
                if picking.partner_id:
                    ticket.partner_id = picking.partner_id
                if picking.sale_id:
                    ticket.sale_order_id = picking.sale_id
                    ticket.sale_date = fields.Date.to_date(picking.sale_id.date_order)
                    Coverage.ensure_from_sale_order(lot, picking.sale_id)
            else:
                cov = Coverage.search([
                    ('lot_id', '=', lot.id),
                    ('company_id', '=', ticket.company_id.id),
                ], limit=1)
                if cov:
                    if cov.partner_id:
                        ticket.partner_id = cov.partner_id
                    if cov.sale_order_id:
                        ticket.sale_order_id = cov.sale_order_id
                    if cov.warranty_start_date:
                        ticket.sale_date = cov.warranty_start_date
                elif lot.partner_ids:
                    ticket.partner_id = lot.partner_ids[:1]

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for ticket in self:
            if ticket.lot_id and ticket.lot_id.product_id != ticket.product_id:
                ticket.lot_id = False

    @api.depends('reception_date', 'done_date', 'state')
    def _compute_sla(self):
        today = fields.Date.context_today(self)
        for ticket in self:
            if not ticket.reception_date:
                ticket.processing_days = 0
                ticket.is_sla_overdue = False
                continue
            end_date = ticket.done_date if ticket.state in ('done', 'rejected') and ticket.done_date else today
            days = max((end_date - ticket.reception_date).days, 0)
            ticket.processing_days = days
            ticket.is_sla_overdue = ticket.state in ('new', 'checking') and days > SLA_MAX_DAYS

    @api.depends('lot_id', 'company_id')
    def _compute_repeat_fault(self):
        for ticket in self:
            if not ticket.lot_id:
                ticket.serial_repair_count = 0
                ticket.is_repeat_fault = False
                continue
            count = self.search_count([
                ('lot_id', '=', ticket.lot_id.id),
                ('company_id', '=', ticket.company_id.id),
            ])
            ticket.serial_repair_count = count
            ticket.is_repeat_fault = count >= REPEAT_FAULT_THRESHOLD

    def _send_status_email(self):
        template = self.env.ref(
            'cybertech_warranty.email_template_warranty_status',
            raise_if_not_found=False,
        )
        if not template:
            return
        for ticket in self:
            if ticket.partner_id.email:
                template.send_mail(
                    ticket.id,
                    force_send=False,
                    email_values={'email_to': ticket.partner_id.email},
                )
                ticket.message_post(
                    body=_('Đã tạo email thông báo trạng thái mới tới %s.', ticket.partner_id.email),
                    subtype_xmlid='mail.mt_note',
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name') or vals['name'] == 'Mới':
                vals['name'] = self.env['ir.sequence'].next_by_code('cybertech.warranty') or 'Mới'
        tickets = super().create(vals_list)
        tickets._send_status_email()
        return tickets

    def action_checking(self):
        self.write({'state': 'checking'})
        self._send_status_email()

    def action_done(self):
        self.write({
            'state': 'done',
            'done_date': fields.Date.context_today(self),
        })
        self._send_status_email()

    def action_reject(self):
        self.write({
            'state': 'rejected',
            'done_date': fields.Date.context_today(self),
        })
        self._send_status_email()

    def action_reset(self):
        self.write({'state': 'new', 'done_date': False})

    def action_create_part_picking(self):
        self.ensure_one()
        if self.picking_id:
            return self.action_view_picking()
        if not self.line_ids:
            raise UserError(_('Vui lòng nhập ít nhất một linh kiện thay thế trước khi xuất kho.'))
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id)], limit=1
        )
        if not warehouse or not warehouse.out_type_id:
            raise UserError(_('Không tìm thấy cấu hình kho xuất hàng cho công ty hiện tại.'))
        picking_type = warehouse.out_type_id
        src_loc = picking_type.default_location_src_id or warehouse.lot_stock_id
        dest_loc = self.partner_id.property_stock_customer
        moves = []
        for line in self.line_ids:
            move_vals = {
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity,
                'product_uom': line.product_id.uom_id.id,
                'location_id': src_loc.id,
                'location_dest_id': dest_loc.id,
                'company_id': self.company_id.id,
            }
            if line.lot_id:
                move_vals['lot_ids'] = [Command.set([line.lot_id.id])]
            moves.append(Command.create(move_vals))
        picking = self.env['stock.picking'].create({
            'partner_id': self.partner_id.id,
            'picking_type_id': picking_type.id,
            'location_id': src_loc.id,
            'location_dest_id': dest_loc.id,
            'origin': self.name,
            'company_id': self.company_id.id,
            'move_ids': moves,
        })
        picking.action_confirm()
        self.picking_id = picking.id
        return self.action_view_picking()

    def action_view_picking(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Phiếu xuất linh kiện'),
            'res_model': 'stock.picking',
            'view_mode': 'form',
            'res_id': self.picking_id.id,
            'target': 'current',
        }

    def action_create_repair_quotation(self):
        self.ensure_one()
        if self.repair_sale_order_id:
            return self.action_view_repair_quotation()
        order_lines = [
            Command.create({
                'product_id': line.product_id.id,
                'product_uom_qty': line.quantity,
                'name': line.note or line.product_id.display_name,
            })
            for line in self.line_ids
        ]
        order = self.env['sale.order'].create({
            'partner_id': self.partner_id.id,
            'origin': self.name,
            'company_id': self.company_id.id,
            'order_line': order_lines,
        })
        self.repair_sale_order_id = order.id
        return self.action_view_repair_quotation()

    def action_view_repair_quotation(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Báo giá sửa chữa'),
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': self.repair_sale_order_id.id,
            'target': 'current',
        }