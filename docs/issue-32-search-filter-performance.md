# Laporan Pengujian Performa Search dan Filter — Issue #32

## 1. Tujuan

Pengujian ini dilakukan untuk mengevaluasi performa endpoint pencarian dan filter resep pada DapurLens sebagai bagian dari pemenuhan NFR-03 (referensi C.4).

Target penerimaan:
- Waktu respons pencarian dan filter kurang dari 3 detik.
- Pengujian menggunakan dataset sebanyak 30 resep.
- Hasil pengukuran didokumentasikan.
- Redis hanya digunakan apabila diperlukan untuk memenuhi target performa.

## 2. Lingkungan Pengujian

| Komponen | Keterangan |
|---|---|
| Backend | FastAPI |
| Database | PostgreSQL |
| Dataset | 30 resep |
| Server | Uvicorn pada localhost |
| Endpoint | `GET /api/foods` |
| Metode pengukuran | HTTP request melalui PowerShell `Invoke-RestMethod` |
| Jumlah pengukuran | 30 request per skenario |
| Warm-up | 3 request per skenario |

Pengujian menggunakan database khusus `dapurlens_benchmark`, yang merupakan salinan database pengembangan dan telah disiapkan dengan 30 resep lengkap beserta data bahan dan langkah memasak.

## 3. Metodologi

Setiap skenario diawali dengan 3 request warm-up yang tidak dimasukkan ke dalam hasil pengukuran. Setelah itu, dilakukan 30 request untuk memperoleh rata-rata waktu respons.

Pengukuran dilakukan dari sisi klien menggunakan HTTP request ke server lokal (`127.0.0.1:8000`). Dengan demikian, waktu yang tercatat mencakup proses request, pemrosesan backend, pengambilan data database, serialisasi respons, dan penerimaan respons oleh klien.

Skenario pengujian:

1. **Baseline:** mengambil seluruh resep melalui `/api/foods`.
2. **Search:** mencari resep dengan kata kunci `ayam` melalui `/api/foods?q=ayam`.
3. **Filter:** memfilter resep berdasarkan tag `daerah` melalui `/api/foods?tag=daerah`.
4. **Combined:** menjalankan pencarian dan filter secara bersamaan melalui `/api/foods?tag=daerah&q=ayam`.

## 4. Hasil Pengujian

Hasil pengukuran dari 30 request untuk setiap skenario:

| Skenario | Jumlah Request | Hasil Resep | Rata-rata Waktu Respons |
|---|---:|---:|---:|
| Baseline | 30 | 30 | 45,12 ms |
| Search (`q=ayam`) | 30 | 7 | 12,01 ms |
| Filter (`tag=daerah`) | 30 | 30 | 41,55 ms |
| Combined | 30 | 7 | 13,60 ms |

Seluruh skenario menghasilkan waktu respons di bawah target 3 detik (3.000 ms).

## 5. Analisis

- **Baseline:** endpoint dapat mengambil 30 resep dengan rata-rata waktu respons 45,12 ms.
- **Search:** pencarian dengan kata kunci `ayam` menghasilkan 7 resep dengan rata-rata 12,01 ms.
- **Filter:** filter tag `daerah` menghasilkan 30 resep dengan rata-rata 41,55 ms. Seluruh resep dalam dataset pengujian memiliki tag tersebut, sehingga skenario ini menguji jalur pemrosesan filter tetapi belum mengukur penyusutan jumlah hasil.
- **Combined:** kombinasi pencarian dan filter menghasilkan 7 resep dengan rata-rata 13,60 ms.

Hasil menunjukkan bahwa seluruh skenario memenuhi target waktu respons kurang dari 3 detik pada lingkungan pengujian lokal.

Pengujian ini merupakan pengukuran lokal dengan dataset 30 resep, bukan simulasi beban produksi atau pengujian konkurensi pengguna.

## 6. Evaluasi Redis

Berdasarkan hasil pengukuran, seluruh skenario telah memenuhi target performa tanpa Redis.

Oleh karena itu, Redis belum diperlukan untuk memenuhi target NFR-03 pada kondisi pengujian ini. Penggunaan Redis dapat dievaluasi kembali apabila volume data, jumlah pengguna bersamaan, atau beban permintaan meningkat.

## 7. Kesimpulan

Berdasarkan pengujian terhadap 30 resep, endpoint `GET /api/foods` berhasil memenuhi target NFR-03 dengan rata-rata waktu respons seluruh skenario berada jauh di bawah 3 detik.

| Kriteria | Hasil |
|---|---|
| Pengujian 30 resep | Terpenuhi |
| Pengujian pencarian | Terpenuhi |
| Pengujian filter | Terpenuhi |
| Pengujian kombinasi search dan filter | Terpenuhi |
| Waktu respons kurang dari 3 detik | Terpenuhi |
| Redis diperlukan | Tidak |

**Status pengujian: Lulus pada lingkungan pengujian lokal.**
