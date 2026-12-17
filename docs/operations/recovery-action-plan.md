# Recovery action plan

Checkpoint: 16 Desember 2026, 17:33 WIB. Dokumentasi tindakan, bukan jaminan kesehatan atau perintah deploy.

## Status

| Gate | Status | Bukti / syarat berikutnya |
|---|---|---|
| G1 Akses dan layanan | PASS pada sampel | Guest dapat diakses, service utama berjalan, HTTP 200. |
| G2 Identifikasi bottleneck | PASS | Host/guest I/O, workload WebDAV, atribusi VM terukur. |
| G3 Pengendalian risiko langsung | PASS | Backup manual dihentikan; job gagal dinonaktifkan; arsip lama dipertahankan. |
| G4 Remote management | PASS | Guest Agent aktif, ping dan guest exec berhasil. Aktivasi setelah reboot belum diuji. |
| G5 Stabilitas storage | PARTIAL | PSI turun, tetapi masih di atas sasaran; status akhir restore belum dikonfirmasi. |
| G6 Backup assurance | OPEN | Target fisik terpisah, backup baru berhasil, verifikasi integritas dan restore test. |
| G7 Disaster recovery | OPEN | RPO/RTO disetujui, recovery test, maintenance/reboot test dan monitoring permanen. |

## P0 — perlindungan data

- Koordinasikan penyelesaian restore pengguna, verifikasi file dapat dibuka dan sync client selesai.
- Inventaris storage fisik terpisah: NAS, server lain atau media eksternal yang sesuai. Jangan gunakan ruang root production untuk arsip besar.
- Sizing berdasarkan data aktual, perubahan harian, kompresi, retention dan ruang cadangan. Rekomendasi awal 4 TB atau lebih bukan sizing final.
- Pilih PBS pada storage fisik terpisah jika tersedia; NFS/NAS atau media terpisah dapat menjadi alternatif. Backup tidak sama dengan RAID.
- Pertahankan arsip lama. Catat backup job yang dimitigasi; siapkan pengganti segera. Jangan biarkan status disabled menjadi solusi permanen.
- Validasi target tersedia dan kapasitas cukup sebelum backup. Jadwalkan di luar restore/sync besar; atur batas throughput sesuai hasil pengukuran.
- Verifikasi backup konsisten dan uji restore pada VM terpisah dengan jaringan terisolasi (hindari konflik IP, hostname, sync job dan layanan production).
- RPO/RTO belum ditentukan; sepakati kebutuhan bisnis sebelum menetapkan SLA.

## P1 — performa dan monitoring

- Setelah workload pemulihan selesai, ambil baseline normal host/guest pada periode 15–30 menit, bukan sekadar status.php.
- Monitor PSI full avg60, read/write await, queue, thin pool data/metadata, root filesystem, available memory, aktif swap, NCITMS, HTTP dan backup success age.
- Ambang awal PSI <5%, thin pool/root <80%; evaluasi tren serta kebutuhan kapasitas. Ambang internal bukan definisi kerusakan disk.
- Jika beban write VM lain masih tinggi, analisis proses di guest terkait dengan otorisasi; jangan menghentikan VM berdasarkan persentase I/O saja.
- Validasi manfaat interval NCITMS 120 detik dan kebutuhan latensi bisnis sebelum membuat konfigurasi persisten. Jika tidak bermanfaat, rollback ke timer asli pada waktu aman.
- PHP-FPM/MySQL/Redis tidak diubah pada insiden ini. Tuning berikutnya harus berbasis baseline, mekanisme konfigurasi Snap yang didukung, rollback dan uji fungsional.
- Monitoring permanen/alerting belum dipasang dalam tindakan yang terverifikasi. Uji pengiriman notifikasi backup, bukan hanya konfigurasi alamat penerima.

## P2 — kapasitas dan maintenance

- Prioritaskan storage SSD enterprise (PLP dan kompatibilitas controller/backplane) serta redundansi yang terverifikasi; pertimbangkan pemisahan workload database dan file.
- Evaluasi penambahan RAM host; CPU tidak menjadi bottleneck utama pada sampel insiden.
- Verifikasi RAID virtual/physical disk, jumlah drive, redundansi dan kondisi controller menggunakan tooling vendor yang sesuai; SMART yang tersedia belum membuktikan semua komponen sehat.
- Rencanakan migrasi dengan backup eksternal terverifikasi dan kapasitas target termasuk pertumbuhan. Jangan mengaktifkan unsafe write cache, menghapus snapshot, swapoff, fstrim atau melakukan benchmark tulis pada workload kritis.
- Kernel dan restart service tertunda: jadwalkan maintenance setelah backup/restore gate lulus, periksa seluruh VM, mounts, Nextcloud, agent, timer dan service setelah reboot.

## Change-control

Setiap perubahan: observasi → hipotesis → preflight → cadangkan konfigurasi → apply satu perubahan → verifikasi → dokumentasi hasil/rollback. Jangan menyatakan tindakan berhasil tanpa output atau pengujian. Commit dokumentasi bukan deployment server.

Referensi: [laporan insiden](../incidents/2026-12-16-storage-io.md) dan [runbook](../runbooks/nextcloud-proxmox-recovery.md).

## Checkpoint lanjutan — 16 Desember 2026, restore V20

Checkpoint 17:33 di atas dipertahankan sebagai riwayat. Guard v1.0.0 sudah aktif dan production smoke test lulus. Monitoring Anggota extension v2.0.0 terpasang, timer collector dan Activity UI admin lulus. Security UI/RBAC, alerting dan kelengkapan arsip belum lulus. Insiden penghapusan massal teridentifikasi dan restore resmi Nextcloud sedang berjalan; bukti sukses parsial bukan acceptance recovery. G5 tetap PARTIAL, G6/G7 OPEN. Prioritaskan rekonsiliasi seluruh akun/storage terdampak sebelum tuning, reboot atau backup besar. Lihat [insiden penghapusan](../incidents/2026-12-16-mass-deletion-recovery.md), [monitoring v2](monitoring-v2-deployment.md) dan [runbook trashbin](../runbooks/nextcloud-trashbin-recovery.md).

## 2026-12-16 — V21 / I/O Governor v1.0.1

The first restore scope passed (296/296). V20.3 identified 1,643 remaining root trashbin entries; three account directories were unavailable. V21 observed pressure subsiding; causality of the transient suspected Office workers is unverified. The guest background governor was installed and kernel configuration and timer checks passed. No global I/O cap or host disk change was applied. See [deployment checkpoint](io-governor-v1.0.1.md) for remaining workload QA, host coordination, rollback/reboot checks and recovery constraints.

## Checkpoint lanjutan — 17 Desember 2026, 12:25 WIB

Lihat [laporan pekerjaan dan insiden](../incidents/2026-12-17-io-and-audit-index.md). Admission V23.3 dan natural skip/rearm V23.4 PASS. Kontensi shared storage terukur; belum ada acceptance workload atau perubahan resource VM. Indeks audit legacy gagal dibaca dengan SQLite 776, recovery ditunda oleh admission. Prioritaskan kelancaran pekerjaan karyawan; lanjutkan recovery hanya pada window aman dengan gate V24.5 tetap berlaku. Security collector timer terpicu, keberhasilan koleksi belum diverifikasi. HTTP terakhir 200 / TTFB 34,900 ms, nol failed units pada sampel. G5 PARTIAL, G6/G7 OPEN. Rekonsiliasi restore, backup independen dan DR belum dinyatakan selesai.
