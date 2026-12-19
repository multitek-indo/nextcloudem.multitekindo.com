# 03 — SOP maintenance dan troubleshooting

**Baseline V27.6 · 17 Desember 2026 · untuk operator berwenang**

[Navigasi utama](../../README.md) · [Inventaris](01-system-overview.md) · [Roadmap](04-roadmap-acceptance.md)

## 1. Aturan keselamatan

Identifikasi host/guest dari inventory internal sebelum SSH. Semua perintah berikut read-only kecuali jika dijelaskan; jangan menjalankan script historis tanpa verifikasi baseline, izin dan rollback. Jangan menjalankan full scan, purge, database rewrite, synthetic write benchmark, zero-fill, blkdiscard, restart/reboot paksa atau mematikan Guard untuk mengejar performa. Jangan mengulang operasi mutasi setelah timeout sebelum memeriksa hasil sebenarnya. Gunakan pekerjaan ringan dan batched; hormati admission.

## 2. Checklist harian (satu pemeriksaan ringan)

### Guest Nextcloud

```bash
date -Is
nextcloud.occ status
cat /proc/pressure/io
df -h /
systemctl --failed --no-pager
curl -fsS --max-time 5 -o /dev/null -w 'HTTP=%{http_code} TTFB=%{time_starttransfer}s\n' http://127.0.0.1/status.php
systemctl list-timers --all --no-pager
```

### Host Proxmox

```bash
date -Is
qm list
free -h
cat /proc/pressure/io
pvesm status
lvs -o lv_name,lv_size,data_percent,metadata_percent
systemctl --failed --no-pager
```

Gunakan hasil secara lokal; redact identitas dan alamat sebelum berbagi. HTTP 200 menunjukkan endpoint dasar merespons, bukan bukti keseluruhan workload sehat. Jika status maintenance/needsDbUpgrade berubah, investigasi upgrade dan logs, jangan menjalankan upgrade tanpa change control.

### Ringkasan yang diperiksa

| Pemeriksaan | Harapan awal | Jika menyimpang |
|---|---|---|
| Guest/host accessible | SSH/console/QGA sesuai izin | Periksa jalur manajemen, jangan reboot refleks |
| Local status | HTTP 200 | Cek service dan log terkait |
| PSI | Target operasional awal full avg60 <5% | Korelasi host/guest dan user workload |
| Thin data/metadata | Target perencanaan <80%; alert mulai 70% | Pantau tren, headroom dan backup |
| Collector | Hasil sukses dan data segar | Cek status defer/backlog/gaps |
| Backup | Success + restore test sesuai RPO/RTO | Eskalasi segera jika backup belum valid |
| Permissions | Guard aktif dan scope sesuai baseline | Hentikan perubahan hak akses, review bukti |

## 3. Jadwal dan lifecycle job

| Job | Jadwal/trigger terdokumentasi | Status/arti |
|---|---|---|
| I/O Governor | ~30 detik setelah inactive | Aktif; state dan kernel cap |
| Legacy monitoring indexer | 5 menit sejak boot dan 5 menit setelah service nonaktif, akurasi 30 detik | 19 Desember operator memastikan disabled/inactive dua kali. [Verifikasi pada boot terjadwal berikutnya](../runbooks/office/README.md#mencegah-jadwal-kembali-saat-reboot) |
| Independent Security Collector | Timer incremental | Aktif pada checkpoint terakhir; cek jadwal aktual |
| MSLM quota collector | 15 menit, dua user per batch | Bounded, dapat defer |
| MSLM Shadow | 15 menit | Smoke PASS; natural/browser QA masih terbuka |
| Host capacity monitor | 15 menit | Natural timer PASS |
| Host telemetry sender | 15 menit | Natural sender/rearm PASS |
| Native Nextcloud cron | Cron aktif | ExpireTrash/Versions personal/group teramati sukses |
| Guest TRIM | Mingguan | Guest execution teruji, reclaim host belum terbukti |
| Recycle capacity baseline / native QA | Transient finite queue | Bukan service permanen; baseline partial dan QA historis selesai melalui local test |

Oneshot inactive setelah success normal. Timer enabled bukan bukti reboot acceptance. Status DEFERRED_IO bukan program rusak. Jangan restart timer/oneshot yang pernah gagal secara otomatis, terutama job yang melakukan mutasi atau membuat akun.

## 4. I/O Governor dan admission

Gunakan state dan journal terbaru, bandingkan dengan PSI. Pada 19 Desember 12.21 WIB timer aktif, checksum cocok dengan V1.0.1 (10/20). State CRITICAL kembali low 0 sesudah low 5 pada 12.14. Setelah autostart indexer dinonaktifkan, avg60 guest 1,48%, Governor masih CRITICAL dengan low 5. Jangan memaksa NORMAL atau menyalakan indexer untuk tes. Lihat [runbook Governor](../runbooks/io-governor-rollback.md). Jangan mengulang rollback. Admission <5% dan pemulihan 10 sampel rendah tetap berlaku pada kedua profil terdokumentasi. Lihat [inventaris](01-system-overview.md) dan [histori](../incidents/2026-12-17-io-and-audit-index.md).

- NORMAL: pekerjaan tambahan masih harus melewati gate.
- PROTECT/CRITICAL: kurangi pekerjaan tambahan, pertahankan user workload.
- DEFERRED: cek apakah tekanan aktual, recovery counter, stale state atau lock; jangan menghapus lock atau reset state agar lulus.
- Low PSI tetapi mode belum NORMAL dapat disebabkan hysteresis; konfirmasi sampel berturut-turut dan state, jangan menganggap pasti error.
- Admission bukan pengendali job in-flight. Verifikasi cgroup dan concurrency untuk background berat. Pekerjaan PHP/database yang melayani request mungkin di luar slice.
- Uji satu perubahan tuning pada waktu yang sesuai, catat before/after, rollback dan workload metrics. Jangan menaikkan threshold lagi hanya karena satu health check baik.

## 5. Storage dan kapasitas

Monitor thin pool data dan metadata secara independen. Ambang internal monitor: NORMAL <70%, WARNING 70–<80%, HIGH 80–<85%, CRITICAL 85–<90%, EMERGENCY ≥90%. Ini ambang perencanaan, bukan definisi kerusakan disk.

| Keadaan | Respons |
|---|---|
| WARNING | Review pertumbuhan dan backup, rencanakan headroom |
| HIGH | Eskalasi kapasitas, cek workload dan storage target; hindari job tambahan besar |
| CRITICAL | Prioritas data availability, koordinasi tindakan kapasitas terkontrol |
| EMERGENCY | Eskalasi segera ke penanggung jawab, rencana mitigasi berizin; jangan menunggu 100% |
| Telemetry missing/stale | Periksa sumber dan timer; status unknown bukan normal |

Guest free space ≠ free pool. Native trash dan versions masih menggunakan blok storage. Hapus permanen bukan solusi darurat saat insiden belum direkonsiliasi. Discard forwarding VM belum aktif pada baseline; backup/recoverability, maintenance approval, verifikasi runtime dan ukuran alokasi before/after merupakan gate reklamasi. Tidak ada bukti reclamation sukses.

## 6. Monitoring Anggota dan MSLM

Periksa hasil job, backlog/gaps, freshness, roster coverage dan UI sesuai peran. Bandingkan actor dan affected user pada Activity. Marker Guard tidak otomatis membuktikan semua DELETE final gagal; gunakan bukti hasil request dan keadaan file. Jangan membandingkan jumlah Activity dengan jumlah file unik tanpa rekonsiliasi.

Error SQLite 776 historis mengindikasikan perlunya rollback oleh SQLite. Kerusakan permanen belum terbukti. Pertahankan DB dan journal berpasangan, jangan hapus sidecar atau rebuild. Recovery terpisah harus memverifikasi writer quiescence, backup, trial recovery pada copy, integritas, lalu native rollback yang disetujui. Periksa ulang [timer dan writer](../runbooks/office/README.md#status-indexer-dan-governor) sebelum recovery. Timer aktif atau status failed tidak memberi jaminan writer sudah berhenti. Raw audit dan independent collector dipertahankan.

MSLM: periksa status PARTIAL/DEFERRED/STALE, cakupan dan timestamp. Shadow OBSERVED dengan gaps bukan bukti coverage lengkap. Tidak ada automatic enforcement di Shadow. Jangan mengaktifkan delegasi Manager sampai backend negative RBAC, scope dan direct URL/export diuji.

## 7. Runbook keputusan insiden

### A. User lambat atau timeout

Untuk gangguan Office, dahulukan [runbook browser dan pengukuran host/guest](../runbooks/office/README.md) serta [rekonstruksi 17 Desember pukul 16.00](../incidents/2026-12-19-office-browser-review.md). Ambil bukti pasif saat gejala terjadi. Tunda uji tambahan pada langkah 5 sampai tekanan stabil dan tidak ada penyimpanan yang meragukan.

1. Catat waktu, operasi, ukuran dan client; uji endpoint lokal dasar, lalu akses produksi normal yang berwenang.
2. Bandingkan PSI host/guest, iostat latency/queue jika alat tersedia, RAM available dan swap-in/out, kapasitas pool.
3. Tentukan apakah bottleneck network/tunnel, aplikasi, database atau shared storage. Jangan menyimpulkan dari satu sample.
4. Jika tekanan tinggi, tunda job tambahan; jangan menghentikan production service. Korelasi proses dan timestamp sebelum perubahan.
5. Uji ulang operasi nyata disposable: upload/download, buka foto/PDF, save/reopen dokumen, sync. Catat durasi dan error pada beban yang sebanding.

### B. File hilang / mass deletion

1. Prioritaskan data: koordinasikan pause client sync terkait, simpan log privat dan scope kejadian.
2. Gunakan Activity dan Security Requests untuk atribusi terbatas, verifikasi target native/trash.
3. Inventaris dan dry-run terbatas berdasarkan user/storage/waktu; periksa konflik dan shared ownership.
4. Restore melalui mekanisme native, bukan akses data-dir; cek content, izin dan post-restore.
5. Rekonsiliasi semua scope yang masih open, baru resume sync terkontrol.
6. Jangan purge atau mengubah Guard/retention selama insiden; native expiry tidak otomatis berhenti, sehingga backup independen/preservasi mendesak.

Rujukan [runbook trashbin](../runbooks/nextcloud-trashbin-recovery.md), [insiden mass deletion](../incidents/2026-12-16-mass-deletion-recovery.md).

### C. Backup gagal atau penuh

Job backup lama ditahan sebagai mitigasi. Simpan arsip lama. Tentukan target fisik independen yang cukup, konsistensi data dan metadata, kebutuhan enkripsi, RPO/RTO dan jadwal; verifikasi backup dan restore pada VM/network terisolasi. Guest Agent dapat membantu tetapi tidak menjamin application consistency. Jangan menyalin backup besar ke root production atau mengaktifkan ulang job gagal tanpa perbaikan. Detail [runbook Proxmox](../runbooks/nextcloud-proxmox-recovery.md) dan [backup catalog / recovery guide](05-backup-recovery-guide.md).

## 8. Jadwal pemeliharaan yang disarankan (belum automation)

| Frekuensi | Aktivitas |
|---|---|
| Harian | Health, kapasitas, job failure, freshness dan backup age |
| Mingguan | Tren pool, backlog, review insiden/permission, TRIM result |
| Bulanan | Review growth dan quota, restore sampling dari backup yang telah valid, patch plan |
| Sebelum perubahan | Baseline, scope, rollback, preflight dan izin |
| Setelah perubahan | Health, functional QA, logs dan checkpoint repo |
| Setelah reboot/upgrade berizin | Timer/agent/Guard, permissions, cache/DB, index HOLD, sync dan restore regression |

RPO/RTO belum disetujui; jadwal backup aktual harus ditetapkan berdasarkan kebutuhan bisnis, bukan sekadar tabel ini.

## 9. Change control dan evidence

Satu perubahan atau satu paket yang koheren: Observe → Decompose → Hypothesis → Test → Verify → Implement → Optimize. Catat versi, waktu WIB, scope, owner, checksum privat, backup/rollback, hasil preflight, hasil perubahan, acceptance dan outstanding. Jangan menganggap commit sebagai deployment. Gunakan [template handoff](04-roadmap-acceptance.md#6-template-checkpoint-dan-handoff) dan review PR. Jangan menyimpan raw output, path privat, kredensial atau file pengguna dalam repository publik.

## 10. Referensi

[Recovery action plan](../operations/recovery-action-plan.md) · [I/O foreground QA](../operations/v22-foreground-io-qa.md) · [Admission QA](../operations/v23.2-indexer-admission-qa.md) · [MSLM checkpoints](../operations/storage-lifecycle-manager-design.md).
