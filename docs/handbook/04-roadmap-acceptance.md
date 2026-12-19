# 04 — Roadmap, acceptance checklist dan handoff

**Baseline V27.6 · 17 Desember 2026**

[Navigasi utama](../../README.md) · [Inventaris](01-system-overview.md) · [Panduan peran](02-user-admin-guide.md) · [SOP](03-operations-sop.md)

## 1. Acceptance gate saat ini

| Gate | Status | Kriteria dan bukti |
|---|---|---|
| G1 Akses dan layanan | PASS pada sampel | HTTP 200, service operasional |
| G2 Identifikasi bottleneck | PASS | Shared storage I/O terukur; bukan proof semua stall dari satu proses |
| G3 Pengendalian risiko langsung | PASS | Guard aktif, job gagal dimitigasi, tanpa purge baru |
| G4 Remote management | PASS | QGA komunikasi/exec/telemetry teruji |
| G5 Stabilitas workload | PARTIAL | Pengguna mengonfirmasi dokumen bisa dibuka kembali. Perlu bukti simpan dan buka ulang per PC, jam sibuk, upload/download, preview, sync, latensi dan overhead |
| G6 Backup assurance | OPEN | Backup independen, integritas dan restore test |
| G7 Disaster recovery | OPEN | RPO/RTO disetujui, recovery rehearsal terisolasi, reboot/upgrade regression |

296/296 kandidat scope pemulihan pertama telah dipulihkan menurut hasil V20.2; baseline 1.643 entri root trashbin lainnya dan tiga direktori tidak tersedia masih perlu rekonsiliasi. Jangan menyatakan seluruh pemulihan tuntas. 180, auto tidak menjamin preservation seluruh file insiden.

## 2. Prioritas

| Prioritas | Pekerjaan | Outcome yang diinginkan |
|---|---|---|
| P0 | Preservasi insiden dan backup independen | Data yang berisiko dapat dipulihkan |
| P0 | Guard V2 dengan pilot terisolasi | Delete biasa dapat kembali tanpa membuka mass delete |
| P0 | [Office dan Files per PC](../runbooks/office/README.md) · [Issue #15](https://github.com/multitek-indo/nextcloudem.multitekindo.com/issues/15) | Buka, simpan dan buka ulang terukur pada jam sepi dan sibuk, kegagalan ditindaklanjuti |
| P1 | Audit index recovery dan RBAC | Monitoring terpercaya dan akses terbatas |
| P1 | Capacity alerting, coverage dan discard plan | Admin dapat bertindak sebelum pool penuh |
| P1 | QA workload lain dan overhead background | Preview, upload, download dan sync tetap lancar |
| P2 | Control Center dan lifecycle management | Kurangi pekerjaan manual, hindari aplikasi duplikat |

Software dapat dikembangkan dengan hardware sekarang. Pengadaan hardware bukan blocker bagi pengembangan non-destruktif; tindakan berisiko terhadap data tetap memerlukan backup dan persetujuan. Tahapan boleh dikerjakan paralel jika tidak mengubah production risk.

## 3. Roadmap versi usulan

Nomor berikut adalah usulan milestone proyek, bukan release terpasang.

### V28 — Smart Recycle Guard V2

Tujuan: anggota dapat menggunakan native Delete ke Deleted files untuk file biasa tanpa approval per file, tetapi tindakan berisiko ditolak atau dieskalasi.

- [ ] Simpan source/versioned release pada penyimpanan privat; test fixture dan rollback.
- [ ] Kebijakan fail-closed, scope eksplisit, native permission tetap dihormati.
- [ ] Atomic rate/volume budgets per user dan lintas user, concurrent requests; nilai limit dipilih dengan approval dan QA, bukan asumsi aman.
- [ ] Lindungi folder rekursif, mount/shared/backend tidak diketahui, queued sync, rename/move dan overwrite sesuai hasil threat model.
- [ ] Pilot terisolasi: izin Delete normal, trash entry, restore, purge denial, negative control, boundary/race tests, stale/unknown/DB error behavior.
- [ ] Pastikan preservation data insiden dan independent restore readiness sebelum memperluas izin.
- [ ] Pilot kecil identitas produksi yang disetujui, cek queued sync, ukur impact, rollback cepat; perluas hanya setelah acceptance.

Guard V1 tetap berlaku sampai perubahan disetujui. Shadow 100/500 request adalah observasi, bukan batas enforcement V2. Jangan menganggap jumlah request sama dengan jumlah file/descendants.

### V29 — Monitoring recovery dan RBAC

- [ ] Native recovery SQLite pada copy, writer quiescence, checkpoint journal, integritas dan rollback.
- [ ] Redesign indexer incremental dengan checkpoint, backpressure, freshness dan bounded runtime.
- [ ] Restore Audit UI, uji catch-up, rearm, fail/restart behavior.
- [ ] Browser Security Requests, export scope, direct URL tests, unauthenticated/ordinary/unmapped manager denial.
- [ ] Manager delegated scope, revoked delegation, target membership and cross-owner Activity tests.
- [ ] Verifikasi tidak ada kebocoran account/file metadata.

### V30 — Automatic notification

- [ ] Pool data/metadata threshold transition, stale telemetry, job/backup failure, suspicious activity.
- [ ] Deduplication, cooldown, recovery message, retry dan delivery audit.
- [ ] Pilih kanal organisasi yang disetujui dan uji end-to-end; secrets privat.
- [ ] Bedakan observed, uncertain, blocked dan successful; jangan alert spam.
- [ ] Define respons dan eskalasi owner.

### V31 — Integrated Control Center

Usulan UI: Overview, Users, Activity, Security, Storage, Recycle, Notifications, Backup, Policies dan System Health. Satukan sumber data yang telah tersedia tanpa membuat mekanisme native baru yang duplikatif.

- [ ] Super Admin global; Manager scope eksplisit; anggota hanya hak native/own scope yang diizinkan.
- [ ] Coverage dan freshness terlihat; UNKNOWN/UNLIMITED dibedakan.
- [ ] No arbitrary shell/path executor; sensitive actions require authorization and audit.
- [ ] User documentation dan RBAC regression.

### V32 — Storage lifecycle dan reclamation

- [ ] Full inventory ringan/incremental, dedup scope dan group layout; jangan full scan periodik.
- [ ] Quota, growth forecast, notification dan request/review workflow.
- [ ] Archive hanya ke tujuan independen terverifikasi, preserve metadata/permission sesuai kebijakan.
- [ ] Discard maintenance setelah backup/restore gate; ukur pool allocation sebelum/sesudah.
- [ ] Tidak ada auto-purge baru berdasarkan usia/hash/quota tanpa kebijakan yang disetujui; native expiration terpisah.
- [ ] Ukur reclaim aktual; approval atau trash move bukan reclaim.

### V33 — Production acceptance

- [ ] Uji browser, desktop sync, mobile, upload/download representatif, PDF/foto/preview, edit-save-reopen, rename/move/share.
- [ ] Ukur latency, throughput, stall, foreground error, host/guest capacity dan overhead pada beban representatif.
- [ ] Verifikasi seluruh job, reboot/upgrade rollback, role boundaries.
- [ ] Backup restore independen dan disaster recovery rehearsal sesuai RPO/RTO.
- [ ] Review dokumentasi, owner, versioned packages dan support handoff.

## 4. Matrix acceptance yang tidak boleh dicampur

| Pengujian | Bukti yang dibutuhkan |
|---|---|
| Installed | Installer exit, version dan source/manifest cocok |
| Smoke PASS | Fungsi spesifik berhasil sekali |
| Natural timer PASS | Trigger natural, hasil dan next schedule |
| RBAC PASS | Positive dan negative tests backend, UI, direct URL/export |
| Data integrity PASS | Konten asli/restored identik, target dan izin diverifikasi |
| Workload PASS | Operasi nyata dan metrik performa representatif |
| Backup PASS | Independent copy yang valid dan restore terisolasi |
| Release accepted | Semua gate yang relevan lulus dan owner menyetujui |

Satu PASS tidak menutup gate lain. Terutama native personal/group recycle PASS bukan persetujuan menonaktifkan Guard atau memberi izin Delete global.

## 5. Definition of done setiap milestone

Fitur dijelaskan (tujuan/cara kerja/cara pakai), source/version terkendali, preflight dan rollback ada, evidence sesuai scope, role boundaries teruji, metrics/limitations jelas, dan dokumentasi di-update. Jika belum lulus, tandai PARTIAL/HOLD/OPEN dengan next action; jangan menyembunyikan failure.

## 6. Template checkpoint dan handoff

Salin template ini untuk update berikutnya. Detail sensitif hanya di evidence privat.

```markdown
## Vxx.x — judul checkpoint
- Waktu WIB:
- Pemilik/approver:
- Tujuan dan dampak bisnis:
- Baseline versi / referensi commit:
- Scope (guest/host/app, bukan identitas sensitif):
- Status: PLANNED / INSTALLED / QA PASS / PARTIAL / HOLD / FAIL
- Bukti preflight (agregat):
- Perubahan yang benar-benar dilakukan:
- Bukti runtime / test result:
- Health, PSI, storage, coverage (beserta timestamp):
- Batasan dan risiko:
- Backup / rollback reference (privat):
- Gate yang masih open:
- Next action yang terukur:
- Hal yang tidak boleh diulang/dilakukan:
```

Alur Git: buat branch dari baseline yang benar, commit dokumen, review diff, PR ke main, merge setelah review sesuai kebijakan. Periksa branch head setelah PR lama merged; jangan terus menambah checkpoint pada branch lama tanpa konsolidasi. Jangan force-push atau menghapus histori tanpa alasan. Jika dokumen hanya merekam proposal, tulis eksplisit. Hanya catat bukti production dari hasil operator/QA, bukan dari keberadaan commit.

## 7. Referensi baseline

[Master handbook](01-system-overview.md) · [Recovery gates](../operations/recovery-action-plan.md) · [MSLM checkpoints](../operations/storage-lifecycle-manager-design.md) · [Insiden 17 Desember](../incidents/2026-12-17-io-and-audit-index.md) · [checkpoint V27.6](https://github.com/multitek-indo/nextcloudem.multitekindo.com/tree/958592d70249d91cebfa5467e2fdb67a3146ab78).
