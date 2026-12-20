"""Dự đoán chi tiêu cuối tháng bằng spending_model.pkl (tạo bởi regression.py)."""
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

FOLDER = Path(__file__).parent
TARGET = "month end spending"
UNIT = 1000  # SpendingData.csv tính bằng nghìn đồng, ứng dụng tính bằng đồng
NUMERIC = ["monthly income", "previous month spending", "monthly budget", "spent first 15 days"]


class Forecaster:
    def __init__(self):
        with open(FOLDER / "spending_model.pkl", "rb") as f:
            self.model = pickle.load(f)

        # Cùng cách chia với regression.py: 200 dòng test là dữ liệu model chưa thấy,
        # nên tỷ lệ thực tế / dự đoán trên đó cho biết model thường lệch bao nhiêu.
        data = pd.read_csv(FOLDER / "SpendingData.csv")
        train, test = train_test_split(data, test_size=0.2, random_state=1009)
        self.ratios = test[TARGET].to_numpy() / self.model.predict(test)
        self.ranges = {c: (train[c].min(), train[c].max()) for c in NUMERIC}

    def predict(self, features, spent, budget):
        """features và kết quả đều tính bằng đồng."""
        row = {k: v / UNIT if k in NUMERIC else v for k, v in features.items()}
        income = row["monthly income"]
        # Ngưỡng suy ra từ SpendingData.csv: low < 10.000 <= medium <= 25.000 < high
        row["income level"] = "low" if income < 10000 else "medium" if income <= 25000 else "high"

        prediction = float(self.model.predict(pd.DataFrame([row]))[0]) * UNIT
        outcomes = prediction * self.ratios
        # Tổng cả tháng không thể thấp hơn số đã chi
        outcomes = outcomes[outcomes >= spent]
        if len(outcomes) == 0:
            outcomes = np.array([spent])
        low, middle, high = np.percentile(outcomes, [10, 50, 90])
        return {
            "estimate": round(middle),
            "low": round(low),
            "high": round(high),
            "over_probability": float((outcomes > budget).mean()),
            "outside_training_range": [
                c for c in NUMERIC if not self.ranges[c][0] <= row[c] <= self.ranges[c][1]
            ],
        }
