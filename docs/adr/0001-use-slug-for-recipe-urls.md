
# ADR-0001: Use Slug for Recipe URLs

- Status: Accepted
- Date: 2026-12-01

## Context

DapurLens membutuhkan pengenal untuk mengakses halaman detail resep melalui URL.

Terdapat dua pilihan pengenal, yaitu database ID dan slug.

Database ID merupakan identitas internal yang digunakan oleh database. Slug merupakan teks yang lebih mudah dibaca dan dapat merepresentasikan nama resep pada URL.

Implementasi backend dan frontend saat ini telah menggunakan slug untuk mengakses resep.

## Decision

DapurLens menggunakan slug sebagai pengenal publik pada URL resep.

Ketentuan implementasi:

1. Backend menghasilkan slug secara otomatis berdasarkan nama resep.
2. Slug diubah menjadi huruf kecil.
3. Spasi dan underscore diganti dengan tanda hubung.
4. Karakter selain huruf, angka, dan tanda hubung dihapus.
5. Jika slug sudah digunakan, backend menambahkan akhiran angka agar tetap unik.
6. Frontend menggunakan slug untuk mengakses detail, mengubah, dan menghapus resep.
7. Database ID tetap digunakan sebagai identitas internal.

## Consequences

### Positive

- URL resep lebih mudah dibaca.
- URL dapat merepresentasikan nama resep.
- Frontend tidak perlu membuat slug sendiri.
- Backend memiliki kendali terhadap keunikan slug.

### Negative

- Perubahan slug dapat menyebabkan URL lama tidak lagi ditemukan.
- Backend harus memastikan slug selalu unik.

### Future Considerations

Slug resep sebaiknya tidak berubah ketika nama resep diedit, kecuali ada kebutuhan khusus untuk mengubah URL dan mekanisme pengalihan URL lama telah disiapkan.
