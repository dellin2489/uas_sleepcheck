import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# ====== KONFIGURASI ======
CSV_PATH = Path("data/Sleep_health_and_lifestyle_dataset.csv")  # sesuaikan
OUT_DIR = Path("app/model_ai")
TARGET = "Sleep Disorder"
TARGET_AKURASI = 0.80   # minimal 80, kalau mentok minimal 75
MIN_AKURASI = 0.75
RANDOM_STATE = 42

NUMERIC = [
    "Age", "Sleep Duration", "Quality of Sleep", "Physical Activity Level",
    "Stress Level", "BMI_Level", "Systolic", "Diastolic",
    "Heart Rate", "Daily Steps",
]
CATEGORICAL = ["Gender"]
FEATURES = NUMERIC + CATEGORICAL

# BMI kategori -> level (ordinal, supaya jarak di KNN masuk akal)
BMI_MAP = {"Normal": 0, "Overweight": 1, "Obese": 2}

# ====== LOAD & PREPROCESS ======
# keep_default_na=False penting: "None" di kolom Sleep Disorder
# kalau tidak, dibaca pandas sebagai NaN
df = pd.read_csv(CSV_PATH, keep_default_na=False)

df["BMI Category"] = df["BMI Category"].replace({"Normal Weight": "Normal"})
df["BMI_Level"] = df["BMI Category"].map(BMI_MAP)
df[["Systolic", "Diastolic"]] = (
    df["Blood Pressure"].str.split("/", expand=True).astype(int)
)

n_awal = len(df)
df = df.drop_duplicates(subset=FEATURES + [TARGET]).reset_index(drop=True)
print(f"Data: {n_awal} baris -> {len(df)} setelah hapus duplikat")
print(df[TARGET].value_counts(), "\n")

X, y = df[FEATURES], df[TARGET]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE
)

# ====== PIPELINE + TUNING ======
pre = ColumnTransformer([
    ("num", StandardScaler(), NUMERIC),
    ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
])
pipe = Pipeline([("pre", pre), ("knn", KNeighborsClassifier())])

param_grid = {
    "knn__n_neighbors": list(range(3, 26, 2)),
    "knn__weights": ["uniform", "distance"],
    "knn__metric": ["euclidean", "manhattan"],
}
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
grid = GridSearchCV(pipe, param_grid, cv=cv, scoring="accuracy", n_jobs=-1)
grid.fit(X_train, y_train)

best = grid.best_estimator_
y_pred = best.predict(X_test)
acc_cv = grid.best_score_
acc_test = accuracy_score(y_test, y_pred)

print("Parameter terbaik :", grid.best_params_)
print(f"Akurasi CV (train): {acc_cv:.4f}")
print(f"Akurasi test      : {acc_test:.4f}\n")
print(classification_report(y_test, y_pred, zero_division=0))
print("Confusion matrix:\n", confusion_matrix(y_test, y_pred, labels=best.classes_))

if acc_test >= TARGET_AKURASI:
    print(f"\n✅ Target {TARGET_AKURASI:.0%} tercapai")
elif acc_test >= MIN_AKURASI:
    print(f"\n⚠️ Di atas {MIN_AKURASI:.0%} tapi belum {TARGET_AKURASI:.0%}")
else:
    print(f"\n❌ Masih di bawah {MIN_AKURASI:.0%}, perlu ubah fitur")

# ====== SIMPAN ======
OUT_DIR.mkdir(parents=True, exist_ok=True)
joblib.dump(best, OUT_DIR / "knn_sleep.joblib")
meta = {
    "features": FEATURES,
    "classes": list(best.classes_),
    "bmi_map": BMI_MAP,
    "best_params": grid.best_params_,
    "accuracy_cv": round(acc_cv, 4),
    "accuracy_test": round(acc_test, 4),
}
(OUT_DIR / "knn_meta.json").write_text(json.dumps(meta, indent=2))