"""Hằng số hiển thị và các hàm định dạng tiền, tháng, ngày."""
from datetime import datetime, timedelta, timezone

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


def today():
    return datetime.now(timezone(timedelta(hours=7))).date()  # giờ Việt Nam


def money(amount):
    return f"{amount:,.0f}".replace(",", ".") + "đ"


def short_money(amount):
    if amount >= 999_500:
        return f"{amount / 1e6:.1f}".replace(".0", "").replace(".", ",") + " triệu"
    if amount >= 1000:
        return f"{amount / 1e3:.0f} nghìn"
    return money(amount)


def month_label(month):
    return f"Tháng {int(month[5:])}/{month[:4]}"


def short_date(iso):
    return f"{iso[8:10]}/{iso[5:7]}"
