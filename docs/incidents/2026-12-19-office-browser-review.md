# Office gagal dibuka sekitar pukul 16.00 WIB pada 17 Desember

**Audit 19 Desember 2026 · G5 PARTIAL · prioritas P0 untuk akses dan keselamatan dokumen**

[Runbook saat gangguan](../runbooks/office/README.md) · [SOP](../handbook/03-operations-sop.md) · [Roadmap](../handbook/04-roadmap-acceptance.md) · [Baseline GitHub yang diperiksa](https://github.com/multitek-indo/nextcloudem.multitekindo.com/tree/5c800a9de66fc69579b4d519a47d6a110d3e08a8)

## Kesimpulan operasional

**Akses dokumen pulih pada percobaan pengguna setelah mitigasi.** Pengguna mengonfirmasi dokumen sudah bisa dibuka kembali. Waktu persis, jumlah PC, durasi buka dan hasil simpan belum dilaporkan. Konfirmasi ini memperbarui laporan gangguan siang 19 Desember. Uji beban jam sibuk dan verifikasi perubahan tersimpan tetap terbuka.

**Apa yang bertahan setelah reboot?** Operator menghapus tautan autostart timer lama pada disk. Selama konfigurasi tidak berubah, boot biasa tidak lagi memicu timer lewat timers.target. Pemanggilan manual atau jalur lain tetap mungkin. Pemeriksaan setelah boot terjadwal berikutnya masih diperlukan. Belum ada perbaikan kode indexer atau perubahan kapasitas storage. Pertahankan HOLD sampai transaksi pendek, kelanjutan batch, integritas indeks dan dampaknya terhadap Office diuji. Selama itu, pantau keterlambatan laporan serta kesehatan collector independen.

Pengguna melaporkan semua dokumen yang dicoba melalui browser pada PC client gagal dibuka sekitar pukul 16.00 WIB, 17 Desember. Pagi 19 Desember membuka Office terasa lancar. Belum ada hitungan PC terdampak, jalur editor yang benar-benar dipakai saat kejadian, kode error, waktu awal/akhir presisi, atau bukti simpan dan buka ulang. Durasi gangguan tidak diketahui. Jangan menganggap terjadi pemadaman dua hari atau seluruh PC sudah pulih.

**Dugaan terkuat adalah lonjakan waktu tunggu I/O pada VM Nextcloud saat membuka dokumen.** Waktu keluhan berimpit dengan lonjakan PSI dan timeout berulang indexer audit lama. Indexer layak diisolasi dari jam produksi. Data yang ada belum menentukan apakah indexer memicu tekanan, ikut melambat karenanya, atau keduanya. Kegagalan jalur editor masih perlu diperiksa. Audit ini tidak memiliki akses langsung ke host, guest, log Office atau browser client.

## Hasil penahanan timer

**Pembaruan terakhir 19 Desember setelah 12.30.51 WIB.** Operator menjalankan disable dengan opsi --no-reload pada timer indexer legacy. Tautan standar timers.target dihapus. Dua pemeriksaan berurutan menunjukkan disabled pada disk dan inactive saat berjalan. Waktu persis perintah tidak tercetak. Konfigurasi autostart dan status saat itu terverifikasi. Setelahnya pengguna melaporkan buka dokumen berhasil. Verifikasi sesudah boot serta simpan dan buka ulang Office masih terbuka.

Pada pengamatan ini, Governor V1.0.1 mencatat CRITICAL, avg60 1,57%, low 5 dan batas 10/6 IOPS untuk slice batch. Nilai avg60 guest 1,48% mendukung tren membaik. Dalam kebijakan yang terdokumentasi, perlu lima sampel rendah berturut-turut lagi jika penghitung tidak kembali nol. Tidak ada bukti bahwa mode sudah NORMAL. Jangan mengulang disable, mengaktifkan writer atau me-restart layanan untuk validasi.

**19 Desember 2026, 12.27.19 WIB (05.27.19 UTC).** Operator menghentikan timer legacy pada guest. Dua pemeriksaan menunjukkan timer inactive namun masih enabled, service failed dengan hasil timeout, MainPID dan ControlPID nol. Pada 12.27.19 timer tetap inactive dan kedua PID tetap nol. Penahanan jadwal terverifikasi. Tanggal dan waktu exit service yang tepat tidak tersedia. Hasil ini belum membuktikan integritas indeks, ketiadaan proses turunan atau keberhasilan membuka dokumen.

| Pengamatan berurutan | PSI full avg10 | avg60 | avg300 |
|---|---:|---:|---:|
| Rangkaian saat gagal memuat Office | 95,01% | 76,80% | 30,61% |
| Setelah stop, pembacaan pertama | 71,11% | 87,76% | 60,19% |
| Setelah stop, pembacaan kedua | 8,80% | 51,44% | 54,53% |
| 12.27.19 WIB | 4,88% | 41,89% | 52,25% |
| 12.29.12 WIB | 18,07% | 32,43% | 44,39% |
| 12.29.22 WIB | 8,73% | 28,08% | 43,03% |
| 12.30.51 WIB | 0,75% | 8,36% | 32,53% |
| Setelah disable, tanpa timestamp | 1,86% | 1,48% | 15,15% |

Waktu dua pembacaan pertama setelah stop tidak tercetak. Jarak antarsampel dan laju perubahan aktual belum diketahui. Rata-rata pendek turun lebih dahulu. Kenaikan sementara avg60 dan avg300 masih dapat mencerminkan stall sebelumnya. Nilai avg60 46,25% pada state Governor dan 41,89% pada /proc diambil terpisah. Mode CRITICAL, low 0 masih sesuai dengan avg60 tinggi. Perbedaan angka tersebut tidak membuktikan error atau kebutuhan reset.

### Pemeriksaan lanjutan 12.30.51 WIB

Pada 12.30.51 operator memeriksa is-active saja dan timer masih inactive. Bukti disable diperoleh sesudah sampel ini. Governor CRITICAL, avg60 pada state 8,94%, low 0. Sampel /proc avg60 8,36% masih di atas ambang pemulihan. Kenaikan kembali avg10 ke 18,07% pukul 12.29.12 menunjukkan perlunya pengamatan lebih panjang. Tidak ada bukti indexer memulai putaran baru dalam interval ini.

Estimasi stall dari [PSI full total](https://docs.kernel.org/accounting/psi.html) menggunakan selisih mikrodetik dibagi durasi antartimestamp. Timestamp shell dibulatkan ke detik dan dicetak sebelum pembacaan, sehingga hasil berupa perkiraan. Jangan menafsirkan angka sebagai utilisasi disk atau persentase request gagal.

| Interval WIB | Durasi nominal | Tambahan full stall | Persentase waktu |
|---|---:|---:|---:|
| 12.27.19–12.29.12 | 113 dtk | 30,016334 dtk | 26,56% |
| 12.29.12–12.29.22 | 10 dtk | 0,509010 dtk | 5,09% |
| 12.29.22–12.30.51 | 89 dtk | 3,553147 dtk | 3,99% |

Operator mengonfirmasi timer terpasang dengan OnBootSec=5min, OnUnitInactiveSec=5min, AccuracySec=30s, Unit menunjuk service indexer dan WantedBy=timers.target. Hanya timers.target terlihat sebagai dependensi balik langsung. Tidak terlihat Also= pada konfigurasi yang diberikan. Aktivasi **timer** 09.33.08 dan jadwal **service** adalah dua peristiwa berbeda. Jeda nominal lima menit dihitung sejak boot atau sejak unit target nonaktif. Waktu proses, penundaan dan admission memengaruhi jarak eksekusi. Jangan mengasumsikan timeout terjadi setiap lima menit.

**Kesimpulan.** Tren membaik setelah proses utama berakhir dan jadwal ditahan. Perintah stop kedua menemukan timer sudah inactive. Belum bisa memisahkan efek berakhirnya writer, perubahan beban lain dan pencegahan trigger berikutnya. Jangan menjalankan kembali writer untuk pembuktian. Audit mentah dan collector independen perlu dicek terpisah. Laporan indeks legacy dapat tertinggal.

**Keputusan berikutnya.** Pertahankan HOLD. Periksa [tren dan hasil uji satu salinan](../runbooks/office/README.md#verifikasi-terpisah). Periksa kembali [autostart saat boot terjadwal berikutnya](../runbooks/office/README.md#mencegah-jadwal-kembali-saat-reboot). Pisahkan keberhasilan membuka dokumen dari verifikasi penyimpanan perubahan. Status G5 tetap PARTIAL.

## Gangguan berulang pada 19 Desember sekitar 12.20–12.22 WIB

**Dampak terkonfirmasi pada browser.** Pengguna kembali gagal membuka dokumen. Pesan antarmuka menyebut pemuatan Nextcloud Office (Collabora) gagal. Waktu klik, jenis kegagalan di server editor, jumlah PC dan waktu pemulihan belum terukur. Identitas, URL, nama berkas dan tangkapan layar tetap privat.

| Urutan WIB | Bukti dari operator | Makna operasional |
|---|---|---|
| 09.29.32 → 09.33.08 | Boot guest lalu timer legacy memasuki active 3 menit 36 detik kemudian. Unit enabled. | HOLD sementara 17 Desember tidak bertahan. Urutan konsisten dengan aktivasi setelah boot. Pemicu persis belum diketahui. |
| 11.31.04, 11.44.08, 11.57.22, 12.10.34 | Empat waktu timeout unik pada boot ini. Setiap waktu muncul dua kali dalam hasil filter. | Kegagalan berulang berjarak 13 menit 4 detik, 13 menit 14 detik dan 13 menit 12 detik. Jangan hitung delapan insiden atau menyimpulkan periode timer dari selisih ini. |
| 12.20.41–12.20.43 | Timer memicu service yang sedang activating dengan PID utama, tanpa timestamp keluar. | Result success saat proses masih berjalan tidak membuktikan penyelesaian. Sampel setelah HOLD menunjukkan timeout tanpa waktu exit. |
| 12.21.42 dan pembacaan sesudahnya | Timer Governor aktif, checksum cocok dengan V1.0.1. State CRITICAL, low 0, full avg60 29,0%, limit state 10/6 IOPS. Kemudian /proc menunjukkan full avg10/60/300 95,01/76,80/30,61% dan some avg10 97,63%. | Tekanan I/O guest sangat tinggi. Output diambil berurutan selama lebih dari satu menit. Jangan menyamakan waktu state dan /proc, atau menganggap low 5 dari 12.14 terus naik. |
| Counter slice | Dua lapisan blok memperlihatkan total byte identik dan jumlah operasi hampir sama. | Angka kumulatif tidak boleh dijumlahkan antar-layer. Perlu delta per interval pada satu perangkat dan pengamatan host untuk atribusi. |

**Keputusan P0 saat insiden.** Operator telah [menahan jadwal legacy](../runbooks/office/README.md#penanganan-darurat). Pertahankan bukti kegagalan. Jangan melakukan rollback ulang, restart editor atau menghapus journal. Satu sampel dengan indexer aktif dan stall berat memperkuat prioritas isolasi, namun belum membuktikan penyebab tunggal.

**Bukti yang masih dibutuhkan.** Bandingkan kondisi sebelum dan sesudah HOLD, terutama 30 menit yang mencakup sekitar dua interval kegagalan historis. Catat PSI, antrean host/guest, timer, proses serta keberhasilan membuka dokumen. Jika tekanan menetap tanpa writer, fokus ke storage host dan proses lainnya. Bila tekanan pulih tetapi Office tetap gagal, cocokkan log WOPI, Collabora dan proxy pada 12.18–12.26 WIB (05.18–05.26 UTC).

## Bukti sebelumnya pada 19 Desember pukul 12.14.54 WIB

Sumber adalah ringkasan output operator guest pukul 05.14.54 UTC. Ini pengamatan setelah laporan pagi, tanpa pengukuran bersamaan pada host atau browser. Status berikut menggantikan asumsi HOLD dan profil saat ini dalam catatan 17 Desember.

| Sinyal | Hasil | Keputusan |
|---|---|---|
| Timer legacy | active dan enabled | HOLD runtime sudah tidak berlaku saat sampel. Riwayat boot, pengaktifan manual atau pemicu lain perlu diperiksa. Belum ada bukti penyebab timer aktif kembali. |
| Service legacy | failed, result timeout, multitekbatch.slice | Periksa waktu eksekusi dan PID sebelum menahan timer. Status gagal dapat tersimpan, sehingga tanggal timeout dan ada tidaknya writer saat ini masih perlu dibuktikan. |
| I/O PSI full guest | avg10 3,94%, avg60 1,88%, avg300 5,33% | Dua jendela pendek berada di bawah 5%, jendela panjang masih lebih tinggi. Belum ada izin batch dan belum terbukti stabil. |
| State Governor | V1.0.1, CRITICAL, avg60 1,19%, low 5 | Sesuai pola pemulihan bertahap. Nilai JSON dan /proc dapat berasal dari dua waktu berbeda. Konfirmasi umur dan pembaruan state. Tidak perlu mengulang rollback. |
| Batas kernel slice | 10/6 read/write IOPS dan 8/4 MiB/s | Cocok dengan CRITICAL. Batas ini sama untuk dua versi. Belum membuktikan checksum, profil efektif atau besarnya I/O aktual. |
| Aplikasi Office | richdocuments dan richdocumentscode enabled | Fokus pada Nextcloud Office / Collabora. Pastikan pilihan CODE bawaan atau server eksternal di pengaturan Office dan korelasikan dengan sesi nyata. |

Pada kebijakan terdokumentasi, recovery memerlukan sepuluh sampel berurutan di bawah 5% dengan jeda nominal 30 detik. Pada 12.14, lima sampel rendah lagi secara nominal membutuhkan sekitar 2,5 menit. Pembacaan 12.21 menunjukkan low kembali nol. Tekanan baru dapat mengulang hitungan. Jika state tidak bergerak, cek timer, service dan jurnal tanpa mereset penghitung. [Langkah triase dan penahanan timer](../runbooks/office/README.md#status-indexer-dan-governor)

## Rekonstruksi 17 Desember (WIB)

| Waktu | Bukti historis | Implikasi |
|---|---|---|
| 11.58–12.00 | Perangkat logis bersama sibuk 89,10–93,93%. Puncak sampel write await 982,06 ms, antrean rata-rata per interval sampai 107,89. | Storage mengalami antrean berat pada siang hari. Tidak ada pengukuran host setara tepat pukul 16.00. |
| 15.46.03–15.49.03 | Indexer mendapat izin mulai, lalu timeout 180 detik dan SIGTERM. | Ada kejadian pembanding 13,5 menit sebelum start berikutnya. Cari apakah request editor juga bermasalah di periode ini. |
| 15.58–15.59.33 | Governor NORMAL, PSI pada sampel 2,49–4,53%. Pukul 15.59.33 indexer kembali mendapat izin. | Pemeriksaan sebelum mulai tidak menjamin kondisi sesudah job aktif. |
| 16.00.04 | Governor CRITICAL, 27,33%. | Perubahan terjadi 31 detik setelah izin mulai. |
| 16.00.17 | Indexer dalam proses start. Guest I/O PSI full avg10 **74,13%**, avg60 **39,66%**. Admission baru ditolak (75). HTTP lokal 200, TTFB **39,442 ms**. | Stall sangat berat berimpit dengan keluhan. Endpoint lokal tetap menjawab tanpa membuka dokumen. |
| 16.01.05–16.02.33 | Waktu modifikasi DB dan journal indexer tercatat 16.01.05. Timeout kedua pada 16.02.33. | Tidak ada hitungan I/O per proses yang membuktikan besaran beban indexer. Waktu pulih Office belum diketahui. |
| 16.10.54 → 16.12.53 | PSI sudah turun ke 2,73/1,27% sebelum timer ditahan. Ketika HOLD dikonfirmasi, 0,69/0,84%. Timer inactive tetapi enabled, writer inactive. | Penurunan sudah mulai sebelum HOLD. Reboot bisa mengaktifkan jadwal kembali. |
| 16.14 dan sesudahnya | MSLM guest baru dipasang sekitar 16.14, batch pertama 16.20. Setelah penundaan 16.35, guest kembali mencapai 16,27/7,43% saat writer legacy inactive. | MSLM belum mengerjakan batch saat kejadian awal. Tekanan bisa berulang tanpa indexer lama. |
| 16.45–16.51 | Lonjakan I/O guest terjadi saat idle CPU 81–92% pada rangkaian sampel. Pada pemeriksaan host, beberapa VM, root dan swap berbagi satu perangkat logis PERC H330. Tidak terlihat paging aktif pada sampel memori. | Jalur bersama rentan antrean. Belum ada bukti kekurangan RAM/CPU sebagai penyebab pukul 16.00 atau kerusakan fisik RAID. |
| Checkpoint V27.5.1 dan V27.7 | Profil 20/30 dipasang setelah kejadian. Pengembalian 10/20 diminta kemudian. | 20/30 tidak menjelaskan awal kejadian. State 19 Desember menunjukkan V1.0.1. Prosedur rollback dan executable masih perlu validasi. |

### Rujukan sesuai revisi saat audit

- [Latensi siang dan pemetaan VM](https://github.com/multitek-indo/nextcloudem.multitekindo.com/blob/5c800a9de66fc69579b4d519a47d6a110d3e08a8/docs/operations/v23.2-indexer-admission-qa.md#L49-L63)
- [Dua timeout, PSI, HOLD dan lonjakan susulan](https://github.com/multitek-indo/nextcloudem.multitekindo.com/blob/5c800a9de66fc69579b4d519a47d6a110d3e08a8/docs/incidents/2026-12-17-io-and-audit-index.md#L102-L122)
- [Topologi, memori, cakupan slice dan urutan profil](https://github.com/multitek-indo/nextcloudem.multitekindo.com/blob/5c800a9de66fc69579b4d519a47d6a110d3e08a8/docs/incidents/2026-12-17-io-and-audit-index.md#L124-L146)
- [Waktu pemasangan dan trigger pertama MSLM](https://github.com/multitek-indo/nextcloudem.multitekindo.com/blob/5c800a9de66fc69579b4d519a47d6a110d3e08a8/docs/operations/storage-lifecycle-manager-design.md#L43-L53)

## Apa yang dapat menjelaskan perbedaan pagi dan sore?

- **Terukur pada 17 Desember.** Saat banyak task menunggu I/O, antrean pada pembacaan berkas, metadata atau transaksi dapat memperlambat penyerahan dokumen ke editor dan penyimpanan kembali. PSI full adalah tren persentase waktu semua task non-idle pada lingkup itu tertahan bersamaan. Angka 74,13% tidak mengukur penggunaan disk atau persentase request gagal.
- **Masuk akal, perlu bukti.** Pagi hari mungkin memiliki lebih sedikit pekerjaan bersamaan, atau jalur editor telah pulih. Kondisi timer pagi itu tidak diketahui. Pada 12.14.54 WIB timer sudah aktif. Tidak ada sampel serentak pagi 19 Desember untuk membedakannya. Bandingkan waktu sepi dan jam sibuk pada hari kerja yang sebanding. Jangan menyalakan indexer bermasalah untuk mereproduksi insiden.
- **Belum tersisih.** Jika folder, PDF dan unduhan sehat tetapi Office saja gagal, periksa koneksi browser ke editor, koneksi antarlayanan, proxy, sesi, hak akses dan kapasitas worker editor. Jika satu PC saja terdampak, gunakan PC pembanding pada jaringan dan hak akses setara. Semua dokumen gagal memperlemah dugaan satu file rusak.
- **Insiden terpisah.** SQLite 776 menjelaskan kegagalan pembacaan indeks Audit Log legacy. Tidak ada bukti editor menggunakan indeks ini untuk membuka dokumen. Kegagalan PUT dalam QA recycle di waktu lain juga tidak membuktikan sumber gangguan Office.

## Keputusan untuk memprioritaskan Nextcloud

| Prioritas | Tindakan dan pemilik | Bukti sebelum dinyatakan efektif |
|---|---|---|
| P0 · operator | Pertahankan HOLD timer legacy. Verifikasi ulang disabled/inactive saat boot terjadwal berikutnya. Jaga audit mentah dan Security Collector independen. | Timer benar-benar inactive, writer berhenti alami, freshness collector diperiksa. Tampilkan keterlambatan dashboard. Jika jadwal aktif kembali, eskalasi untuk penahanan timer terkontrol. |
| P0 · operator | Lindungi Files, WebDAV, editor, PHP, DB, Redis dan proxy. Di jam kerja tunda batch tambahan yang berat, jadwalkan agar tidak tumpang tindih dengan sync besar, backup atau restore. | Bandingkan jam sibuk dengan beban serupa, catat kegagalan dan waktu buka/simpan. Hindari batas global VM. Pertahankan preservasi darurat, cron native dan layanan pengguna. |
| P0 · admin | Tinjau bukti historis selagi masih tersimpan dan lakukan uji per PC sesuai runbook. Verifikasi ulang kapasitas host dan backup independen. | Hasil log dengan zona waktu, jumlah PC teruji/target, integritas perubahan setelah buka ulang, statistik host dan guest. |
| P1 · pemelihara job | Untuk pekerjaan opsional yang terbukti berat, terapkan satu per satu batas batch, satu job aktif, checkpoint transaksi pendek, pemeriksaan ulang di antara batch dan jeda saat tekanan naik. Uji di luar produksi, catat backlog dan rollback. | Pastikan keanggotaan cgroup proses yang berjalan dan perubahan io.stat. Uji defer, resume tanpa duplikasi dan waktu eksekusi di bawah timeout. DB/PHP yang melayani request dapat berada di luar slice. |
| P1 · infrastruktur | Selidiki latensi pada perangkat bersama, pisahkan jadwal VM lain dan periksa iDRAC secara baca-saja. Pertimbangkan pemisahan storage jika antrean berulang sesudah beban tambahan terkendali. | Mapping volume terkini, status RAID dan drive, aktivitas controller, sebelum/sesudah pada beban setara. Hindari perubahan cache RAID, pembelian RAM atau tuning worker tanpa data. |

### Batas perlindungan yang harus diperhitungkan

Pada V27.5, `multitekbatch.slice` mencakup indexer, sedangkan MSLM collector, Shadow dan dua unit sementara berada di `system.slice`. Admission memeriksa kondisi awal. `io.max` mengatur pekerjaan pada cgroup dan perangkat yang dituju. Keduanya tidak mencadangkan kapasitas fisik untuk Nextcloud. Pindahkan hanya job opsional yang terukur berat melalui perubahan terpisah setelah memeriksa batas waktu. Membatasi writer terlalu keras bisa memperpanjang transaksi hingga timeout.

Bandingkan checksum dan state dengan [runbook Governor](../runbooks/io-governor-rollback.md). Jangan menimpa executable yang sudah V1.0.1. Bila bukti berbeda, investigasi versi lokal dan kesegaran state terlebih dahulu. Ambang masuk lebih rendah mempercepat respons terhadap tekanan yang terukur, tetapi tidak mencegah lonjakan dalam satu interval kontrol. Perubahan profil, pemindahan slice dan perbaikan indexer harus diuji terpisah.

### Urutan perubahan yang disarankan

1. **Sekarang.** Pantau dampak HOLD yang sudah terverifikasi, uji satu salinan setelah kondisi stabil dan periksa arsip 15.44–16.15 WIB sebelum rotasi. Simpan bukti perubahan dari enabled/active ke disabled/inactive. Tetapkan pemilik dan waktu tinjau backlog. Pemulihan timer memerlukan persetujuan setelah integritas DB, backup dan uji writer lulus.
2. **Hari kerja berikutnya.** Gunakan 15.30–16.30 WIB sebagai periode pengamatan awal karena mencakup kedua timeout. Hindari pekerjaan berat opsional selama periode ini dan jam kerja lainnya. Bandingkan dengan pagi tanpa mengubah profil. Jika keluhan berulang saat slice sepi, dahulukan log Office dan antrean di luar slice.
3. **Perubahan terbatas.** Bila ada bukti beban tambahan yang berimpit, geser satu job ke waktu sepi. Periksa hasil pada jam sibuk berikutnya, umur backlog dan ketepatan backup. Kembalikan perubahan terjadwal terakhir bila berdampak buruk sesuai rencana yang disetujui. Jangan mengaktifkan kembali writer rusak sebagai uji pembanding.
4. **Peringatan dini yang diusulkan.** Pisahkan alarm kegagalan simpan atau timeout multi-PC dari alarm infrastruktur. Tunda batch opsional segera bila admission menolak. Eskalasi jika full avg60 host atau guest ≥5% pada dua pemeriksaan berurutan berjarak satu menit, atau latensi pengguna melampaui target. Gunakan satu notifikasi per kejadian dan catat pemulihan setelah operasi nyata berhasil. Ini usulan awal untuk diuji dengan baseline. Belum ada alarm atau timer baru.

### Risiko yang tetap terbuka

- Thin pool terakhir 79,04% data, 2,97% metadata. Ini mendekati ambang internal HIGH 80%. Kapasitas dan latensi adalah dua masalah berbeda. Pantau keduanya, jangan purge, trim atau menghapus snapshot selama investigasi. [Bukti kapasitas](2026-12-17-io-and-audit-index.md)
- [PR #14](https://github.com/multitek-indo/nextcloudem.multitekindo.com/pull/14) mencatat operator menonaktifkan Guard V1 setelah baseline handbook. Konfirmasi status efektif, hindari uji Delete dan sync massal. Bukti yang ada tidak menghubungkan perubahan Guard dengan pemulihan Office.
- [Backup independen dan restore uji](../handbook/05-backup-recovery-guide.md) serta DR tetap terbuka. Jangan meniadakan backup untuk mengejar performa. Pertahankan preservasi, target independen dan jadwal terkoordinasi. Pekerjaan ini tidak mengubah server.
