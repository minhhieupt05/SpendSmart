"""Trang Thêm khoản chi: nhập tay và nhập từ CSV, cạnh nhau, kèm danh sách vừa ghi."""
import pandas as pd
import streamlit as st

from ui import client
from ui.components import card_title, page_header, recent_list
from ui.format import CATEGORIES, TEMPLATE, money, today
from ui.state import AppState

state = AppState.get()
page_header("pencil", "Thêm khoản chi", "Ghi từng khoản hoặc nhập cả file. Bỏ trống nhóm thì ứng dụng tự phân loại.")


def manual_form():
    now = today()
    with st.form("manual", clear_on_submit=True, border=False):
        description = st.text_input("Mô tả", max_chars=200, placeholder="Ví dụ: Grab đi làm")
        left, right = st.columns(2)
        amount = left.number_input("Số tiền (đồng)", 1, 10**12, None, 1000, placeholder="45000")
        day = right.date_input("Ngày", now, max_value=now, format="DD/MM/YYYY")
        category = st.selectbox("Nhóm", [None, *CATEGORIES],
                                format_func=lambda c: CATEGORIES.get(c, "Tự phân loại theo mô tả"))
        submitted = st.form_submit_button("Ghi khoản chi", type="primary", icon=":material/add:", width="stretch")
    if not submitted:
        return
    if not description.strip() or not amount or not day:
        st.warning("Hãy điền mô tả, số tiền và ngày.")
        return
    item = client.classify({"date": day.isoformat(), "description": description.strip(),
                            "amount": amount, "category": category})
    if item:
        state.add([item], f"Đã ghi {money(amount)} vào nhóm {CATEGORIES[item['category']]}.")
        st.rerun()


def import_form():
    file = st.file_uploader("File CSV có các cột date, description, amount", type="csv",
                            key=f"upload{state.upload_key}",
                            help="Cột category không bắt buộc. Bỏ trống thì ứng dụng tự phân loại.")
    st.download_button("Tải file mẫu", TEMPLATE.encode("utf-8-sig"), "mau_giao_dich.csv", "text/csv",
                       icon=":material/download:", type="tertiary")
    if not file:
        return
    result = client.import_csv(file.name, file.getvalue())
    if not result:
        return
    new, repeated = state.split_duplicates(result["transactions"])
    if result["errors"]:
        with st.expander(f"{len(result['errors'])} dòng sẽ bị bỏ qua"):
            st.dataframe(pd.DataFrame(result["errors"]).rename(columns={"line": "Dòng", "reason": "Lý do"}),
                         hide_index=True)
    if repeated and st.checkbox(f"Nhập cả {len(repeated)} khoản trùng với khoản đã ghi"):
        new += repeated
    if not new:
        st.info("File không có khoản chi mới nào để nhập.")
    elif st.button(f"Nhập {len(new)} khoản chi", type="primary", icon=":material/upload:"):
        state.add(new, f"Đã nhập {len(new)} khoản chi.")
        state.upload_key += 1
        st.rerun()


manual, upload = st.columns(2, gap="medium")
with manual, st.container(border=True, key="card-manual"):
    card_title("pencil", "Nhập tay")
    manual_form()
with upload, st.container(border=True, key="card-upload"):
    card_title("upload", "Nhập từ CSV")
    import_form()

with st.container(border=True, key="card-recent"):
    card_title("list", "Vừa ghi gần đây", f"{len(state.transactions)} khoản" if state.transactions else "")
    recent_list(state.recent(6), "Các khoản bạn ghi sẽ hiện ở đây.")
    if state.transactions:
        st.page_link("views/overview.py", label="Xem tổng quan tháng", icon=":material/arrow_forward:")
