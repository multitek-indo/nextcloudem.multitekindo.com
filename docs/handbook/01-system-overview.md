# 01 — Master handbook: sistem dan inventaris fitur

**Checkpoint: V27.6 | 17 Desember 2026 | Status: baseline terdokumentasi, bukan live audit**

[Navigasi utama](../../README.md) · [Panduan peran](02-user-admin-guide.md) · [SOP](03-operations-sop.md) · [Roadmap](04-roadmap-acceptance.md)

## 1. Tujuan bisnis

Menjaga penyimpanan dokumen perusahaan tetap dapat diakses, cepat dan aman; mengurangi pekerjaan berulang Admin dan Manager; mencegah kehilangan data; memberi informasi kapasitas sebelum terjadi kehabisan storage. Prioritas: pekerjaan karyawan dahulu, otomatisasi tambahan mengikuti kapasitas yang tersedia. Recycle bin, monitoring, backup dan storage fisik merupakan fungsi berbeda.

## 2. Cara membaca status

| Status | Makna |
|---|---|
| AKTIF | Terpasang dan ada bukti runtime/konfigurasi positif pada checkpoint tertentu |
| QA PASS | Skenario tertentu berhasil, bukan jaminan semua client/role/backend |
| PARTIAL | Terpasang atau diuji sebagian; coverage/acceptance belum lengkap |
| HOLD | Sengaja ditahan atau belum bisa dilanjutkan |
| PLANNED | Usulan, belum menjadi fitur produksi |

Checkpoint terbaru menggantikan status proposal awal, tetapi tidak menghapus histori. Angka kapasitas dan hasil health check merupakan pengukuran historis. Tidak ada akses live server dalam audit konsolidasi ini.

## 3. Arsitektur

```mermaid
flowchart TD
  U[User: browser, desktop sync, mobile] --> NC[Nextcloud Files / WebDAV / Group Folders]
  NC --> P[Native permissions dan No-Delete Guard]
  P --> F[Active files]
  P --> T[Native trashbin dan versions]
  T --> F
  NC --> A[Activity dan audit logs]
  A --> C[Monitoring Anggota / Security Collector]
  C --> S[Smart Protection Shadow]
  F --> M[MSLM quota dan filesystem snapshot]
  S --> M
  H[Proxmox thin pool] --> Q[Host telemetry via Guest Agent]
  Q --> M
  G[PSI / admission / I/O Governor] -. kontrol pekerjaan tambahan .-> C
  G -. admission .-> M
  F --> D[Guest filesystem / virtual disk]
  T --> D
  D --> H
```

Diagram konseptual, bukan urutan hook API yang dijamin. Monitoring tidak berada pada jalur wajib setiap request file. Nextcloud berjalan pada guest Ubuntu di Proxmox; storage host dipakai oleh beberapa VM. Cache lokal APCu, Redis untuk distributed cache dan locking, serta database aplikasi mendukung Nextcloud. Guest Agent merupakan jalur manajemen administratif, bukan layanan yang diberikan kepada pengguna.

## 4. Inventaris fitur

| Komponen | Status | Cara kerja dan batasan |
|---|---|---|
| Files / WebDAV / Group Folders | AKTIF | Penyimpanan, upload, download, share dan izin native; QA workload penuh masih terbuka |
| Desktop Sync / mobile | AKTIF sebagai jalur akses | Delete lokal pada folder sync dapat mengirim DELETE ke server; pengujian client representatif belum lengkap |
| No-Delete Guard V1.0.0 | AKTIF | Event sebelum penghapusan menolak operasi pada scope grup yang dilindungi; tidak menjamin semua backend dan overwrite |
| Personal Deleted files / restore | QA PASS | Native DELETE, list trash, restore dan integritas konten berhasil pada file uji terisolasi |
| Group Folder Deleted files / restore | QA PASS | Backend group folder teruji pada folder QA, bukan seluruh permission produksi |
| Manual permanent delete | QA PASS | DELETE individual pada trash ditolak HTTP 403 di kedua skenario QA; bukan proteksi semua jalur admin/expiry |
| Native trash expiration | AKTIF | Cron menjalankan job personal dan group; jumlah byte dibersihkan belum terukur |
| Native versions expiration | AKTIF | Cron personal dan group terverifikasi; versi lama tidak dijamin tersedia selamanya |
| Activity Database | QA PASS admin | Pelaku, affected user, aktivitas, pagination/export batch; scope role dan seluruh export belum lulus |
| Admin audit log | AKTIF terakhir diperiksa | Pencatatan native dipertahankan, terpisah dari indeks legacy |
| Legacy Audit Log index | HOLD | 19 Desember, timer disabled/inactive dikonfirmasi dua kali. Recovery SQLite, umur backlog, collector independen dan pengecekan setelah boot berikutnya tetap terbuka |
| Security Requests Collector V2 | AKTIF terakhir diperiksa | Incremental log → SQLite independen; request ID, metode, client dan marker Guard; UI/RBAC belum lengkap |
| Smart Protection Shadow V27.2 | QA PASS | Analisis bounded window, agregat WATCH/HIGH; observasi saja, bukan enforcement |
| MSLM read-only dashboard V27.1 | AKTIF | Admin melihat cached quota, guest filesystem dan ringkasan kapasitas |
| MSLM quota sampling | PARTIAL | Maksimum dua akun per siklus 15 menit; coverage terakhir yang dikonfirmasi 2/16; deferral dapat membuat data stale |
| MSLM host telemetry | QA PASS transport | Host aggregate via QGA; penerimaan/tampilan browser belum dikonfirmasi |
| Recycle capacity baseline | PARTIAL | One-shot bounded walk; belum merupakan inventory berkala lengkap |
| Adaptive I/O Governor | PARTIAL | 19 Desember, checksum V1.0.1 cocok. Sampel setelah disable masih CRITICAL, low 5. Pengguna bisa membuka dokumen kembali. Uji simpan dan buka ulang masih terbuka |
| Batch admission | AKTIF | Gate sebelum pekerjaan dimulai, bukan pembatalan in-flight atau lock sepanjang semua job |
| Proxmox capacity monitor V1.0 | AKTIF | Thin-pool metadata tiap 15 menit, journal severity; pengiriman notifikasi eksternal belum ada |
| QEMU Guest Agent | QA PASS | Ping/exec/telemetry berhasil; backup freeze/thaw dan reboot regression belum lulus |
| APCu / Redis / preview limits | AKTIF | Cache dan batas preview terkonfirmasi; bukan bukti tuning baru PHP/database |
| NCITMS interval experiment | PARTIAL | 30 → 120 detik secara runtime, manfaat belum terbukti dan dapat hilang setelah reboot |
| Weekly guest TRIM | AKTIF | Eksekusi dilaporkan; blok discard belum diteruskan QEMU ke thin pool |
| Role-based access control (RBAC) | PARTIAL | Admin page teruji, negative tests dan delegasi Manager belum lengkap |
| Smart Recycle Guard V2 | PLANNED | Izin Delete normal terkontrol dan proteksi mass delete real-time belum diaktifkan |
| Alerting otomatis | PLANNED | Journal/dashboard saja; tidak ada bukti delivery Telegram/email/native notification |
| Approval/archive/quota workflow | PLANNED | Tidak ada executor atau pemindahan/penghapusan otomatis baru |
| Physical storage reclamation | HOLD | Discard blocker; verifikasi backup, maintenance dan ukuran reclaim belum selesai |
| Backup independen / disaster recovery | OPEN | Job backup lama gagal dan ditahan; pengganti dan restore test belum terbukti |

Versi aplikasi Monitoring Anggota di metadata masih 1.2.0, extension V2.0.0; MSLM metadata 0.1.0, milestone V27.1/Shadow V27.2. V27.6 adalah checkpoint proyek, bukan versi Nextcloud atau satu paket aplikasi.

## 5. Proteksi file dan recycle

Guard V1 memeriksa user dan scope kebijakan pada event sebelum penghapusan; pada QA anggota, operasi Delete ditolak 403 sedangkan create/edit/rename/move/download berhasil. Proteksi tidak menggantikan permission native. Jangan menonaktifkan Guard secara global untuk mengembalikan Delete; queued sync dan insiden sebelumnya menimbulkan risiko.

Native trashbin sudah aktif. Ketika operasi Delete diizinkan oleh permission dan Guard, backend Nextcloud dapat memindahkan file ke Deleted files. Restore native mengembalikan file sesuai hak akses. V27.5.2–V27.6 membuktikan personal dan folder QA bersama: upload 201, delete 204, original absent 404, trash list 207, permanent DELETE denied 403, restore 201, isi identik, entry trash hilang setelah restore. Akun QA dinonaktifkan dan membership grup QA dicabut. Pengujian ini tidak membuka izin Delete anggota produksi.

Kebijakan retensi historis: **180, auto**; penghapusan trash manual dinonaktifkan. Bukan jaminan 180 hari tanpa pengecualian atau pasti expired tepat 180 hari. Quota, backend dan kebijakan native dapat memengaruhi expiration. Cron native tetap berjalan meskipun indeks audit HOLD; amankan data insiden di backup independen, jangan mengandalkan trashbin sebagai backup.

## 6. Monitoring: jangan salah membaca data

- Audit Log: indeks log lama; HOLD berarti data UI dapat kosong/stale, bukan bukti data pengguna hilang.
- Activity: record pelaku dan akun terdampak; record share dapat tumpang tindih, satu aksi dapat menghasilkan banyak record.
- Security Requests: kelompok request dan marker Guard, bukan jumlah file berhasil terhapus. User-Agent menunjukkan jenis client, bukan identitas fisik atau niat.
- Shadow: observasi agregat, window 15 menit, maksimal 10.000 record; ambang WATCH/HIGH mengukur request terklasifikasi per pelaku, bukan jumlah file. Data nol hanya pada scope teramati, bukan bukti nihil insiden. Deferred/backlog/gaps/stale harus ditampilkan eksplisit.

Monitoring tidak boleh otomatis dianggap memblokir aktivitas; enforcement produksi masih Guard V1.

## 7. Storage dan kapasitas

| Metrik terakhir terdokumentasi | Nilai historis |
|---|---:|
| Thin pool Proxmox data | 79,04% |
| Thin pool total / allocated / free | 1709,49 / 1351,18 / 358,31 GiB |
| Thin pool metadata | 2,97% |
| Guest filesystem | sekitar 63% / 542 GiB tersedia |
| Pertumbuhan net RRD 7 hari | +3,45 GiB/hari |
| Pertumbuhan net RRD 30 hari | +13,67 GiB/hari |
| Proyeksi mencapai 85% jika laju berlanjut | 29,5 / 7,5 hari |
| Target perencanaan thin pool | 70%; bukan target reclaim yang terbukti |

Guest filesystem dan host thin pool bukan angka yang bisa dijumlahkan. Quota user mengukur penggunaan logis; shared objects dapat terhitung lebih dari sekali. File yang dipindahkan ke trash masih memakai storage; hapus permanen tidak otomatis mengurangi alokasi host. Guest TRIM telah berjalan, tetapi discard forwarding VM belum diaktifkan pada pemeriksaan terakhir. Verifikasi perubahan dan pengukuran pool diperlukan sebelum mengklaim reklamasi.

Baseline recycle V27.3: personal trash 1.048 file / 2,8412 GiB; personal versions 1.008 file / 0,6471 GiB, keduanya PARTIAL. Group trash direktori teramati kosong; group versions dua file sangat kecil; cakupan layout belum terbukti lengkap. Total personal teramati 3,4883 GiB, bukan total server atau reclaim estimate.

## 8. Performa dan I/O

**Tambahan 19 Desember · G5 PARTIAL.** [Audit Office](../incidents/2026-12-19-office-browser-review.md) mencocokkan laporan kegagalan dengan lonjakan I/O pada 17 Desember. Aplikasi Nextcloud Office dan CODE bawaan terdeteksi enabled. Verifikasi rute efektif dan hasil simpan per PC. Ikuti [runbook Office](../runbooks/office/README.md) untuk membedakan jalur browser, editor, aplikasi dan storage.

PSI full menunjukkan stall seluruh task non-idle pada scope, bukan utilization disk. Governor menggunakan full avg60. V1.0.1 memakai ambang masuk PROTECT 10% dan CRITICAL 20%. Pada V1.0.2 ambangnya 20% dan 30%. Pemulihan membutuhkan 10 sampel berturut-turut <5%, sekitar 5 menit nominal. Admission tetap mensyaratkan full avg10 dan avg60 <5%, governor NORMAL dan batch check valid. Ambang lebih tinggi tidak otomatis menghilangkan penundaan.

| Mode | Read IOPS | Write IOPS |
|---|---:|---:|
| NORMAL | 40 | 25 |
| PROTECT | 20 | 12 |
| CRITICAL | 10 | 6 |

Bandwidth slice 8 MiB/s read, 4 MiB/s write. Nilai ini hanya limit cgroup background yang ditetapkan, bukan batas disk/VM atau jaminan SLA. Collector MSLM, Shadow, dan transient QA/scan berada di system.slice pada bukti terakhir; admission saja bukan continuous throttling. Pekerjaan database/PHP yang dipanggil dari OCC/DAV juga dapat terjadi di cgroup produksi. Jangan menaikkan limit atau menurunkan safety gate tanpa workload QA.

Update setelah V27.6: operator melaporkan respons lebih lambat setelah perubahan profil dan meminta rollback. Kausalitas belum terukur. Lihat [runbook rollback](../runbooks/io-governor-rollback.md) dan [panduan backup](05-backup-recovery-guide.md). State dan checksum V1.0.1 pada 19 Desember cocok. Riwayat tindakan dan efektivitas masih perlu dievaluasi. Jangan jalankan rollback ulang.

Bukti V27.6: HTTP lokal 200, TTFB 28,655 ms, governor NORMAL, PSI full avg10 2,10% / avg60 1,81%. status.php bukan benchmark upload/download/editing melalui akses pengguna.

## 9. Referensi dan histori

- [Guard V1 deployment](../operations/nodelete-v1-deployment.md)
- [Monitoring V2](../operations/monitoring-v2-deployment.md)
- [MSLM design dan checkpoints](../operations/storage-lifecycle-manager-design.md)
- [I/O dan audit index, termasuk V1.0.2](../incidents/2026-12-17-io-and-audit-index.md)
- [Insiden mass deletion](../incidents/2026-12-16-mass-deletion-recovery.md)
- [Recovery action plan](../operations/recovery-action-plan.md)
- [Native Nextcloud Deleted files](https://docs.nextcloud.com/server/stable/user_manual/en/files/deleted_file_management.html)
- [Trashbin retention](https://docs.nextcloud.com/server/stable/admin_manual/configuration_files/trashbin_configuration.html)
- [Linux PSI](https://docs.kernel.org/accounting/psi.html)

Bukti konsolidasi: [checkpoint V27.6 yang dipin](https://github.com/multitek-indo/nextcloudem.multitekindo.com/tree/958592d70249d91cebfa5467e2fdb67a3146ab78). Tidak ada deployment server oleh dokumen ini.
