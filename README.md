# Proyek UAS - Sleep Check App

Aplikasi web klasifikasi kualitas tidur menggunakan FastAPI, Machine Learning, dan PostgreSQL.

## Cara Menjalankan Proyek (Setup Awal)

1. **Clone Repository**

   ```bash
   git clone https://github.com/dellin2489/uas_sleepcheck.git
   cd uas_sleepcheck
   ```

2. **Buat Virtual Environment & Install Dependency**

   ```bash
   py -3.13 -m venv venv (Jika di laptop ada 2 atau lebih versi python)
   venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```

3. **Konfigurasi Database (.env & SQL)**

   - Salin file `.env.example` menjadi `.env`:

     ```bash
     copy .env.example .env
     ```

   - Buka file `.env`, lalu isi `DB_PASSWORD` sesuai dengan password PostgreSQL di komputermu.
   - Buat database baru bernama `sleepcheck` di pgAdmin / PostgreSQL lokalmu.

4. **Setup Database & Data Dummy (Opsional)**

   - Buat database baru di PostgreSQL (misalnya `sleepcheck`).
   - Jalankan seluruh skrip yang ada pada file `database.sql` melalui pgAdmin 4 untuk membuat struktur tabel.
   - Jalankan server FastAPI (`uvicorn app.main:app --reload`), lalu buka web di browser.
   - Masuk ke halaman **Prediksi** dan isi data profil awal (Nama, Usia, Gender, Tinggi Badan) minimal satu kali agar sesi browser (`user_id = 1`) terbentuk di database.
   - *(Opsional)* Jika ingin langsung melihat contoh riwayat data tidur yang sudah terisi penuh (1–7 November 2026), jalankan query berikut di **Query Tool pgAdmin 4**:

   ```sql
   -- 1. Pastikan periode dan catatan harian masuk ke user_id = 1
   INSERT INTO sleep_periods (id, user_id, start_date, end_date, status)
   VALUES (1, 1, '2026-11-01', '2026-11-07', 'completed')
   ON CONFLICT (id) DO NOTHING;

   INSERT INTO daily_sleep_records (
      user_id, period_id, record_date, weight_kg, bmi, bmi_category,
      sleep_duration, physical_activity, stress_level, heart_rate,
      daily_steps, systolic, diastolic
   ) VALUES
   (1, 1, '2026-11-01', 65.0, 22.49, 'Normal', 7.5, 45, 4, 72, 7500, 118, 78),
   (1, 1, '2026-11-02', 65.2, 22.56, 'Normal', 7.0, 40, 5, 74, 6800, 120, 80),
   (1, 1, '2026-11-03', 65.0, 22.49, 'Normal', 8.0, 60, 3, 70, 8500, 116, 76),
   (1, 1, '2026-11-04', 64.8, 22.42, 'Normal', 7.2, 50, 4, 72, 7200, 118, 78),
   (1, 1, '2026-11-05', 65.0, 22.49, 'Normal', 6.8, 35, 6, 76, 6200, 122, 82),
   (1, 1, '2026-11-06', 65.1, 22.53, 'Normal', 7.5, 55, 4, 71, 8000, 118, 78),
   (1, 1, '2026-11-07', 65.0, 22.49, 'Normal', 8.2, 60, 3, 69, 9000, 115, 75);

   INSERT INTO predictions (
      user_id, period_id, start_date, end_date, knn_label, knn_proba
   ) VALUES (
      1, 1, '2026-11-01', '2026-11-07', 'None',
      '{"None": 0.87, "Insomnia": 0.08, "Sleep Apnea": 0.05}'::jsonb
   );

   -- 2. Sinkronisasi Sequence ID
   SELECT setval(pg_get_serial_sequence('sleep_periods', 'id'), COALESCE((SELECT MAX(id) FROM sleep_periods), 1));
   SELECT setval(pg_get_serial_sequence('daily_sleep_records', 'id'), COALESCE((SELECT MAX(id) FROM daily_sleep_records), 1));
   SELECT setval(pg_get_serial_sequence('predictions', 'id'), COALESCE((SELECT MAX(id) FROM predictions), 1));
   ```

5. **Jalankan Aplikasi**

   ```bash
   uvicorn app.main:app --reload
   ```

   Buka browser di `http://127.0.0.1:8000`.

## Alur Kerja Git (Aturan Anggota Kelompok)

1. **Ambil update terbaru dari branch `main`:**

   ```bash
   git pull origin main
   ```

2. **Buat branch baru untuk pengerjaan fiturmu:**

   ```bash
   git checkout -b nama-branch-kamu
   ```

   *(Contoh usulan nama branch: `anggota1-ai`, `anggota2-backend`, `anggota3-frontend`, `anggota4-fitur`)*

3. **Simpan dan unggah perubahan:**

   ```bash
   git add .
   git commit -m "Deskripsi pekerjaan"
   git push -u origin nama-branch-kamu
   ```

4. **Buat Pull Request (PR) di GitHub:**

   * Buka repositori di GitHub (`https://github.com/dellin2489/uas_sleepcheck`), klik tombol **Compare & pull request**.

   * Minta ketua/anggota lain untuk review dan merge ke `main`.