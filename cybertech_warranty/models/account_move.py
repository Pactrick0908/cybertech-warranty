from odoo import _, fields, models

from .warranty_coverage import ALERT_EXPIRING


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _cybertech_find_coverage_for_lot(self, lot, sale_order, company):
        Coverage = self.env['cybertech.warranty.coverage']
        coverage = Coverage.search([
            ('lot_id', '=', lot.id),
            ('company_id', '=', company.id),
        ], limit=1)
        if coverage:
            return coverage
        move_line = self.env['stock.move.line'].search([
            ('lot_id', '=', lot.id),
            ('state', '=', 'done'),
            ('picking_id.picking_type_code', '=', 'outgoing'),
            ('picking_id.sale_id', '!=', False),
        ], order='date desc', limit=1)
        if move_line:
            return Coverage.ensure_from_sale_order(lot, move_line.picking_id.sale_id)
        return Coverage.create({
            'lot_id': lot.id,
            'partner_id': sale_order.partner_id.id,
            'product_id': lot.product_id.id,
            'sale_order_id': False,
            'warranty_start_date': fields.Date.context_today(self),
            'base_warranty_months': lot.product_id.warranty_months or 12,
            'company_id': company.id,
        })

    def _compute_payment_state(self):
        res = super()._compute_payment_state()
        paid = self.filtered(
            lambda m: m.move_type == 'out_invoice' and m.payment_state in ('paid', 'in_payment')
        )
        if paid:
            paid._cybertech_apply_warranty_on_paid()
        return res

    def _cybertech_apply_warranty_on_paid(self):
        Coverage = self.env['cybertech.warranty.coverage']
        Extension = self.env['cybertech.warranty.extension']
        for move in self:
            payment_date = fields.Date.to_date(move.invoice_date) or fields.Date.context_today(move)
            for inv_line in move.invoice_line_ids:
                sale_lines = inv_line.sale_line_ids
                if not sale_lines:
                    continue
                for sol in sale_lines:
                    product = sol.product_id
                    if not product.is_warranty_extension:
                        continue
                    lot = sol._cybertech_get_warranty_lot()
                    if not lot:
                        continue
                    if Extension.search([
                        ('sale_line_id', '=', sol.id),
                        ('invoice_id', '=', move.id),
                        ('state', '=', 'done'),
                    ], limit=1):
                        continue
                    months = product.warranty_extension_months or 0
                    if not months:
                        continue
                    sale_order = sol.order_id
                    coverage = self._cybertech_find_coverage_for_lot(
                        lot, sale_order, move.company_id
                    )
                    ext = Extension.create({
                        'coverage_id': coverage.id,
                        'sale_order_id': sale_order.id,
                        'sale_line_id': sol.id,
                        'invoice_id': move.id,
                        'product_id': product.id,
                        'extension_months': months,
                        'payment_date': payment_date,
                        'state': 'done',
                        'note': _('Gia hạn sau thanh toán hóa đơn %s', move.name),
                    })
                    coverage._reset_expiry_notice_if_needed()
                    coverage.flush_recordset()
                    coverage.invalidate_recordset()
                    bill_template = self.env.ref(
                        'cybertech_warranty.email_template_warranty_extension_bill',
                        raise_if_not_found=False,
                    )
                    if bill_template and coverage.partner_id.email:
                        bill_template.send_mail(
                            ext.id,
                            force_send=True,
                            email_values={'email_to': coverage.partner_id.email},
                        )
                    coverage.message_post(
                        body=_(
                            'Đã gia hạn thêm %(months)s tháng sau thanh toán. '
                            'Hạn mới: %(end)s (còn %(days)s ngày).',
                            months=months,
                            end=coverage.warranty_end,
                            days=coverage.days_remaining,
                        ),
                        subtype_xmlid='mail.mt_note',
                    )
                    if coverage.warranty_alert == ALERT_EXPIRING:
                        coverage.message_post(
                            body=_(
                                'Máy vẫn trong nhóm sắp hết hạn (%(days)s ngày). '
                                'Có thể đề xuất gói gia hạn tiếp.',
                                days=coverage.days_remaining,
                            ),
                            subtype_xmlid='mail.mt_note',
                        )