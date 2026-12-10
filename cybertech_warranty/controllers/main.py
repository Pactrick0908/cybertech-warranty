from dateutil.relativedelta import relativedelta
from markupsafe import escape

from odoo import Command, http
from odoo.http import request


STATE_LABELS = {
    'new': ('Mới tiếp nhận', '#0dcaf0'),
    'checking': ('Đang kiểm tra', '#ffc107'),
    'done': ('Hoàn thành', '#198754'),
    'rejected': ('Từ chối', '#dc3545'),
}

ALERT_LABELS = {
    'valid': ('Còn bảo hành', '#198754'),
    'expiring_soon': ('Sắp hết hạn', '#fd7e14'),
    'expired': ('Hết bảo hành', '#dc3545'),
    'unknown': ('Chưa đủ dữ liệu', '#6c757d'),
}

BASE_CSS = """
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f4f6f9; margin: 0; padding: 24px 16px; color: #1f2937; }
    .container { max-width: 760px; margin: 0 auto; }
    .hero { background: #111827; color: #fff; padding: 24px; border-radius: 12px; margin-bottom: 20px; }
    .hero h1 { margin: 0 0 6px; font-size: 22px; }
    .hero p { margin: 0; color: #9ca3af; font-size: 14px; }
    .search-box { display: flex; gap: 8px; margin-top: 16px; }
    .search-box input { flex: 1; padding: 12px 14px; border: none; border-radius: 8px; font-size: 15px; }
    .search-box button { padding: 12px 20px; background: #2563eb; color: #fff; border: none; border-radius: 8px; font-weight: 600; cursor: pointer; }
    .card { background: #fff; border-radius: 10px; padding: 16px; margin-bottom: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
    .row-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }
    .badge { color: #fff; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }
    .meta { font-size: 14px; color: #4b5563; margin-top: 4px; }
    .empty { background: #fff; padding: 20px; border-radius: 10px; text-align: center; color: #6b7280; }
    h3 { margin: 18px 0 10px; font-size: 16px; color: #111827; }
    .plans { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 14px; }
    .plan-card { background: #fff; border: 2px solid #e5e7eb; border-radius: 12px; padding: 20px; display: flex; flex-direction: column; justify-content: space-between; }
    .plan-card.highlight { border-color: #2563eb; }
    .price { font-size: 24px; font-weight: 700; color: #2563eb; margin: 10px 0; }
    .btn { display: inline-block; text-align: center; padding: 10px 16px; border-radius: 8px; font-weight: 600; text-decoration: none; cursor: pointer; border: none; font-size: 14px; }
    .btn-primary { background: #2563eb; color: #fff; }
    .btn-success { background: #16a34a; color: #fff; }
    .btn-outline { background: #fff; color: #374151; border: 1px solid #d1d5db; }
    table.bill { width: 100%; border-collapse: collapse; margin: 12px 0; }
    table.bill td { padding: 10px; border-bottom: 1px solid #e5e7eb; font-size: 14px; }
    .success-box { background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; padding: 16px; border-radius: 10px; margin-bottom: 16px; }
"""


def _wrap_html(title, body):
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <title>{escape(title)}</title>
    <style>{BASE_CSS}</style>
</head>
<body>
    <div class="container">{body}</div>
</body>
</html>"""


class WarrantyPublicController(http.Controller):

    @http.route(['/warranty/check'], type='http', auth='public', website=False, csrf=False)
    def warranty_check(self, query='', serial='', **kwargs):
        search_term = (query or serial or '').strip()
        coverages = request.env['cybertech.warranty.coverage'].sudo()
        tickets = request.env['cybertech.warranty'].sudo()

        if search_term:
            coverages = coverages.search([
                '|', '|',
                ('lot_id.name', 'ilike', search_term),
                ('partner_id.phone', 'ilike', search_term),
                ('partner_id.email', 'ilike', search_term),
            ], limit=10)
            tickets = tickets.search([
                '|', '|', '|',
                ('name', 'ilike', search_term),
                ('lot_id.name', 'ilike', search_term),
                ('partner_id.phone', 'ilike', search_term),
                ('partner_id.email', 'ilike', search_term),
            ], order='id desc', limit=20)

        html = self._render_check_page(search_term, coverages, tickets)
        return request.make_response(html, headers=[('Content-Type', 'text/html; charset=utf-8')])

    def _render_check_page(self, search_term, coverages, tickets):
        q_esc = escape(search_term)
        coverage_rows = ''
        for cov in coverages:
            label, color = ALERT_LABELS.get(cov.warranty_alert, ('Không rõ', '#6c757d'))
            extend_url = escape(f'/warranty/extend/{cov.id}?token={cov._get_portal_token()}')
            coverage_rows += f"""
            <div class="card">
                <div class="row-top">
                    <strong>Serial: {escape(cov.lot_id.name or '')}</strong>
                    <span class="badge" style="background:{color}">{escape(label)}</span>
                </div>
                <div class="meta">Sản phẩm: <b>{escape(cov.product_id.display_name or '')}</b></div>
                <div class="meta">Khách hàng: {escape(cov.partner_id.name or '')}</div>
                <div class="meta">Ngày vào bảo hành: {escape(str(cov.warranty_start_date or ''))} &bull;
                    Hạn bảo hành: <b>{escape(str(cov.warranty_end or ''))}</b> &bull;
                    Còn lại: <b>{cov.days_remaining} ngày</b>
                </div>
                <div style="margin-top: 12px;">
                    <a class="btn btn-primary" href="{extend_url}">Gia hạn bảo hành ngay</a>
                </div>
            </div>"""

        ticket_rows = ''
        for tk in tickets:
            st_label, st_color = STATE_LABELS.get(tk.state, ('Không rõ', '#6c757d'))
            result_html = (
                f'<div class="meta">Kết quả xử lý: {escape(tk.result_note)}</div>'
                if tk.result_note else ''
            )
            ticket_rows += f"""
            <div class="card">
                <div class="row-top">
                    <strong>{escape(tk.name or '')} — Serial: {escape(tk.lot_id.name or 'N/A')}</strong>
                    <span class="badge" style="background:{st_color}">{escape(st_label)}</span>
                </div>
                <div class="meta">Sản phẩm: <b>{escape(tk.product_id.display_name or '')}</b></div>
                <div class="meta">Ngày tiếp nhận: {escape(str(tk.reception_date or ''))} &bull;
                    Loại lỗi: {escape(tk.fault_id.name or 'Chưa phân loại')}
                </div>
                {result_html}
            </div>"""

        results_html = ''
        if search_term:
            if not coverages and not tickets:
                results_html = '<div class="empty">Không tìm thấy hồ sơ bảo hành phù hợp. Vui lòng kiểm tra lại Số Serial hoặc Số điện thoại.</div>'
            else:
                if coverage_rows:
                    results_html += f'<h3>Hồ sơ thời hạn bảo hành</h3>{coverage_rows}'
                if ticket_rows:
                    results_html += f'<h3>Tiến độ phiếu bảo hành / sửa chữa</h3>{ticket_rows}'

        body = f"""
        <div class="hero">
            <h1>CYBERTECH — Tra cứu Bảo hành Trực tuyến</h1>
            <p>Không cần giữ phiếu giấy: nhập Số Serial, Mã phiếu, Số điện thoại hoặc Email để kiểm tra ngay.</p>
            <form class="search-box" method="get" action="/warranty/check">
                <input type="text" name="query" value="{q_esc}" placeholder="Nhập Số Serial, SĐT hoặc Mã phiếu..." required="required"/>
                <button type="submit">Tra cứu</button>
            </form>
        </div>
        {results_html}
        """
        return _wrap_html('Tra cứu Bảo hành CYBERTECH', body)

    def _get_verified_coverage(self, coverage_id, token):
        cov = request.env['cybertech.warranty.coverage'].sudo().browse(coverage_id)
        if not cov.exists() or token != cov._get_portal_token():
            return None
        return cov

    @http.route(['/warranty/extend/<int:coverage_id>'], type='http', auth='public', website=False, csrf=False)
    def warranty_extend_plans(self, coverage_id, token='', **kwargs):
        cov = self._get_verified_coverage(coverage_id, token)
        if not cov:
            return request.make_response(
                _wrap_html('Liên kết không hợp lệ', '<div class="empty">Liên kết gia hạn không hợp lệ hoặc đã hết hạn.</div>'),
                headers=[('Content-Type', 'text/html; charset=utf-8')],
                status=404,
            )

        plans = request.env['product.product'].sudo().search(
            [('is_warranty_extension', '=', True), ('sale_ok', '=', True)],
            order='warranty_extension_months asc',
        )
        plan_cards = ''
        for idx, plan in enumerate(plans):
            highlight = ' highlight' if idx == 0 else ''
            checkout_url = escape(
                f'/warranty/extend/{cov.id}/checkout?product_id={plan.id}&token={token}'
            )
            new_end = (
                cov.warranty_end + relativedelta(months=plan.warranty_extension_months)
                if cov.warranty_end else ''
            )
            plan_cards += f"""
            <div class="plan-card{highlight}">
                <div>
                    <strong style="font-size:17px;">{escape(plan.name)}</strong>
                    <div class="price">{plan.list_price:,.0f} VNĐ</div>
                    <div class="meta">Cộng thêm: <b>+{plan.warranty_extension_months} tháng</b> bảo hành</div>
                    <div class="meta">Hạn mới dự kiến: <b>{escape(str(new_end))}</b></div>
                </div>
                <div style="margin-top: 16px;">
                    <a class="btn btn-primary" style="width:100%; box-sizing:border-box;" href="{checkout_url}">Chọn gói này</a>
                </div>
            </div>"""

        body = f"""
        <div class="hero">
            <h1>Bảng giá Gia hạn Bảo hành PC</h1>
            <p>Serial: <b>{escape(cov.lot_id.name or '')}</b> &bull; {escape(cov.product_id.display_name or '')}</p>
        </div>
        <div class="card">
            <div class="meta">Khách hàng: <b>{escape(cov.partner_id.name or '')}</b> ({escape(cov.partner_id.email or 'Chưa có email')})</div>
            <div class="meta">Hạn bảo hành hiện tại: <b>{escape(str(cov.warranty_end or ''))}</b> &bull; Còn lại: <b>{cov.days_remaining} ngày</b></div>
        </div>
        <h3>Chọn gói gia hạn phù hợp</h3>
        <div class="plans">{plan_cards}</div>
        <div style="margin-top: 16px;">
            <a class="btn btn-outline" href="/warranty/check?query={escape(cov.lot_id.name or '')}">&larr; Quay lại tra cứu</a>
        </div>
        """
        return request.make_response(_wrap_html('Bảng giá Gia hạn CYBERTECH', body), headers=[('Content-Type', 'text/html; charset=utf-8')])

    @http.route(['/warranty/extend/<int:coverage_id>/checkout'], type='http', auth='public', website=False, csrf=False)
    def warranty_extend_checkout(self, coverage_id, product_id=0, token='', **kwargs):
        cov = self._get_verified_coverage(coverage_id, token)
        plan = request.env['product.product'].sudo().browse(int(product_id or 0))
        if not cov or not plan.exists() or not plan.is_warranty_extension:
            return request.make_response(
                _wrap_html('Không tìm thấy gói', '<div class="empty">Gói gia hạn không hợp lệ.</div>'),
                headers=[('Content-Type', 'text/html; charset=utf-8')],
                status=404,
            )

        new_end = (
            cov.warranty_end + relativedelta(months=plan.warranty_extension_months)
            if cov.warranty_end else ''
        )
        body = f"""
        <div class="hero">
            <h1>Thanh toán Gia hạn Bảo hành</h1>
            <p>Xác nhận thông tin đơn hàng và thanh toán trực tuyến</p>
        </div>
        <div class="card">
            <table class="bill">
                <tr><td>Khách hàng</td><td><b>{escape(cov.partner_id.name or '')}</b></td></tr>
                <tr><td>Email nhận Bill</td><td><b>{escape(cov.partner_id.email or 'Không có')}</b></td></tr>
                <tr><td>Thiết bị &amp; Serial</td><td><b>{escape(cov.product_id.display_name or '')}</b> ({escape(cov.lot_id.name or '')})</td></tr>
                <tr><td>Gói gia hạn đã chọn</td><td><b>{escape(plan.name)}</b> (+{plan.warranty_extension_months} tháng)</td></tr>
                <tr><td>Hạn bảo hành mới sau thanh toán</td><td><b style="color:#16a34a;">{escape(str(new_end))}</b></td></tr>
                <tr><td>Tổng thanh toán</td><td><b style="font-size:18px; color:#2563eb;">{plan.list_price:,.0f} VNĐ</b></td></tr>
            </table>
            <form method="post" action="/warranty/extend/{cov.id}/pay" style="margin-top: 16px; display:flex; gap:10px; flex-wrap:wrap;">
                <input type="hidden" name="token" value="{escape(token)}"/>
                <input type="hidden" name="product_id" value="{plan.id}"/>
                <button type="submit" class="btn btn-success">Xác nhận Thanh toán ngay</button>
                <a class="btn btn-outline" href="/warranty/extend/{cov.id}?token={escape(token)}">Chọn gói khác</a>
            </form>
        </div>
        """
        return request.make_response(_wrap_html('Thanh toán Gia hạn CYBERTECH', body), headers=[('Content-Type', 'text/html; charset=utf-8')])

    @http.route(['/warranty/extend/<int:coverage_id>/pay'], type='http', auth='public', website=False, methods=['POST'], csrf=False)
    def warranty_extend_pay(self, coverage_id, product_id=0, token='', **kwargs):
        cov = self._get_verified_coverage(coverage_id, token)
        plan = request.env['product.product'].sudo().browse(int(product_id or 0))
        if not cov or not plan.exists() or not plan.is_warranty_extension:
            return request.make_response(
                _wrap_html('Lỗi thanh toán', '<div class="empty">Thông tin thanh toán không hợp lệ.</div>'),
                headers=[('Content-Type', 'text/html; charset=utf-8')],
                status=400,
            )

        env = request.env
        company = cov.company_id
        order = env['sale.order'].sudo().create({
            'partner_id': cov.partner_id.id,
            'company_id': company.id,
            'warranty_coverage_id': cov.id,
            'order_line': [
                Command.create({
                    'product_id': plan.id,
                    'product_uom_qty': 1.0,
                    'warranty_lot_id': cov.lot_id.id,
                })
            ],
        })
        order.action_confirm()
        invoices = order._create_invoices()
        invoices.action_post()

        journal = env['account.journal'].sudo().search([
            ('type', 'in', ('bank', 'cash')),
            ('company_id', '=', company.id),
        ], limit=1)
        if journal and invoices:
            env['account.payment.register'].with_context(
                active_model='account.move',
                active_ids=invoices.ids,
            ).sudo().create({'journal_id': journal.id}).action_create_payments()

        cov.invalidate_recordset()
        inv_name = invoices[:1].name or order.name
        email_note = (
            f'Hóa đơn (Bill) và thông tin hạn bảo hành mới đã được gửi về email <b>{escape(cov.partner_id.email)}</b>.'
            if cov.partner_id.email
            else 'Khách hàng chưa có địa chỉ email.'
        )

        body = f"""
        <div class="hero">
            <h1>Thanh toán Thành công!</h1>
            <p>Cảm ơn Quý khách đã gia hạn bảo hành tại CYBERTECH</p>
        </div>
        <div class="success-box">
            <strong>Đã gia hạn thêm +{plan.warranty_extension_months} tháng bảo hành!</strong><br/>
            {email_note}
        </div>
        <div class="card">
            <table class="bill">
                <tr><td>Mã Hóa đơn (Bill)</td><td><b>{escape(inv_name)}</b> (Đơn hàng {escape(order.name)})</td></tr>
                <tr><td>Serial thiết bị</td><td><b>{escape(cov.lot_id.name or '')}</b></td></tr>
                <tr><td>Gói dịch vụ</td><td><b>{escape(plan.name)}</b></td></tr>
                <tr><td>Số tiền đã thanh toán</td><td><b>{invoices[:1].amount_total:,.0f} VNĐ</b></td></tr>
                <tr><td>Hạn bảo hành mới</td><td><b style="color:#16a34a;">{escape(str(cov.warranty_end or ''))}</b></td></tr>
                <tr><td>Số ngày bảo hành còn lại</td><td><b style="color:#16a34a; font-size:18px;">{cov.days_remaining} ngày</b></td></tr>
            </table>
            <div style="margin-top: 16px;">
                <a class="btn btn-primary" href="/warranty/check?query={escape(cov.lot_id.name or '')}">Xem lại Hồ sơ bảo hành</a>
            </div>
        </div>
        """
        return request.make_response(_wrap_html('Thanh toán Thành công - CYBERTECH', body), headers=[('Content-Type', 'text/html; charset=utf-8')])
