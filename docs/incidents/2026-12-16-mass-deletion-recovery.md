# Incident report — penghapusan massal dan pemulihan 16 Desember 2026

Checkpoint: restore V20 **sedang berjalan**. Belum ada hasil akhir exit code, inventaris setelah restore, atau rekonsiliasi seluruh data.

## Temuan V19–V19.1

- Filter pengguna pada Monitoring Anggota lama adalah filter pelaku, bukan akun terdampak. Nilai nol pada filter akun terdampak tidak membuktikan tidak terjadi penghapusan.
- Activity Database menunjukkan 4.178 record penghapusan oleh satu akun terhadap data akun lain. Rentang 11:22:19–13:23:11 WIB; puncak 225 record dalam satu menit. Query awal juga menemukan 148 record pemulihan.
- Investigasi V20 memperlihatkan delapan akun dengan record penghapusan terkait satu pelaku; hitungan antar-akun dapat tumpang tindih karena share. Jangan menjumlahkannya sebagai jumlah file unik.
- Arsip audit yang tersedia pada periode 13:20–13:25 WIB memuat 1.187 record DELETE dengan 29 request ID berbeda, dan User-Agent Nextcloud Desktop Windows. Ini mengidentifikasi client pada akhir insiden, bukan sumber seluruh kejadian atau niat orang yang mengoperasikan akun.
- Arsip sebelum 13:20 WIB belum ditemukan untuk periode insiden. Identitas komputer fisik, pemicu sinkronisasi dan kesengajaan belum terbukti.
- Dua akun utama termasuk dalam group yang dilindungi Guard v1.0.0. Insiden utama mendahului aktivasi Guard. Pengujian produksi sebelumnya berhasil pada jalur file/folder yang diuji; tidak membuktikan semua jalur aman.

## Monitoring

Ekstensi v2.0.0 terpasang, collector incremental aktif; Activity UI admin menampilkan 4.178 record dan indikator massal sesuai hasil query. Lihat [deployment monitoring](../operations/monitoring-v2-deployment.md).

## Restore V20

- Nextcloud 35.0.4, trashbin dan Guard aktif, maintenance false, tidak membutuhkan upgrade DB saat preflight.
- Inventaris awal dua akun utama: 296 entri (279 file, 17 folder) dan 1.643 entri (834 file, 809 folder). Ini entri root personal trashbin, bukan jumlah isi rekursif maupun seluruh group folder.
- Filesystem guest sebelum restore: 64% terpakai, sekitar 527 GiB tersedia menurut df. Kapasitas thin pool host belum diverifikasi kembali.
- Dry-run restore akun terdampak dan group folder yang dapat diaksesnya selesai tanpa exit error. Restore resmi Nextcloud dengan batas tanggal 16 Desember WIB kemudian berjalan.
- Cuplikan terminal berikutnya memperlihatkan banyak operasi berstatus success pada direktori tujuan yang dilaporkan Nextcloud. Belum ada ringkasan akhir, sehingga jumlah sukses total, kegagalan, konflik dan integritas data belum diketahui.
- Jangan menjalankan restore paralel, mengosongkan trashbin, atau mengubah Guard/permission selama recovery. Koordinasikan pause sync client yang berpotensi konflik. Jangan memulihkan semua salinan akun lain tanpa rekonsiliasi share.

## Acceptance gates

1. Tunggu proses V20 selesai di sisi operator; simpan exit code, log sukses/gagal dan hasil dry-run setelah restore.
2. Bandingkan inventaris sebelum/sesudah; periksa tujuan file dan konflik nama melalui metadata dan akses Nextcloud, bukan sekadar jumlah trashbin.
3. Rekonsiliasi personal trashbin akun lain serta shared/group storage; pulihkan hanya kandidat yang memang belum pulih. Hindari duplikasi dan overwrite.
4. Cocokkan record Activity dengan objek dan path yang dapat diverifikasi. Catat data yang tidak tersedia, termasuk kemungkinan trashbin expired atau kehilangan permanen. Trashbin kosong bukan bukti semua data pulih.
5. Uji akses file dan sinkronisasi terkendali sebelum resume seluruh client. Verifikasi host thin pool, PSI, HTTP dan failed units.
6. Backup eksternal serta restore test independen tetap gate terbuka.

Dokumen ini hanya checkpoint agregat. Identitas akun, file, raw audit, kredensial, alamat jaringan dan lokasi bukti privat tidak dipublikasikan.
