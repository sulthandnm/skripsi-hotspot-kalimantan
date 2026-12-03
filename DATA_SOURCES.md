# Sumber, atribusi dan batas penggunaan

Audit dilakukan 2 Desember 2026 pada empat berkas proyek; bukan audit seluruh komputer. Nilai tidak diubah oleh pengemasan. ZIP berukuran 48.482 MiB, checksum di data/manifest.json.

| Variabel | Berkas hasil prapemrosesan | MiB |
|---|---|---:|
| precipitation | CHIRPS (Precipitation Data) Monthly/chirps_bulanan_indonesia.nc | 29.845 |
| hotspot_points | Hotspot/hotspot_gabungan_bersih.csv.gz | 19.098 |
| dmi | IOD/iod_dmi_clean_monthly.csv | 0.045 |
| nino34 | NINO3.4/nino34_clean_monthly.csv | 0.021 |

- **CHIRPS:** prapemrosesan bulanan Indonesia, 300 bulan 2001–2025, grid sumber sekitar 0,05°, curah hujan mm/bulan. [CHC](https://chc.ucsb.edu/data/chirps/) menyatakan data CHIRPS public domain. Tetap sebut sumber, versi produk historis dan metode pengolahan. Jangan mengganti dengan CHIRPS versi baru tanpa validasi. Portal historis pengguna: https://data.chc.ucsb.edu/products/. Sumber CHIRPS mendukung kelayakan berbagi; paket ini bukan produk resmi CHC.
- **Hotspot:** berkas titik bersih dari proses FIRMS/MODIS lokal. Kolom dan tipe tersedia di audit_sumber.json. [Kebijakan FIRMS pada katalog resmi Google Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/FIRMS) menyatakan berbagi terbuka dengan ketentuan sitasi/disclaimer LANCE/FIRMS. Produk/collection arsip yang tepat dan sitasi DOI perlu dilengkapi dari unduhan asli; jangan mengambil DOI produk NRT secara otomatis. [NASA FIRMS FAQ](https://www.earthdata.nasa.gov/data/tools/firms/faq) dan [sumber FIRMS](https://firms.modaps.eosdis.nasa.gov/).
- **DMI dan Niño3.4:** pengguna menyebut NOAA, tetapi URL produk/tabel asal dan ketentuan khusus **belum dapat dipastikan dari dua CSV**. Portal NOAA saja tidak memastikan provenance. Minta/cari URL unduhan asli dan atribusi sebelum berbagi publik; paket privat disiapkan untuk pekerjaan sendiri. Jangan menyatakan izin redistribusi terverifikasi untuk kedua berkas ini.

Data berisi pengamatan lingkungan, waktu, koordinat, dan indeks. Audit kolom/teks dilakukan tanpa memasukkan token atau email ke laporan; lihat hitungan pola pada audit_sumber.json. Ini tidak membuktikan tidak ada seluruh jenis informasi sensitif. Notebook siap upload tidak menyertakan NIM/nama lengkap, jalur Windows pribadi, dokumen proposal, .venv, atau hasil lama. Modul yang dipilih diperiksa terhadap kata kunci kredensial/jalur lokal.

**Keterbatasan ilmiah:** masker CHIRPS lama dibuat dari keseluruhan periode; grid akhir administratif 0,25° dan suhu ERA5-Land belum tersedia pada config. EDA memakai jendela koordinat, bukan klaim batas final Kalimantan. Data aktual hanya untuk audit/eksplorasi; pemodelan bagian G–I menggunakan simulasi. Jangan menyebut paket ini tensor akhir siap training penelitian.

Tidak ditambahkan lisensi terbuka yang mengklaim kepemilikan semua data. Sebelum repo menjadi publik, lengkapi sitasi tiap produk serta tinjau keluaran notebook. GitHub tidak memberikan hak baru atas data pihak ketiga.
