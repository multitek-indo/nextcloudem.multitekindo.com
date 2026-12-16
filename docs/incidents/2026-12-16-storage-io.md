# Incident report — 16 Desember 2026

Status pada checkpoint 17:33 WIB: **operasional, tren pemulihan; stabilitas dan disaster recovery belum lulus verifikasi**.

## Ringkasan

Console VM Nextcloud sempat tidak responsif dan muncul pesan kegagalan service sinkronisasi NCITMS. Investigasi berlapis dari guest hingga hypervisor menunjukkan tekanan storage, bukan saturasi CPU sebagai penyebab dominan pada sampel. Workload WebDAV, pemulihan Deleted Files, sinkronisasi client dan backup lokal yang berjalan bersamaan merupakan kontributor yang masuk akal dan terobservasi. Hubungan kausal masing-masing belum diuji dengan workload terkontrol.

Tidak ada bukti yang cukup untuk menyatakan serangan, pencurian data atau kegagalan fisik HDD. Pemeriksaan SMART yang tersedia melaporkan OK; status RAID/redundansi lengkap belum terverifikasi.

## Kronologi (WIB)

| Tahap | Bukti dan tindakan | Hasil |
|---|---|---|
| V1 | Console/guest berhasil diakses; service Nextcloud dan timer NCITMS diperiksa. | Service utama berjalan, hasil sync berhasil, oneshot inactive setelah selesai merupakan perilaku normal. |
| V2 | Audit CPU, RAM, swap, PSI, iostat, status.php. | Guest I/O PSI full avg10 17,40%; latensi tulis virtual disk mencapai 229,87 ms dalam sampel. CPU/RAM guest tidak dominan pada saat itu. |
| V3 | Audit hypervisor, virtual disk, thin pool, proses KVM, controller. | Storage bersama teridentifikasi sebagai bottleneck; ruang cadangan RAM host terbatas. |
| V4 | Pemeriksaan perangkat fisik dan workload PHP-FPM/MySQL; log NCITMS. | SMART OK pada disk yang terdeteksi; request Forms gagal sekitar 30 detik dan sync berikutnya sukses. Penyebab timeout belum terbukti. |
| V5 | Uji runtime interval NCITMS 30 → 120 detik, tanpa restart Nextcloud. | Timer aktif, hasil sync sukses; tekanan storage tidak membaik pada sampel pendek. Latensi tulis virtual disk sempat mencapai 4,35 s. |
| V6 | Mapping Snap loop, status refresh, PHP worker, proses D-state, konfigurasi cache. | Tidak ada Snap change aktif; APCu dan Redis sudah dikonfigurasi; preview dibatasi 1024×1024; I/O PSI guest tinggi. |
| V7 | Klasifikasi access log dengan agregasi dan tanpa identitas client. | 98,53% request pada sampel adalah WebDAV; log PHP menunjukkan batas worker pernah tercapai. Tidak ada bukti pencurian dari HTTP 207. |
| V8 | Inspeksi startup PHP-FPM dan agregasi User-Agent/response size. | Pool ondemand, batas otomatis dihitung dari total RAM. Traffic konsisten dengan Nextcloud client; operator mengonfirmasi adanya restore dan backup bersamaan. |
| V9 | Audit backup dan perbaikan QEMU Guest Agent. | Backup manual lokal dihentikan; agent terinstal, service aktif dan host ping/guest exec berhasil. Log menunjukkan backup terjadwal berulang gagal dengan Broken pipe. |
| V10 | Simpan konfigurasi job dan storage; nonaktifkan hanya job backup gagal; verifikasi VM dan arsip lama. | PASS: enabled=0; VM production tetap running dan arsip lama tetap tersedia. |
| V11 | Health check host dan guest melalui QEMU Guest Agent. | HTTP 200, TTFB 33,704 ms, PHP-FPM 9 proses, NCITMS exit 0. Tekanan disk masih tinggi. |
| V12 | Sampling iostat 60 detik dan lima request lokal status.php. | 5/5 HTTP 200; TTFB rata-rata 33,93 ms. HDD masih sekitar 90% sibuk dalam sampel. |
| V13 | Atribusi I/O proses KVM dan sampling host. | Nextcloud dominan; VM lain juga berkontribusi pada write. Guest exec mengembalikan PID akibat timeout; output guest V13 belum diambil, bukan bukti agent gagal. Host tidak aktif swapping selama sampel interval. |
| 17:33 | Monitor ringan host setiap 10 detik. | Host load 1 menit 2,17; I/O PSI full avg10 9,30%, avg60 11,37%, avg300 17,41%. Tren membaik, belum normal sepenuhnya. |

## Bukti kuantitatif

| Metrik | V6 | V11 | V12 |
|---|---:|---:|---:|
| Guest load average 1 menit | 15,39 | 3,64 | 2,85 |
| Guest I/O PSI full avg10 (%) | 63,12 | 34,76 | 30,85 |
| PHP-FPM process count (termasuk master jika terhitung) | 34 | 9 | 7 |
| TTFB lokal status.php (ms) | 151,143 | 33,704 | 33,93 (rata-rata 5 request) |

| Host I/O PSI full avg10 | Nilai |
|---|---:|
| V11 | 29,87% |
| V12 awal | 35,52% |
| V12 akhir | 25,59% |
| V13 | 13,03% |
| 17:33 WIB | 9,30% |

Pengurangan relatif dari V12 awal ke 17:33 adalah 73,82%. Ini bukan benchmark workload identik dan tidak membuktikan peningkatan permanen. Endpoint status.php menguji respons aplikasi dasar, bukan performa WebDAV end-to-end. V13 mengukur I/O proses, bukan seluruh transaksi perangkat fisik.

## Perubahan yang benar-benar dilakukan

1. Runtime systemd drop-in timer NCITMS: interval setelah service inactive diubah menjadi 120 detik; konfigurasi asli tetap utuh. Perubahan hilang pada reboot.
2. Task backup lokal manual dihentikan dengan kontrol task Proxmox, bukan power stop VM.
3. Paket qemu-guest-agent diinstal, service dijalankan, ping/get-osinfo/guest exec berhasil. Tidak ada reboot.
4. Konfigurasi backup disalin ke direktori root-only lokal, lalu satu job backup gagal dinonaktifkan. Tidak ada penghapusan arsip atau perubahan scheduler global.
5. Monitoring host/guest dan analisis log secara read-only.

Tidak dilakukan tuning PHP-FPM/MySQL/Redis, perubahan CPU/RAM, upgrade massal, fstrim, swapoff, atau reboot. Tidak ada bukti bahwa restore pengguna sudah selesai.

## Analisis backup

Backup snapshot sebelumnya melewati filesystem freeze karena Guest Agent belum tersedia. Setelah instalasi, kemampuan komunikasi agent terbukti; proses backup dengan freeze/thaw belum diuji. Agent tidak menjamin konsistensi aplikasi.

Log backup terjadwal memperlihatkan Broken pipe pada pipeline VMA/ZSTD. Kapasitas target lokal yang tidak memadai merupakan hipotesis terkuat, tetapi tidak ditemukan pesan ENOSPC eksplisit pada log yang diperiksa. Backup manual terakhir dihentikan operator (interrupted by signal), bukan kegagalan yang identik.

Job lama tetap disabled sebagai mitigasi sementara. Jangan mengaktifkan ulang tanpa target yang layak dan hasil preflight. Keberhasilan backup baru dan restore test merupakan gate terbuka.

## Evidence dan batas publikasi

Sumber: output terminal operator selama investigasi V1–V13, termasuk hasil audit 16 Desember 2026 serta monitor 17:33 WIB. Raw output, identitas host/akun, detail lokasi backup dan ID job tidak dipublikasikan. Data ini adalah checkpoint historis, bukan monitoring real-time. Dokumentasi tidak menjalankan tindakan apa pun pada server.
