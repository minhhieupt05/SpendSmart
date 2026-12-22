"""Gọi SpendSmart API (api.py)."""
import os

import requests
import streamlit as st

API_URL = os.environ.get("SPENDSMART_API_URL", "http://127.0.0.1:8000").rstrip("/")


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


def analyze(payload):
    return call_api("/analyze", json=payload)


def classify(item):
    return call_api("/transactions/classify", json=item)


def import_csv(name, content):
    return call_api("/transactions/import", files={"file": (name, content, "text/csv")})
