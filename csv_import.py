"""Đọc file CSV giao dịch do người dùng tải lên."""
import csv
import io
import re
from datetime import datetime

from categorizer import CATEGORIES, strip_accents

COLUMNS = {
    "date": {"date", "ngay", "ngay giao dich"},
    "description": {"description", "mo ta", "noi dung", "dien giai"},
    "amount": {"amount", "so tien"},
    "category": {"category", "nhom", "danh muc"},
}
CATEGORY_NAMES = {
    "an uong": "food", "di lai": "transport", "mua sam": "shopping",
    "nha va hoa don": "rent and bills", "giai tri": "entertainment", "khac": "other",
    **{c: c for c in CATEGORIES},
}


def _key(text):
    return " ".join(strip_accents(text or "").lower().split())


def parse_amount(text):
    text = re.sub(r"(vnđ|vnd|đ|₫|\s)", "", (text or "").lower())
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d{1,2})?", text):      # 3.500.000 hoặc 3.500.000,00
        text = text.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?", text):    # 3,500,000 hoặc 3,500,000.00
        text = text.replace(",", "")
    elif not re.fullmatch(r"\d+(\.\d{1,2})?", text):
        raise ValueError("số tiền không hợp lệ, hãy ghi số dương như 45000")
    amount = round(float(text))
    if not 0 < amount <= 10**12:
        raise ValueError("số tiền phải lớn hơn 0 và không quá 1.000 tỷ")
    return amount


def parse_date(text):
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime((text or "").strip(), pattern).date()
        except ValueError:
            pass
    raise ValueError("ngày không hợp lệ, hãy ghi như 2026-12-05 hoặc 05/12/2026")


def read_csv(content, today):
    """Trả về (các dòng hợp lệ, các dòng lỗi). Báo ValueError nếu không đọc được cả file."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("File không phải UTF-8. Trong Excel, hãy lưu dạng CSV UTF-8.") from None

    first_line = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=first_line.count)
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    found = {}
    for header in reader.fieldnames or []:
        for name, aliases in COLUMNS.items():
            if _key(header) in aliases:
                found.setdefault(name, header)
    missing = [c for c in ("date", "description", "amount") if c not in found]
    if missing:
        raise ValueError("File thiếu cột: " + ", ".join(missing))

    rows, errors = [], []
    try:
        for record in reader:
            line = reader.line_num
            try:
                day = parse_date(record[found["date"]])
                if day > today:
                    raise ValueError("ngày ở tương lai")
                description = (record[found["description"]] or "").strip()[:200]
                if not description:
                    raise ValueError("thiếu mô tả")
                amount = parse_amount(record[found["amount"]])
                given = _key(record[found["category"]]) if "category" in found else ""
                if given and given not in CATEGORY_NAMES:
                    raise ValueError("không có nhóm này: " + given)
                rows.append({"date": day, "description": description, "amount": amount,
                             "category": CATEGORY_NAMES.get(given)})
            except ValueError as error:
                errors.append({"line": line, "reason": str(error)})
    except csv.Error:
        raise ValueError("File CSV bị hỏng, không đọc được.") from None
    return rows, errors
