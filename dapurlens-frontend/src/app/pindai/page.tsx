"use client";

import { ChangeEvent, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ApiError,
  decrementLocalGuestQuota,
  GUEST_QUOTA_LIMIT,
  getGuestScanQuota,
  getLocalGuestQuotaRemaining,
  recognizeFood,
  setLocalGuestQuotaRemaining,
  validateScanFile,
} from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { RecognitionResult } from "@/types/food";

type Status = "idle" | "loading" | "done" | "error";
type ErrorKind = "validation" | "quota" | "service" | "auth" | "general" | null;

export default function ScanPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { user, token, loading: authLoading, logout } = useAuth();

  const [quota, setQuota] = useState<{
    limit: number;
    remaining: number;
  } | null>(null);

  const [showQuotaModal, setShowQuotaModal] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [result, setResult] = useState<RecognitionResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [errorKind, setErrorKind] = useState<ErrorKind>(null);

  useEffect(() => {
    if (authLoading) return;

    if (user) {
      setQuota(null);
      return;
    }

    const localRemaining = getLocalGuestQuotaRemaining();
    setQuota({ limit: GUEST_QUOTA_LIMIT, remaining: localRemaining });

    getGuestScanQuota()
      .then((serverQuota) => {
        const syncedRemaining = setLocalGuestQuotaRemaining(
          Math.min(localRemaining, serverQuota.remaining)
        );
        setQuota({
          limit: serverQuota.limit || GUEST_QUOTA_LIMIT,
          remaining: syncedRemaining,
        });
      })
      .catch(() => {
        // Tetap gunakan counter localStorage jika endpoint quota tidak dipakai/gagal
      });
  }, [authLoading, user]);

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    const validationError = validateScanFile(file);

    if (validationError) {
      if (previewUrl) URL.revokeObjectURL(previewUrl);

      setSelectedFile(null);
      setPreviewUrl(null);
      setResult(null);
      setErrorMsg(validationError);
      setErrorKind("validation");
      setStatus("error");

      e.target.value = "";
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);

    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setResult(null);
    setErrorMsg(null);
    setErrorKind(null);
    setStatus("idle");
  }

  async function handleScan() {
    if (!selectedFile) return;

    if (!user && quota && quota.remaining <= 0) {
      setErrorKind("quota");
      setErrorMsg(
        `Kuota pindai gratis tamu (${quota.limit}x) sudah habis. Masuk atau daftar untuk melanjutkan.`
      );
      setShowQuotaModal(true);
      return;
    }

    setStatus("loading");
    setErrorMsg(null);
    setErrorKind(null);

    try {
      const res = await recognizeFood(selectedFile, token);

      setResult(res);
      setStatus("done");

      if (!user) {
        const nextRemaining =
          typeof res.guestRemaining === "number"
            ? setLocalGuestQuotaRemaining(res.guestRemaining)
            : decrementLocalGuestQuota();

        setQuota((q) => ({
          limit: q?.limit ?? GUEST_QUOTA_LIMIT,
          remaining: nextRemaining,
        }));
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setQuota((q) =>
          q
            ? { ...q, remaining: 0 }
            : { limit: 3, remaining: 0 }
        );

        setErrorKind("quota");
        setErrorMsg(
          "Kuota pemindaian telah mencapai batas. Masuk atau daftar akun untuk memindai tanpa batas."
        );
        setShowQuotaModal(true);
        setStatus("idle");
        return;
      }

      if (err instanceof ApiError && err.status === 401) {
        logout();
        setErrorKind("auth");
        setErrorMsg(
          "Sesi login Anda sudah berakhir. Masuk lagi, atau pindai sebagai tamu."
        );
        setStatus("error");
        return;
      }

      if (
        (err instanceof ApiError && err.status >= 500) ||
        err instanceof TypeError
      ) {
        setErrorKind("service");
        setErrorMsg(
          "Layanan pemindaian sedang mengalami gangguan atau tidak tersedia saat ini. Silakan coba beberapa saat lagi."
        );
        setStatus("error");
        return;
      }

      setErrorKind("general");
      setErrorMsg(
        err instanceof Error ? err.message : "Terjadi kesalahan saat memindai foto."
      );
      setStatus("error");
    }
  }

  function reset() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);

    setSelectedFile(null);
    setPreviewUrl(null);
    setResult(null);
    setErrorMsg(null);
    setErrorKind(null);
    setStatus("idle");

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  return (
    <div className="min-h-screen bg-stone-50 px-4 py-8 text-stone-900 md:px-6">
      <main className="mx-auto w-full max-w-md md:max-w-3xl lg:max-w-6xl">
        <Link
          href="/"
          className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-[#C1272D]"
        >
          &larr; Kembali
        </Link>

        <h1 className="mb-1 font-serif text-2xl font-bold text-stone-900">
          Pindai Makanan
        </h1>

        {user && (
          <Link
            href="/riwayat"
            className="mb-3 inline-block text-xs font-bold text-[#C1272D] underline"
          >
            Lihat riwayat pindai
          </Link>
        )}

        <div className="mb-3 text-sm text-stone-500">
          {!authLoading && !user && quota && (
            <p className="mb-4 rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-800">
              Mode tamu: sisa{" "}
              <span className="font-bold">{quota.remaining}</span> dari{" "}
              {quota.limit} pindai gratis.{" "}
              <Link href="/login" className="font-bold underline">
                Masuk
              </Link>{" "}
              untuk pindai tanpa batas.
            </p>
          )}

          Ambil atau unggah foto makanan untuk mencari tahu namanya.
        </div>

        {!previewUrl ? (
          <label className="flex h-56 cursor-pointer flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-stone-300 bg-white text-stone-400">
            <svg
              width="32"
              height="32"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <rect x="3" y="7" width="18" height="13" rx="2" />
              <circle cx="12" cy="13.5" r="3.5" />
              <path d="M8 7l1.5-2h5L16 7" />
            </svg>

            <span className="text-sm font-semibold">
              Ketuk untuk ambil/pilih foto
            </span>

            <span className="text-xs text-stone-400">
              JPEG, PNG, atau WebP • Maksimal 5 MB
            </span>

            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              capture="environment"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>
        ) : (
          <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={previewUrl}
              alt="Pratinjau foto"
              className="h-56 w-full object-cover"
            />
          </div>
        )}

        {previewUrl && status !== "loading" && (
          <div className="mt-3 flex gap-2">
            <button
              onClick={reset}
              className="flex-1 rounded-xl border border-stone-200 bg-white py-2.5 text-sm font-semibold text-stone-600"
            >
              Ganti Foto
            </button>

            <button
              onClick={handleScan}
              disabled={authLoading}
              className="flex-1 rounded-xl bg-[#C1272D] py-2.5 text-sm font-bold text-white disabled:opacity-60"
            >
              Pindai
            </button>
          </div>
        )}

        {status === "loading" && (
          <div className="mt-4 flex items-center justify-center gap-2 py-4 text-sm text-stone-500">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-stone-300 border-t-[#C1272D]" />
            Menganalisis foto...
          </div>
        )}

        {status === "error" && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <p className="font-semibold">
              {errorKind === "service"
                ? "Layanan pemindaian gagal"
                : errorKind === "quota"
                  ? "Kuota pemindaian habis"
                  : "Terjadi kendala"}
            </p>
            <p className="mt-1 text-xs">{errorMsg}</p>
            {selectedFile && errorKind === "service" && (
              <button
                type="button"
                onClick={handleScan}
                className="mt-3 rounded-lg bg-[#C1272D] px-3 py-1.5 text-xs font-bold text-white"
              >
                Coba Pindai Lagi
              </button>
            )}
          </div>
        )}

        {status === "done" &&
          result?.status === "MATCHED" &&
          result.food && (
            <Link
              href={`/resep/${result.food.slug}`}
              className="mt-4 block overflow-hidden rounded-2xl border border-stone-200 bg-white"
            >
              <div
                className="flex h-32 items-center justify-center text-5xl"
                style={{
                  background: `linear-gradient(135deg, ${result.food.gradientFrom}, ${result.food.gradientTo})`,
                }}
              >
                {result.food.emoji}
              </div>

              <div className="p-4">
                <p className="mb-1 text-xs font-bold text-emerald-600">
                  Cocok {Math.round(result.confidence * 100)}%
                </p>

                <h2 className="font-serif text-lg font-bold text-stone-900">
                  {result.food.name}
                </h2>

                <p className="text-sm text-stone-500">
                  {result.food.region}
                </p>

                <p className="mt-2 text-xs font-bold text-[#C1272D]">
                  Lihat resep lengkap &rarr;
                </p>
              </div>
            </Link>
          )}

        {status === "done" && result?.status === "UNCERTAIN" && (
          <div className="mt-4">
            <div className="mb-3 rounded-xl bg-amber-50 p-3">
              <p className="text-sm font-semibold text-amber-800">
                Hasil pengenalan belum pasti
              </p>

              <p className="mt-1 text-xs text-amber-700">
                {result.message ||
                  "Pilih salah satu kemungkinan makanan di bawah ini untuk melihat resepnya."}
              </p>
            </div>

            {result.candidates.length > 0 ? (
              <>
                <p className="mb-2 text-xs font-bold uppercase tracking-wide text-stone-500">
                  Kemungkinan makanan
                </p>

                <div className="space-y-2">
                  {result.candidates.map((c, index) => (
                    <Link
                      key={c.slug}
                      href={`/resep/${c.slug}`}
                      className="flex items-center justify-between rounded-xl border border-stone-200 bg-white px-4 py-3"
                    >
                      <div>
                        <p className="text-sm font-semibold text-stone-800">
                          {c.name}
                        </p>

                        {index === 0 && (
                          <p className="mt-1 text-xs text-[#C1272D]">
                            Prediksi utama AI
                          </p>
                        )}
                      </div>

                      <span className="text-xs font-semibold text-stone-500">
                        {Math.round(c.confidence * 100)}%
                      </span>
                    </Link>
                  ))}
                </div>
              </>
            ) : (
              <div className="rounded-xl bg-stone-100 p-4 text-center">
                <p className="text-sm text-stone-600">
                  Tidak ada daftar kandidat alternatif yang tersedia.
                </p>
                <Link
                  href="/"
                  className="mt-3 inline-block rounded-xl bg-[#C1272D] px-4 py-2 text-xs font-bold text-white"
                >
                  Cari manual lewat jelajah resep
                </Link>
              </div>
            )}
          </div>
        )}

        {status === "done" && result?.status === "NOT_RECOGNIZED" && (
          <div className="mt-4 rounded-xl bg-stone-100 p-4 text-center">
            <p className="font-semibold text-stone-800">
              Makanan belum dikenali
            </p>

            <p className="mt-2 text-sm text-stone-600">
              {result.message ||
                "Foto belum dapat dikenali sebagai makanan dalam katalog."}
            </p>

            <Link
              href="/"
              className="mt-3 inline-block rounded-xl bg-[#C1272D] px-4 py-2.5 text-xs font-bold text-white"
            >
              Cari manual lewat jelajah resep
            </Link>
          </div>
        )}

        {showQuotaModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-6">
            <div className="w-full max-w-sm rounded-2xl bg-white p-5 shadow-xl">
              <h2 className="mb-1 font-serif text-lg font-bold text-stone-900">
                Pindai gratis sudah habis
              </h2>

              <p className="mb-4 text-sm text-stone-600">
                Tamu hanya mendapat {quota?.limit ?? 3}x pemindaian gratis.
                Daftar atau masuk untuk memindai tanpa batas.
              </p>

              <div className="flex gap-2">
                <Link
                  href="/login"
                  className="flex-1 rounded-xl bg-[#C1272D] py-2.5 text-center text-sm font-bold text-white"
                >
                  Masuk
                </Link>

                <Link
                  href="/register"
                  className="flex-1 rounded-xl border border-[#C1272D] py-2.5 text-center text-sm font-bold text-[#C1272D]"
                >
                  Daftar
                </Link>
              </div>

              <button
                onClick={() => setShowQuotaModal(false)}
                className="mt-3 w-full text-xs font-semibold text-stone-400"
              >
                Tutup
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}