# Proyek UAS - Sleep Check App

Aplikasi web klasifikasi kualitas tidur menggunakan **FastAPI**, **Machine Learning**, dan **PostgreSQL**.

## Prasyarat

- Python 3.13 (atau versi yang kompatibel dengan `requirements.txt`)
- PostgreSQL + pgAdmin 4
- Git

## Cara Menjalankan Proyek

### 1. Clone Repository

```bash
git clone https://github.com/dellin2489/uas_sleepcheck.git
cd uas_sleepcheck
```

### 2. Buat Virtual Environment & Install Dependency

```bash
py -3.13 -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

> **Catatan:** Gunakan `py -3.13` jika di laptop terpasang 2 atau lebih versi Python. Jika hanya ada satu versi, cukup `python -m venv venv`.

### 3. Konfigurasi Environment (`.env`)

Salin `.env.example` menjadi `.env`:

```bash
copy .env.example .env
```

Buka `.env`, lalu isi `DB_PASSWORD` sesuai password PostgreSQL di komputermu.

### 4. Setup Database

1. Buat database baru bernama `sleepcheck` di pgAdmin / PostgreSQL lokalmu.
2. Jalankan seluruh skrip di file `database.sql` melalui **Query Tool pgAdmin 4** untuk membuat struktur tabel.

### 5. Jalankan Aplikasi

```bash
uvicorn app.main:app --reload
```

Buka browser di <http://127.0.0.1:8000>.

### 6. Buat Profil Awal

Masuk ke halaman **Prediksi**, lalu isi data profil (Nama, Usia, Gender, Tinggi Badan) minimal satu kali agar sesi browser (`user_id = 1`) terbentuk di database.

### 7. Data Dummy (Opsional)

Jika ingin langsung melihat contoh riwayat tidur yang sudah terisi penuh (1–7 November 2026), jalankan query berikut di **Query Tool pgAdmin 4**:

> **Penting:** Lakukan langkah 6 terlebih dahulu, karena query ini memakai `user_id = 1`.

```sql
WITH new_period AS (
    INSERT INTO sleep_periods (user_id, start_date, end_date, status)
    VALUES (1, '2026-11-01', '2026-11-07', 'completed')
    RETURNING id
),
insert_daily AS (
    INSERT INTO daily_sleep_records (
        user_id, period_id, record_date, weight_kg, bmi, bmi_category,
        sleep_duration, physical_activity, stress_level, heart_rate,
        daily_steps, systolic, diastolic
    )
    SELECT 1, id, d.record_date, d.weight_kg, d.bmi, d.bmi_category,
           d.sleep_duration, d.physical_activity, d.stress_level, d.heart_rate,
           d.daily_steps, d.systolic, d.diastolic
    FROM new_period,
    (VALUES
        ('2026-11-01'::date, 65.0, 22.49, 'Normal', 7.5, 45, 4, 72, 7500, 118, 78),
        ('2026-11-02'::date, 65.2, 22.56, 'Normal', 7.0, 40, 5, 74, 6800, 120, 80),
        ('2026-11-03'::date, 65.0, 22.49, 'Normal', 8.0, 60, 3, 70, 8500, 116, 76),
        ('2026-11-04'::date, 64.8, 22.42, 'Normal', 7.2, 50, 4, 72, 7200, 118, 78),
        ('2026-11-05'::date, 65.0, 22.49, 'Normal', 6.8, 35, 6, 76, 6200, 122, 82),
        ('2026-11-06'::date, 65.1, 22.53, 'Normal', 7.5, 55, 4, 71, 8000, 118, 78),
        ('2026-11-07'::date, 65.0, 22.49, 'Normal', 8.2, 60, 3, 69, 9000, 115, 75)
    ) AS d(
        record_date, weight_kg, bmi, bmi_category, sleep_duration,
        physical_activity, stress_level, heart_rate, daily_steps,
        systolic, diastolic
    )
)
INSERT INTO predictions (
    user_id, period_id, start_date, end_date, knn_label, knn_proba
)
SELECT
    1, id, '2026-11-01', '2026-11-07', 'None',
    '{"None": 0.87, "Insomnia": 0.08, "Sleep Apnea": 0.05}'::jsonb
FROM new_period;
```

## Alur Kerja Git (Aturan Anggota Kelompok)

### 1. Ambil update terbaru dari `main`

```bash
git pull origin main
```

### 2. Buat branch baru untuk fiturmu

```bash
git checkout -b nama-branch-kamu
```

Contoh nama branch: `anggota1-ai`, `anggota2-backend`, `anggota3-frontend`, `anggota4-fitur`.

### 3. Simpan dan unggah perubahan

```bash
git add .
git commit -m "Deskripsi pekerjaan"
git push -u origin nama-branch-kamu
```

### 4. Buat Pull Request (PR)

1. Buka repositori: <https://github.com/dellin2489/uas_sleepcheck>
2. Klik tombol **Compare & pull request**.
3. Minta ketua/anggota lain untuk me-review dan merge ke `main`.