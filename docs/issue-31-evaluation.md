# Evaluasi Baseline AI — Issue #31

## 1. Tujuan

Evaluasi ini dilakukan untuk menguji ulang modul Vision setelah perubahan prompt dan konfigurasi confidence threshold. Pengujian berfokus pada ketepatan pengenalan makanan, kemunculan status `UNCERTAIN`, jumlah alternatif kandidat, dan waktu pemrosesan gambar.

## 2. Metodologi

- Dataset: 20 foto makanan baru.
- Cakupan: 10 kategori makanan, masing-masing 2 foto.
- Katalog pembanding: 50 resep dari workbook DapurLens.
- Model: Gemini Vision (`gemini-3.6-flash`, sesuai konfigurasi default saat evaluasi).
- Setiap foto diproses satu kali melalui model. Hasil mentah yang sama digunakan untuk membandingkan dua konfigurasi threshold.
- Konfigurasi produksi: `VISION_MATCH_THRESHOLD=0.6` dan `VISION_UNCERTAIN_THRESHOLD=0.3`.
- Konfigurasi eksperimen: `VISION_MATCH_THRESHOLD=0.9` dan `VISION_UNCERTAIN_THRESHOLD=0.3`.
- Waktu yang dicatat mengukur pemanggilan pengenalan AI, termasuk retry jika terjadi kegagalan sementara, tetapi tidak termasuk pembacaan foto dari arsip ZIP.

Perbandingan threshold dilakukan pada keluaran model yang sama agar perbedaan status dan kandidat aplikasi dapat dievaluasi tanpa melakukan pemanggilan Gemini dua kali untuk setiap foto.

## 3. Hasil pengujian per foto

| No. | Label sebenarnya | Prediksi top-1 | Confidence | Waktu (detik) |
|---:|---|---|---:|---:|
| 1 | Arsik Ikan Mas | Arsik Ikan Mas | 0.98 | 32.825 |
| 2 | Arsik Ikan Mas | Arsik Ikan Mas | 0.98 | 34.538 |
| 3 | Asam Pedas Baung | Asam Pedas Baung | 0.92 | 35.815 |
| 4 | Asam Pedas Baung | Asam Pedas Baung | 0.85 | 307.404 |
| 5 | Ayam Betutu | Ayam Betutu | 0.95 | 58.031 |
| 6 | Ayam Betutu | Ayam Betutu | 0.95 | 66.238 |
| 7 | Ayam Rica-Rica Kemangi | Ayam Rica-Rica Kemangi | 0.88 | 32.790 |
| 8 | Ayam Rica-Rica Kemangi | Ayam Woku | 0.95 | 329.073 |
| 9 | Ayam Taliwang | Ayam Taliwang | 0.85 | 6.876 |
| 10 | Ayam Taliwang | Ayam Taliwang | 0.90 | 4.772 |
| 11 | Ayam Tangkap | Ayam Tangkap | 0.98 | 22.828 |
| 12 | Ayam Tangkap | Ayam Tangkap | 0.98 | 6.460 |
| 13 | Ayam Woku | Ayam Woku | 0.92 | 4.658 |
| 14 | Ayam Woku | Ayam Rica-Rica Kemangi | 0.88 | 15.041 |
| 15 | Binte Biluhuta | Binte Biluhuta | 0.95 | 4.423 |
| 16 | Binte Biluhuta | Binte Biluhuta | 0.90 | 20.397 |
| 17 | Cireng Isi Ayam | Cireng Isi Ayam | 0.95 | 29.064 |
| 18 | Cireng Isi Ayam | Cireng Isi Ayam | 0.98 | 156.752 |
| 19 | Coto Makassar | Coto Makassar | 0.88 | 13.462 |
| 20 | Coto Makassar | Coto Makassar | 0.98 | 4.999 |

## 4. Perbandingan konfigurasi threshold

| Metrik | Threshold 0.6 / 0.3 | Threshold 0.9 / 0.3 |
|---|---:|---:|
| Jumlah foto | 20 | 20 |
| Akurasi top-1 | 90% (18/20) | 90% (18/20) |
| Akurasi top-4 model | 100% (20/20) | 100% (20/20) |
| Akurasi kandidat yang ditampilkan aplikasi | 90% (18/20) | 95% (19/20) |
| MATCHED | 20 (100%) | 15 (75%) |
| UNCERTAIN | 0 (0%) | 5 (25%) |
| NOT_RECOGNIZED | 0 (0%) | 0 (0%) |

### Analisis

1. Kedua konfigurasi menghasilkan akurasi top-1 sebesar 90%. Perubahan threshold tidak mengubah prediksi model karena keluaran Gemini yang dibandingkan sama.
2. Akurasi top-4 mencapai 100%. Pada seluruh foto, label yang benar tersedia pada hasil utama atau salah satu dari tiga alternatif menurut hasil evaluasi.
3. Threshold 0.6 menghasilkan seluruh status `MATCHED`, sehingga aplikasi hanya menampilkan kandidat utama pada semua foto.
4. Threshold 0.9 menghasilkan lima status `UNCERTAIN`. Status tersebut memungkinkan aplikasi menampilkan kandidat utama beserta alternatifnya.
5. Akurasi kandidat yang ditampilkan aplikasi meningkat dari 90% menjadi 95% pada konfigurasi eksperimen. Peningkatan ini berasal dari perubahan penanganan kandidat alternatif, bukan peningkatan akurasi prediksi top-1.

### Kesalahan klasifikasi

Ditemukan dua kesalahan prediksi top-1:

- Foto kedua Ayam Rica-Rica Kemangi diprediksi sebagai Ayam Woku dengan confidence 0.95.
- Foto kedua Ayam Woku diprediksi sebagai Ayam Rica-Rica Kemangi dengan confidence 0.88.

Temuan ini menunjukkan adanya kemiripan visual antara kedua kategori makanan yang masih perlu diperhatikan dalam evaluasi berikutnya.

## 5. Evaluasi waktu pemrosesan

- Foto yang selesai dalam maksimal 10 detik: 6 dari 20 foto (30%).
- Foto yang membutuhkan lebih dari 10 detik: 14 dari 20 foto (70%).
- Rata-rata waktu pemrosesan: sekitar 59,32 detik.
- Median waktu pemrosesan: sekitar 25,95 detik.

Dengan demikian, target waktu foto ke hasil maksimal 10 detik pada C.4 belum tercapai pada pengujian ini.

Terdapat waktu pemrosesan yang sangat tinggi pada beberapa foto, termasuk 307,404 detik dan 329,073 detik. Salah satu permintaan juga mengalami retry akibat gangguan sementara. Hasil waktu ini merupakan pengukuran pada lingkungan pengujian dan bukan jaminan waktu respons pada seluruh kondisi jaringan.

## 6. Evaluasi terhadap C.4

| Indikator C.4 | Target | Hasil evaluasi | Kesimpulan |
|---|---|---|---|
| Ketepatan pengenalan | Minimal 70% foto uji benar pada hasil utama atau salah satu dari tiga alternatif | 100% (20/20) berdasarkan hasil top-4 | Tercapai |
| Waktu foto ke hasil | Maksimal 10 detik pada koneksi normal | 30% foto selesai dalam maksimal 10 detik | Belum tercapai |
| Respons pencarian dan filter | Di bawah 3 detik (NFR-03) | Tidak diukur dalam pengujian ini | Belum dievaluasi |
| Cakupan resep | Minimal 30 resep terkategori pada rilis awal | Tidak dievaluasi melalui pengujian foto ini | Belum dievaluasi |
| Penerimaan pengguna | Uji sederhana dengan minimal 10 responden | Tidak dilakukan dalam pengujian ini | Belum dievaluasi |

Indikator keberlanjutan setelah MVP tidak menjadi objek pengujian Issue #31.

## 7. Evaluasi NFR-06 dan keputusan threshold

Eksperimen threshold 0.9 berhasil menghasilkan status `UNCERTAIN` pada 5 dari 20 foto. Dengan demikian, perilaku `UNCERTAIN` yang sebelumnya tidak muncul pada baseline dapat diamati dalam pengujian ini.

Hasil eksperimen tidak menjadi alasan untuk langsung mengubah nilai default produksi. Konfigurasi produksi tetap menggunakan threshold 0.6 dan 0.3. Threshold 0.9 dicatat sebagai konfigurasi eksperimen yang memperlihatkan perilaku alternatif kandidat dengan lebih jelas.

## 8. Keterbatasan pengujian

1. Pengujian hanya mencakup 20 foto dari 10 kategori makanan, sehingga belum mewakili seluruh variasi foto makanan.
2. Waktu pemrosesan dipengaruhi kondisi layanan dan retry, sementara kondisi koneksi tidak dikontrol secara khusus.
3. File JSON hasil run pertama menyimpan ringkasan evaluasi, tetapi array detail `results` kosong. Oleh karena itu, keluaran alternatif per foto tidak dapat diaudit ulang dari file JSON tersebut. Angka agregat top-4 dicatat berdasarkan hasil evaluasi yang tampil di terminal.
4. Pengujian ini tidak mencakup respons pencarian, cakupan resep dalam aplikasi, ataupun penerimaan pengguna.

## 9. Kesimpulan

Pengujian ulang terhadap 20 foto menunjukkan bahwa modul Vision mencapai akurasi top-1 sebesar 90% dan akurasi top-4 sebesar 100% pada dataset internal. Eksperimen threshold 0.9 berhasil memunculkan status `UNCERTAIN` pada lima foto dan meningkatkan akurasi kandidat yang ditampilkan aplikasi dari 90% menjadi 95%.

Meskipun target ketepatan pengenalan C.4 tercapai, target waktu maksimal 10 detik belum terpenuhi. Optimasi waktu pemrosesan dan evaluasi lebih lanjut terhadap kemiripan kategori Ayam Rica-Rica Kemangi dan Ayam Woku masih diperlukan.

Threshold produksi tetap dipertahankan pada 0.6 dan 0.3. Hasil threshold 0.9 digunakan sebagai hasil eksperimen untuk mengevaluasi perilaku `UNCERTAIN`, bukan sebagai perubahan konfigurasi produksi.
