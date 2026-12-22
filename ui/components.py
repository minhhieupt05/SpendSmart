"""Các khối giao diện dùng lại giữa các trang."""
import calendar
from html import escape
from datetime import timedelta

import streamlit as st

from ui.format import CATEGORIES, money, month_label, short_date, short_money, today
from ui.icons import icon


def sample_csv(until):
    """Dữ liệu mẫu: tháng trước và tháng này, tính đến hôm nay."""
    pattern = [(1, "Tiền nhà", 3500000), (2, "Đi chợ đầu tháng", 620000), (3, "Đổ xăng", 90000),
               (4, "Cà phê với bạn", 85000), (5, "Tiền điện", 410000), (6, "Internet", 220000),
               (8, "Siêu thị WinMart", 540000), (9, "Áo khoác", 450000), (11, "Grab đi làm", 68000),
               (12, "Xem phim CGV", 210000), (13, "Cơm trưa cả tuần", 350000), (14, "Thuốc cảm", 120000),
               (16, "Đi chợ", 480000), (18, "Shopee", 390000), (20, "Lẩu cuối tuần", 420000),
               (23, "Đổ xăng", 90000), (25, "Quà sinh nhật", 500000), (27, "Siêu thị", 610000)]
    previous = until.replace(day=1) - timedelta(days=1)
    lines = ["date,description,amount"]
    for month in (previous, until):
        lines += [f"{month.replace(day=d)},{text},{amount}"
                  for d, text, amount in pattern if month.replace(day=d) <= until]
    return "\n".join(lines)



# ---------- Trang vở ----------
def sheet(result, label, is_current):
    """Câu kết luận và thanh chi tiêu so với ngân sách."""
    total, budget, forecast = result["total"], result["budget"], result["forecast"]
    this_month = "Tháng này" if is_current else label
    detail = ""

    if total > budget:
        verdict = f"{this_month} bạn đã chi vượt ngân sách {short_money(total - budget)}."
        if forecast:
            detail = f"Đến cuối tháng, tổng chi có thể lên khoảng {short_money(forecast['estimate'])}."
    elif forecast:
        gap = forecast["estimate"] - budget
        verdict = (f"Tháng này bạn có thể vượt ngân sách khoảng {short_money(gap)}." if gap > 0
                   else f"Tháng này bạn có thể còn dư khoảng {short_money(-gap)}.")
        percent = min(99, max(1, round(forecast["over_probability"] * 100)))
        detail = f"Khả năng vượt ngân sách: {percent}%."
        if gap <= 0 and percent >= 30:
            detail += " Vẫn khá sát, nên để ý các khoản chi còn lại."
    elif result["status"] == "finished":
        verdict = f"{label} bạn còn dư {short_money(budget - total)}."
    else:
        verdict = f"Tháng này bạn đã chi {short_money(total)}, còn {short_money(budget - total)}."
        detail = {
            "too_early": "Từ ngày 15, bạn sẽ thấy ước tính chi tiêu cuối tháng ở đây.",
            "needs_first_half": "Ghi thêm các khoản đã chi từ ngày 1 đến 15 để xem ước tính cuối tháng.",
            "needs_previous_month": "Nhập tổng chi tháng trước ở trang Hồ sơ & ngân sách để xem ước tính cuối tháng.",
        }[result["status"]]

    scale = max(budget, total, forecast["high"] if forecast else 0) * 1.06
    at = lambda amount: f"{amount / scale * 100:.2f}%"
    marks = f'<div class="spent" style="width:{at(total)}"></div>'
    key = f"<span><i></i>Đã chi {money(total)}</span>"
    if forecast and forecast["high"] > total:
        low = max(forecast["low"], total)
        marks += (f'<div class="range" style="left:{at(low)};width:{at(forecast["high"] - low)}"></div>'
                  f'<div class="estimate" style="left:{at(forecast["estimate"])}"></div>')
        key += (f'<span><i class="tick"></i>Ước tính cuối tháng {short_money(forecast["estimate"])}</span>'
                f'<span><i class="hatch"></i>Khoảng dễ xảy ra: {short_money(low)} đến '
                f'{short_money(forecast["high"])}</span>')
    side = " near-start" if budget / scale < 0.5 else ""
    marks += (f'<div class="limit{side}" style="left:{at(budget)}">'
              f'<span class="limit-label">Ngân sách {short_money(budget)}</span></div>')
    if detail:
        detail = f'<p class="detail">{detail}</p>'
    tone, tag = status_tone(result)
    over = " over" if total > budget else ""
    st.html(f'<section class="sheet tone-{tone}{over}"><div class="sheet-top"><span class="pill">'
            f'<span class="dot"></span>{tag}</span><span class="sheet-month">{icon("calendar", 15)}'
            f'{label}</span></div><h2 class="verdict">{verdict}</h2>{detail}'
            f'<div class="track" aria-hidden="true"><div class="rail"></div>{marks}</div>'
            f'<div class="key">{key}</div></section>')


def status_tone(result):
    """Màu và nhãn ngắn cho tình trạng tháng: ok, warn hoặc danger."""
    total, budget, forecast = result["total"], result["budget"], result["forecast"]
    if total > budget:
        return "danger", "Đã vượt ngân sách"
    if forecast:
        if forecast["estimate"] > budget:
            return "danger", "Có nguy cơ vượt"
        if forecast["over_probability"] >= 0.3:
            return "warn", "Cần để ý"
        return "ok", "Trong tầm kiểm soát"
    if result["status"] == "finished":
        return "ok", "Đã khép tháng"
    if total >= budget * 0.85:
        return "warn", "Sắp chạm ngân sách"
    return "ok", "Trong tầm kiểm soát"


def stat_cards(result, month, is_current):
    """Bốn thẻ số liệu chính dưới trang vở."""
    total, budget, forecast = result["total"], result["budget"], result["forecast"]
    tone, _ = status_tone(result)
    used = total / budget
    left = budget - total

    spent_tone = "danger" if total > budget else "warn" if used >= 0.85 else "neutral"
    cards = [("wallet", "Đã chi", money(total), f"{used * 100:.0f}% ngân sách",
              f'<div class="meter"><div style="width:{min(used, 1) * 100:.1f}%"></div></div>', spent_tone)]
    if left >= 0:
        cards.append(("coins", "Còn lại", money(left), f"trên ngân sách {short_money(budget)}", "", "ok"))
    else:
        cards.append(("coins", "Đã vượt", money(-left), f"so với ngân sách {short_money(budget)}", "", "danger"))

    if is_current:
        year, number = map(int, month.split("-"))
        days_left = calendar.monthrange(year, number)[1] - today().day + 1
        per_day = max(left, 0) / days_left
        cards.append(("calendar", "Mỗi ngày còn chi được", money(per_day),
                      f"trong {days_left} ngày còn lại", "", "warn" if left <= 0 else "neutral"))
    else:
        previous = result["previous_month_spending"]
        cards.append(("calendar", "Tháng trước", money(previous) if previous else "Chưa có",
                      "tổng chi để so sánh", "", "neutral"))

    if forecast:
        percent = min(99, max(1, round(forecast["over_probability"] * 100)))
        cards.append(("trend", "Ước tính cuối tháng", money(forecast["estimate"]),
                      f"khả năng vượt {percent}%", "", tone))
    else:
        hint = {"finished": "tháng đã kết thúc", "too_early": "có từ ngày 15",
                "needs_first_half": "cần chi tiêu ngày 1 đến 15",
                "needs_previous_month": "cần tổng chi tháng trước"}.get(result["status"], "")
        cards.append(("trend", "Ước tính cuối tháng", "Chưa có", hint, "", "neutral"))

    html = "".join(
        f'<div class="stat tone-{t}"><div class="stat-head"><span class="stat-icon">{icon(i, 16)}</span>'
        f'{title}</div><div class="stat-value">{value}</div><div class="stat-sub">{sub}</div>{extra}</div>'
        for i, title, value, sub, extra, t in cards)
    st.html(f'<div class="stats">{html}</div>')


def group_table(by_category, total):
    largest = max(by_category.values()) or 1
    rows = ""
    for key, amount in sorted(by_category.items(), key=lambda kv: -kv[1]):
        slug = key.replace(" ", "-")
        share = f"{amount / total * 100:.0f}%" if total else "0%"
        fill = f'<div class="fill" style="width:{amount / largest * 100:.1f}%"></div>' if amount else ""
        rows += (f'<li class="group cat-{slug}{" empty" if not amount else ""}">'
                 f'<span class="cat-icon">{icon(key, 16)}</span>'
                 f'<div class="group-main"><div class="group-line"><span class="name">{CATEGORIES[key]}</span>'
                 f'<span class="sum">{money(amount)}</span></div>'
                 f'<div class="group-line"><div class="bar">{fill}</div><span class="share">{share}</span></div>'
                 f'</div></li>')
    st.html(f'<ul class="groups">{rows}</ul>')


def card_title(name, title, note=""):
    note = f'<span class="card-note">{note}</span>' if note else ""
    st.html(f'<div class="card-title"><span class="card-icon">{icon(name, 18)}</span>'
            f'<h3>{title}</h3>{note}</div>')




# ---------- Bố cục trang ----------
def page_header(name, title, subtitle, state=None):
    """Tiêu đề trang; nếu truyền state thì có thêm ô chọn tháng ở bên phải. Trả về tháng đang xem."""
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    left.html(f'<header class="page-head"><span class="page-icon">{icon(name, 20)}</span><div>'
              f'<h1>{title}</h1><p>{subtitle}</p></div></header>')
    if state is None:
        return None
    months = state.months()
    current = state.current_month()
    picked = right.selectbox("Xem tháng", months, index=months.index(current), format_func=month_label,
                             key=f"month-{title}")
    state.month = picked
    return picked


def recent_list(items, empty="Chưa có khoản chi nào."):
    if not items:
        st.html(f'<p class="muted-note">{empty}</p>')
        return
    rows = "".join(
        f'<li class="recent cat-{t["category"].replace(" ", "-")}">'
        f'<span class="cat-icon">{icon(t["category"], 16)}</span>'
        f'<div class="recent-main"><b>{escape(t["description"])}</b>'
        f'<small>{CATEGORIES[t["category"]]} · {short_date(t["date"])}</small></div>'
        f'<span class="recent-amount">{money(t["amount"])}</span></li>' for t in items)
    st.html(f'<ul class="recents">{rows}</ul>')


def empty_state(label):
    steps = [("user", "Đặt ngân sách", "Nhập thu nhập và ngân sách ở trang Hồ sơ & ngân sách."),
             ("pencil", "Ghi khoản chi", "Nhập tay hoặc tải file CSV, ứng dụng tự phân loại."),
             ("trend", "Xem ước tính", "Từ ngày 15, biết trước cuối tháng có vượt hay không.")]
    steps = "".join(f'<li><span class="step-icon">{icon(i, 18)}</span><b>{n}. {t}</b><span>{d}</span></li>'
                    for n, (i, t, d) in enumerate(steps, 1))
    st.html('<section class="sheet empty"><div class="sheet-top"><span class="pill"><span class="dot">'
            f'</span>Bắt đầu</span></div><h2 class="verdict">Ghi khoản chi đầu tiên để bắt đầu theo dõi '
            f'{label.lower()}.</h2><ol class="steps">{steps}</ol></section>')


def sidebar_summary(state):
    """Thẻ nhỏ dưới menu: đã chi tháng này so với ngân sách, tính ngay tại trình duyệt."""
    spent, budget = state.spent(state.this_month), state.profile["monthly_budget"]
    used = spent / budget
    tone = "danger" if used > 1 else "warn" if used >= 0.85 else "ok"
    st.html(f'<div class="side-summary tone-{tone}"><small>Tháng {int(state.this_month[5:])} đã chi</small>'
            f'<b>{short_money(spent) if spent else "0đ"}</b>'
            f'<div class="meter"><div style="width:{min(used, 1) * 100:.1f}%"></div></div>'
            f'<small>{used * 100:.0f}% ngân sách {short_money(budget)}</small></div>')
