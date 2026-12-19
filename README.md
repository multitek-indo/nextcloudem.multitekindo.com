# Nextcloud Eka Mulya — Dokumentasi Operasional

**Baseline dokumentasi: 17 Desember 2026 · checkpoint V27.6**

Portal acuan pengelolaan Nextcloud, keamanan data, monitoring anggota, kapasitas storage, performa, pemulihan insiden dan pengembangan sistem. Mulai dari panduan sesuai peran, bukan dari kronologi instalasi.

> Repository ini berisi dokumentasi, bukan paket deployment. Status di bawah adalah bukti terakhir yang tercatat, bukan monitoring real-time. Jangan menerapkan perubahan produksi hanya karena terdapat perintah atau rancangan di dokumen.

## Prioritas produksi · 19 Desember 2026

**Office gagal dibuka sekitar pukul 16.00 WIB pada 17 Desember.** Waktu keluhan berimpit dengan lonjakan I/O guest dan timeout indexer lama. Pengguna melaporkan buka Office lancar pagi 19 Desember. Verifikasi simpan dan buka ulang per PC masih terbuka (G5 PARTIAL). Status Guard pada baseline historis perlu dicocokkan dengan [laporan operator di PR #14](https://github.com/multitek-indo/nextcloudem.multitekindo.com/pull/14) sebelum mengandalkan proteksi Delete.

**Insiden berulang 19 Desember sekitar 12.20–12.22 WIB.** Browser melaporkan gagal memuat Collabora. Guest I/O PSI full avg10 mencapai 95,01% dalam rangkaian pemeriksaan. Timer legacy aktif kembali setelah boot dan indexer teramati berjalan. Checksum Governor V1.0.1 cocok. [Mitigasi khusus timer dan pemeriksaan pemulihan](docs/runbooks/office/README.md#penanganan-darurat). Lihat pengamatan berikutnya untuk status operasional. Ringkasan versi lama di bawah merekam histori.

**HOLD terverifikasi pada guest.** Operator menonaktifkan autostart indexer lama. Dua pemeriksaan menunjukkan disabled pada disk dan inactive saat berjalan. PSI full avg10/avg60 menjadi 1,86/1,48%, Governor CRITICAL dengan 5 dari 10 sampel pemulihan. Jangan mengulang stop atau disable. [Verifikasi Office](docs/runbooks/office/README.md#verifikasi-terpisah) dan [pemeriksaan saat boot terjadwal berikutnya](docs/runbooks/office/README.md#mencegah-jadwal-kembali-saat-reboot) masih terbuka. [Lihat tren pascainsiden](docs/incidents/2026-12-19-office-browser-review.md#hasil-penahanan-timer).

1. [Baca kronologi, penyebab yang mungkin dan prioritas tindakan](docs/incidents/2026-12-19-office-browser-review.md).
2. [Ikuti runbook Office](docs/runbooks/office/README.md) untuk pemeriksaan host/guest dan [lembar uji PC offline](docs/runbooks/office/office-client.html).
3. [Catat hasil agregat di Issue #15](https://github.com/multitek-indo/nextcloudem.multitekindo.com/issues/15). Simpan CSV dan bukti mentah secara privat.

## Mulai dari sini

| Dokumen | Untuk siapa | Isi |
|---|---|---|
| [Master handbook dan inventaris fitur](docs/handbook/01-system-overview.md) | Semua pengelola | Arsitektur, fitur, cara kerja, status, batasan dan bukti |
| [Panduan penggunaan berdasarkan peran](docs/handbook/02-user-admin-guide.md) | Anggota, Manager, Admin, Super Admin | Files, sync, restore, monitoring, pengaturan dan eskalasi |
| [SOP operasional dan troubleshooting](docs/handbook/03-operations-sop.md) | Operator infrastruktur | Pemeriksaan rutin, scheduler, I/O, storage, insiden dan change control |
| [Backup catalog dan recovery guide](docs/handbook/05-backup-recovery-guide.md) | Admin dan operator | Klasifikasi backup, inventaris lokal, restore, integritas dan DR |
| [Runbook rollback I/O Governor](docs/runbooks/io-governor-rollback.md) | Operator guest | Rollback 20/30 ke 10/20, checksum, timer dan verifikasi |
| [Roadmap dan acceptance checklist](docs/handbook/04-roadmap-acceptance.md) | Pemilik sistem dan pengembang | Prioritas, gate keamanan, target versi dan template handoff |

## Status singkat V27.6

- Nextcloud operasional pada checkpoint terakhir; pengujian native personal dan Group Folder Delete → Deleted files → Restore berhasil pada akun terisolasi, termasuk penolakan permanent delete melalui jalur yang diuji.
- Guard V1 masih memblokir penghapusan anggota produksi; Guard V2 belum aktif.
- Monitoring Anggota: Activity admin teruji; Security Collector aktif pada bukti terakhir; indeks Audit Log legacy ditahan sementara dan perlu dipulihkan.
- Storage Manager (MSLM) terpasang dalam mode read-only; quota coverage parsial, host telemetry transport teruji, RBAC/browser acceptance belum lengkap.
- Riwayat Governor V1.0.2 (20/30) disusul laporan state V1.0.1 pada 19 Desember. Validasi executable dan timer tetap diperlukan. Admission aktif pada baseline; monitoring kapasitas host serta cron native teruji. Reklamasi thin pool belum dibuktikan.
- Backup independen, rekonsiliasi insiden, dan disaster recovery masih terbuka.

## Dokumentasi teknis dan histori

### Deployment dan desain
- [No-Delete Guard V1.0.0](docs/operations/nodelete-v1-deployment.md)
- [Monitoring Anggota V2.0.0](docs/operations/monitoring-v2-deployment.md)
- [Adaptive I/O Governor V1.0.1 — histori](docs/operations/io-governor-v1.0.1.md)
- [V22 Foreground I/O QA](docs/operations/v22-foreground-io-qa.md)
- [V23.2–V24.6 Indexer admission QA](docs/operations/v23.2-indexer-admission-qa.md)
- [MSLM: desain awal, deployment dan checkpoint V27.6](docs/operations/storage-lifecycle-manager-design.md)
- [Recovery action plan](docs/operations/recovery-action-plan.md)

### Insiden dan runbook
- [16 Desember — storage I/O](docs/incidents/2026-12-16-storage-io.md)
- [16 Desember — mass deletion recovery](docs/incidents/2026-12-16-mass-deletion-recovery.md)
- [17 Desember — I/O, audit index, kapasitas dan Governor V1.0.2](docs/incidents/2026-12-17-io-and-audit-index.md)
- [Runbook Nextcloud / Proxmox](docs/runbooks/nextcloud-proxmox-recovery.md)
- [Runbook Deleted Files recovery](docs/runbooks/nextcloud-trashbin-recovery.md)

Dokumen histori mempertahankan status saat masing-masing checkpoint dibuat. Untuk status konsolidasi baca handbook dahulu.

## Tata kelola

Gunakan branch → commit → review/PR → merge untuk perubahan dokumentasi. Untuk perubahan server: observasi → preflight → backup/rollback → implementasi terbatas → QA → catat hasil. Bedakan rancangan, deployment, smoke test dan acceptance penuh. Tidak ada perubahan produksi yang dijalankan oleh repository ini.

Repository publik: jangan unggah kredensial, IP privat, identitas akun, daftar file pengguna, raw log, screenshot sensitif, konfigurasi rahasia, source mekanisme keamanan atau arsip backup. Simpan paket release, source sensitif, checksum lengkap dan rollback operasional di penyimpanan privat berizin. Status terbaru harus didasarkan pada bukti aktual; jangan menimpa sejarah insiden.
