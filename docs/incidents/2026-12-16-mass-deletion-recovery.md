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

## Checkpoint V20.1 — verifikasi setelah restore

Status pemulihan akun terdampak pertama: 296 kandidat awal, 296 operasi success, 0 entri personal trashbin tanggal insiden dan 0 kandidat pada dry-run sesudah restore. Activity restore meningkat 148 → 444 (delta 296), konsisten dengan jumlah operasi; record terkait akun lain juga dapat mencerminkan pemulihan yang sama. Satu baris cocok dengan pencarian kata error generik; isi baris belum diperiksa. Exit code akhir V20 belum diberikan secara eksplisit, tetapi laporan post-restore tersedia. Akun kedua masih memiliki 1.643 entri, sesuai dry-run; belum dipulihkan karena perlu rekonsiliasi salinan shared dan pemilik asli. Seluruh objek dan delapan akun terdampak belum lulus verifikasi integritas. Guard aktif, HTTP 200 / 47,308 ms, failed units 0, filesystem guest 64% terpakai, I/O PSI full avg10 3,80%, avg60 14,23%, avg300 27,13%. Thin pool host belum diverifikasi. Jangan ulang restore akun pertama; lanjutkan rekonsiliasi kandidat tersisa dan validasi tujuan. Tidak ada klaim 100% recovery keseluruhan.

## Checkpoint V20.2 — confirmed restore exit status and reconciliation blocker

The operator provided final V20 exit codes: restore 0, verification 0, second-account preview 0. The official restore summary reports 296 out of 296 files successfully restored. The generic error-match review returned zero unresolved warning lines. First-account recovery within the inspected scope is complete; full integrity and other-account recovery remain open. The next reconciliation stopped at a read-only Activity SELECT after the client reached its 60-second timeout. No additional restore occurred in V20.2; filecache and storage metadata reconciliation were not reached. A subsequent guest sample showed I/O PSI full avg10 45.12%, avg60 61.83%, avg300 44.43%. The storage stall is significant; exact workload attribution and query plan are unverified. Do not retry the expensive query or increase timeout blindly. Reuse existing affected-account reports and perform root trashbin inventory before selective recovery. Existing second-account count 1,643 remains the last verified inventory. Preserve logs, avoid parallel restore and keep Guard enabled.
