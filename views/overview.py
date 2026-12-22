"""Trang Tổng quan: kết luận của tháng, số liệu chính, tổng theo nhóm, khoản chi gần đây."""
import streamlit as st

from ui import client
from ui.components import (card_title, empty_state, group_table, page_header, recent_list, sample_csv,
                           sheet, stat_cards)
from ui.format import FIELD_NAMES, month_label, short_money, today
from ui.state import AppState

state = AppState.get()
month = page_header("home", "Tổng quan", "Tình hình chi tiêu và ước tính cuối tháng.", state)
label = month_label(month)
rows = state.rows(month)

if not rows:
    empty_state(label)
    actions = st.container(horizontal=True, vertical_alignment="center", gap="small")
    if actions.button("Xem thử với dữ liệu mẫu", type="primary", icon=":material/auto_awesome:"):
        loaded = client.import_csv("mau.csv", sample_csv(today()).encode())
        if loaded:
            state.add(loaded["transactions"], f"Đã nạp {len(loaded['transactions'])} khoản chi mẫu.")
            state.month = state.this_month
            st.rerun()
    actions.page_link("views/add_expense.py", label="Ghi khoản chi", icon=":material/add:")
    st.stop()

result = client.analyze(state.analysis_payload(month))
if not result:
    st.stop()

sheet(result, label, month == state.this_month)
stat_cards(result, month, month == state.this_month)
if result["forecast"] and result["forecast"]["outside_training_range"]:
    names = ", ".join(FIELD_NAMES[c] for c in result["forecast"]["outside_training_range"])
    st.warning(f"Ước tính có thể lệch nhiều vì {names} nằm ngoài khoảng mà mô hình đã học.")
if result["status"] == "ready":
    st.caption("Ước tính dựa trên các khoản chi từ ngày 1 đến 15, nên hãy ghi đủ nửa đầu tháng.")

st.space("small")
groups, recent = st.columns([1.15, 1], gap="medium")
with groups, st.container(border=True, key="card-groups"):
    card_title("chart", "Tổng theo nhóm", short_money(result["total"]))
    group_table(result["by_category"], result["total"])
with recent, st.container(border=True, key="card-recent"):
    card_title("list", "Khoản chi gần đây", f"{len(rows)} khoản")
    recent_list(sorted(rows.values(), key=lambda t: t["date"], reverse=True)[:6])
    st.page_link("views/transactions.py", label="Xem tất cả giao dịch", icon=":material/arrow_forward:")
