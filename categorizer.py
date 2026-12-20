"""Phân loại khoản chi theo từ khóa trong mô tả.

Dữ liệu train không có mô tả giao dịch nên không thể học bước này bằng model.
Muốn nhận diện thêm, chỉ cần bổ sung từ khóa (viết có dấu) vào KEYWORDS.
"""
import re
import unicodedata

KEYWORDS = {
    "food": [
        "ăn sáng", "ăn trưa", "ăn tối", "ăn uống", "đi ăn", "đồ ăn", "cơm", "phở", "bún", "bánh mì",
        "cà phê", "cafe", "coffee", "trà sữa", "highlands", "phúc long", "starbucks", "lẩu", "nhà hàng",
        "quán ăn", "đi chợ", "siêu thị", "thực phẩm", "rau", "trái cây", "winmart", "bách hóa xanh",
        "co.opmart", "grabfood", "grab food", "shopeefood", "shopee food", "befood", "kfc", "pizza",
    ],
    "transport": [
        "grab", "xanh sm", "taxi", "xe ôm", "xe buýt", "xe bus", "bus", "metro", "xăng", "đổ xăng",
        "gửi xe", "sửa xe", "rửa xe", "vé xe", "vé tàu", "vé máy bay", "vietjet", "phí cầu đường", "vetc",
    ],
    "shopping": [
        "shopee", "lazada", "tiki", "tiktok shop", "quần áo", "áo", "quần", "váy", "giày", "dép",
        "túi xách", "mỹ phẩm", "điện thoại", "laptop", "tai nghe", "đồ gia dụng", "uniqlo", "mua sắm",
    ],
    "rent and bills": [
        "tiền nhà", "thuê nhà", "tiền trọ", "tiền phòng", "thuê phòng", "chung cư", "phí quản lý",
        "tiền điện", "tiền nước", "evn", "internet", "wifi", "cước", "nạp điện thoại", "4g", "gas",
        "tiền rác", "hóa đơn",
    ],
    "entertainment": [
        "xem phim", "vé phim", "cgv", "lotte cinema", "netflix", "spotify", "youtube premium", "game",
        "steam", "karaoke", "du lịch", "khách sạn", "concert", "ca nhạc", "bida", "bowling",
    ],
}
# Bỏ dấu đi thì dễ nhầm: "quần" với "quận"/"quán", "váy" với "vay"
NEEDS_ACCENTS = {"áo", "quần", "váy", "dép"}
CATEGORIES = [*KEYWORDS, "other"]


def strip_accents(text):
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if not unicodedata.combining(c))


def _compile(words):
    # (?<![\w.]) để "google.com" không bị hiểu là "cơm"
    return [(len(w), c, re.compile(rf"(?<![\w.]){re.escape(w)}(?!\w)")) for w, c in words]


_ACCENTED = _compile([(w, c) for c, ws in KEYWORDS.items() for w in ws])
_PLAIN = _compile([(strip_accents(w), c) for c, ws in KEYWORDS.items() for w in ws
                   if w not in NEEDS_ACCENTS])


def categorize(description):
    """Trả về nhóm chi, hoặc None nếu không nhận ra."""
    text = unicodedata.normalize("NFC", description).lower()
    # Mô tả có dấu thì so khớp có dấu, để "bún" và "bùn" không lẫn vào nhau
    rules = _PLAIN if strip_accents(text) == text else _ACCENTED
    # Cụm dài hơn thắng: "grabfood" -> food, "nạp điện thoại" -> rent and bills
    hits = [(length, category) for length, category, pattern in rules if pattern.search(text)]
    return max(hits, key=lambda hit: hit[0])[1] if hits else None
