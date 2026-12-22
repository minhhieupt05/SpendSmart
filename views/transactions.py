"""Trang Giao dịch: lọc, đổi nhóm, xóa và tải về các khoản chi của tháng."""
from datetime import date

import pandas as pd
import streamlit as st

from ui.components import card_title, page_header
from ui.format import CATEGORIES, CATEGORY_KEYS, money, month_label
from ui.state import AppState

state = AppState.get()
month = page_header("list", "Giao dịch", "Bấm vào ô Nhóm để đổi nhóm, đánh dấu Xóa để bỏ khoản chi.", state)
rows = state.rows(month)

if not rows:
    st.html(f'<div class="empty-card"><b>Chưa có khoản chi nào trong {month_label(month).lower()}.</b>'
            '<span>Ghi khoản đầu tiên để bắt đầu.</span></div>')
    st.page_link("views/add_expense.py", label="Thêm khoản chi", icon=":material/add:")
    st.stop()

search, groups = st.columns([2, 1.4])
query = search.text_input("Tìm theo mô tả", placeholder="Ví dụ: Grab, siêu thị…", key="tx-search")
picked = groups.multiselect("Nhóm", list(CATEGORIES), format_func=CATEGORIES.get, placeholder="Tất cả nhóm",
                            key="tx-groups")
shown = {i: t for i, t in rows.items()
         if query.lower().strip() in t["description"].lower() and (not picked or t["category"] in picked)}

with st.container(border=True, key="card-table"):
    total = sum(t["amount"] for t in shown.values())
    card_title("wallet", f"Các khoản chi {month_label(month).lower()}", f"{len(shown)} khoản · {money(total)}")
    unknown = sum(not t["recognized"] for t in shown.values())
    if unknown:
        st.info(f"{unknown} khoản chưa nhận ra nên đang ở nhóm Khác. Bấm vào ô Nhóm để chọn lại.")
    order = sorted(shown, key=lambda i: (shown[i]["date"], i), reverse=True)
    table = pd.DataFrame({
        "Ngày": [date.fromisoformat(shown[i]["date"]) for i in order],
        "Mô tả": [shown[i]["description"] for i in order],
        "Số tiền": [shown[i]["amount"] for i in order],
        "Nhóm": [CATEGORIES[shown[i]["category"]] for i in order],
        "Xóa": False,
    }, index=order)
    edited = st.data_editor(
        table, hide_index=True, width="stretch", disabled=["Ngày", "Mô tả", "Số tiền"],
        key=f"table{month}{state.table_key}",
        column_config={
            "Ngày": st.column_config.DateColumn(format="DD/MM/YYYY", width="small"),
            "Số tiền": st.column_config.NumberColumn(format="localized", width="small"),
            "Nhóm": st.column_config.SelectboxColumn(options=list(CATEGORY_KEYS), required=True),
            "Xóa": st.column_config.CheckboxColumn(width="small"),
        })

    moved = edited.index[edited["Nhóm"] != table["Nhóm"]]
    if len(moved):
        state.recategorize({i: CATEGORY_KEYS[edited.at[i, "Nhóm"]] for i in moved})
        st.rerun()

    left, right = st.columns(2)
    marked = edited.index[edited["Xóa"]]
    if len(marked) and right.button(f"Xóa {len(marked)} khoản đã chọn", icon=":material/delete:",
                                    key="delete-rows"):
        state.remove(marked)
        state.notice = f"Đã xóa {len(marked)} khoản chi."
        st.rerun()
    everything = pd.DataFrame(state.transactions.values())
    everything = everything[["date", "description", "amount", "category"]].sort_values("date")
    left.download_button("Tải tất cả giao dịch", everything.to_csv(index=False).encode("utf-8-sig"),
                         "giao_dich.csv", "text/csv", icon=":material/download:")

st.html('<p class="footnote"><span class="footnote-icon">!</span>Dữ liệu mất khi bạn tải lại trang. '
        'Hãy tải tất cả giao dịch về để lần sau nhập lại.</p>')
