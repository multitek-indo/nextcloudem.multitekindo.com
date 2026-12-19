# Office di browser · panduan operator dan IT client

[Audit 17–19 Desember](../../incidents/2026-12-19-office-browser-review.md) · [Pelacakan G5 di #15](https://github.com/multitek-indo/nextcloudem.multitekindo.com/issues/15) · [SOP produksi](../../handbook/03-operations-sop.md) · [Uji Files dan sync](../../operations/v22-foreground-io-qa.md)

Gunakan saat dokumen gagal dibuka, lambat, atau perubahan belum pasti tersimpan. Langkah diagnostik pasif dapat dilakukan ketika ada keluhan. Uji tulis hanya pada salinan khusus dan saat kondisi stabil. Alat di direktori ini opsional, tanpa instalasi layanan atau penjadwalan otomatis.

## Penanganan darurat

**Operator sudah menahan timer dan menonaktifkan autostart.** Dua pemeriksaan menunjukkan disabled/inactive. Jangan ulangi stop atau disable. Lanjutkan ke [verifikasi pemulihan](#verifikasi-terpisah). Gunakan bagian tindakan darurat hanya jika timer kembali aktif.

**Gangguan 19 Desember sekitar 12.20–12.22 WIB.** Browser gagal memuat Collabora. PSI full avg10 guest mencapai 95,01%. Checksum Governor cocok dengan V1.0.1. Jangan ulangi rollback, melakukan scan atau memulai ulang Nextcloud, database atau CODE. Biarkan tab yang memuat perubahan belum tersimpan tetap terbuka. Hentikan uji tambahan.

### Tahan pemicu jadwal tanpa menghentikan proses

Untuk operator berwenang pada **guest Nextcloud**. Gunakan ketika timer kembali aktif sesudah boot dan operasi pengguna terganggu. Dampak yang diterima sementara adalah indeks laporan lama tertinggal. Pertahankan audit mentah dan Security Collector independen. Jangan jalankan saat unit sedang diubah. Periksa bahwa unit lokal tidak memiliki mekanisme khusus yang dapat menghentikan layanan lain. Pada bukti terbaru, Triggers menunjuk ke indexer, sedangkan RequiredBy, BoundBy, ConsistsOf dan PropagatesStopTo kosong.

**Blok ini melakukan perubahan runtime.** Pemeriksaan berikut hanya menargetkan timer legacy. Jika jadwal sudah berhenti, cukup lanjut ke bagian verifikasi. Bila ada dependensi, properti hilang atau state berubah, periksa manual. Jangan memaksa stop. Pemeriksaan dan tindakan tidak atomik.

```bash
(
set -eu
export LC_ALL=C SYSTEMD_PAGER=cat
T=monitoringanggota-index.timer
S=monitoringanggota-index.service
info=$(systemctl show --all "$T" \
  -p Id -p LoadState -p ActiveState -p Triggers -p PropagatesStopTo \
  -p ConsistsOf -p BoundBy -p RequiredBy -p RequisiteOf -p UpheldBy \
  -p OnSuccess -p OnFailure)
for expected in "Id=$T" LoadState=loaded "Triggers=$S" PropagatesStopTo= \
    ConsistsOf= BoundBy= RequiredBy= RequisiteOf= UpheldBy= OnSuccess= OnFailure=; do
    grep -Fxq "$expected" <<<"$info" || { echo "REVIEW $expected"; exit 1; }
done
if grep -Fxq ActiveState=inactive <<<"$info"; then
    echo TIMER_ALREADY_INACTIVE
    exit 0
fi
grep -Fxq ActiveState=active <<<"$info" || { echo REVIEW_TIMER_STATE; exit 1; }
systemctl --job-mode=fail stop "$T" || { echo VERIFY_TIMER_STATE; exit 1; }
test "$(systemctl show "$T" -p ActiveState --value)" = inactive ||
    { echo VERIFY_TIMER_STATE; exit 1; }
echo TIMER_INACTIVE_VERIFY_WRITER
)
```

### Verifikasi terpisah

**Checkpoint 19 Desember.** Operator telah menghentikan timer dan menonaktifkan autostart. Pada sampel terakhir, avg10/avg60 sudah di bawah 5%, tetapi Governor masih CRITICAL, low 5. Jika dibutuhkan, gunakan pemeriksaan baca-saja berikut. Status failed/timeout dengan kedua PID nol menyimpan bukti kegagalan sebelumnya. Jangan melakukan reset-failed untuk mengubah tampilan.

```bash
TZ=Asia/Jakarta date -Is
systemctl --root=/ is-enabled monitoringanggota-index.timer || true
systemctl show monitoringanggota-index.timer -p ActiveState
systemctl show monitoringanggota-index.service -p ActiveState -p Result \
  -p MainPID -p ControlPID -p ExecMainExitTimestamp
cat /proc/pressure/io
```

1. **Timer inactive** menahan pemicu terjadwal. Status enabled berarti jadwal dapat kembali saat boot. Perintah stop timer tidak menyelesaikan job yang sudah berjalan atau mencegah pemicu lain.
2. **Writer masih activating atau PID belum nol.** Tunggu hingga proses keluar alami atau mencapai batas waktu yang sudah dikonfigurasi. Jangan kill, restart, reset-failed atau hapus journal SQLite. Dengan batas historis 180 detik dan start 12.20.41 WIB, 12.23.41 WIB merupakan waktu cek awal. Tidak ada jaminan proses berakhir tepat saat itu. Jika tetap aktif, periksa status proses dan antrean storage secara pasif.
3. **Writer inactive atau failed dan kedua PID nol.** Catat waktu. Periksa proses tersisa di cgroup sebelum recovery indeks. Bandingkan PSI sekarang dan satu kali 30–60 detik kemudian. Pantau 15–30 menit pada beban alami untuk mendeteksi kekambuhan. Jangan menyamakan perubahan avg10 dengan pulihnya Office.
4. **Jika PSI tetap tinggi**, bandingkan host dan guest dengan [sampel pasif](office_io.py) sesuai panduan di bawah. Ingat bahwa device mapper dan disk di bawahnya bisa mencatat I/O yang sama. **Jika stabil tetapi Office masih gagal**, periksa Files dan unduhan pembanding lalu cocokkan log editor, WOPI, SSL, proxy dan batas worker pada waktu gagal. Jangan melonggarkan validasi TLS.
5. **Setelah stabil**, coba satu salinan uji kecil di tab baru. Verifikasi simpan penanda dan buka ulang setelah konfirmasi server. Catat hasil di [Issue #15](https://github.com/multitek-indo/nextcloudem.multitekindo.com/issues/15) secara agregat. Lanjutkan QA per PC secara bertahap.

### Membedakan kendala saat ini dari riwayat stall

Untuk pemeriksaan cepat, ambil satu interval pasif sepuluh detik pada guest. Tidak perlu Python tambahan jika sudah memakai [office_io.py](office_io.py) dengan device yang benar. Persentase interval dihitung dari selisih counter full dalam mikrodetik dan durasi aktual. Periksa bersama avg10 dan avg60. Satu interval ringan tidak menutup insiden.

```bash
python3 -I -B - <<'PY'
import time
from pathlib import Path

def sample():
    text = Path('/proc/pressure/io').read_text()
    row = next(s for s in text.splitlines() if s.startswith('full '))
    fields = dict(pair.split('=', 1) for pair in row.split()[1:])
    return time.monotonic_ns(), int(fields['total']), row

try:
    t0, u0, before = sample()
    print(before, flush=True)
    time.sleep(10)
    t1, u1, after = sample()
    print(after)
    if t1 <= t0 or not 0 <= (u1-u0)*1000 <= t1-t0:
        raise ValueError
    print(f"full_interval={(u1-u0)*100000/(t1-t0):.2f}% seconds={(t1-t0)/1e9:.2f}")
except (OSError, ValueError, KeyError, StopIteration):
    raise SystemExit("PSI_UNKNOWN")
PY
```

- **Interval rendah, avg60 masih tinggi** — lanjutkan observasi ringan, pertahankan HOLD dan jangan memaksa Governor NORMAL. Pastikan state diperbarui. Hitungan pemulihan dimulai setelah sampel rata-rata 60 detik memenuhi ambang, bukan saat timer dihentikan.
- **Interval tetap tinggi atau kembali naik saat timer inactive dan PID nol** — cek antrean host, VM lain dan proses guest pada interval yang sama sesuai panduan di bawah. Jangan fokus hanya pada indexer.
- **Aktivitas pengguna kembali lancar** — konfirmasi satu dokumen uji di sesi baru sesudah kondisi stabil. Catat hasil bersama waktu dan PSI. Untuk verifikasi pascainsiden 19 Desember, gunakan pengamatan alami 30 menit agar mencakup sekitar dua selang timeout historis.

[Definisi avg10, avg60, avg300 dan total](https://docs.kernel.org/accounting/psi.html)

### Mencegah jadwal kembali saat reboot

**Perubahan sudah dilakukan pada 19 Desember.** Operator mengonfirmasi disabled/inactive dua kali setelah 12.30.51 WIB. Jangan menjalankan ulang blok perubahan pada kondisi ini. Saat boot terjadwal berikutnya, gunakan [verifikasi baca-saja](#verifikasi-terpisah) setelah melewati pemicu awal lima menit beserta toleransinya. Periksa jurnal boot untuk memastikan tidak ada pemicu lain. Hindari reboot khusus untuk pengujian.

**Dasar keputusan.** Pada 12.30.51 WIB timer sudah inactive. Konfigurasi operator hanya menunjukkan `WantedBy=timers.target` untuk instalasi, tanpa `Also=`. Pemicu `OnBootSec=5min` dan `OnUnitInactiveSec=5min` memakai toleransi 30 detik. Menahan autostart mencegah aktivasi melalui tautan boot standar. Langkah ini tidak mengurangi beban saat ini karena timer sudah berhenti. Trigger manual atau unit lain masih dapat mengaktifkannya.

**Dampak dan prasyarat.** Tunggu respons guest stabil. Pertahankan audit mentah dan Security Collector independen. Laporan Audit Log legacy akan tertinggal. Tetapkan pemilik dan waktu review backlog. Pastikan tidak ada perubahan unit bersamaan. Gunakan hanya pada guest yang benar dengan konfigurasi standar yang telah ditinjau. Periksa dan simpan status awal, konfigurasi dan symlink secara privat. Untuk pemeriksaan lokal gunakan `systemctl cat monitoringanggota-index.timer` dan `systemctl list-dependencies --reverse monitoringanggota-index.timer`. Jika terdapat alias, `Also=`, symlink tambahan buatan manual atau hubungan yang belum jelas, hentikan di tahap HOLD runtime dan review. Perintah disable dapat menghapus tautan manual dan turut menonaktifkan unit yang disebut dalam `Also=`.

**Perubahan autostart setelah disetujui.** Blok untuk Bash berikut memeriksa status timer, target tautan standar dan proses writer. Hanya perubahan konfigurasi boot yang dilakukan. Verifikasi status di disk terpisah dari status aktif. Tidak menggunakan `--now`, tidak memuat ulang manager dan tidak memulai timer.

```bash
(
set -eu
export LC_ALL=C SYSTEMD_PAGER=cat
T=monitoringanggota-index.timer
S=monitoringanggota-index.service
LINK=/etc/systemd/system/timers.target.wants/$T
test "$(systemctl show "$T" -p ActiveState --value)" = inactive
test "$(systemctl show "$T" -p Triggers --value)" = "$S"
test "$(systemctl show "$T" -p NeedDaemonReload --value)" = no
case "$(systemctl show "$S" -p ActiveState --value)" in
    inactive|failed) ;;
    *) echo REVIEW_WRITER; exit 1 ;;
esac
test "$(systemctl show "$S" -p MainPID --value)" = 0
test "$(systemctl show "$S" -p ControlPID --value)" = 0
test "$(systemctl --root=/ is-enabled "$T")" = enabled
test -L "$LINK"
test "$(readlink -e "$LINK")" = "/etc/systemd/system/$T"
unit=$(systemctl cat "$T")
if grep -Eq '^[[:space:]]*(Also|Alias|RequiredBy|UpheldBy)[[:space:]]*=' <<<"$unit"; then
    echo REVIEW_INSTALL
    exit 1
fi
systemctl --no-reload disable "$T"
test ! -L "$LINK"
test "$(systemctl --root=/ is-enabled "$T" || true)" = disabled
test "$(systemctl show "$T" -p ActiveState --value)" = inactive
echo TIMER_DISABLED_ON_DISK_AND_INACTIVE
)
```

Jika blok berhenti, cek ulang status pada disk serta runtime. Jangan langsung mengulang. Status `disabled` dan `inactive` masing-masing dapat menghasilkan exit code nonnol saat diperiksa dengan is-enabled dan is-active. Dengan `--no-reload`, dependensi yang dimuat systemd bisa masih mencerminkan konfigurasi lama hingga reload terencana atau boot. Verifikasi ulang pada boot terjadwal berikutnya tanpa reboot khusus. Jangan menilai mitigasi dari keluaran disable saja.

**Rollback konfigurasi boot.** Hanya setelah recovery indeks, perbaikan writer, pengujian serta persetujuan. Untuk unit standar yang awalnya enabled, jalankan `systemctl --no-reload enable monitoringanggota-index.timer` lalu periksa `systemctl --root=/ is-enabled monitoringanggota-index.timer` dan tautan asli. Timer tetap perlu diverifikasi inactive. Untuk melanjutkan eksekusi, lakukan review terpisah terhadap admission, jam sepi dan risiko catch-up. Mengaktifkan timer ketika batas `OnBootSec` sudah lewat dapat segera memicu service.

[Aturan timer](https://man7.org/linux/man-pages/man5/systemd.timer.5.html) · [Dampak disable, enable dan no-reload](https://man7.org/linux/man-pages/man1/systemctl.1.html)

## Ketika ada keluhan

1. **Jaga perubahan yang belum tersimpan.** Jangan tutup atau muat ulang tab yang masih menyimpan pekerjaan, menimpa dokumen atau mengulang Save setelah timeout. Minta IT memeriksa versi server dari sesi lain yang berwenang. Catat waktu WIB hingga detik, tahap gagal dan kode error tanpa URL atau isi berkas.
2. **Tentukan luas dampak.** Tanyakan apakah Files, PDF dan unduhan juga lambat, apakah terjadi pada dokumen lain dan PC lain. Gunakan pekerjaan yang sedang berlangsung. Tunda tes tambahan selama pengguna terganggu.
3. **Lindungi pekerjaan pengguna.** Jangan mulai scan, reindex, restore massal, preview massal atau backup lokal tambahan. Jangan hentikan Nextcloud, editor, audit mentah, Security Collector, cron native, VM atau transaksi aktif. Koordinasikan pekerjaan preservasi dan backup independen agar tidak berimpit.
4. **Selaraskan waktu.** Ambil pengamatan host dan guest yang beririsan dengan keluhan. Simpan bukti privat sebelum log berotasi. Jika simpan gagal, data berubah tak terduga atau banyak PC berhenti bersamaan, eskalasi segera ke penanggung jawab produksi.
5. **Pilih cabang diagnosis** dari tabel di bawah. Satu HTTP 200 lokal tidak menutup insiden.

| Temuan pada waktu yang sama | Fokus berikutnya |
|---|---|
| Files, PDF, unduh dan Office lambat di beberapa PC, PSI/await/antrean naik | Bandingkan disk logis host, LV VM dan disk guest. Korelasikan sync, PHP, DB, pekerjaan VM lain dan batch. Jika host tenang, periksa antrean dan limit lokal guest. |
| Semua dokumen Office gagal, Files dan unduh sehat di beberapa PC | Identifikasi editor, cek pemuatan aset, sesi editor, proxy, WebSocket bila dipakai dan akses balik editor ke Nextcloud. |
| Satu PC gagal, PC pembanding sehat | Bandingkan browser/profil bersih yang disetujui, DNS/TLS, proxy, Wi-Fi/LAN dan kebijakan keamanan. Gunakan sesi terpisah yang berwenang dengan izin setara. Jangan matikan proteksi endpoint. |
| Editor tampil, simpan atau buka ulang gagal | Periksa status callback/WOPI, file lock, izin, quota, versi backend, PHP/DB dan latensi tulis. Pertahankan salinan kerja. Jangan hapus lock atau paksa overwrite. |
| Hanya satu berkas atau tipe gagal | Uji salinan kecil berformat sama dan periksa dukungan format, izin, ukuran, kompleksitas dan konversi secara terpisah. |
| HTTP 401/403, 423, 502/503/504 atau koneksi putus | Pisahkan sesi/otorisasi, lock dan upstream. Catat komponen penghasil error dan waktunya. Kode saja tidak menentukan akar masalah. |

## Bukti 17 Desember yang perlu diamankan

Pada guest berwenang, baca jurnal lokal jika masih tersedia. WIB = UTC+7. Rentang 15.44–16.15 mencakup start 15.46.03 dan 15.59.33 serta HOLD 16.12.53. Untuk kasus baru, sesuaikan tanggal dan waktu. Catat jika output terpotong.

```bash
TZ=Asia/Jakarta journalctl --no-pager -o short-iso -n 160 \
  --since '2026-12-17 15:44:00' --until '2026-12-17 16:15:00' \
  -u multitek-io-governor.service -u monitoringanggota-index.service
```

Bandingkan kedua interval 180 detik dengan menit sebelum, sesudah dan waktu tanpa indexer. Cocokkan log privat proxy, Apache, PHP-FPM, Nextcloud dan editor untuk 08.44–09.15 UTC. Periksa antrean worker, timeout, status, durasi upstream, kegagalan load/save dan proses storage/backup terjadwal. Gunakan sumber log dan grafik yang sudah ada, termasuk rotasi jika tersedia. Jangan melakukan pencarian rekursif di data-dir atau membaca DB audit yang bermasalah. Jika tidak ada request editor di log, bedakan tidak ada trafik dari log yang tidak lengkap. PSI saat ini tidak dapat merekonstruksi nilai pada tanggal insiden.

## Pemeriksaan ringan pada guest

Periksa unit dari inventaris lokal. Bila nama timer berbeda, gunakan unit pemicu yang benar dari `TriggeredBy`. Periksa hasil secara privat. Perintah berikut tidak mengubah timer.

```bash
date -Is
systemctl show monitoringanggota-index.service \
  -p LoadState -p ActiveState -p Result -p MainPID -p ControlPID -p Slice -p TriggeredBy
systemctl show monitoringanggota-index.timer multitek-io-governor.timer \
  -p Id -p LoadState -p ActiveState -p UnitFileState -p LastTriggerUSec -p NextElapseUSecMonotonic
systemctl show multitek-io-governor.service -p Result -p ExecMainStatus
cat /proc/pressure/io
cat /sys/fs/cgroup/multitekbatch.slice/io.max
sha256sum /usr/local/sbin/multitek-io-governor
```

- HOLD legacy harus dibuktikan dari unit yang ditemukan, timer inactive, writer tanpa proses aktif dan PID nol. Unit writer dapat masih menyimpan status failed. Jika timer masih enabled, cek ulang setelah reboot. Jika aktif kembali, koordinasikan penahanan **timer legacy saja** dengan operator. Verifikasi dependensi stop dan tunggu writer selesai alami. Jangan hapus journal SQLite atau lock. Raw audit dan collector independen harus tetap berjalan.
- Cocokkan checksum, versi, mode dan batas kernel dengan [profil Governor](../io-governor-rollback.md). Jangan menganggap profil sudah berubah karena PR. Gunakan `multitek-batch --check` hanya pada preflight yang sesuai. Exit 75 berarti tunda. Kesalahan, status usang atau lock tidak jelas juga berarti tunda.
- Untuk batch opsional, pertahankan persyaratan guest full avg10 **dan** avg60 <5%, Governor NORMAL dan admission berhasil. Sebagai tambahan untuk QA, minta host full avg60 <5%, kapasitas cukup dan tren stabil. Tunda jika pool data atau metadata ≥80%, ada keluhan, indikator meningkat, status belum diketahui atau recovery berisiko sedang berjalan. Ini ambang awal internal. Pekerjaan produksi normal tetap diprioritaskan.
- Ketika sistem stabil, cek satu kali `sudo nextcloud.occ app:list --enabled` pada instalasi Snap yang sesuai. Identifikasi aplikasi yang melayani format tersebut melalui pengaturan admin serta request editor aktual. Jangan membagikan output lengkap. Beberapa aplikasi dapat terpasang bersamaan.

## Status indexer dan Governor

**19 Desember, 12.14.54 WIB.** Timer teramati active/enabled dengan service failed/timeout. Bukti berikutnya menunjukkan empat waktu timeout unik dan run baru mulai 12.20.41 WIB. Periksa perbedaan timestamp mulai timer, mulai dan akhir service, serta waktu baca state.

### Diagnosis baca-saja

Jalankan pada guest yang terverifikasi. Output tetap disimpan privat. Perintah berikut membatasi pembacaan jurnal ke 60 entri terakhir unit pada boot saat ini dan hanya menampilkan waktu baris kegagalan yang dikenali. Pesan systemd dapat berbeda atau arsip terpotong. Output kosong tidak membuktikan nihil timeout.

```bash
(
export TZ=Asia/Jakarta LC_ALL=C SYSTEMD_PAGER=cat
date -Is
uptime -s
systemctl show monitoringanggota-index.timer -p ActiveState -p UnitFileState \
  -p ActiveEnterTimestamp -p LastTriggerUSec -p Triggers
systemctl show monitoringanggota-index.service -p ActiveState -p Result \
  -p ExecMainStartTimestamp -p ExecMainExitTimestamp -p MainPID -p ControlPID
systemctl list-timers --all --no-pager monitoringanggota-index.timer multitek-io-governor.timer
journalctl -b -n 60 --no-pager -o short-iso -u monitoringanggota-index.service |
  awk '/Failed with result .timeout.|start operation timed out/ {print $1, "TIMEOUT_MARKER"}'
stat -c 'STATE_MTIME=%y' /run/multitek-io-governor.json
systemctl show multitek-io-governor.service -p Result -p ExecMainExitTimestamp
python3 -I -B - <<'PY'
import json
from pathlib import Path
try:
    state = json.loads(Path("/run/multitek-io-governor.json").read_text())
    if not isinstance(state, dict) or not {"version", "mode", "psi_full_avg60", "low"} <= state.keys():
        raise ValueError
    print({key: state.get(key) for key in ("version", "mode", "psi_full_avg60", "low")})
except (OSError, ValueError):
    print("STATE_UNREADABLE_OR_INVALID")
PY
cat /proc/pressure/io
)
```

Satu timeout dapat menghasilkan dua marker. Periksa pasangan timestamp start/exit untuk menghitung kejadian. Bila waktu boot berdekatan dengan aktivasi timer, cocokkan jurnal boot sebelum menyimpulkan penyebab. Jangan melakukan reset-failed selama diagnosis. Ambil satu pembacaan ulang setelah satu atau dua periode timer jika state tampak usang. Periksa waktu pembaruan dan hasil service Governor. Jika data stale, tidak valid atau CRITICAL, tunda batch tambahan.

### Penahanan terencana ketika writer sudah berhenti

Gunakan bagian ini untuk maintenance terencana. Saat gangguan produksi dan writer masih berjalan, gunakan [penanganan darurat](#penanganan-darurat) agar jadwal berikutnya dapat ditahan tanpa menunggu writer keluar.

**Dampak** — indeks lama dan laporan yang membacanya bisa tertinggal. Pastikan pencatatan audit mentah serta Security Collector independen tetap berjalan. Periksa unit dan dependensi lokal, termasuk action khusus dan pemicu lain. Catat status awal, backlog, penanggung jawab dan waktu tinjau. Jangan jalankan ketika ada perubahan unit lain atau pemulihan DB berlangsung.

Blok berikut khusus unit yang terdokumentasi dan default **hanya preflight**. Setelah persetujuan untuk menahan timer, ubah `APPLY=0` menjadi `APPLY=1` di salinan lokal. Blok menolak properti yang hilang, dependensi terkait stop, status tak dikenal, PID yang masih berjalan atau antrean unit. Bila ditolak, tinjau hasil diagnosis dan biarkan writer selesai alami. Hindari retry otomatis. Pemeriksaan dan stop tidak atomik.

```bash
(
set -eu
export LC_ALL=C SYSTEMD_PAGER=cat
APPLY=0
T=monitoringanggota-index.timer
S=monitoringanggota-index.service
check_property() {
    actual=$(systemctl show --all "$1" -p "$2") || exit 1
    if [ "$actual" != "$2=$3" ]; then
        printf 'REVIEW %s %s\n' "$1" "$2" >&2
        exit 1
    fi
}
check_writer_idle() {
    check_property "$S" LoadState loaded
    check_property "$S" Slice multitekbatch.slice
    state=$(systemctl show "$S" -p ActiveState --value) || exit 1
    case "$state" in
        failed|inactive) ;;
        *) echo WRITER_NEEDS_REVIEW >&2; exit 1 ;;
    esac
    check_property "$S" MainPID 0
    check_property "$S" ControlPID 0
    jobs=$(systemctl list-jobs --no-legend --no-pager --plain "$T" "$S") || exit 1
    if [ -n "$jobs" ]; then echo JOB_PENDING >&2; exit 1; fi
}
check_property "$T" LoadState loaded
check_property "$T" UnitFileState enabled
check_property "$T" ActiveState active
check_property "$T" Triggers "$S"
for prop in PropagatesStopTo ConsistsOf BoundBy RequiredBy RequisiteOf OnSuccess OnFailure UpheldBy; do
    check_property "$T" "$prop" ""
done
check_writer_idle
if [ "$APPLY" != 1 ]; then echo PREFLIGHT_ONLY; exit 0; fi
systemctl --job-mode=fail stop "$T" || { echo STOP_FAILED_VERIFY_STATE >&2; exit 1; }
echo TIMER_STOP_REQUEST_COMPLETED
check_property "$T" ActiveState inactive
check_property "$T" UnitFileState enabled
check_writer_idle
echo TIMER_RUNTIME_HOLD_OBSERVED
)
```

Setelah permintaan stop, jika verifikasi gagal, timer mungkin sudah berhenti. Periksa ulang kedua unit, proses writer dan pemicu lain. Jangan hentikan service, jangan hapus lock, jangan memulai timer kembali secara otomatis. Status failed lama bisa tetap ada. Pastikan cgroup writer tidak memiliki proses tersisa sebelum recovery DB. HOLD runtime ini tidak mengubah enablement, dapat berakhir setelah reboot, dan tidak menghalangi pemicu lain. Catat ulang status setelah perubahan dan setelah reboot.

**Pemulihan jadwal** — hanya jika status awal active/enabled, sesudah backup, recovery indeks pada salinan, validasi integritas, perbaikan writer, admission aman dan persetujuan. Tinjau potensi eksekusi langsung sebelum `systemctl start monitoringanggota-index.timer`. Verifikasi trigger natural, hasil, rearm, umur backlog dan dampak pada Office. Jangan start service manual untuk menguji.

[Relasi antarunit systemd](https://man7.org/linux/man-pages/man5/systemd.unit.5.html) · [Perilaku systemctl](https://man7.org/linux/man-pages/man1/systemctl.1.html)

## Jalur editor

Pengamatan 19 Desember mengonfirmasi aplikasi Nextcloud Office dan Built-in CODE aktif. Mulai dari **Pengaturan administrasi → Office**. Tanpa mengubah atau menyimpan setelan, periksa apakah CODE bawaan dipilih atau ada server Collabora eksternal. Konfirmasi lewat satu sesi kerja normal. Jika memang memakai CODE bawaan, bedakan waktu awal proses dan waktu pembukaan berikutnya, ruang direktori temporer, log layanan serta waktu WOPI. Jangan hapus isi direktori temporer atau memulai ulang CODE saat dokumen aktif. [Panduan CODE bawaan](https://github.com/CollaboraOnline/richdocumentscode)

| Integrasi terverifikasi lokal | Pemeriksaan pada jalur normal, tanpa mengubah konfigurasi |
|---|---|
| Nextcloud Office / Collabora (`richdocuments`) | Browser harus mencapai Nextcloud dan editor. Periksa konektivitas dua arah Nextcloud ↔ Collabora, TLS, discovery dan capabilities. Pada server eksternal, periksa rute `/hosting/discovery`, `/hosting/capabilities`, aset `/browser` dan WebSocket `/cool/…/ws` pada proxy. Periksa log WOPI saat editor meminta metadata, membaca dan menyimpan. Untuk CODE bawaan, pastikan Nextcloud dapat mencapai hostname sendiri dan gunakan rute bawaan aktual. |
| ONLYOFFICE (`onlyoffice`) | Periksa apakah browser dapat memuat skrip editor dan membuat sesi. Document Server harus dapat mengunduh dokumen dari Nextcloud, mengirim callback dan menyediakan hasil baru untuk diambil Nextcloud. Periksa status antarlayanan, TLS dan kesesuaian autentikasi secara privat. Konfirmasi penyimpanan akhir sesudah sesi uji terakhir selesai. |
| Lain atau belum pasti | Catat jenis dan versi integrasi, lokasi layanan dan jalur akses yang sebenarnya. Jangan menebak endpoint dari domain repo atau memasang editor baru untuk diagnosis. |

Di DevTools → Network, catat durasi DNS, TCP, TLS, waktu tunggu, status HTTP dan fase putusnya sesi. Nilai DNS/TLS dapat kosong jika koneksi dipakai ulang. Cocokkan dengan log server, terutama akses balik yang tidak terlihat di browser. Jangan membagikan HAR, URL bertoken, cookie, JWT atau screenshot. Jangan menonaktifkan validasi sertifikat, memperluas allowlist atau menaikkan timeout tanpa bukti.

## Sampel I/O serentak selama 30 detik

[office_io.py](office_io.py) menggunakan Python 3.8+ standar dan membaca counter Linux. Tinjau revisi dahulu dan salin hanya file ini ke lokasi privat yang disetujui di kedua mesin. Tidak ada panggilan jaringan, permintaan ke dokumen, penulisan file oleh skrip atau pemanggilan service. Jalankan dari direktori file dengan hak baca minimum. Batalkan dengan Ctrl+C bila diperlukan.

1. Di tiap node cek `date -Is`, sinkronisasi jam, `lsblk -o KNAME,TYPE,MAJ:MIN,PKNAME,SIZE` dan `findmnt -no SOURCE /`. Untuk host, cocokkan volume VM Nextcloud dari inventaris Proxmox dengan LV dan perangkat logis bersama. Cek `lvs -o lv_name,lv_size,data_percent,metadata_percent` di host. Nama device bisa berubah. Jangan mengasumsikan mapping lama.
2. Mulai dua terminal mendekati detik WIB yang sama. Pilih KNAME disk host yang mendasari pool dan disk virtual guest yang sesuai dengan `io.max`. Jangan menjumlahkan statistik parent, partisi dan dm/LV. Gunakan contoh berikut di **masing-masing** node. Tidak perlu menginstal paket.

**Terminal host Proxmox**

```bash
read -r -p 'KNAME perangkat logis bersama host: ' DEVICE
python3 -I -B office_io.py host "$DEVICE"
```

**Terminal guest Nextcloud**

```bash
read -r -p 'KNAME disk virtual guest: ' DEVICE
python3 -I -B office_io.py guest "$DEVICE"
```

3. Setiap baris JSON berisi awal dan akhir interval WIB, durasi aktual, IOPS, waktu tunggu baca/tulis rata-rata per operasi selesai, antrean rata-rata dan jumlah I/O yang masih berlangsung. `full_pct` memuat avg10, avg60 dan perubahan total stall dalam interval. `batch_ops` menghitung selisih operasi slice **hanya** pada major:minor yang dipilih. Nilai nol tidak mengesampingkan aktivitas di layer atau cgroup lain. `governor` berasal dari state lokal, tidak memvalidasi checksum atau timer.
4. Default enam interval lima detik, `--samples` menerima 1–12. Jika alat sudah tersedia, `iostat -xz -y 5 6` dan `pidstat -d 5 6` di terminal terpisah pada jendela sama bisa membantu atribusi. Jangan jalankan berurutan lalu menyamakan timestamp. Periksa secara privat, jangan unggah nama proses atau raw output.
5. `null` pada await berarti tidak ada operasi selesai atau metrik tidak tersedia. `missing` menandai data tidak lengkap, misalnya counter reset, PSI tidak tersedia, izin baca kurang, slice tidak muncul atau state tak dikenal. Skrip menandai state berumur >90 detik sebagai tidak tersedia untuk diagnosis, tanpa mengubah kebijakan Governor. Exit 0 hanya berarti data lengkap, 1 parsial, 2 input tidak valid. **Jangan pakai exit code ini untuk admission.**

## Uji per PC saat stabil

Unduh [office-client.html](office-client.html) menggunakan tombol unduh file mentah GitHub. Buka salinan lokal di browser operator. Ini formulir pencatatan manual offline. Tidak mengakses server atau merekam aktivitas PC. Tetapkan satu daftar nomor PC privat yang sama di setiap periode. Gunakan lembar terpisah untuk setiap format, kelas ukuran dan periode. Simpan CSV secara privat sebelum menutup atau memuat ulang tab. Bila HTML tidak diizinkan, gunakan kolom waktu WIB, nomor PC, browser, jaringan, format, empat durasi dan hasil secara manual. Nomor PC dan catatan tiap percobaan tidak masuk GitHub.

1. Tentukan jumlah PC dari inventaris, browser/versi, jalur jaringan dan kelas dokumen yang mewakili pekerjaan. Siapkan salinan terpisah tanpa data sensitif dengan izin edit biasa untuk setiap PC. Hindari uji serentak buatan. Jangan melakukan Delete. Pisahkan sesi pertama dan buka ulang.
2. Gunakan jalur produksi yang biasa dipakai. Ukur waktu ke daftar Files siap, lalu dari klik dokumen sampai editor bisa menerima input. Catat pembanding PDF atau unduhan kecil jika aman.
3. Edit penanda unik pada salinan. Ukur dari permintaan simpan atau pemicu autosave sampai perubahan terkonfirmasi pada server. Perhitungkan editor yang menyelesaikan callback setelah semua sesi uji ditutup normal. Jangan menutup tab dengan pekerjaan yang statusnya meragukan. Bila durasi atau hasil tidak dapat dipastikan, pilih **Belum pasti**.
4. Buka ulang dari sesi baru atau unduh ulang melalui Nextcloud dan periksa penanda pada versi yang tersimpan. Ukur waktu buka ulang. Hanya pilih **Penanda terbukti** jika seluruh tahap selesai. Bila gagal, catat tahap dan kode error secara privat, biarkan waktu tahap yang tidak selesai kosong, hentikan QA tambahan. Jangan menimpa hasil gagal dengan retry.
5. Bandingkan jam sepi dengan jam sibuk yang setara, termasuk sekitar pukul 16.00 WIB pada hari kerja. Amati 15–30 menit aktivitas alami per periode, dengan sampel singkat berpasangan saat operasi. Catat jumlah pengguna aktif secara agregat bila tersedia. Jangan menganggap satu sampel 30 detik mewakili seluruh periode.

### Syarat verifikasi

- Tiap PC target memiliki bukti berhasil di kedua periode sesuai format kerjanya. Nomor unik dihitung sekali per lembar. Cakupan tidak membuktikan keberhasilan. Semua kegagalan, konflik dan penanda hilang harus ditindaklanjuti. Uji ulang terpisah setelah mitigasi.
- Bandingkan jumlah percobaan, kegagalan, median dan maksimum per tahap dengan baseline sebanding serta target yang disepakati pemilik proses. Median formulir hanya mencakup durasi buka yang tercatat. Jangan hilangkan timeout dari jumlah percobaan. Bila baseline atau target belum tersedia, tandai performa PARTIAL.
- Cocokkan dengan PSI, latensi, antrean, pekerjaan bersamaan dan kesehatan layanan. Periksa ulang Files, preview, upload kecil dan sync normal sesuai [V22](../../operations/v22-foreground-io-qa.md). Verifikasi Office saja belum menutup G5. G6/G7 memerlukan bukti terpisah.
- Rekam agregat di [Issue #15](https://github.com/multitek-indo/nextcloudem.multitekindo.com/issues/15). Untuk perubahan produksi, gunakan satu variabel per tahap, preflight, backup dan rollback teruji. Bila kinerja memburuk, batalkan perubahan terakhir sesuai runbook yang disetujui dan catat hasil ulang.

```text
WIB / periode / kelas ukuran dan format / jenis editor
PC unik teruji vs target / percobaan / sukses / gagal / belum pasti
Median dan maksimum Files, buka, simpan, buka ulang / penanda valid
PSI host dan guest / await dan antrean / cakupan waktu / missing
Profil Governor / timer dan writer / batch / kapasitas pool
Tahap gagal / keputusan / mitigasi / bukti sesudah / status G5
```

### Pemeriksaan alat dan rujukan

Dari root repo, `python3 -B -m unittest discover -s docs/runbooks/office -v` menjalankan [uji metrik](test_office_io.py) dan [simulasi stop timer](test_timer_hold.py) pada mesin pengembangan Linux dengan Bash dan grep. Simulasi tidak menggunakan systemctl asli. Untuk QA formulir dengan data fiktif, masukkan target dua PC, satu sukses dan satu gagal pada PC pertama, satu gagal pada PC kedua. Verifikasi dua PC unik, tiga percobaan, dua kegagalan, durasi kosong untuk tahap gagal dan tiga baris data di CSV. Lakukan di workstation uji tanpa dokumen produksi.

[Linux PSI](https://docs.kernel.org/accounting/psi.html) · [Statistik I/O Linux](https://docs.kernel.org/admin-guide/iostats.html) · [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) · [OCC app:list](https://docs.nextcloud.com/server/stable/admin_manual/occ_apps.html) · [Log Nextcloud Snap](https://github.com/nextcloud-snap/nextcloud-snap/wiki/Managing-logs) · [Troubleshooting Nextcloud Office](https://docs.nextcloud.com/server/latest/admin_manual/office/troubleshooting.html) · [Proxy Collabora](https://docs.nextcloud.com/server/latest/admin_manual/office/proxy.html) · [Alur ONLYOFFICE](https://github.com/ONLYOFFICE/onlyoffice-nextcloud)
