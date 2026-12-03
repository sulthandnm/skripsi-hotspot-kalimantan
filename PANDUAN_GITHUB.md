# Panduan GitHub dan Google Colab untuk skripsi

Paket ini belum diunggah. Anda sendiri yang memilih akun, repositori, akses, dan melakukan publikasi. Mulai dengan repositori **privat** karena URL produk historis DMI/Niño3.4 dan atribusi produk MODIS yang tepat masih perlu dilengkapi. Privat bukan pengganti kewajiban menghormati ketentuan data.

## 1. Kenali istilah yang akan dipakai

| Istilah | Arti dalam pekerjaan ini |
|---|---|
| Repositori | Folder proyek di GitHub dengan riwayat perubahan |
| Branch | Jalur perubahan; gunakan `main` dahulu |
| Commit | Rekaman versi kode dengan ID SHA; bukan sekadar nama berkas |
| Clone/fetch | Mengambil kode dan strukturnya dari repositori ke komputer Colab |
| Raw URL | Alamat isi satu berkas tanpa halaman tampilan GitHub |
| Release/tag | Versi terbitan yang dapat memiliki lampiran ZIP data |
| Runtime/kernel | Mesin sementara/proses Python yang menjalankan sel |
| Token | Kredensial akses GitHub; perlakukan seperti kata sandi |
| Checksum SHA-256 | Sidik berkas untuk mendeteksi perubahan; bukan bukti ilmiah bahwa data benar |

Membuka notebook dari GitHub **hanya membuka notebook**. Sel persiapan masih perlu mengambil kode pendukung dan data. Kita menggunakan Git untuk kode yang saling terkait dan GitHub Releases untuk satu paket data. Unduhan raw cocok untuk satu CSV kecil, tetapi bukan alur utama paket ini.

## 2. Periksa data sebelum mengunggah

Lihat `DATA_SOURCES.md` dan `audit_sumber.json`. Paket data berisi empat berkas prapemrosesan yang benar-benar dipakai notebook: CHIRPS bulanan, titik hotspot bersih, DMI bulanan, dan Niño3.4 bulanan. Metadata/kolom serta ukuran/checksum diperiksa; tidak ada kolom identitas orang pada tabel yang diperiksa. Itu bukan audit seluruh folder skripsi.

Berkas CHIRPS sekitar 29,8 MiB, melampaui batas unggah browser ke folder repositori, yaitu **25 MiB per berkas**. Git biasa menolak berkas lebih besar dari **100 MiB**, sementara aset Release harus kurang dari **2 GiB per berkas**. Karena ingin menggunakan antarmuka web, paket dataset ditempatkan sebagai aset Release, bukan commit dataset berulang. [Batas resmi GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).

Batas aset Release merujuk pada [About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases). Tidak perlu Git LFS pada rancangan ini. LFS menyimpan pointer dalam Git; keberadaan pointer saja bukan keberadaan data. Notebook menolak pointer LFS agar tidak dibaca sebagai CSV/NetCDF. [Dokumentasi LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage).

Unggah **isi folder `repo_siap_upload` saja** ke bagian Code. Jangan unggah `.venv`, `.env`, token, konfigurasi CDS/NASA pribadi, proposal lengkap, data tambahan yang belum ditinjau, model besar, dan keluaran eksekusi. `.gitignore` membantu Git, tetapi jangan mengandalkannya sebagai penyaring berkas yang Anda seret ke browser. Notebook siap unggah sudah dibersihkan dari outputs dan NIM/nama lengkap pada bagian pembuka.

## 3. Buat akun dan repositori

1. Buka https://github.com/, pilih **Sign up**, isi email, buat akun, verifikasi email. Jika sudah punya, cukup **Sign in**.
2. Pilih **New repository** dari menu tambah (+) atau halaman repositori akun.
3. Pilih Owner akun Anda; isi Repository name, misalnya `skripsi-hotspot-kalimantan`.
4. Pilih **Private** dahulu. Public berarti kode dan aset Release dapat dilihat semua orang. Ubah ke publik hanya setelah memeriksa hak berbagi dan atribusi data.
5. Centang pembuatan README agar branch `main` tersedia, lalu **Create repository**. Jangan memberi lisensi terbuka pada seluruh paket data tanpa dasar; atribusi dataset tercatat terpisah.

[Panduan resmi membuat repositori](https://docs.github.com/en/repositories/creating-and-managing-repositories/quickstart-for-repositories).

## 4. Unggah kode dan manifest melalui browser

1. Ekstrak `Paket_Kode_Colab_GitHub.zip` di komputer. Buka folder `repo_siap_upload` hasil ekstraksi.
2. Pada halaman Code repositori, pilih branch `main`, lalu **Add file → Upload files**.
3. Seret **isi** folder tersebut (README, requirements, config, folder notebooks, src, data, dan berkas lainnya). Jangan menyeret folder pembungkus sehingga semua berkas masuk satu tingkat terlalu dalam.
4. Pastikan `.gitignore` ikut terbawa; jika tidak, gunakan **Add file → Create new file**, beri nama `.gitignore`, salin isinya dari paket.
5. Tulis pesan commit, misalnya `Tambahkan panduan Colab dan manifest data v1`. Pilih commit langsung ke `main`, lalu **Commit changes**.
6. Periksa bahwa `notebooks/panduan_skripsi_colab.ipynb`, `src/metode_belajar.py`, `src/visualisasi_preprocessing.py`, `config.json`, dan `data/manifest.json` ada pada lokasi yang benar. Jangan unggah ZIP kode sebagai satu file jika ingin membuka notebook di dalamnya.
7. Salin alamat halaman repositori, misalnya `https://github.com/NAMA_AKUN/skripsi-hotspot-kalimantan`. PEMILIK adalah `NAMA_AKUN`, REPOSITORI adalah `skripsi-hotspot-kalimantan`.

[Panduan resmi unggah berkas](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository).

## 5. Unggah paket data sebagai Release

1. Dari repositori, buka **Releases → Draft a new release** (atau **Create a new release**).
2. Buat tag **`data-v1`**, pilih Target `main`, beri judul `Data prapemrosesan untuk latihan v1`.
3. Salin ringkasan/atribusi dari `DATA_SOURCES.md` ke catatan Release, termasuk keterbatasan provenance.
4. Lampirkan **`data_preprocessing_v1.zip`** sebagai aset biner. Jangan mengekstraknya ke folder Code. Dua berkas ZIP kode/data memiliki kegunaan berbeda.
5. Setelah memastikan akses repositori dan isi data, klik **Publish release**. Pada repo privat, Release tetap mengikuti akses repo; publish di sini tidak mengubah repo menjadi publik. Draf belum terbit tidak dipakai alur notebook ini.
6. Pastikan tab Assets memuat nama ZIP tepat dan ukuran yang masuk akal. ZIP source code otomatis dari GitHub bukan dataset ini.

[Panduan resmi Release](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).

## 6. Buka notebook di Colab

1. Buka https://colab.research.google.com/ dan masuk akun Google.
2. Pilih **File → Open notebook → GitHub**, masukkan URL repo, pilih `main`, buka `notebooks/panduan_skripsi_colab.ipynb`.
3. Untuk repo privat, aktifkan **Include Private Repos** dan ikuti otorisasi GitHub jika ditampilkan. Ini berbeda dari token yang dipakai mesin Colab untuk mengunduh data.
4. Alternatif: **File → Upload notebook**, pilih notebook dari paket; konfigurasi repo tetap harus diisi.
5. Pada **Runtime → Change runtime type**, pilih Python 3 dan CPU. Pilih Runtime Version yang menggunakan **Python 3.12** (dokumentasi yang diperiksa 2 Desember 2026 mencantumkan `2026.07`). Ketersediaan versi lama terbatas; sel awal memeriksa versi aktual. GPU belum diperlukan untuk latihan 3×4 sel.

Tautan berikut adalah **template belum aktif**, ganti kedua placeholder setelah repo ada:

```text
https://colab.research.google.com/github/PEMILIK/REPOSITORI/blob/main/notebooks/panduan_skripsi_colab.ipynb
```

Untuk badge di README, gunakan alamat tersebut sebagai target gambar `https://colab.research.google.com/assets/colab-badge.svg`. Sel konfigurasi juga mencetak tautan yang dapat diklik setelah nama repo diisi. [Contoh resmi Colab–GitHub](https://github.com/googlecolab/colabtools/blob/main/notebooks/colab-github-demo.ipynb), [versi runtime](https://research.google.com/colaboratory/runtime-version-faq.html).

## 7. Akses privat dengan Colab Secrets

Jika repo publik, set `REPO_PRIVAT=False`; token tidak dibutuhkan untuk pembacaan biasa.

Jika privat, buat **fine-grained personal access token** di GitHub: foto profil → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token. Pilih resource owner akun Anda, tanggal kedaluwarsa pendek yang memadai, **Only select repositories** → hanya repositori skripsi. Beri **Repository permissions → Contents: Read-only**; Metadata read mengikuti aturan GitHub. Token ini untuk mengambil data/kode, bukan push. Organisasi bisa memerlukan persetujuan tambahan. [Petunjuk resmi token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens).

Di Colab, buka panel **Secrets** (ikon kunci), tambah nama **`GITHUB_TOKEN`**, tempel nilai token di panel tersebut, aktifkan **Notebook access**. Set `REPO_PRIVAT=True`. Kode membaca `userdata.get('GITHUB_TOKEN')`; jangan mencetak hasilnya. Jangan masukkan token ke URL, Markdown, sel kode, config, chat, atau pesan commit. Bila token terlanjur terpapar, revoke di GitHub dan buat yang baru. Helper memakai token hanya selama fetch/API dan tidak menyimpannya di `.git/config` atau hasil eksperimen. [Implementasi resmi Colab Secrets](https://github.com/googlecolab/colabtools/blob/main/google/colab/userdata.py).

## 8. Isi konfigurasi dan jalankan sel berurutan

Isi `PEMILIK`, `REPOSITORI`, `ACUAN_KODE='main'`, `TAG_DATA='data-v1'`, dan `REPO_PRIVAT`. Biarkan nama aset mengikuti manifest. Parameter penelitian disatukan di dictionary `PENELITIAN`; tetap gunakan periode/split yang ada untuk praktikum ini karena beberapa pemeriksaan sengaja mengharapkan 300 bulan. `UJI_SINGKAT=True` tetap latihan sintetis, bukan pelatihan penuh aktual.

Sel mengambil kode pada commit tertentu, memasang versi pustaka, mengambil aset Release, memverifikasi hash, lalu menampilkan ringkasan. Jika pustaka berubah, **Restart session** dan jalankan ulang dari awal; tidak perlu mengunggah ulang. Peringatan dependensi paket bawaan Colab harus dibaca; notebook ini tidak memakai JAX atau PyTorch. Bila impor gagal, gunakan runtime Python 3.12 yang bersih dan pasang requirements lagi, bukan mengganti angka versi sembarangan.

`ACUAN_KODE` dapat diganti dengan SHA commit **40 karakter** dari riwayat commit GitHub. Jalankan notebook yang dibuka dari commit yang sama agar sel notebook dan modul pendukung seversi. Periksa juga bila Anda mengedit notebook langsung di Colab: perubahan belum tersimpan bukan bagian dari SHA repo. Catat `CATATAN_PERUBAHAN_NOTEBOOK` dan simpan salinannya. Setiap eksekusi menyimpan SHA kode, hash ZIP, hash tiap dataset, ID Release/aset, konfigurasi, dan versi paket. ID hasil dibuat dari konfigurasi/commit dan RUN_ID agar eksperimen tidak bercampur.

**Latihan:** jelaskan perbedaan mengubah `main` dengan memilih SHA commit tetap. Mengapa tag data saja belum cukup tanpa checksum?

## 9. Simpan hasil dan notebook

`/content` bersifat sementara. Default `SIMPAN_DI_DRIVE=True` akan meminta pemasangan Drive **sebelum** pelatihan dan menyimpan hasil/checkpoint langsung di `MyDrive/Skripsi_Hasil_Colab/`. Jangan pindahkan data input ke Drive; data diambil dari GitHub tiap runtime baru. Menonaktifkan Drive membuat hasil hanya lokal Colab dan dapat hilang saat runtime dihapus.

Sel terakhir membuat ZIP hasil dan menyimpan daftar versi pustaka. Aktifkan `UNDUH_HASIL=True` untuk mengunduh ZIP ke komputer; selain itu ZIP tetap tersedia di folder hasil. Simpan salinan notebook melalui **File → Save a copy in Drive** atau **File → Download → Download .ipynb**.

Untuk menyimpan notebook ke GitHub: tinjau keluaran sel, hapus outputs sensitif, pilih **File → Save a copy in GitHub**, periksa repositori/branch/path `notebooks/panduan_skripsi_colab.ipynb`, isi pesan commit yang menjelaskan perubahan, dan konfirmasi. Otorisasi penyimpanan Colab terpisah dari token baca. Buka GitHub untuk memeriksa commit. Menyimpan notebook tidak otomatis menyimpan model `.keras`, grafik, CSV, ZIP hasil, atau dataset.

## 10. Memperbarui data dan mengulang percobaan

Jangan mengganti diam-diam aset `data-v1`. Buat paket `data_preprocessing_v2.zip`, hitung ukuran dan SHA256 tiap berkas serta ZIP, perbarui `data/manifest.json`, commit perubahan, buat Release/tag `data-v2`, lalu sesuaikan `TAG_DATA` dan ACUAN_KODE. `tools/siapkan_data.py` membantu membuat ZIP+manifest dari empat berkas tanpa mengunggah apa pun; jalankan pada folder kerja yang Anda kuasai. Jangan menyatakan data baru sebanding sebelum mengecek periode, satuan, kalender dan metode preprocessing. Penambahan bulan setelah 2025 memerlukan perubahan pemeriksaan serta rancangan split, bukan sekadar mengganti file.

Saat runtime terputus, hubungkan kembali, jalankan dari awal, gunakan konfigurasi/commit/RUN_ID yang sama untuk menemukan cache/backup di Drive. Training yang telah selesai akan dilatih ulang bila sel training dijalankan kembali; `BackupAndRestore` membantu training yang belum selesai. Gunakan RUN_ID baru untuk perubahan metode. Statistik transformasi tetap dipelajari dari data latih.

## 11. Kesalahan umum

| Gejala | Tindakan |
|---|---|
| Placeholder belum diganti | Isi nama akun dan repo, bukan URL panjang |
| Git gagal / HTTP 404 | Periksa repo, tag data, branch/SHA, dan akses privat |
| HTTP 401/403 | Periksa Secrets, izin repo, masa berlaku token, atau rate limit; jangan print token |
| SHA256 berbeda | Pasangan ZIP dan manifest salah/berubah; jangan melewati pemeriksaan |
| Pointer LFS / HTML | Unggah data biner asli sebagai aset Release |
| Python bukan 3.12 | Pilih runtime versi yang sesuai; jangan menghapus pemeriksaan tanpa uji |
| Instalasi meminta restart | Restart session lalu jalankan kembali dari awal |
| Data/model belum tersedia | Baca status aktual vs sintetis; jangan mengarang suhu atau hasil |

Keberhasilan upload bukan keberhasilan analisis. Sebelum bimbingan, Anda harus bisa menunjukkan sumber data, makna tiap sumbu tensor, pembagian waktu, alasan transformasi hanya memakai train, serta mengapa metrik sintetis tidak menjawab RQ penelitian nyata.
