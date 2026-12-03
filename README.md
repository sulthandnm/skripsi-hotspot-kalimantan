# Praktikum hotspot: Colab dan GitHub

Baca **PANDUAN_GITHUB.md** dahulu; seluruh panduan juga ada di notebook. Metode: copula + ConvLSTM; data aktual untuk audit/eksplorasi, simulasi untuk latihan model. Suhu dan poligon final belum tersedia.

```text
notebooks/panduan_skripsi_colab.ipynb  # buka di Colab
src/                                # helper metode dan visualisasi
config.json                         # periode, split, nama berkas
data/manifest.json                  # checksum dan versi empat data
data/raw/                           # kosong; bukan lokasi upload dataset
data/processed/                     # diisi saat notebook mengambil Release
requirements.txt                    # pustaka inti, Python 3.12
tools/siapkan_data.py                # buat paket data versi berikutnya
DATA_SOURCES.md                      # atribusi dan keterbatasan provenance
audit_sumber.json                    # struktur dan kualitas sumber
```

1. Buat repo privat dahulu, unggah isi folder ini pada branch main.
2. Buat Release `data-v1`, lampirkan `data_preprocessing_v1.zip` yang disediakan terpisah.
3. Buka notebook di Colab; pilih runtime Python 3.12 dan CPU. Jangan upload .venv.
4. Isi PEMILIK/REPOSITORI/REPO_PRIVAT. Siapkan GITHUB_TOKEN di Colab Secrets bila privat.
5. Jalankan sel berurutan; setelah instalasi pertama, restart session jika diminta.
6. Simpan hasil di Drive dan unduh ZIP; angka model latihan bukan hasil skripsi.

Template tautan (belum aktif, ganti PEMILIK dan REPOSITORI):
`https://colab.research.google.com/github/sulthandnm/skripsi-hotspot-kalimantan/blob/main/notebooks/panduan_skripsi_colab.ipynb`

Tidak ada upload otomatis. Repo belum ditentukan. Uji Colab langsung, autentikasi akun pengguna dan unduhan Release pengguna menunggu repo dibuat. Lihat LAPORAN_UJI.md untuk cakupan uji lokal.
