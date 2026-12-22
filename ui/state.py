"""Kho dữ liệu dùng chung cho mọi trang.

Mỗi phiên trình duyệt chỉ có một AppState (singleton theo phiên), cất trong st.session_state.
Các trang không đọc st.session_state trực tiếp mà luôn đi qua AppState.get(), nên chuyển
trang không làm mất giao dịch, hồ sơ hay tháng đang xem.
"""
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta

import streamlit as st

from ui.format import today

DEFAULT_PROFILE = {
    "monthly_income": 18_000_000, "monthly_budget": 10_000_000, "previous_month_spending": None,
    "gender": "female", "age_group": "18-24", "occupation": "office worker", "city": "ho chi minh",
    "household": "single", "budget_habit": "none",
}


def identity(item):
    return item["date"], item["description"], item["amount"]


@dataclass
class AppState:
    transactions: dict = field(default_factory=dict)
    profile: dict = field(default_factory=lambda: dict(DEFAULT_PROFILE))
    month: str | None = None
    last_id: int = 0
    upload_key: int = 0
    table_key: int = 0
    notice: str | None = None

    _KEY = "_spendsmart_state"

    @classmethod
    def get(cls) -> "AppState":
        if cls._KEY not in st.session_state:
            st.session_state[cls._KEY] = cls()
        return st.session_state[cls._KEY]

    # ---------- Giao dịch ----------
    def add(self, items, notice=None):
        for item in items:
            self.last_id += 1
            self.transactions[self.last_id] = item
        if items:
            self.month = max(t["date"] for t in items)[:7]
        if notice:
            self.notice = notice

    def remove(self, ids):
        for i in ids:
            self.transactions.pop(i, None)
        self.table_key += 1

    def recategorize(self, changes):
        for i, category in changes.items():
            self.transactions[i] |= {"category": category, "recognized": True}
        self.table_key += 1

    def split_duplicates(self, items):
        """Tách các khoản đã có; so theo số lần xuất hiện để hai ly cà phê giống nhau vẫn được giữ."""
        existing = Counter(identity(t) for t in self.transactions.values())
        new, repeated = [], []
        for item in items:
            if existing[identity(item)] > 0:
                existing[identity(item)] -= 1
                repeated.append(item)
            else:
                new.append(item)
        return new, repeated

    def rows(self, month):
        return {i: t for i, t in self.transactions.items() if t["date"].startswith(month)}

    def recent(self, limit=5):
        return sorted(self.transactions.values(), key=lambda t: t["date"], reverse=True)[:limit]

    # ---------- Tháng ----------
    @property
    def this_month(self):
        return today().isoformat()[:7]

    def months(self):
        return sorted({self.this_month, *(t["date"][:7] for t in self.transactions.values())}, reverse=True)

    def current_month(self):
        if self.month not in self.months():
            self.month = self.this_month
        return self.month

    def analysis_payload(self, month):
        """Chỉ gửi tháng đang xem và tháng trước đó."""
        year, number = map(int, month.split("-"))
        previous = (date(year, number, 1) - timedelta(days=1)).isoformat()[:7]
        return {"month": month, "profile": self.profile,
                "transactions": [t for t in self.transactions.values() if t["date"][:7] in (month, previous)]}

    def spent(self, month):
        return sum(t["amount"] for t in self.rows(month).values() if t["date"] <= today().isoformat())

    def pop_notice(self):
        notice, self.notice = self.notice, None
        return notice
