# Laporan pekerjaan dan insiden — 17 Desember 2026

Checkpoint terakhir: 12:25 WIB, berdasarkan output operator, bukan pemantauan live.
Status: layanan utama tersedia pada sampel; indeks audit legacy belum pulih; stabilitas storage belum diterima sepenuhnya.

## Ringkasan

- Governor I/O dan batch protection dipertahankan. Admission control V23.3 berhasil dipasang; natural skip dan timer rearm V23.4 terbukti.
- Kontensi storage bersama host/guest terukur. Tekanan turun pada sebagian sampel, tetapi masih terjadi lonjakan. Tidak ada perubahan resource VM atau tuning database utama.
- Insiden fungsional Monitoring Anggota: indeks audit historis tidak dapat dibaca. SQLite 3.46.1 mengembalikan kode 776 SQLITE_READONLY_ROLLBACK. Hot journal membutuhkan native rollback. Data hilang atau korup belum terbukti.
- Recovery V24.5 ditolak oleh admission sebelum perubahan apa pun. Pengamatan V24.6 juga belum menemukan window aman; pekerjaan karyawan tidak boleh terganggu.
- Pemeriksaan terakhir menunjukkan HTTP 200 dengan TTFB 34,900 ms dan nol failed systemd units. Timer governor, kesehatan VM, legacy indexer, dan security collector terlihat terjadwal/terpicu; keberhasilan collector dan pencatatan audit belum terverifikasi dari output tersebut. Status No-Delete Guard belum diuji ulang hari ini.

## Kronologi (WIB)

| Waktu / versi | Bukti dan hasil | Status |
|---|---|---|
| 11:51–11:52, V23.2 | Admission belum terpasang; governor CRITICAL, batch exit 75; indexer masih berjalan. Guest full PSI avg60 33,29–35,95%; enam HTTP 200. | Diagnosis PASS |
| ~11:55, V23.3 | Backup konfigurasi, drain indexer, instalasi admission, validasi unit dan smoke test; timer dipulihkan. Deferral aman saat PSI tinggi. | Installation PASS |
| 11:58–12:00, V23.4 | Natural ExecCondition exit 75, service inactive, timer rearm lima menit; nol failed unit. Shared storage host utilization 89,10–93,93%, write await maksimum sampel 982,06 ms. | Protective skip PASS; contention confirmed |
| 12:05–12:06, V24.1–2 | Mapping VM/LV terverifikasi; VM Nextcloud dominan pada sampel terbaru, workload VM lain bervariasi. Host final full PSI avg60 3,98%, guest 8,82%. | Attribution PASS; no tuning |
| ~12:06, V24.3 | Screenshot dashboard menampilkan indeks belum tersedia/terkunci, semua counter nol. | Functional FAIL |
| 12:11, V24.3 | File indeks dan rollback journal ditemukan. Writer memakai DELETE journaling, reader read-only, exception disamarkan. | Diagnosis |
| 12:13, V24.4 | Read-only probe SQLite 776; journal magic valid. | Root cause confirmed |
| 12:15:54, V24.5 | Admission ditolak: full PSI avg10 10,10%, avg60 5,99%. Backup recovery, timer pause, dan rollback belum dilakukan. | DEFERRED |
| 12:22, V24.6 | Deferral berulang; sampel terakhir avg10 12,05%, avg60 10,21%. Keputusan prioritaskan jam kerja. | HOLD |
| ~12:25, checkpoint | HTTP 200 / 34,900 ms; nol failed unit; timer security collector baru terpicu. | Limited health PASS |

## Insiden dan dampak

1. **Storage contention (ongoing):** latensi tinggi pada shared rotational-reported logical storage; controller RAID teridentifikasi, kesehatan drive fisik dan level RAID belum diverifikasi. Aktivitas karyawan mungkin berkontribusi, bukan atribusi kausal yang terbukti. Endpoint status.php tidak mengukur performa WebDAV, sync atau Office.
2. **Audit index unavailable (open):** dashboard read-only gagal karena SQLite membutuhkan rollback. Indexer sebelumnya timeout berulang dan admission menunda eksekusi baru. Hubungan timeout dengan transaksi awal belum terbukti. Counter nol bukan bukti data audit dihapus. Security collector independen; status keberhasilan dan kelengkapan data perlu verifikasi tersendiri.
3. **Prioritas bisnis:** tidak mengganggu pekerjaan pengguna. Tidak ada global VM cap, shutdown VM, restart Nextcloud, perubahan threshold, penghapusan journal, atau rebuild indeks yang dilakukan dalam checkpoint ini. Tidak mengklaim tidak ada downtime historis; hanya tidak ada restart dalam perubahan yang dilaporkan.

## Handoff dan tindakan berikutnya

P0: pertahankan layanan produksi. Verifikasi hasil security collector dan freshness serta audit logging secara ringan; verifikasi guard secara aman tanpa menghapus file produksi. Di periode aktivitas rendah, cek ulang read-only schema; jika masih kode 776, jalankan prosedur V24.5 yang telah ditinjau dan tetap patuhi admission. Simpan pasangan DB/journal, uji native rollback pada salinan dan quick_check, lalu recovery asli jika seluruh gate lulus. Jangan menghapus journal manual. Uji dashboard, filter, export, security UI, dan natural indexer catch-up.
P1: evaluasi graceful shutdown, transaction size/checkpoint, error classification dan monitoring backlog; WAL hanya kandidat setelah recovery, backup dan uji kompatibilitas. Lanjutkan QA foreground, host/guest, kapasitas dan pemisahan workload sesuai pengukuran.
P0 terpisah: lanjutkan rekonsiliasi restore insiden 16 Desember serta backup eksternal; tidak ada bukti pekerjaan tersebut selesai pada checkpoint ini.

Acceptance: G1–G4 PASS pada checkpoint terdokumentasi sebelumnya; G5 PARTIAL, G6/G7 OPEN. Recovery audit, normal successful indexing, workload acceptance, reboot/rollback dan disaster recovery masih pending.

## Referensi internal

- [Detail V23.2–V24.6](../operations/v23.2-indexer-admission-qa.md)
- [Rencana pemulihan](../operations/recovery-action-plan.md)
- [Insiden storage sebelumnya](2026-12-16-storage-io.md)
- [Insiden penghapusan massal sebelumnya](2026-12-16-mass-deletion-recovery.md)

Dokumen publik ini hanya memuat ringkasan teknis dan hasil pengukuran. Raw log, identitas pengguna, alamat privat, kredensial, isi audit dan backup tidak disertakan. Tidak ada deployment dari commit dokumentasi ini.

## Addendum — 17 December: mass deletion activity investigation (OPEN)

Admin Activity UI for 17 December displayed 14,524 deletion-related records, concentrated in two actors (14,496 and 28 records). Visible examples around 11:36 and 11:45 WIB show repeated events across affected accounts. Activity UI is a separate source from the unavailable legacy audit index; its visibility does not prove SQLite recovery. These are event records, not unique objects, successful requests, or proof of intent. Nextcloud Activity upstream file-delete hook can generate notifications before deletion and per affected user; move-related visibility changes may also generate deletion activity. Installed-version behavior and Guard event ordering still need local verification. Previous Guard acceptance covered a designated group and limited disposable-file tests, not every user/client/storage route. Actual deletion outcomes and protected-group membership at event time remain unverified. P0 investigation: verify Guard enabled and membership, inspect independent security requests with freshness/coverage and correlate request IDs, methods and final HTTP outcomes (including Guard denial), then verify a small sample of original objects in authorized server views and relevant trashbin; distinguish denied, successful, moved/restored and unknown. Avoid full exports/scans, restore, production delete tests or disrupting employees during business hours. If actual unapproved deletion is confirmed, escalate and contain the specific affected route/account in coordination with operator. Do not publish screenshots, actor identities, file paths or raw logs. Reference: https://github.com/nextcloud/activity/blob/main/lib/FilesHooks.php. No new production changes or deletion outcomes verified by this addendum.

### V24.7 audit checkpoint — 12:33 WIB

Operator output: Guard v1.0.0, admin audit and trashbin enabled; both actors currently members of the intended protected group. Effective configured group and historical membership not yet verified. Independent security collector timer active/enabled; latest oneshot completed successfully (exit 0). Guest full PSI avg10 28.61%, avg60 19.91%; local HTTP 200, TTFB 41.681 ms; zero failed units. No configuration changes. Activity counts do not establish deletion outcomes. V24.8: bounded indexed read-only query of independent request collector for relevant actor/time windows, report explicit Guard marker counts versus unknown outcomes and collector backlog/freshness/gaps. Deployment schema does not store final HTTP response status; correlate authorized access-log evidence and verify sample objects in server view/trashbin. No full scan, forced collector run, destructive test, or employee disruption. Investigation OPEN.

### V24.8 — positive Guard denial evidence, 12:36 WIB

Effective configured protected group matches the current memberships observed in V24.7. Bounded read-only query of independent Security Collector for the two actors, 11:30 inclusive–11:50 exclusive WIB: 3,497 request groups, all with nonempty distinct request IDs; 3,494 DELETE groups carry explicit Guard denial markers (3,493 + 1), zero indexed DELETE groups without denial marker, three MOVE groups with unknown outcomes. Thus 100% of the observed DELETE groups have denial evidence, not a global protection guarantee or proof of object integrity. Daily Activity totals and the narrower request window are not a one-to-one reconciliation. Collector update age 18 s, active-source backlog 0 bytes, detected gaps 0, last exit 0; these do not establish complete historical coverage. No HTTP final status or object existence confirmation from this query. No actor intent or physical endpoint identity established. Earlier suspicion of mass successful deletion is not supported by these sampled DELETE groups. Keep incident PARTIAL/verification open for final response outcomes where available, representative original-object/trashbin checks, three MOVE outcomes and other deletion routes. No raw request IDs, actor identities or paths published.

Guest latest local HTTP 200 / TTFB 21.913 ms; full PSI avg10 0.48%, avg60 3.97%, avg300 12.27%. Short sample is improved, not sustained workload acceptance or a verified admission grant. Respect business-hours hold; no production changes, forced indexing, restore or native rollback performed. Legacy audit SQLite recovery remains pending separately. G5 PARTIAL; G6/G7 OPEN.

### V26.1 storage capacity audit — 14:13–14:14 WIB

Thin pool 79.04% data / 2.97% metadata, 1,792,532,480 KiB total, 375,714,807 KiB available (~358.3 GiB). VG unallocated space <16.25 GiB. Guest filesystem 891 GiB used, 542 GiB available, 63% used; inode usage 2%. Thin pool grew 0.11 percentage points (~1.88 GiB) since the 12:05 sample; insufficient for daily growth forecast. VM100 thin allocation 75.71% of 1520 GiB. Guest and host capacity measure different layers; difference is not a verified reclaimable amount. Host physical logical device reports no discard, thin LV advertises discard; persistent VM100 disk config lacks explicit discard=on despite guest advertising discard capability. Weekly guest fstrim enabled; previous run reported 48.4 GiB on root, not proof of physical or pool space returned. Verify running QEMU disk discard policy, pending configuration, and thin-pool effective discard handling; pool-level reclamation can work without physical-device TRIM if the thin layer processes discards. One old snapshot on stopped VM remains unreviewed; no deletion or reclaim estimate. Host and guest pressure samples differ in time; guest full PSI avg10 48.83%, avg60 28.68%, so no active trim or cleanup during business hours. Trashbin retention explicitly 180, auto; versions setting returned blank (default expected but confirm successful read). Preserve trashbin/versions and incident recovery data; quota-driven expiration may still occur. Next: lightweight capacity trend monitoring, read-only discard path checks, reviewed off-peak reclaim trial only after backup/recovery readiness. No production changes. References: https://man7.org/linux/man-pages/man7/lvmthin.7.html and https://docs.nextcloud.com/server/stable/admin_manual/configuration_files/trashbin_configuration.html.

### V26.2 — discard-path diagnosis, 15:17 WIB

VM100 persistent/current scsi0 configuration has no discard=on and no pending disk change was reported. Running QEMU launch arguments show discard=ignore at throttle, raw and host_device layers, with detect-zeroes=on; this confirms a configured discard forwarding blocker at launch/runtime evidence level (live QMP revalidation recommended before/after maintenance). Thin LV advertises 64 KiB granularity / 64 MiB maximum discard. Pool configured passdown, kernel status rw no_discard_passdown queue_if_no_space; lack of physical passdown does not preclude internal thin-pool reclamation. Pool data allocation unchanged from 14:13 sample: 79.04%, metadata 2.97%, available ~358.3 GiB; host full PSI avg60 0.96%. VG free <16.25 GiB. Autoextend threshold 100 disables automatic extension even though monitored; configured 20% increment would require ~342 GiB for this pool, not currently available. No storage changes or reclamation performed.

V26.3 recommendation: preserve uninterrupted employee operations and existing guard/retention. Use existing Proxmox RRD storage history to estimate observed net growth and plan threshold alerting. Review independent backup/restore readiness and arrange approved maintenance before changing VM100 disk discard option; preserve every existing disk option, avoid detach/hot unplug or forced shutdown. Candidate configuration adds discard=on only. Verify effective running QEMU discard=unmap after any required orderly stop/start; then perform a bounded off-peak guest filesystem TRIM trial with host/guest PSI and before/after thin allocation measurements. Guest reported trimmed bytes are not reclaimed bytes. No blkdiscard on production LV, zero-fill, snapshot removal, retention cleanup, autoextend change or active trim now. Recovery audit index and prior restore/backup gates remain open. References: https://man7.org/linux/man-pages/man7/lvmthin.7.html and https://pve.proxmox.com/pve-docs/chapter-qm.html.

### V26.3 — RRD storage growth baseline, 15:31 WIB

Read-only Proxmox RRD analysis completed: day 1,440 valid points, net -15.10 GiB (-15.11 GiB/day); week 336 points, net +24.10 GiB (+3.45 GiB/day); month 1,439 points, net +409.94 GiB (+13.67 GiB/day). Endpoint pool usage 79.04%, metadata 2.97%, available 375,714,807 KiB (~358.3 GiB); host full PSI avg60 1.15%. Conditional forecasts to 85%: 29.5 days at weekly rate or 7.5 days at monthly rate; to 90%: 54.2 or 13.7 days. Different windows overlap; trends are not independent and neither gives a guaranteed exhaustion date. RRD measures pool allocation across VMs, not Nextcloud file growth specifically; cause of 24-hour decrease and month increase is unverified. Prioritize capacity planning using higher observed monthly rate; no proof of current free-block reclamation. No configuration changed.

V26.4 candidate: lightweight host-only capacity checker reading pve/data LVM metadata every 15 minutes, journal output including usage and free headroom, independent data and metadata thresholds (70/80/85/90%), fail clearly on unavailable readings. Local journal warnings only; external notification delivery and installation not yet verified. No automatic cleanup, quota change, VM restart, discard, snapshot removal or LVM extension. Confirm backup readiness, schedule reviewed off-peak discard change and measured reclaim trial; continue pending audit recovery and restore reconciliation. Public documentation contains aggregate metrics only.
