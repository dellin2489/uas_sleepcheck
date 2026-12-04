// Konfirmasi sebelum menghapus data
document.querySelectorAll(".form-hapus").forEach(function (form) {
  form.addEventListener("submit", function (e) {
    var tanggal = form.dataset.tanggal || "ini";
    if (!confirm('Yakin ingin menghapus riwayat tanggal "' + tanggal + '"?')) {
      e.preventDefault();
    }
  });
});

// Pencarian tanggal
var inputCari = document.getElementById("cari-tanggal");
if (inputCari) {
  var jumlah = document.getElementById("jumlah-data");
  var kosong = document.getElementById("tidak-ditemukan");
  var baris = document.querySelectorAll(".history-table tbody tr");

  inputCari.addEventListener("input", function () {
    var kata = inputCari.value.trim().toLowerCase();
    var tampil = 0;
    baris.forEach(function (row) {
      var tanggal = row.querySelector(".kolom-tanggal").textContent.toLowerCase();
      var cocok = tanggal.includes(kata);
      row.style.display = cocok ? "" : "none";
      if (cocok) tampil++;
    });
    if (jumlah) jumlah.textContent = tampil + " data";
    if (kosong) kosong.style.display = tampil === 0 ? "" : "none";
  });
}

// === KALENDER TIDUR ===
(function () {
  const daysContainer = document.getElementById("calendar-days");
  const monthLabel = document.getElementById("cal-month-name");
  const yearLabel = document.getElementById("cal-year");
  const detailBox = document.getElementById("calendar-detail");
  const prevBtn = document.getElementById("prev-month");
  const nextBtn = document.getElementById("next-month");
  const dataEl = document.getElementById("calendar-data");

  if (!daysContainer || !dataEl) return;

  const CALENDAR_DATA = JSON.parse(dataEl.textContent);

  const namaBulan = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
  let currentDate = new Date();
  let currentYear = currentDate.getFullYear();
  let currentMonth = currentDate.getMonth();

  function renderCalendar(year, month) {
    daysContainer.innerHTML = "";
    monthLabel.textContent = namaBulan[month];
    yearLabel.textContent = year;

    const firstDay = new Date(year, month, 1).getDay();
    const totalDays = new Date(year, month + 1, 0).getDate();

    for (let i = 0; i < firstDay; i++) {
      const empty = document.createElement("div");
      daysContainer.appendChild(empty);
    }

    for (let day = 1; day <= totalDays; day++) {
      const cell = document.createElement("div");
      cell.classList.add("cal-day");
      cell.textContent = day;

      const mm = String(month + 1).padStart(2, "0");
      const dd = String(day).padStart(2, "0");
      const dateKey = `${year}-${mm}-${dd}`;
      const info = CALENDAR_DATA[dateKey];

      if (info) {
        cell.classList.add("has-data");
      }

      // Semua tanggal bisa diklik
      cell.addEventListener("click", function () {
        document.querySelectorAll(".cal-day.selected").forEach((el) => el.classList.remove("selected"));
        cell.classList.add("selected");

        if (info) {
          detailBox.innerHTML = `
            <div class="detail-header">Catatan Tidur: ${dd} ${namaBulan[month]} ${year}</div>
            <div class="detail-grid">
              <div class="detail-item">
                <span class="detail-label">Durasi Tidur</span>
                <span class="detail-value">${info.sleep_duration} jam</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Berat Badan</span>
                <span class="detail-value">${info.weight_kg} kg (${info.bmi_category})</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Aktivitas Fisik</span>
                <span class="detail-value">${info.physical_activity} menit</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Tingkat Stres</span>
                <span class="detail-value">${info.stress_level} / 10</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Detak Jantung</span>
                <span class="detail-value">${info.heart_rate} bpm</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Langkah Harian</span>
                <span class="detail-value">${info.daily_steps}</span>
              </div>
              <div class="detail-item">
                <span class="detail-label">Tekanan Darah</span>
                <span class="detail-value">${info.systolic}/${info.diastolic} mmHg</span>
              </div>
            </div>
          `;
        } else {
          detailBox.innerHTML = `
            <div class="detail-header">${dd} ${namaBulan[month]} ${year}</div>
            <div class="detail-empty">
              Belum ada catatan tidur pada tanggal ini.<br>
              <a href="/predict">Isi Data Sekarang</a>
            </div>
          `;
        }
      });

      daysContainer.appendChild(cell);
    }
  }

  prevBtn.addEventListener("click", function () {
    currentMonth--;
    if (currentMonth < 0) {
      currentMonth = 11;
      currentYear--;
    }
    renderCalendar(currentYear, currentMonth);
  });

  nextBtn.addEventListener("click", function () {
    currentMonth++;
    if (currentMonth > 11) {
      currentMonth = 0;
      currentYear++;
    }
    renderCalendar(currentYear, currentMonth);
  });

  renderCalendar(currentYear, currentMonth);
})();