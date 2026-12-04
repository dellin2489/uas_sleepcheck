# ml/train_knn.py
"""
Pelatihan model KNN final + laporan evaluasi untuk halaman "Model AI".

Jalankan dari folder utama proyek:   python ml/train_knn.py

Menghasilkan:
  app/model_ai/knn_sleep_model.joblib   pipeline utuh (scaler + encoder + KNN) untuk website
  app/model_ai/model_meta.json          angka untuk halaman Model AI
  app/static/model/*.png                grafik halaman Model AI
  data/split/train.csv, test.csv        hasil pembagian data

Prinsip evaluasi (supaya angkanya jujur):
  1. Data kembar persis dibuang, lalu baris dengan INPUT identik dikelompokkan (grup).
     Satu grup tidak pernah terpisah ke data latih dan data uji sekaligus.
  2. Pemilihan parameter hanya memakai data latih (cross-validation berkelompok).
  3. Estimasi akurasi utama = nested cross-validation berkelompok (25 ujian).
  4. Fitur Occupation dan Quality of Sleep tidak dipakai (lihat catatan di laporan).
"""
import json
import os
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (accuracy_score, confusion_matrix,
                             f1_score, precision_recall_fscore_support)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# ====================== KONFIGURASI ======================
ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "Sleep_health_and_lifestyle_dataset.csv"
MODEL_DIR = ROOT / "app" / "model_ai"
MODEL_PATH = MODEL_DIR / "knn_sleep_model.joblib"
META_PATH = MODEL_DIR / "model_meta.json"
IMG_DIR = ROOT / "app" / "static" / "model"
SPLIT_DIR = ROOT / "data" / "split"

TARGET = "Sleep Disorder"
SEED = 42                                   # pembagian data latih/uji
NESTED_REPEATS = int(os.getenv("NESTED_REPEATS", "5"))
NESTED_SEEDS = tuple(range(10, 10 + NESTED_REPEATS))   # 5 seed x 5 fold = 25 ujian

NUMERIC = ["Age", "Sleep Duration", "Physical Activity Level", "Stress Level",
           "Heart Rate", "Daily Steps", "Systolic", "Diastolic"]
CATEGORICAL = ["Gender", "BMI Category"]
FEATURES = NUMERIC + CATEGORICAL
ORDER = ["None", "Insomnia", "Sleep Apnea"]

PARAM_GRID = {
    "knn__n_neighbors": list(range(3, 22, 2)),
    "knn__weights": ["uniform", "distance"],
    "knn__metric": ["euclidean", "manhattan"],
}
for d in (MODEL_DIR, IMG_DIR, SPLIT_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ====================== 1. DATA ======================
# keep_default_na=False wajib: supaya label "None" tidak dibaca sebagai NaN
raw = pd.read_csv(DATA_PATH, keep_default_na=False)
rows_raw = len(raw)
raw["BMI Category"] = raw["BMI Category"].replace({"Normal Weight": "Normal"})
raw[["Systolic", "Diastolic"]] = raw["Blood Pressure"].str.split("/", expand=True).astype(int)

# a. buang baris kembar persis (semua kolom kecuali Person ID)
df = raw.drop_duplicates(subset=[c for c in raw.columns if c != "Person ID"]).reset_index(drop=True)
print(f"Data: {rows_raw} baris -> {len(df)} setelah hapus duplikat")

X, y = df[FEATURES], df[TARGET]

# b. kelompokkan baris yang INPUT-nya identik (bisa berlabel berbeda)
groups = pd.factorize(X.astype(str).agg("|".join, axis=1))[0]
g = df.assign(_g=groups).groupby("_g")[TARGET].agg(
    size="size", nunique="nunique", majority=lambda s: s.value_counts().iloc[0])
data_quality = {
    "groups": int(len(g)),
    "rows_in_twin_groups": int(g.loc[g["size"] > 1, "size"].sum()),
    "conflicting_groups": int((g["nunique"] > 1).sum()),
    "ceiling_accuracy": round(float(g["majority"].sum() / len(df)), 4),
}
print("Kualitas data:", data_quality)


def make_pipe(num_cols):
    pre = ColumnTransformer([
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    return Pipeline([("pre", pre), ("knn", KNeighborsClassifier())])


def cv(seed):
    return StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)


def macro(y_true, y_pred):
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
    return {"accuracy": accuracy_score(y_true, y_pred), "precision": p, "recall": r, "f1": f}


def rnd(d, n=4):
    return {k: round(float(v), n) for k, v in d.items()}


# ====================== 2. PEMBAGIAN DATA (latih/uji) ======================
train_idx, test_idx = next(cv(SEED).split(X, y, groups))
X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
g_train = groups[train_idx]
assert not set(groups[train_idx]) & set(groups[test_idx]), "ada grup yang bocor ke data uji"

train_df = X_train.assign(**{TARGET: y_train})
test_df = X_test.assign(**{TARGET: y_test})
train_df.to_csv(SPLIT_DIR / "train.csv", index=False)
test_df.to_csv(SPLIT_DIR / "test.csv", index=False)
split_info = {
    "test_size": round(len(X_test) / len(X), 3),
    "random_state": SEED,
    "stratified": True,
    "grouped": True,
    "train": {c: int((y_train == c).sum()) for c in ORDER},
    "test": {c: int((y_test == c).sum()) for c in ORDER},
}
print(f"Latih {len(X_train)} / Uji {len(X_test)}")

# ====================== 3. TUNING (hanya data latih) ======================
grid = GridSearchCV(make_pipe(NUMERIC), PARAM_GRID, cv=cv(SEED),
                    scoring="f1_macro", n_jobs=-1)
grid.fit(X_train, y_train, groups=g_train)
best = grid.best_estimator_
classes = list(best.classes_)
print("Parameter terbaik:", grid.best_params_, "| F1-macro CV:", round(grid.best_score_, 4))

pred_train, pred_test = best.predict(X_train), best.predict(X_test)
train_m, test_m = macro(y_train, pred_train), macro(y_test, pred_test)
print("Uji   :", rnd(test_m))

p, r, f, s = precision_recall_fscore_support(y_test, pred_test, labels=classes, zero_division=0)
report = {c: {"precision": round(float(p[i]), 4), "recall": round(float(r[i]), 4),
              "f1": round(float(f[i]), 4), "support": int(s[i])} for i, c in enumerate(classes)}
cm = confusion_matrix(y_test, pred_test, labels=classes)

res = pd.DataFrame(grid.cv_results_).sort_values(
    ["rank_test_score", "param_knn__n_neighbors"]).reset_index(drop=True)
best_cv = float(res.loc[0, "mean_test_score"])
trials = [{
    "label": f"Percobaan {i + 1}",
    "n_neighbors": int(res.loc[i, "param_knn__n_neighbors"]),
    "weights": str(res.loc[i, "param_knn__weights"]),
    "metric": str(res.loc[i, "param_knn__metric"]),
    "f1_cv": round(float(res.loc[i, "mean_test_score"]), 4),
    "delta": round(best_cv - float(res.loc[i, "mean_test_score"]), 4),
} for i in range(5)]

# ====================== 4. NESTED CV (estimasi utama) ======================
nested_acc, nested_f1, nested_k = [], [], []
for seed in NESTED_SEEDS:
    for tr, te in cv(seed).split(X, y, groups):
        gs = GridSearchCV(make_pipe(NUMERIC), PARAM_GRID, cv=cv(seed),
                          scoring="f1_macro", n_jobs=-1)
        gs.fit(X.iloc[tr], y.iloc[tr], groups=groups[tr])
        pr = gs.predict(X.iloc[te])
        nested_acc.append(accuracy_score(y.iloc[te], pr))
        nested_f1.append(f1_score(y.iloc[te], pr, average="macro"))
        nested_k.append(int(gs.best_params_["knn__n_neighbors"]))
nested = {
    "accuracy_mean": round(float(np.mean(nested_acc)), 4),
    "accuracy_std": round(float(np.std(nested_acc)), 4),
    "mean": round(float(np.mean(nested_f1)), 4),      # F1-macro
    "std": round(float(np.std(nested_f1)), 4),
    "n_runs": len(nested_acc),
    "k_counts": {str(k): int(v) for k, v in sorted(pd.Series(nested_k).value_counts().items())},
}
print("Nested CV:", nested)

# ====================== 5. ANALISIS DURASI TIDUR ======================
NUM_B = [c for c in NUMERIC if c != "Sleep Duration"]
gridB = GridSearchCV(make_pipe(NUM_B), PARAM_GRID, cv=cv(SEED), scoring="f1_macro", n_jobs=-1)
gridB.fit(X_train[NUM_B + CATEGORICAL], y_train, groups=g_train)
mB = macro(y_test, gridB.best_estimator_.predict(X_test[NUM_B + CATEGORICAL]))

sd = df["Sleep Duration"]
ss_total = float(((sd - sd.mean()) ** 2).sum())
ss_between = float(sum(len(gr) * (gr.mean() - sd.mean()) ** 2 for _, gr in sd.groupby(y)))
sleep_analysis = {
    "eta_squared": round(ss_between / ss_total, 4),
    "means": {c: round(float(sd[y == c].mean()), 2) for c in classes},
    "dengan": {"cv_f1": round(float(grid.best_score_), 4),
               "test_accuracy": round(test_m["accuracy"], 4), "test_f1": round(test_m["f1"], 4)},
    "tanpa": {"cv_f1": round(float(gridB.best_score_), 4),
              "test_accuracy": round(mB["accuracy"], 4), "test_f1": round(mB["f1"], 4)},
}

# ====================== 6. GRAFIK ======================
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
COLORS = {"None": "#2a7f8e", "Insomnia": "#e08a3c", "Sleep Apnea": "#8a5fbf"}


def save(name):
    plt.tight_layout()
    plt.savefig(IMG_DIR / name, dpi=130, bbox_inches="tight")
    plt.close()


counts = y.value_counts().reindex(ORDER)
plt.figure(figsize=(5.5, 5))
plt.pie(counts.values, labels=[f"{k} ({v})" for k, v in counts.items()],
        colors=[COLORS[k] for k in counts.index], autopct="%1.1f%%", startangle=90,
        wedgeprops={"edgecolor": "white"})
plt.title("Distribusi kelas Sleep Disorder")
save("pie_kelas.png")

corr = df[NUMERIC].corr()
plt.figure(figsize=(7.5, 6.2))
im = plt.imshow(corr.values, cmap="coolwarm", vmin=-1, vmax=1)
plt.colorbar(im, fraction=0.046)
plt.xticks(range(len(NUMERIC)), NUMERIC, rotation=45, ha="right")
plt.yticks(range(len(NUMERIC)), NUMERIC)
for i in range(len(NUMERIC)):
    for j in range(len(NUMERIC)):
        plt.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=8,
                 color="white" if abs(corr.values[i, j]) > 0.6 else "black")
plt.title("Korelasi antar fitur numerik")
save("korelasi.png")

plt.figure(figsize=(5.2, 4.6))
plt.imshow(cm, cmap="Blues")
plt.xticks(range(len(classes)), classes)
plt.yticks(range(len(classes)), classes)
for i in range(len(classes)):
    for j in range(len(classes)):
        plt.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=13,
                 color="white" if cm[i, j] > cm.max() / 2 else "black")
plt.xlabel("Prediksi")
plt.ylabel("Aktual")
plt.title("Confusion matrix (data uji)")
save("confusion_matrix.png")

plt.figure(figsize=(7, 4.2))
for metric, color in (("manhattan", "#2a7f8e"), ("euclidean", "#e08a3c")):
    sub = res[res["param_knn__metric"] == metric]
    line = sub.groupby("param_knn__n_neighbors")["mean_test_score"].max()
    plt.plot(line.index, line.values, marker="o", color=color, label=metric)
plt.axvline(grid.best_params_["knn__n_neighbors"], color="gray", linestyle="--", linewidth=1)
plt.xlabel("Jumlah tetangga (k)")
plt.ylabel("F1-macro CV (5-fold berkelompok)")
plt.title("Pengaruh nilai k terhadap F1-macro")
plt.xticks(sorted(res["param_knn__n_neighbors"].unique()))
plt.legend(title="Jarak")
plt.grid(alpha=0.25)
save("k_vs_f1.png")

plt.figure(figsize=(6, 4.2))
bp_ = plt.boxplot([sd[y == c] for c in ORDER], tick_labels=ORDER, patch_artist=True,
                  medianprops={"color": "black"})
for patch, c in zip(bp_["boxes"], ORDER):
    patch.set_facecolor(COLORS[c])
    patch.set_alpha(0.8)
plt.ylabel("Durasi tidur (jam)")
plt.title("Durasi tidur menurut kelas")
plt.grid(axis="y", alpha=0.25)
save("boxplot_durasi.png")

xs, w = np.arange(len(ORDER)), 0.38
plt.figure(figsize=(6.4, 4.2))
b1 = plt.bar(xs - w / 2, [split_info["train"][c] for c in ORDER], w, label="Data latih", color="#2a7f8e")
b2 = plt.bar(xs + w / 2, [split_info["test"][c] for c in ORDER], w, label="Data uji", color="#e08a3c")
for bars in (b1, b2):
    for rect in bars:
        plt.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 0.8,
                 int(rect.get_height()), ha="center", fontsize=9)
plt.xticks(xs, ORDER)
plt.ylabel("Jumlah baris")
plt.title("Pembagian data latih dan uji per kelas")
plt.legend()
plt.grid(axis="y", alpha=0.25)
save("split_data.png")

# ====================== 7. SIMPAN MODEL DAN META ======================
joblib.dump(best, MODEL_PATH)
meta = {
    "dataset": {"rows_raw": rows_raw, "rows_clean": int(len(df)),
                "class_counts": {k: int(v) for k, v in counts.items()},
                "features": FEATURES},
    "data_quality": data_quality,
    "train_rows": int(len(X_train)),
    "test_rows": int(len(X_test)),
    "split": split_info,
    "classes": classes,
    "best_params": {"n_neighbors": int(grid.best_params_["knn__n_neighbors"]),
                    "weights": grid.best_params_["knn__weights"],
                    "metric": grid.best_params_["knn__metric"]},
    "cv_f1": round(float(grid.best_score_), 4),
    "nested_cv": nested,
    "train_metrics": rnd(train_m),
    "test_metrics": rnd(test_m),
    "report": report,
    "confusion": {"labels": classes, "matrix": cm.tolist()},
    "trials": trials,
    "total_trials": int(len(res)),
    "sleep_analysis": sleep_analysis,
    "sklearn_version": sklearn.__version__,
}
META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

print("\n==================== RINGKASAN ====================")
print(f"Model tersimpan : {MODEL_PATH}")
print(f"Versi sklearn   : {sklearn.__version__}  (tulis di requirements.txt)")
print(f"Parameter       : {meta['best_params']}")
print(f"Nested CV       : akurasi {nested['accuracy_mean']:.3f} ± {nested['accuracy_std']:.3f} | "
      f"F1-macro {nested['mean']:.3f} ± {nested['std']:.3f} ({nested['n_runs']} ujian)")
print(f"Data uji (1 split, seed {SEED}): akurasi {test_m['accuracy']:.3f} | F1-macro {test_m['f1']:.3f}")
print(f"Batas atas akurasi dataset: {data_quality['ceiling_accuracy']:.3f}")