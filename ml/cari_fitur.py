from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import (
    GridSearchCV, RepeatedStratifiedKFold, cross_val_score,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

CSV_PATH = Path("data/Sleep_health_and_lifestyle_dataset.csv")  # sesuaikan
TARGET = "Sleep Disorder"
BMI_MAP = {"Normal": 0, "Overweight": 1, "Obese": 2}

POOL_NUM = [
    "Age", "Sleep Duration", "Quality of Sleep", "Physical Activity Level",
    "Stress Level", "BMI_Level", "Systolic", "Diastolic",
    "Heart Rate", "Daily Steps",
]
POOL_CAT = ["Gender", "Occupation"]

df = pd.read_csv(CSV_PATH, keep_default_na=False)
df["BMI Category"] = df["BMI Category"].replace({"Normal Weight": "Normal"})
df["BMI_Level"] = df["BMI Category"].map(BMI_MAP)
df[["Systolic", "Diastolic"]] = df["Blood Pressure"].str.split("/", expand=True).astype(int)
df = df.drop_duplicates(subset=POOL_NUM + POOL_CAT + [TARGET]).reset_index(drop=True)
X, y = df[POOL_NUM + POOL_CAT], df[TARGET]
print("Jumlah data unik:", len(df))

GRID = {
    "knn__n_neighbors": [3, 5, 7, 9, 11, 15],
    "knn__weights": ["uniform", "distance"],
    "knn__metric": ["euclidean", "manhattan"],
}
CV = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=42)


def make_pipe(num, cat):
    tr = []
    if num:
        tr.append(("num", StandardScaler(), num))
    if cat:
        tr.append(("cat", OneHotEncoder(handle_unknown="ignore"), cat))
    return Pipeline([("pre", ColumnTransformer(tr)), ("knn", KNeighborsClassifier())])


def skor(num, cat):
    gs = GridSearchCV(make_pipe(num, cat), GRID, cv=CV, scoring="accuracy", n_jobs=-1)
    gs.fit(X, y)
    return gs.best_score_


# ====== FORWARD SELECTION ======
sel_num, sel_cat, best = [], [], 0.0
sisa = [(f, "num") for f in POOL_NUM] + [(f, "cat") for f in POOL_CAT]

while sisa:
    hasil = []
    for f, t in sisa:
        n = sel_num + [f] if t == "num" else sel_num
        c = sel_cat + [f] if t == "cat" else sel_cat
        hasil.append((skor(n, c), f, t))
    s, f, t = max(hasil)
    if s <= best + 0.002:   # tidak ada perbaikan berarti -> berhenti
        break
    best = s
    (sel_num if t == "num" else sel_cat).append(f)
    sisa.remove((f, t))
    print(f"+ {f:<25} -> akurasi CV {s:.4f}")

print("\nNUMERIC     =", sel_num)
print("CATEGORICAL =", sel_cat)

# ====== ESTIMASI JUJUR (nested CV) ======
inner = GridSearchCV(make_pipe(sel_num, sel_cat), GRID, cv=5, scoring="accuracy", n_jobs=-1)
outer = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=7)
nested = cross_val_score(inner, X, y, cv=outer, scoring="accuracy")
print(f"\nAkurasi nested CV: {nested.mean():.4f} ± {nested.std():.4f}")