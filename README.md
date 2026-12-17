# nextcloudem.multitekindo.com

nextcloud eka mulya server

Dokumentasi operasional dan pemulihan infrastruktur Nextcloud Ekamulya.

## Dokumentasi

- [Laporan pekerjaan dan insiden 17 Desember 2026](docs/incidents/2026-12-17-io-and-audit-index.md) — checkpoint 12:25 WIB, admission control, storage contention, dan recovery indeks audit tertunda.

- [Laporan insiden 16 Desember 2026](docs/incidents/2026-12-16-storage-io.md) — kronologi, bukti, tindakan V1–V13 dan status.
- [Runbook pemulihan dan monitoring](docs/runbooks/nextcloud-proxmox-recovery.md) — diagnosis, Guest Agent, pengendalian backup, verifikasi dan rollback.
- [Rencana tindak lanjut](docs/operations/recovery-action-plan.md) — baseline, backup eksternal, upgrade dan acceptance gates.

- [No-Delete Guard v1.0.0](docs/operations/nodelete-v1-deployment.md) — deployment dan batas perlindungan.
- [Insiden penghapusan massal dan pemulihan](docs/incidents/2026-12-16-mass-deletion-recovery.md) — atribusi, cakupan dampak, checkpoint restore V20.
- [Monitoring Anggota v2.0.0](docs/operations/monitoring-v2-deployment.md) — deployment, QA dan pekerjaan tersisa.
- [Runbook pemulihan Deleted Files](docs/runbooks/nextcloud-trashbin-recovery.md) — dry-run, pemantauan, rekonsiliasi dan verifikasi.

## Kebijakan

Repository ini menyimpan dokumentasi, bukan konfigurasi production yang dapat langsung diterapkan. Semua perubahan server membutuhkan preflight, verifikasi, dan rollback. Jangan menyimpan password, token, IP privat, identitas akun, raw access log, konfigurasi rahasia atau arsip backup di Git.

Status operasional ditentukan oleh hasil pengukuran terbaru, bukan oleh keberadaan dokumentasi ini.

## Performance controls

- [Adaptive I/O Governor v1.0.1](docs/operations/io-governor-v1.0.1.md) — verified installation, current scope and open QA gates.
- [V22 Foreground I/O acceptance](docs/operations/v22-foreground-io-qa.md) — proposed live workload QA; results pending.
- [V23.2 Indexer admission QA](docs/operations/v23.2-indexer-admission-qa.md) — V23.2–V24.6, admission installation and natural skip verified; audit recovery and workload acceptance pending.
