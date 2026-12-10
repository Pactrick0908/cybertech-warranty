import hashlib
import hmac
from datetime import timedelta
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError

ALERT_VALID = 'valid'
ALERT_EXPIRING = 'expiring_soon'
ALERT_EXPIRED = 'expired'
ALERT_UNKNOWN = 'unknown'

EXPIRING_THRESHOLD_DAYS = 30
EXPIRY_MILESTONES = (7, 15, 30)


class WarrantyCoverage(models.Model):
    _name = 'cybertech.warranty.coverage'
    _description = 'Hồ sơ bảo hành theo Serial'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'lot_id'
    _order = 'warranty_end asc, id desc'

    lot_id = fields.Many2one(
        'stock.lot',
        string='Số Serial',
        required=True,
        ondelete='restrict',
        tracking=True,
        index=True,
    )
    partner_id = fields.Many2one('res.partner', string='Khách hàng', tracking=True)
    product_id = fields.Many2one('product.product', string='Sản phẩm', required=True, tracking=True)
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Đơn bán hàng gốc',
        help='Ngày vào hành lấy theo ngày đặt hàng trên SO này.',
        tracking=True,
    )
    warranty_start_date = fields.Date(
        string='Ngày vào hành',
        required=True,
        tracking=True,
        help='Mặc định = ngày đơn bán hàng (date_order trên SO).',
    )
    base_warranty_months = fields.Integer(
        string='Tháng bảo hành chuẩn',
        default=12,
        required=True,
    )
    extension_months_total = fields.Integer(
        string='Tổng tháng gia hạn',
        compute='_compute_totals',
        store=True,
    )
    warranty_end = fields.Date(string='Hạn bảo hành', compute='_compute_totals', store=True)
    days_remaining = fields.Integer(
        string='Còn (ngày)',
        compute='_compute_totals',
        store=True,
    )
    warranty_alert = fields.Selection(
        [
            (ALERT_UNKNOWN, 'Chưa đủ dữ liệu'),
            (ALERT_VALID, 'Còn bảo hành'),
            (ALERT_EXPIRING, 'Sắp hết hạn'),
            (ALERT_EXPIRED, 'Hết bảo hành'),
        ],
        string='Tình trạng hạn',
        compute='_compute_totals',
        store=True,
    )
    expiry_notice_sent = fields.Boolean(string='Đã thông báo sắp hết', default=False)
    notice_30d_sent = fields.Boolean(string='Đã báo mốc 30 ngày', default=False)
    notice_15d_sent = fields.Boolean(string='Đã báo mốc 15 ngày', default=False)
    notice_7d_sent = fields.Boolean(string='Đã báo mốc 7 ngày', default=False)
    extension_ids = fields.One2many(
        'cybertech.warranty.extension',
        'coverage_id',
        string='Lịch sử gia hạn',
    )
    warranty_ids = fields.One2many('cybertech.warranty', 'coverage_id', string='Phiếu sửa chữa')
    company_id = fields.Many2one(
        'res.company',
        default=lambda self: self.env.company,
        required=True,
    )

    _sql_constraints = [
        (
            'lot_company_unique',
            'unique(lot_id, company_id)',
            'Mỗi Serial chỉ có một hồ sơ bảo hành trong cùng công ty.',
        ),
    ]

    @api.depends(
        'warranty_start_date',
        'base_warranty_months',
        'extension_ids.state',
        'extension_ids.extension_months',
    )
    def _compute_totals(self):
        today = fields.Date.context_today(self)
        for cov in self:
            extra = sum(
                cov.extension_ids.filtered(lambda e: e.state == 'done').mapped('extension_months')
            )
            cov.extension_months_total = extra
            total_months = (cov.base_warranty_months or 0) + extra
            if cov.warranty_start_date and total_months:
                end = cov.warranty_start_date + relativedelta(months=total_months)
                cov.warranty_end = end
                days = (end - today).days
                cov.days_remaining = days if days > 0 else 0
                if end < today:
                    cov.warranty_alert = ALERT_EXPIRED
                    cov.days_remaining = 0
                elif days <= EXPIRING_THRESHOLD_DAYS:
                    cov.warranty_alert = ALERT_EXPIRING
                else:
                    cov.warranty_alert = ALERT_VALID
            else:
                cov.warranty_end = False
                cov.days_remaining = 0
                cov.warranty_alert = ALERT_UNKNOWN

    @api.model
    def ensure_from_sale_order(self, lot, sale_order):
        if not lot or not sale_order:
            return self.env['cybertech.warranty.coverage']
        product = lot.product_id
        partner = sale_order.partner_id
        start = fields.Date.to_date(sale_order.date_order)
        months = product.warranty_months or product.product_tmpl_id.warranty_months or 12
        coverage = self.search([
            ('lot_id', '=', lot.id),
            ('company_id', '=', sale_order.company_id.id),
        ], limit=1)
        vals = {
            'partner_id': partner.id,
            'product_id': product.id,
            'sale_order_id': sale_order.id,
            'warranty_start_date': start,
            'base_warranty_months': months,
        }
        if coverage:
            if not coverage.sale_order_id:
                coverage.write(vals)
            return coverage
        return self.create({
            'lot_id': lot.id,
            'company_id': sale_order.company_id.id,
            **vals,
        })

    def action_create_extension_quotation(self):
        self.ensure_one()
        product_12 = self.env.ref(
            'cybertech_warranty.product_warranty_extend_12',
            raise_if_not_found=False,
        )
        product_24 = self.env.ref(
            'cybertech_warranty.product_warranty_extend_24',
            raise_if_not_found=False,
        )
        if not product_12 and not product_24:
            raise UserError(_('Chưa cấu hình sản phẩm dịch vụ gia hạn trong hệ thống.'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Báo giá gia hạn bảo hành'),
            'res_model': 'sale.order',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_partner_id': self.partner_id.id,
                'default_warranty_coverage_id': self.id,
                'default_warranty_lot_id': self.lot_id.id,
            },
        }

    @api.model
    def _cron_warranty_expiry_notice(self):
        today = fields.Date.context_today(self)
        horizon = today + timedelta(days=EXPIRING_THRESHOLD_DAYS)
        coverages = self.search([
            ('warranty_end', '!=', False),
            ('warranty_end', '>=', today),
            ('warranty_end', '<=', horizon),
        ])
        template = self.env.ref(
            'cybertech_warranty.email_template_warranty_expiry',
            raise_if_not_found=False,
        )
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        group_sales = self.env.ref('cybertech_warranty.group_warranty_user', raise_if_not_found=False)

        for cov in coverages:
            days = (cov.warranty_end - today).days
            if cov.days_remaining != days or cov.warranty_alert != ALERT_EXPIRING:
                cov.write({
                    'days_remaining': days,
                    'warranty_alert': ALERT_EXPIRING,
                })

            milestone = False
            sent_vals = {}
            if days <= 7 and not cov.notice_7d_sent:
                milestone = 7
                sent_vals = {
                    'notice_7d_sent': True,
                    'notice_15d_sent': True,
                    'notice_30d_sent': True,
                }
            elif days <= 15 and not cov.notice_15d_sent:
                milestone = 15
                sent_vals = {
                    'notice_15d_sent': True,
                    'notice_30d_sent': True,
                }
            elif days <= 30 and not cov.notice_30d_sent:
                milestone = 30
                sent_vals = {'notice_30d_sent': True}

            if not milestone:
                continue

            email_status = _('khách hàng chưa có email')
            if template and cov.partner_id.email:
                template.with_context(
                    expiry_milestone=milestone,
                    days_left=days,
                ).send_mail(
                    cov.id,
                    force_send=False,
                    email_values={'email_to': cov.partner_id.email},
                )
                email_status = _('đã tạo email gửi tới %s', cov.partner_id.email)

            body = _(
                '[Đợt %(milestone)s ngày] Serial %(serial)s của %(partner)s còn %(days)s ngày bảo hành '
                '(hạn %(end)s) — %(email_status)s. Có thể đề xuất dịch vụ gia hạn thêm 1 hoặc 2 năm.',
                milestone=milestone,
                serial=cov.lot_id.name,
                partner=cov.partner_id.display_name,
                days=days,
                end=cov.warranty_end,
                email_status=email_status,
            )
            cov.message_post(body=body, subtype_xmlid='mail.mt_note')

            if not cov.expiry_notice_sent:
                if activity_type and group_sales:
                    cov.activity_schedule(
                        activity_type_id=activity_type.id,
                        summary=_('Bảo hành sắp hết — liên hệ gia hạn'),
                        note=body,
                        user_id=self.env.user.id,
                    )
                sent_vals['expiry_notice_sent'] = True

            cov.write(sent_vals)

    def _reset_expiry_notice_if_needed(self):
        for cov in self:
            if cov.warranty_alert != ALERT_EXPIRING and (
                cov.expiry_notice_sent
                or cov.notice_30d_sent
                or cov.notice_15d_sent
                or cov.notice_7d_sent
            ):
                cov.write({
                    'expiry_notice_sent': False,
                    'notice_30d_sent': False,
                    'notice_15d_sent': False,
                    'notice_7d_sent': False,
                })

    def _get_portal_token(self):
        self.ensure_one()
        secret = self.env['ir.config_parameter'].sudo().get_param('database.secret', 'cybertech-warranty')
        msg = f'{self.id}:{self.lot_id.id}'.encode()
        return hmac.new(secret.encode(), msg, hashlib.sha256).hexdigest()[:24]

    def get_extend_portal_url(self):
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url', 'http://localhost:8069').rstrip('/')
        return f'{base_url}/warranty/extend/{self.id}?token={self._get_portal_token()}'