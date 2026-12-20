"""Giao diện SpendSmart. Chạy server trước, rồi: streamlit run app.py"""
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API_URL = os.environ.get("SPENDSMART_API_URL", "http://127.0.0.1:8000").rstrip("/")

CATEGORIES = {
    "food": "Ăn uống", "transport": "Đi lại", "shopping": "Mua sắm",
    "rent and bills": "Nhà và hóa đơn", "entertainment": "Giải trí", "other": "Khác",
}
CATEGORY_KEYS = {label: key for key, label in CATEGORIES.items()}
GENDERS = {"female": "Nữ", "male": "Nam"}
AGES = {"18-24": "18 đến 24", "25-34": "25 đến 34", "35-44": "35 đến 44", "45+": "Từ 45"}
JOBS = {"office worker": "Nhân viên văn phòng", "student": "Sinh viên", "business owner": "Chủ kinh doanh",
        "freelancer": "Làm tự do", "retired": "Đã nghỉ hưu"}
CITIES = {"ho chi minh": "TP. Hồ Chí Minh", "ha noi": "Hà Nội", "da nang": "Đà Nẵng", "other": "Nơi khác"}
HOUSEHOLDS = {"single": "Một mình", "couple": "Hai vợ chồng", "family with kids": "Gia đình có con"}
FIELD_NAMES = {"monthly income": "thu nhập", "monthly budget": "ngân sách",
               "previous month spending": "chi tiêu tháng trước", "spent first 15 days": "chi tiêu 15 ngày đầu"}
TEMPLATE = ("date,description,amount,category\n"
            "2026-12-01,Tiền nhà,3500000,Nhà và hóa đơn\n"
            "2026-12-02,Grab đi làm,45000,\n")


# ---------- Tiện ích ----------
def money(amount):
    return f"{amount:,.0f}".replace(",", ".") + "đ"


def short_money(amount):
    if amount >= 999_500:
        return f"{amount / 1e6:.1f}".replace(".0", "").replace(".", ",") + " triệu"
    if amount >= 1000:
        return f"{amount / 1e3:.0f} nghìn"
    return money(amount)


def call_api(path, **kwargs):
    """Gọi server; khi lỗi thì báo cách xử lý và trả về None."""
    try:
        response = requests.post(API_URL + path, timeout=20, **kwargs)
    except requests.RequestException:
        st.error("Không kết nối được máy chủ. Hãy chạy `uvicorn api:app --port 8000` rồi thử lại.")
        return None
    if response.ok:
        return response.json()
    try:
        detail = response.json()["detail"]
    except (ValueError, KeyError, TypeError):
        detail = None
    st.error(detail if isinstance(detail, str) else
             f"Máy chủ không xử lý được yêu cầu (mã {response.status_code}). Hãy kiểm tra lại thông tin đã nhập.")
    return None


def add_transactions(items):
    for item in items:
        st.session_state.last_id += 1
        st.session_state.transactions[st.session_state.last_id] = item


def identity(item):
    return item["date"], item["description"], item["amount"]


def sample_csv(today):
    """Dữ liệu mẫu: tháng trước và tháng này, tính đến hôm nay."""
    pattern = [(1, "Tiền nhà", 3500000), (2, "Đi chợ đầu tháng", 620000), (3, "Đổ xăng", 90000),
               (4, "Cà phê với bạn", 85000), (5, "Tiền điện", 410000), (6, "Internet", 220000),
               (8, "Siêu thị WinMart", 540000), (9, "Áo khoác", 450000), (11, "Grab đi làm", 68000),
               (12, "Xem phim CGV", 210000), (13, "Cơm trưa cả tuần", 350000), (14, "Thuốc cảm", 120000),
               (16, "Đi chợ", 480000), (18, "Shopee", 390000), (20, "Lẩu cuối tuần", 420000),
               (23, "Đổ xăng", 90000), (25, "Quà sinh nhật", 500000), (27, "Siêu thị", 610000)]
    previous = today.replace(day=1) - timedelta(days=1)
    lines = ["date,description,amount"]
    for month in (previous, today):
        lines += [f"{month.replace(day=d)},{text},{amount}"
                  for d, text, amount in pattern if month.replace(day=d) <= today]
    return "\n".join(lines)


# ---------- Trang vở ----------
def sheet(result, month_label, is_current):
    """Câu kết luận và thanh chi tiêu so với ngân sách."""
    total, budget, forecast = result["total"], result["budget"], result["forecast"]
    this_month = "Tháng này" if is_current else month_label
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
        verdict = f"{month_label} bạn còn dư {short_money(budget - total)}."
    else:
        verdict = f"Tháng này bạn đã chi {short_money(total)}, còn {short_money(budget - total)}."
        detail = {
            "too_early": "Từ ngày 15, bạn sẽ thấy ước tính chi tiêu cuối tháng ở đây.",
            "needs_first_half": "Ghi thêm các khoản đã chi từ ngày 1 đến 15 để xem ước tính cuối tháng.",
            "needs_previous_month": "Nhập tổng chi tháng trước ở mục thông tin của bạn để xem ước tính cuối tháng.",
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
    st.html(f'<section class="sheet"><h2 class="verdict">{verdict}</h2>{detail}'
            f'<div class="track" aria-hidden="true">{marks}</div><div class="key">{key}</div></section>')


def group_table(by_category, total):
    largest = max(by_category.values()) or 1
    rows = ""
    for key, amount in sorted(by_category.items(), key=lambda kv: -kv[1]):
        bar = f'<div style="width:{amount / largest * 100:.1f}%"></div>' if amount else '<div class="none"></div>'
        share = f"{amount / total * 100:.0f}%" if total else "0%"
        rows += (f'<tr><td class="name">{CATEGORIES[key]}</td><td class="bar">{bar}</td>'
                 f'<td class="sum">{money(amount)}</td><td class="share">{share}</td></tr>')
    st.html(f'<table class="groups"><tbody>{rows}</tbody></table>')


# ---------- Các phần nhập liệu ----------
def profile_form():
    with st.sidebar:
        st.subheader("Thông tin của bạn")
        income = st.number_input("Thu nhập mỗi tháng (đồng)", 1_000, 10**12, 18_000_000, 500_000)
        st.caption(money(income))
        budget = st.number_input("Ngân sách mỗi tháng (đồng)", 1_000, 10**12, 10_000_000, 500_000)
        st.caption(money(budget))
        previous = st.number_input("Tổng chi tháng trước (đồng)", 1_000, 10**12, None, 500_000,
                                   placeholder="Tự cộng từ giao dịch",
                                   help="Chỉ cần nhập nếu bạn chưa ghi đủ giao dịch của tháng trước.")
        if previous:
            st.caption(money(previous))
        pick = lambda label, options: st.selectbox(label, options, format_func=options.get)
        household = pick("Bạn sống cùng ai", HOUSEHOLDS)
        job = pick("Công việc", JOBS)
        age = pick("Độ tuổi", AGES)
        gender = pick("Giới tính", GENDERS)
        city = pick("Nơi ở", CITIES)
        habit = st.checkbox("Tôi thường theo dõi ngân sách")
    return {"monthly_income": income, "monthly_budget": budget, "previous_month_spending": previous,
            "gender": gender, "age_group": age, "occupation": job, "city": city, "household": household,
            "budget_habit": "active" if habit else "none"}


def manual_form(today):
    with st.form("manual", clear_on_submit=True, border=False):
        description = st.text_input("Mô tả", max_chars=200, placeholder="Ví dụ: Grab đi làm")
        left, right = st.columns(2)
        amount = left.number_input("Số tiền (đồng)", 1, 10**12, None, 1000, placeholder="45000")
        day = right.date_input("Ngày", today, max_value=today, format="DD/MM/YYYY")
        category = st.selectbox("Nhóm", [None, *CATEGORIES],
                                format_func=lambda c: CATEGORIES.get(c, "Tự phân loại theo mô tả"))
        submitted = st.form_submit_button("Ghi khoản chi", type="primary")
    if not submitted:
        return
    if not description.strip() or not amount or not day:
        st.warning("Hãy điền mô tả, số tiền và ngày.")
        return
    item = call_api("/transactions/classify", json={
        "date": day.isoformat(), "description": description.strip(), "amount": amount, "category": category})
    if item:
        add_transactions([item])
        st.session_state.notice = f"Đã ghi {money(amount)} vào nhóm {CATEGORIES[item['category']]}."
        st.session_state.go_to_month = item["date"][:7]
        st.rerun()


def import_form():
    file = st.file_uploader("File CSV có các cột date, description, amount", type="csv",
                            key=f"upload{st.session_state.upload_key}",
                            help="Cột category không bắt buộc. Bỏ trống thì ứng dụng tự phân loại.")
    st.download_button("Tải file mẫu", TEMPLATE.encode("utf-8-sig"), "mau_giao_dich.csv", "text/csv")
    if not file:
        return
    result = call_api("/transactions/import", files={"file": (file.name, file.getvalue(), "text/csv")})
    if not result:
        return

    # Giao dịch trùng: so theo số lần xuất hiện, để hai ly cà phê giống nhau trong file vẫn được giữ
    existing = Counter(identity(t) for t in st.session_state.transactions.values())
    new, repeated = [], []
    for item in result["transactions"]:
        if existing[identity(item)] > 0:
            existing[identity(item)] -= 1
            repeated.append(item)
        else:
            new.append(item)

    if result["errors"]:
        with st.expander(f"{len(result['errors'])} dòng sẽ bị bỏ qua"):
            st.dataframe(pd.DataFrame(result["errors"]).rename(columns={"line": "Dòng", "reason": "Lý do"}),
                         hide_index=True)
    if repeated and st.checkbox(f"Nhập cả {len(repeated)} khoản trùng với khoản đã ghi"):
        new += repeated
    if not new:
        st.info("File không có khoản chi mới nào để nhập.")
    elif st.button(f"Nhập {len(new)} khoản chi", type="primary"):
        add_transactions(new)
        st.session_state.upload_key += 1
        st.session_state.notice = f"Đã nhập {len(new)} khoản chi."
        st.session_state.go_to_month = max(t["date"] for t in new)[:7]
        st.rerun()


def transaction_table(month):
    rows = {i: t for i, t in st.session_state.transactions.items() if t["date"].startswith(month)}
    unknown = sum(not t["recognized"] for t in rows.values())
    if unknown:
        st.info(f"{unknown} khoản chưa nhận ra nên đang ở nhóm Khác. Bấm vào ô Nhóm để chọn lại.")
    order = sorted(rows, key=lambda i: (rows[i]["date"], i), reverse=True)
    table = pd.DataFrame({
        "Ngày": [date.fromisoformat(rows[i]["date"]) for i in order],
        "Mô tả": [rows[i]["description"] for i in order],
        "Số tiền": [rows[i]["amount"] for i in order],
        "Nhóm": [CATEGORIES[rows[i]["category"]] for i in order],
        "Xóa": False,
    }, index=order)
    edited = st.data_editor(
        table, hide_index=True, width="stretch", disabled=["Ngày", "Mô tả", "Số tiền"],
        key=f"table{month}{st.session_state.table_key}",
        column_config={
            "Ngày": st.column_config.DateColumn(format="DD/MM/YYYY", width="small"),
            "Số tiền": st.column_config.NumberColumn(format="localized", width="small"),
            "Nhóm": st.column_config.SelectboxColumn(options=list(CATEGORY_KEYS), required=True),
            "Xóa": st.column_config.CheckboxColumn(width="small"),
        })

    moved = edited.index[edited["Nhóm"] != table["Nhóm"]]
    if len(moved):
        for i in moved:
            st.session_state.transactions[i] |= {"category": CATEGORY_KEYS[edited.at[i, "Nhóm"]], "recognized": True}
        st.session_state.table_key += 1
        st.rerun()

    left, right = st.columns(2)
    marked = edited.index[edited["Xóa"]]
    if len(marked) and right.button(f"Xóa {len(marked)} khoản đã chọn"):
        for i in marked:
            del st.session_state.transactions[i]
        st.session_state.table_key += 1
        st.session_state.notice = f"Đã xóa {len(marked)} khoản chi."
        st.rerun()
    everything = pd.DataFrame(st.session_state.transactions.values())
    everything = everything[["date", "description", "amount", "category"]].sort_values("date")
    left.download_button("Tải tất cả giao dịch", everything.to_csv(index=False).encode("utf-8-sig"),
                          "giao_dich.csv", "text/csv")


# ---------- Trang chính ----------
def main():
    st.set_page_config(page_title="SpendSmart", page_icon="📒", layout="wide")
    st.html(Path(__file__).parent / "style.css")
    state = st.session_state
    state.setdefault("transactions", {})
    for name in ("last_id", "upload_key", "table_key"):
        state.setdefault(name, 0)
    if notice := state.pop("notice", None):
        st.toast(notice)

    today = datetime.now(timezone(timedelta(hours=7))).date()
    this_month = today.isoformat()[:7]
    profile = profile_form()

    months = sorted({this_month, *(t["date"][:7] for t in state.transactions.values())}, reverse=True)
    if (target := state.pop("go_to_month", None)) in months:
        state.month = target
    if state.get("month") not in months:
        state.month = this_month
    label = lambda m: f"Tháng {int(m[5:])}/{m[:4]}"
    left, right = st.columns([3, 1], vertical_alignment="bottom")
    left.title("SpendSmart")
    month = right.selectbox("Xem tháng", months, format_func=label, key="month")

    has_rows = any(t["date"].startswith(month) for t in state.transactions.values())
    if has_rows:
        # Chỉ gửi tháng đang xem và tháng trước đó
        year, number = map(int, month.split("-"))
        previous = (date(year, number, 1) - timedelta(days=1)).isoformat()[:7]
        result = call_api("/analyze", json={
            "month": month, "profile": profile,
            "transactions": [t for t in state.transactions.values() if t["date"][:7] in (month, previous)]})
        if result:
            sheet(result, label(month), month == this_month)
            if result["forecast"] and result["forecast"]["outside_training_range"]:
                names = ", ".join(FIELD_NAMES[c] for c in result["forecast"]["outside_training_range"])
                st.warning(f"Ước tính có thể lệch nhiều vì {names} nằm ngoài khoảng mà mô hình đã học.")
            if result["status"] == "ready":
                st.caption("Ước tính dựa trên các khoản chi từ ngày 1 đến 15, nên hãy ghi đủ nửa đầu tháng.")
    else:
        result = None
        st.html('<section class="sheet"><h2 class="verdict">Ghi khoản chi đầu tiên để bắt đầu theo dõi '
                f'{label(month).lower()}.</h2></section>')
        if st.button("Xem thử với dữ liệu mẫu"):
            loaded = call_api("/transactions/import",
                              files={"file": ("mau.csv", sample_csv(today).encode(), "text/csv")})
            if loaded:
                add_transactions(loaded["transactions"])
                st.rerun()

    st.space("small")
    entry, groups = st.columns(2, gap="large")
    with entry:
        st.subheader("Thêm khoản chi")
        manual, upload = st.tabs(["Nhập tay", "Nhập từ CSV"])
        with manual:
            manual_form(today)
        with upload:
            import_form()
    if result:
        with groups:
            st.subheader("Tổng theo nhóm")
            group_table(result["by_category"], result["total"])
    if has_rows:
        st.subheader(f"Các khoản chi {label(month).lower()}")
        transaction_table(month)
        st.caption("Dữ liệu mất khi bạn tải lại trang. Hãy tải tất cả giao dịch về để lần sau nhập lại.")


main()
