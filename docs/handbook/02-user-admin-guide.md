# 02 — Panduan penggunaan dan pengelolaan berdasarkan peran

**Baseline V27.6 · 17 Desember 2026**

[Navigasi utama](../../README.md) · [Inventaris](01-system-overview.md) · [SOP](03-operations-sop.md)

## 1. Prinsip akses

Role bisnis tidak otomatis memberi hak teknis. Nextcloud memeriksa permission folder, grup, share dan kebijakan aplikasi. Manager tidak otomatis mempunyai akses ke seluruh file atau data pribadi karyawan. Super Admin dalam panduan ini berarti administrator berwenang penuh, bukan nama role teknis baru yang telah dibuktikan. Menu dapat berbeda menurut bahasa, versi dan hak akses.

| Fungsi | Anggota | Manager | Admin/Super Admin |
|---|---|---|---|
| Files, upload, edit, share | Sesuai izin | Sesuai izin | Sesuai izin |
| Delete file aktif | Diblokir Guard untuk anggota terlindungi | Bergantung izin dan membership Guard | Bergantung izin dan kebijakan |
| Deleted files / restore | Milik sendiri/yang diizinkan | Sesuai izin | Sesuai izin; recovery khusus lewat operator |
| Monitoring Anggota | Jangan diberikan akses audit global | Delegasi belum diterima penuh | Activity UI admin PASS |
| Storage Manager | Bukan dashboard anggota | Denied secara default hingga delegasi teruji | Read-only dashboard |
| Ubah quota/grup/folder | Tidak | Hanya kewenangan native yang telah disetujui | Ya, sesuai change control |
| Kebijakan Guard, I/O, backup | Tidak | Eskalasi | Operator berizin |
| Approval/notification otomatis | Belum tersedia | Belum tersedia | Belum tersedia |

## 2. Anggota: pekerjaan sehari-hari

### 2.1 Simpan dan kelola dokumen

1. Login melalui portal Nextcloud resmi perusahaan; gunakan kredensial pribadi dan MFA jika ditetapkan.
2. Buka Files, pilih penyimpanan pribadi atau folder bersama sesuai tugas.
3. Gunakan tombol upload untuk dokumen/foto/PDF; pastikan upload selesai dan file bisa dibuka. Jangan mengandalkan nama file yang terlihat sebelum sync selesai.
4. Buat folder, rename atau edit sesuai izin. Gunakan Share hanya untuk penerima yang berwenang. Untuk data bersama, cek lokasi sebelum memindahkan file agar tidak memutus akses tim.
5. Jika edit melalui aplikasi Office, simpan lalu buka kembali untuk memastikan perubahan tersimpan. Hubungi Admin jika ada konflik atau timeout.

Fungsi Delete saat ini dibatasi oleh Guard V1 untuk anggota terlindungi. HTTP 403 saat delete pada scope terlindungi adalah perilaku kebijakan yang diharapkan, bukan otomatis kerusakan Nextcloud. Jangan mencoba melewati pembatasan dengan rename/move, memutus akun atau menghapus cache.

### 2.2 Desktop Sync dan Virtual Files

Desktop client menyelaraskan perubahan folder lokal dengan server. Tombol Delete pada folder sync dapat mengirim DELETE ke server dan memicu perubahan pada perangkat lain. Guard dapat menolak permintaan tersebut; client mungkin menunjukkan error/retry. Untuk menghemat ruang disk PC, gunakan fitur **Free up local space / virtual files** jika tersedia dan telah dipastikan sesuai versi client, bukan Delete. Unlink akun atau selective sync perlu mengikuti prosedur IT; jangan menghapus folder sinkronisasi secara rekursif untuk mengatasi konflik.

Jika terjadi mass delete atau sync error berulang, hentikan/pause sync pada client terkait dengan arahan Admin, simpan pesan error dan waktu kejadian, jangan mengulangi operasi yang sama.

### 2.3 Restore Deleted files

1. Buka Files → Deleted files.
2. Cari dokumen menurut nama/waktu/lokasi asal, pastikan milik Anda atau termasuk akses yang sah.
3. Pilih Restore. Jangan menggunakan Empty trash atau mencoba delete permanen.
4. Buka lokasi tujuan; periksa nama file, isi, izin dan sync.
5. Jika file tidak ditemukan, jangan menyimpulkan hilang permanen; laporkan ke Admin untuk pemeriksaan share, retensi dan backup.

QA native personal dan group folder lulus pada fixture terisolasi (V27.5.2–V27.6). Ketersediaan entri tergantung backend, hak akses dan expiry; bukan jaminan semua file yang dihapus di masa lampau masih dapat dipulihkan. Anggota terlindungi belum dapat menghapus file normal sampai Guard V2 diterima.

### 2.4 File Versions

Buka detail file dan tab Versions jika tersedia, pilih versi yang benar berdasarkan waktu, preview/download bila tersedia sebelum restore. Pemulihan versi dapat mengganti konten file aktif: koordinasikan dengan kolaborator. Versi lama mengikuti native expiration dan tidak menggantikan backup.

## 3. Manager: pengawasan unit kerja

- Awasi data dan folder sesuai izin native. Koordinasikan penyimpanan, quota dan kebijakan share dengan Admin.
- Untuk insiden: kumpulkan waktu WIB, aktivitas, scope folder/akun dan efek bisnis; kirim melalui kanal privat, jangan posting raw log atau dokumen ke GitHub publik.
- Monitoring Anggota memiliki Activity, Audit Log dan Security Requests, tetapi akses Manager ke data lintas pengguna/export belum lulus negative RBAC dan scope test. Jangan memberikan akses global atau mengandalkan UI admin sebagai bukti.
- Storage Manager read-only; delegasi Manager harus eksplisit dan diuji, belum dibuka untuk Manager tanpa delegasi. Jangan mengisi mapping delegasi hanya agar menu muncul.
- Review permintaan archive/delete/quota masih dilakukan dengan prosedur internal; workflow otomatis masih rancangan.

## 4. Admin/Super Admin: pengelolaan Nextcloud

### 4.1 User dan grup

Pada menu administrasi Users, cari akun yang berwenang; periksa status enabled, membership, quota, role, dan kebutuhan pekerjaan sebelum mengubah. Onboarding: buat akun, tambahkan hanya grup diperlukan, verifikasi login dan folder yang benar. Offboarding: nonaktifkan akses setelah koordinasi, pertahankan data sesuai kebijakan; jangan langsung menghapus akun atau trash. Pastikan kepemilikan/share dan data pemulihan telah direkonsiliasi.

### 4.2 Team folders / Group Folders

Buka Administration settings → Team folders (nama menu dapat berbeda). Periksa grup yang terhubung, quota dan hak akses seperti write/delete/share serta Advanced Permissions. Catat baseline sebelum perubahan. Uji user berwenang dan user di luar scope menggunakan file disposable. Jangan menonaktifkan Guard V1 untuk mengatasi masalah izin: ACL lama dan Guard merupakan mekanisme berbeda dan perubahan global dapat membuka queued sync deletes.

### 4.3 Monitoring Anggota

Buka Monitoring Anggota pada navigasi jika akun berwenang. Pilih sumber yang sesuai:

| Pertanyaan | Sumber | Cara membaca |
|---|---|---|
| Siapa memicu aktivitas file? | Activity | Filter actor dan rentang waktu |
| Siapa terdampak? | Activity | Filter affected user; bukan actor |
| Percobaan delete/move dan marker Guard? | Security Requests | Kelompok request; periksa coverage dan freshness |
| Riwayat audit lama? | Audit Log | Indeks bisa tertinggal setelah timeout. Jangan gunakan angka nol sebagai bukti aman |
| Export laporan? | Fitur export yang diizinkan | Verifikasi scope, pagination, interval; jangan ekspor ke kanal publik |

Contoh investigasi: tentukan waktu dan affected user, cari actor terkait, bandingkan request marker dengan hasil HTTP serta keadaan objek/trash, lalu simpan bukti privat. Jangan menyimpulkan jumlah file dari jumlah request atau Activity records.

### 4.4 Storage Manager

Login sebagai administrator berwenang; pilih Storage Manager pada menu Nextcloud. Dashboard read-only. Periksa sample time, status, coverage user, guest usage, host pool dan ringkasan Shadow jika tampil. Jika host panel kosong, cek transport/snapshot dan browser rendering melalui operator. Snapshot UNKNOWN, UNLIMITED dan stale bukan keadaan yang sama; versi saat ini masih dapat mencampur UNKNOWN/UNLIMITED. Tidak tersedia tombol eksekusi archive, purge atau perubahan quota otomatis yang telah diterima produksi.

Prioritaskan kapasitas fisik host (seluruh VM) dan guest secara terpisah. Bila melewati threshold, eskalasi ke operator; jangan menyuruh anggota melakukan penghapusan massal untuk mengurangi storage.

### 4.5 Restore administrasi

Pemulihan file yang user tidak dapat akses harus mengikuti otorisasi dan scope yang sah. Untuk bulk recovery, gunakan [runbook resmi internal](../runbooks/nextcloud-trashbin-recovery.md): inventaris, dry-run, cek konflik/share, restore terbatas, verifikasi isi dan post-restore. Jangan memindahkan file dari direktori data mentah atau memodifikasi filecache. Jangan membersihkan trash insiden untuk mengejar kapasitas.

## 5. Pelaporan masalah

| Gejala | Tindakan awal |
|---|---|
| Delete ditolak | Cek membership/permission dan Guard, bukan disable Guard |
| File hilang | Pause sync client terkait, simpan waktu, cek Deleted files/Versions dan laporan Admin |
| Upload/download lambat | Catat ukuran, durasi, client dan jalur akses; operator cek PSI, storage dan jaringan |
| Office gagal dibuka atau simpan belum pasti | Pertahankan tab berisi pekerjaan, jangan ulangi simpan. Laporkan jam WIB, tahap dan kode error. IT mengikuti [runbook Office per PC](../runbooks/office/README.md). |
| Edit/PDF/foto tidak tampil | Catat client, versi, error; uji file disposable, jangan ubah konfigurasi global |
| Monitoring kosong | Cek waktu pembaruan, timeout indexer dan collector terpisah |
| Storage Manager tidak tampil | Cek role, navigation dan akses; jangan membuka delegasi sebelum RBAC PASS |
| Notifikasi tidak muncul | Belum ada delivery otomatis teruji; cek journal/dashboard dan laporkan manual |

Data operasional (nama akun, file, log, alamat privat) disimpan melalui kanal internal terbatas. Panduan ini tidak memberi akses baru atau mengubah kebijakan produksi.
