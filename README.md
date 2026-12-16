# nextcloudem.multitekindo.com

nextcloud eka mulya server

Dokumentasi operasional dan pemulihan infrastruktur Nextcloud Ekamulya.

## Dokumentasi

- [Laporan insiden 16 Desember 2026](docs/incidents/2026-12-16-storage-io.md) — kronologi, bukti, tindakan V1–V13 dan status.
- [Runbook pemulihan dan monitoring](docs/runbooks/nextcloud-proxmox-recovery.md) — diagnosis, Guest Agent, pengendalian backup, verifikasi dan rollback.
- [Rencana tindak lanjut](docs/operations/recovery-action-plan.md) — baseline, backup eksternal, upgrade dan acceptance gates.

## Kebijakan

Repository ini menyimpan dokumentasi, bukan konfigurasi production yang dapat langsung diterapkan. Semua perubahan server membutuhkan preflight, verifikasi, dan rollback. Jangan menyimpan password, token, IP privat, identitas akun, raw access log, konfigurasi rahasia atau arsip backup di Git.

Status operasional ditentukan oleh hasil pengukuran terbaru, bukan oleh keberadaan dokumentasi ini.
