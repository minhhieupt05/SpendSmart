import pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, OrdinalEncoder
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.svm import SVR
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from lazypredict.Supervised import LazyRegressor
# from ydata_profiling import ProfileReport

data = pd.read_csv("SpendingData.csv")
# profile = ProfileReport(data, title="Spending Report")
# profile.to_file("spending_report.html")
target = "month end spending"
# 6 khoản chi cộng lại đúng bằng target, "over budget" suy ra từ target -> phải bỏ
leak_cols = [
    "food spending", "transport spending", "shopping spending",
    "rent and bills spending", "entertainment spending", "other spending",
    "over budget"
]
x = data.drop([target] + leak_cols, axis=1)
y = data[target]

x_train, x_test, y_train, y_test = train_test_split(
    x, y,
    test_size=0.2,
    random_state=1009
)

num_transformer = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])

nom_transformer = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(sparse_output=False, handle_unknown="ignore"))
])

age_groups = ["18-24", "25-34", "35-44", "45+"]
income_levels = ["low", "medium", "high"]
genders = x_train["gender"].unique()
budget_habits = x_train["budget habit"].unique()

ord_transformer = Pipeline(steps=[
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OrdinalEncoder(categories=[age_groups, income_levels, genders, budget_habits]))
])

preprocessor = ColumnTransformer(transformers=[
    ("num_features", num_transformer, ["monthly income", "previous month spending", "monthly budget", "spent first 15 days"]),
    ("nom_features", nom_transformer, ["occupation", "city", "household", "month"]),
    ("others", ord_transformer, ["age group", "income level", "gender", "budget habit"])
])

pipeline = Pipeline(steps=[
    ("preprocessor", preprocessor),
    ("regressor", RandomForestRegressor(random_state=1009)),
])

params = {
    "regressor__n_estimators": [50, 100, 200],
    "regressor__criterion": ["squared_error", "absolute_error"],
    "preprocessor__num_features__imputer__strategy": ["median", "mean"],
}

model = GridSearchCV(
    pipeline,
    param_grid=params,
    cv=6,
    scoring="r2",
    verbose=0,
    n_jobs=6
)

model.fit(x_train, y_train)
print(model.best_score_)
print(model.best_params_)
y_predict = model.predict(x_test)
print("MAE: {}".format(mean_absolute_error(y_test, y_predict)))
print("MSE: {}".format(mean_squared_error(y_test, y_predict)))
print("R2: {}".format(r2_score(y_test, y_predict)))

# Lưu cả pipeline (tiền xử lý + model tốt nhất) để dùng lại mà không cần train
with open("spending_model.pkl", "wb") as file:
    pickle.dump(model.best_estimator_, file)

# reg = LazyRegressor(verbose=0,ignore_warnings=False, custom_metric=None )
# models,predictions = reg.fit(x_train, x_test, y_train, y_test)
