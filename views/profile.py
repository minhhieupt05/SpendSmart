"""Trang Hồ sơ & ngân sách: thông tin dùng cho phần ước tính cuối tháng."""
import streamlit as st

from ui.components import card_title, page_header
from ui.format import AGES, CITIES, GENDERS, HOUSEHOLDS, JOBS, money
from ui.state import AppState

state = AppState.get()
profile = state.profile
page_header("user", "Hồ sơ & ngân sách", "Thông tin này giúp mô hình ước tính chi tiêu cuối tháng sát với bạn hơn.")


def pick(label, options, key):
    return st.selectbox(label, options, index=list(options).index(profile[key]), format_func=options.get)


with st.form("profile", border=False):
    money_card, person_card = st.columns(2, gap="medium")
    with money_card, st.container(border=True, key="card-money"):
        card_title("wallet", "Tài chính hằng tháng")
        income = st.number_input("Thu nhập mỗi tháng (đồng)", 1_000, 10**12, profile["monthly_income"], 500_000)
        budget = st.number_input("Ngân sách mỗi tháng (đồng)", 1_000, 10**12, profile["monthly_budget"], 500_000)
        previous = st.number_input("Tổng chi tháng trước (đồng)", 1_000, 10**12, profile["previous_month_spending"],
                                   500_000, placeholder="Tự cộng từ giao dịch",
                                   help="Chỉ cần nhập nếu bạn chưa ghi đủ giao dịch của tháng trước.")
        st.html(f'<p class="muted-note">Hiện tại: thu nhập {money(profile["monthly_income"])}, '
                f'ngân sách {money(profile["monthly_budget"])}.</p>')
    with person_card, st.container(border=True, key="card-person"):
        card_title("user", "Về bạn")
        household = pick("Bạn sống cùng ai", HOUSEHOLDS, "household")
        job = pick("Công việc", JOBS, "occupation")
        left, right = st.columns(2)
        with left:
            age = pick("Độ tuổi", AGES, "age_group")
        with right:
            gender = pick("Giới tính", GENDERS, "gender")
        city = pick("Nơi ở", CITIES, "city")
        habit = st.toggle("Tôi thường theo dõi ngân sách", profile["budget_habit"] == "active")
    _, save = st.columns([3, 1])
    saved = save.form_submit_button("Lưu thông tin", type="primary", icon=":material/save:", width="stretch")

if saved:
    state.profile = {"monthly_income": income, "monthly_budget": budget, "previous_month_spending": previous,
                     "gender": gender, "age_group": age, "occupation": job, "city": city, "household": household,
                     "budget_habit": "active" if habit else "none"}
    state.notice = "Đã lưu thông tin của bạn."
    st.rerun()
