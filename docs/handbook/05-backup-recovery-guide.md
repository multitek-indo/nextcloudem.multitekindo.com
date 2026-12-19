# 05 — Backup catalog, rollback dan recovery guide

**Baseline V27.6 / V27.7 dokumentasi · 17 Desember 2026**

[README](../../README.md) · [SOP](03-operations-sop.md) · [Governor rollback](../runbooks/io-governor-rollback.md) · [Roadmap](04-roadmap-acceptance.md)

## 1. Prinsip: ketahui apa yang hendak dipulihkan

| Kelas | Isi | Mengembalikan | Tidak menjamin |
|---|---|---|---|
| Configuration rollback | Source aplikasi, config, unit, metadata, permission export | Perubahan software tertentu | Pemulihan dokumen atau seluruh VM |
| Release package | ZIP/source versioned, manifest, installer, rollback | Instalasi ulang versi yang cocok | Salinan data produksi |
| Evidence / inventory | JSON state, log, daftar trash, hasil QA | Analisis, rekonsiliasi, perbandingan | Pemulihan konten |
| Application database recovery | Salinan database konsisten, journal/sidecar sesuai engine | Indeks/DB dalam scope | Backup seluruh Nextcloud |
| Native trash/versions | File terhapus atau versi terdahulu yang masih tersedia | File/versi tertentu | Ketahanan terhadap expiry, kerusakan disk, ransomware atau kehilangan VM |
| VM/app backup independen | Data, database, konfigurasi, aplikasi dan dependency yang konsisten | Recovery pada scope yang dicadangkan | Jaminan restore tanpa pengujian |

Backup konfigurasi kecil tidak sama dengan backup data. Snapshot satu storage juga tidak independen dari kegagalan storage tersebut. Arsip yang tersimpan pada root atau host yang sama tidak memenuhi G6 hanya karena dapat dibaca.

## 2. Inventaris artefak berdasarkan checkpoint

Lokasi lengkap, nama akun, raw log, ACL detail, config secret dan hasil file listing privat **tidak dipublikasikan**. Nama artefak di bawah adalah nama file/pola atau kategori yang diketahui dari evidence, bukan klaim bahwa semua file saat ini masih ada.

| Komponen | Artefak / isi | Status evidence | Pemakaian |
|---|---|---|---|
| Governor V1.0.2 upgrade | governor.original, state-before.json | Backup dir dibuat saat deployment PASS | Restore executable V1.0.1 setelah checksum; JSON hanya referensi |
| Governor rollback 10/20 | governor.v1.0.2, state-current.json (contoh runbook baru) | Dibuat hanya jika rollback dijalankan; belum terkonfirmasi | Kembalikan versi 1.0.2 jika rollback gagal atau disetujui |
| No-Delete Guard V18 | Backup source/konfigurasi dan export group permission/ACL sebelumnya | Deployment record menyebut backup lokal | Review rollback sesuai versi; jangan disable Guard sebelum permission lama dipulihkan/QA dan insiden aman |
| Monitoring Anggota V2 | Backup controller/source dan rollback installer | Deployment record menyebut tersedia | Kembalikan komponen extension sesuai dependency; jangan timpa DB produksi |
| Governor V1.0.1 install | Rollback script/konfigurasi slice dan timer | Local backup/rollback dibuat | Menghapus instalasi hanya bila scope dan dependency cocok; berbeda dari rollback 1.0.2→1.0.1 |
| Indexer admission V23.3 | Backup konfigurasi unit sebelum drop-in | Deployment mencatat backup | Rollback admission secara terkontrol setelah review legacy HOLD; tidak boleh otomatis menyalakan indexer |
| Legacy SQLite audit | DB + rollback journal terkait | Existing DB/journal teridentifikasi; recovery backup konsisten belum terkonfirmasi | Native recovery pada copy setelah writer drain; jangan hapus journal atau menyalin pasangan yang tidak konsisten |
| MSLM V27.1 | Multitek_MSLM_V27.1_RC1.zip, SHA256SUMS, installer/rollback | Package pinned, install guest/host PASS | Source release, bukan backup user data; rollback sesuai komponen guest/host |
| MSLM navigation fix | info.xml sebelum patch | Private backup dibuat, patch PASS | Kembalikan metadata saja jika diperlukan; versi/dependency harus cocok |
| MSLM Shadow V27.2 | MSLM_V27.2_Shadow_RC1.zip dan private source backup | Manifest PASS, backup dibuat saat install | Gunakan scoped rollback; pertahankan source Security Collector |
| Storage inventory | after-cleanup.json, v20.3-trashbin-inventory.json | Historical artifacts ditemukan; bukan backup konten | Rekonsiliasi data; empty inventory tidak berarti semua data pulih |
| Proxmox backup config | jobs.cfg, storage.cfg, job export sesuai prosedur historis | Config job dicadangkan sebelum mitigasi | Review per-job, jangan overwrite seluruh konfigurasi cluster |
| Arsip backup VM lama | Arsip existing pada target lama | Dipertahankan saat job gagal ditahan; umur/integritas/restore belum diterima | Inventaris read-only, verifikasi pada target terisolasi |
| Backup independen Nextcloud/VM | Data, DB, config, custom apps, secrets dan dependency yang diperlukan | OPEN; backup pengganti belum lulus | Full application/VM recovery sesuai RPO/RTO |

Untuk detail bukti lihat [Guard deployment](../operations/nodelete-v1-deployment.md), [Monitoring deployment](../operations/monitoring-v2-deployment.md), [I/O governor install](../operations/io-governor-v1.0.1.md), [admission QA](../operations/v23.2-indexer-admission-qa.md), [MSLM checkpoints](../operations/storage-lifecycle-manager-design.md) dan [Proxmox runbook](../runbooks/nextcloud-proxmox-recovery.md).

## 3. Temukan backup pada server secara aman (read-only)

Pilih guest/host sesuai scope. Gunakan log installer lokal untuk mencari direktori yang dicetak sebagai Backup atau Backup path. Jangan scan seluruh data Nextcloud, isi trash atau mount backup saat jam kerja. Contoh pencarian terbatas di root, hanya nama folder:

```bash
test "$(id -u)" -eq 0
find /root -maxdepth 1 -type d \
  \( -name 'multitek-*' -o -name 'mslm-*' \) -printf '%TY-%Tm-%Td %TH:%TM %p\n' |
  sort
```

Setelah memilih satu direktori yang tepat, gunakan variabel privat, bukan menyalin path dari dokumentasi publik:

```bash
B='/ISI/DIREKTORI/BACKUP_TERVERIFIKASI'
test -d "$B" && test ! -L "$B" &&
  find "$B" -maxdepth 2 -type f -printf '%TY-%Tm-%Td %TH:%TM %s %P\n'
```

Jangan mengeksekusi rollback yang ditemukan secara otomatis. File dapat mengandung secret. Inventaris tidak membuktikan integritas atau kesesuaian versi.

## 4. Validasi sebelum menggunakan backup

1. Verifikasi host, scope, versi, timestamp, tujuan pemulihan dan otorisasi.
2. Pastikan backup regular file yang sesuai, owner/mode, checksum terhadap manifest asli terpercaya. Jangan membuat checksum baru lalu menganggap backup lama valid.
3. Baca installer/rollback dahulu; identifikasi efek terhadap timer, service, permission, data dan dependency versi berikutnya.
4. Cadangkan konfigurasi aktif secara terpisah, simpan rollback point baru.
5. Gunakan atomic replacement untuk file source tunggal; validasi syntax/config sebelum aktivasi.
6. Jika aplikasi memiliki DB migration, ACL atau perubahan schema, rollback source saja mungkin tidak kompatibel. Jangan downgrade DB secara manual.
7. Lakukan QA spesifik, integritas dan negative test jika relevan. Jangan menyatakan fitur pulih karena HTTP 200 saja.
8. Simpan hasil, checksum dan lokasi secara privat, dokumentasikan status agregat di GitHub.

Contoh checksum satu file (read-only):
```bash
sha256sum -- "$FILE_BACKUP" "$FILE_AKTIF"
stat -- "$FILE_BACKUP" "$FILE_AKTIF"
```
Isi variabel setelah menentukan file yang tepat. Untuk paket ZIP, verifikasi checksum ZIP terhadap checkpoint terpercaya sebelum ekstraksi; review isi, ekstrak di staging root-only, validasi manifest dengan working directory yang tepat. Jangan unzip langsung menimpa production.

## 5. Cara memilih prosedur pemulihan

| Gejala | Pilihan |
|---|---|
| Respons melambat setelah threshold berubah | [Governor rollback](../runbooks/io-governor-rollback.md) setelah baseline match; ukur respons user |
| Menu MSLM hilang setelah metadata change | Review backup info.xml dan dependency, scoped metadata rollback, browser QA |
| Extension monitoring bermasalah | Rollback source sesuai release dan dependency; jangan ubah indeks SQLite tanpa prosedur recovery |
| Legacy Audit Log kosong/locked | HOLD; jaga DB/journal, trial native recovery pada copy, integritas, approval |
| Guard bermasalah | Scope/permission review, coordinated rollback hanya setelah kontrol pengganti siap; jangan membuka queued sync delete |
| File pengguna hilang | Native Deleted files / Versions bila tersedia; bulk melalui [runbook trashbin](../runbooks/nextcloud-trashbin-recovery.md) |
| VM/storage gagal atau data tidak tersedia pada trash | Backup independen dan restore terisolasi; bukan file rollback program |

### Rollback Guard / ACL

Backup source, configuration dan permission export harus cocok dengan versi yang akan dipulihkan. Guard V1 saat ini melindungi anggota; mengembalikan ACL/permission lama perlu review karena beberapa pola ACL juga memengaruhi rename. Jangan menonaktifkan Guard global dengan pending sync deletes. Uji disposable fixture, authorized/unauthorized role, content integrity dan native restore. Tidak ada prosedur generik yang aman untuk semua perubahan ACL.

### Legacy SQLite index

File DB dengan hot rollback journal harus diperlakukan sebagai satu scope pemulihan; salinan mentah saat writer aktif belum tentu konsisten. Periksa [status timer aktual](../runbooks/office/README.md#status-indexer-dan-governor) dan pastikan HOLD yang disetujui serta writer benar-benar berhenti sebelum recovery. Jaga bukti, jangan membuka indeks immutable, menghapus journal, membuat ulang DB atau menyalin DB/journal acak. Lakukan recovery native pada copy setelah quiescence dan backup yang memadai, cek integritas, review before live recovery. Indeks legacy bukan database utama Nextcloud.

## 6. Backup data/VM independen

G6/G7 masih OPEN. Sebelum menyatakan backup siap:

- Inventaris aplikasi Nextcloud Snap, data storage (termasuk group folders dan external storage yang relevan), database konsisten, config, custom apps, material key/secret yang diperlukan, serta konfigurasi host terkait. Jangan menyimpan secret di Git.
- Pilih destination fisik/failure domain independen dengan kapasitas cukup dan akses terbatas. PBS, NAS atau media lain perlu desain sesuai kondisi; jangan menganggap sudah tersedia.
- Tentukan RPO (maksimum kehilangan data yang diterima) dan RTO (target waktu pemulihan) dengan pemilik bisnis; keduanya belum disepakati.
- Gunakan mekanisme backup yang didukung dan konsisten untuk versi Snap/Proxmox yang terpasang. Guest Agent bukan bukti application consistency.
- Backup terjadwal harus diperiksa exit result, ukuran, timestamp, integritas, retention, ruang dan delivery alert. Simpan arsip lama sampai pengganti terverifikasi.
- Uji restore ke VM/network terisolasi, hindari benturan hostname/IP dan sync otomatis. Verifikasi login, permission, sampel file/Group Folder, DB, custom apps, audit, restore/versions, scheduler dan konfigurasi Guard.
- Ukur durasi, data gap dan kemampuan rollback. Baru nyatakan G6/G7 sesuai acceptance aktual.

### Pemeriksaan arsip Proxmox (read-only)

Gunakan storage ID yang sudah diverifikasi pada host:
```bash
pvesm status
pvesm list "$STORAGE_ID" --content backup
```
Jangan memulai backup/restore besar hanya untuk mengecek keberadaan arsip. Lihat [runbook Proxmox](../runbooks/nextcloud-proxmox-recovery.md#5-backup-safety) untuk mitigasi job lama.

## 7. Register backup internal (template)

Simpan register yang berisi path sebenarnya di penyimpanan privat, bukan repo publik. Satu baris per artefak:

| ID | Host/scope | Versi | Waktu | Jenis | Lokasi privat | SHA/manifest | Restore test | Status | Owner |
|---|---|---|---|---|---|---|---|---|---|
| contoh-ID | guest/host/app | release | ISO/WIB | config/release/data/evidence | referensi privat | fingerprint | tanggal/hasil | VERIFIED/UNVERIFIED/OPEN | role |

Simpan juga dependency, expiry/retention, encryption/key recovery reference, kapasitas dan langkah rollback. Jangan menaruh password/token di register plaintext. Simpan set backup yang diperlukan pada failure domain terpisah. Review backup yang sudah tidak relevan hanya setelah data retention/incident hold dipenuhi; dokumen ini tidak memberi izin menghapus backup.

## 8. Status akhir

File backup konfigurasi beberapa deployment sudah tercatat; keberadaan aktual semua artefak belum diperiksa live. Rollback Governor diminta, belum ada output eksekusi. Backup independen dan disaster recovery belum terbukti. Jangan mengulang backup/restore atau membuat perubahan produksi dari dokumentasi ini tanpa preflight.
