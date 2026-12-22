"""Giao diện SpendSmart. Chạy server trước, rồi: streamlit run app.py

app.py chỉ làm khung chung (cấu hình, CSS, thanh bên, menu); mỗi trang nằm trong views/,
dữ liệu dùng chung nằm trong ui.state.AppState.
"""
from pathlib import Path

import streamlit as st

from ui.components import sidebar_summary
from ui.icons import icon_css
from ui.state import AppState

ROOT = Path(__file__).parent

st.set_page_config(page_title="SpendSmart", page_icon=":material/savings:", layout="wide")
st.html(ROOT / "style.css")
st.html(icon_css())
st.logo(str(ROOT / "assets" / "logo.svg"), size="large")

state = AppState.get()

page = st.navigation({
    "Theo dõi": [
        st.Page("views/overview.py", title="Tổng quan", icon=":material/dashboard:", default=True),
        st.Page("views/add_expense.py", title="Thêm khoản chi", icon=":material/add_circle:"),
        st.Page("views/transactions.py", title="Giao dịch", icon=":material/receipt_long:"),
    ],
    "Cài đặt": [
        st.Page("views/profile.py", title="Hồ sơ & ngân sách", icon=":material/person:"),
    ],
})

with st.sidebar:
    sidebar_summary(state)

if notice := state.pop_notice():
    st.toast(notice, icon=":material/check_circle:")

page.run()
