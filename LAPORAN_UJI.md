# Laporan pengujian adaptasi Colab–GitHub

Tanggal: 2 Desember 2026. Lingkungan: **Windows CPU, Python 3.12.14**. Pengujian ini bukan sesi Google Colab.

## Pengujian notebook

- Notebook distribusi: 88 sel, 37 sel kode; keluaran dibersihkan untuk unggahan.
- Salinan uji dijalankan dari kernel baru secara berurutan: **0 error**.
- Dependensi dipasang pada lingkungan baru terpisah, pemeriksaan `pip check` lulus. Tidak menyalin .venv Windows ke Colab.
- Untuk uji notebook, sumber kode diganti fixture Git lokal dan respons HTTP Release disimulasikan. Fungsi unduh/ekstraksi/validasi tetap dijalankan dengan ZIP empat data aktual; tidak ada akses data Windows tersembunyi dari sel penelitian.
- Pembacaan NetCDF, CSV, kualitas data, deret waktu aktual, marginal/copula/tensor sintetis, M0 dan M1 masing-masing maksimal 3 epoch, satu seed, evaluasi dan simpan/muat model dijalankan.
- Model dan metrik tersebut merupakan **latihan sintetis**, bukan hasil penelitian Kalimantan.
- Struktur sumber: CHIRPS (300,348,924), int16 mm/month; 1.325.242 rekaman hotspot, tanpa nilai hilang pada kolom atau duplikasi baris penuh pada berkas bersih. DMI/Niño3.4 memiliki nilai kosong di seluruh arsip; irisan 2001–2025 diperiksa lengkap oleh notebook. Tidak ada imputasi otomatis nilai target.

## Pengujian pengambilan data dan akses

- Fetch kode **langsung melalui internet** dari repo publik resmi `googlecolab/open_in_colab` berhasil; commit `12eb9b705917c94d2dd23fb63b3d8c258f715cc0`; remote tersimpan tanpa kredensial.
- GitHub API publik repo tersebut merespons HTTP 200.
- Uji HTTP/autentikasi tiruan: 5 kelompok pemeriksaan lulus (token tidak pada argv/berkas, kesalahan HTTP, kegagalan koneksi, pembatasan host, penghapusan Authorization lintas host).
- Uji penolakan pointer LFS, HTML, berkas kosong, path keluar folder, serta checksum salah lulus.

## Batas pengujian dan langkah pengguna

**Belum diuji:** pemasangan pada Linux/Google Colab, fetch/Release dari repo Anda, token privat akun Anda, pemasangan Google Drive, dan unduhan browser. URL repo belum diberikan. Setelah membuat repo, isi konfigurasi 0A, jalankan 0B–0E dahulu dan periksa tabel empat checksum sebelum melanjutkan. Pilih runtime Python 3.12. Bila instalasi mengubah versi paket, restart session.

Suhu ERA5-Land, poligon final, penyelarasan grid administratif serta training penuh data penelitian belum tersedia pada alur ini. `UJI_SINGKAT=False` tetap memakai data sintetis.

Salinan uji dengan keluaran disimpan lokal di folder `pengujian_lokal`; tidak dimasukkan ke paket unggahan karena memuat lokasi komputer lokal. Notebook asli lama tidak ditimpa. Paket baru tidak memuat .venv, token, proposal atau data mentah tambahan.
