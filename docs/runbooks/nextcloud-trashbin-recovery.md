# Runbook — pemulihan Deleted Files melalui SSH

## Prinsip

Gunakan mekanisme resmi Nextcloud sesuai versi terpasang. Periksa help lokal `nextcloud.occ trashbin:restore --help` untuk opsi, scope, format tanggal dan dry-run. Jangan memindahkan data mentah dari files_trashbin atau memodifikasi filecache langsung. Jangan menonaktifkan Guard hanya karena restore berlangsung. Jangan melakukan purge trashbin.

## Sebelum restore

- Identifikasi interval WIB, akun terdampak dan storage asli. Query Activity berdasarkan actor dan affecteduser, inventaris trashbin per akun dan group storage. Catat bahwa jumlah record/objek/entri root berbeda.
- Koordinasikan pause client sync yang relevan; simpan log sebelum rotasi. Pastikan tidak ada restore lain atau backup besar berjalan.
- Periksa filesystem guest dan thin pool host; ruang guest bukan bukti kapasitas host.
- Gunakan dry-run dengan scope dan rentang terbatas. Simpan output dalam folder privat. Review target dan konflik, lalu restore berurutan hanya untuk data yang diperlukan. Jangan otomatis memulihkan semua salinan share pada banyak akun.

## Selama restore

Monitor dari sesi SSH terpisah. Gunakan log aktual dari laporan operator, jangan menebak path. Contoh read-only:

```bash
: "${LOG:?Set LOG ke path log restore aktual}"
grep -c ': success' "$LOG" || true
ps -eo pid,etimes,args | grep '[t]rashbin:restore' || true
cat /proc/pressure/io
df -h /
```

Jumlah baris success adalah indikator operasi, bukan jumlah file rekursif. Ukur selisih success dalam interval nyata untuk estimasi throughput. Jangan gunakan ctime log sebagai waktu mulai; ctime berubah saat metadata berubah. ETA hanya bermakna jika jumlah kandidat yang sebanding telah diketahui. Perhatikan ukuran folder, konflik, error dan workload.

## Setelah restore

- Simpan exit code, ringkasan sukses/gagal dan post-restore dry-run; inventaris kembali trashbin. Verifikasi file di tujuan yang dilaporkan melalui Nextcloud, termasuk izin dan file yang mungkin berganti nama/lokasi.
- Cocokkan objek dan path dengan riwayat Activity; sampel buka file dan cek integritas dengan referensi apabila tersedia. Jangan menyatakan 100% pulih hanya dari penurunan trashbin.
- Rekonsiliasi salinan owner/recipient dan storage bersama; restore kandidat yang belum ada hanya setelah konflik diperiksa.
- Verifikasi sync terkendali, Guard, collector, HTTP, failed units dan storage host/guest. Resume client setelah validasi.
- Bila data tidak ada lagi pada trashbin atau backup, catat gap; jangan mengarang hasil pemulihan. Backup eksternal dan restore test wajib menjadi pekerjaan terpisah.

Status V20 terakhir: restore masih berlangsung, cuplikan success tersedia, hasil akhir belum diterima.
