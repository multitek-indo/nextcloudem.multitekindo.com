# Monitoring Anggota — extension v2.0.0

Tanggal: 16 Desember 2026. Status: **installed; backend dan Activity UI admin PASS; RBAC dan Security UI pending**.

## Arsitektur

- Audit Log lama dipertahankan, termasuk indexer existing. Filter pelaku tidak identik dengan akun terdampak.
- Activity Database menyediakan pelaku, akun terdampak, jenis dan detail record yang masih tersedia, pagination dan export batch.
- Security Requests menggunakan collector incremental dengan SQLite terpisah; request ID untuk pengelompokan, User-Agent untuk klasifikasi client, pesan Guard untuk percobaan diblokir.
- Jangan menjumlahkan record audit, Activity dan grup request sebagai jumlah penghapusan sukses. User-Agent bukan bukti identitas komputer fisik atau kesengajaan.
- Ekstensi v2.0.0 dipasang di atas metadata aplikasi 1.2.0; jangan mengklaim paket Nextcloud telah dinaikkan versi.

## Bukti deployment

| Pemeriksaan | Hasil |
|---|---|
| Preflight skema dan checksum controller | PASS |
| PHP lint sebelum dan sesudah install | PASS |
| Backup source dan rollback lokal | Tersedia |
| Collector timer enabled / active | PASS |
| Collector terakhir exit | 0, success |
| Grup request keamanan | 184 → 290 |
| Grup blocked | 10 |
| Backlog collector | 95.857.987 → 79.080.511 byte |
| Gaps collector baru | 0 pada sampel, bukan bukti riwayat lengkap |
| Durasi collector terakhir | 2,814 detik |
| Peak memory collector | 10,3 MiB menurut journal |
| Guard | Tetap aktif |
| Local status endpoint | HTTP 200, 47,591 ms |
| Failed units | 0 |
| Audit Log admin UI | PASS; 46.143 record saat screenshot |
| Activity admin UI | PASS; 4.354 record pada satu akun terdampak, 4.178 penghapusan oleh akun lain; indikator massal tampil |
| Security Requests browser UI | Belum terverifikasi |
| Manager dan anggota biasa RBAC, termasuk direct URL/export | Belum terverifikasi |
| Notifikasi otomatis | Belum dipasang |
| Arsip log lengkap, upgrade/reboot regression | Belum terverifikasi |

Tidak ada perubahan schema database utama, restart layanan, atau perubahan Guard menurut output installer. Collector adalah oneshot; inactive setelah sukses merupakan perilaku normal. Timer enabled tidak membuktikan uji reboot telah dilakukan.

## Operasional

Biarkan timer mengerjakan backlog secara incremental. Hindari pemaksaan collector berulang ketika restore atau storage pressure tinggi. Periksa timer, exit code service, journal agregat, backlog, gaps, usia indeks dan respons aplikasi. Pisahkan indikator gap indeks lama dari collector baru.

Gunakan akun admin dan manager yang berwenang untuk smoke test; pastikan anggota biasa ditolak untuk setiap sumber dan export. Verifikasi scope pada backend, termasuk pelaku di luar group yang berdampak pada anggota. Jangan menganggap tampilan admin sebagai bukti RBAC manager. Uji query/CSV, pagination, data yang melampaui retention, log rotation, dan notifikasi deduplicated sebelum acceptance penuh.

Rollback menggunakan skrip yang dibuat installer pada backup lokal yang sesuai, setelah memeriksa dependency dan perubahan berikutnya. Jangan menyalin konfigurasi mentah atau source mekanisme keamanan ke repository publik. Simpan source release dan checksum dalam penyimpanan versioned yang aksesnya dibatasi; belum terbukti tersimpan di repository privat.

## Next

P0: selesaikan recovery data dan validasi Security UI/RBAC. P1: alerting, perbaikan UI, retensi/cakupan arsip, monitoring host/guest dan backup eksternal. Tidak ada notifikasi yang diklaim aktif sebelum pengujian.
