"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError, getDetections } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import DetectionImage from "@/components/DetectionImage";
import {
  DetectionSummary,
  STATUS_LABEL,
  STATUS_STYLE,
  formatDate,
} from "@/types/detection";

const PAGE_SIZE = 20;

export default function RiwayatPage() {
  const router = useRouter();
  const { user, token, loading: authLoading, logout } = useAuth();

  const [items, setItems] = useState<DetectionSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !user) router.replace("/login");
  }, [authLoading, user, router]);

  useEffect(() => {
    if (authLoading || !token) return;

    getDetections(token, PAGE_SIZE, 0)
      .then((data) => {
        setItems(data);
        setHasMore(data.length === PAGE_SIZE);
      })
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          logout();
          return;
        }
        setError(err instanceof Error ? err.message : "Terjadi kesalahan");
      })
      .finally(() => setLoading(false));
  }, [authLoading, token, logout]);

  async function loadMore() {
    if (!token) return;
    setLoadingMore(true);
    try {
      const data = await getDetections(token, PAGE_SIZE, items.length);
      setItems((prev) => [...prev, ...data]);
      setHasMore(data.length === PAGE_SIZE);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Terjadi kesalahan");
    } finally {
      setLoadingMore(false);
    }
  }

  if (authLoading || !user || !token) {
    return (
      <div className="min-h-screen bg-stone-50 px-4 py-8 text-sm text-stone-500">
        Memuat...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 px-4 py-8 text-stone-900 md:px-6">
      <main className="mx-auto w-full max-w-md md:max-w-3xl">
        <Link
          href="/pindai"
          className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-[#C1272D]"
        >
          &larr; Pindai
        </Link>

        <h1 className="mb-1 font-serif text-2xl font-bold text-stone-900">
          Riwayat Pindai
        </h1>
        <p className="mb-4 text-sm text-stone-500">
          Hasil pindai milikmu, terbaru di atas.
        </p>

        {error && (
          <p className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-600">
            {error}
          </p>
        )}

        {loading && (
          <p className="py-6 text-center text-sm text-stone-500">Memuat riwayat...</p>
        )}

        {!loading && items.length === 0 && !error && (
          <div className="rounded-xl bg-white p-6 text-center">
            <p className="font-semibold text-stone-800">Belum ada riwayat</p>
            <p className="mt-1 text-sm text-stone-500">
              Pindai makanan pertamamu untuk melihatnya di sini.
            </p>
            <Link
              href="/pindai"
              className="mt-3 inline-block rounded-xl bg-[#C1272D] px-4 py-2.5 text-xs font-bold text-white"
            >
              Mulai pindai
            </Link>
          </div>
        )}

        <div className="space-y-2">
          {items.map((item) => (
            <Link
              key={item.id}
              href={`/riwayat/${item.id}`}
              className="flex items-center gap-3 rounded-xl border border-stone-200 bg-white p-3"
            >
              <DetectionImage
                imageId={item.image_id}
                token={token}
                className="h-16 w-16 shrink-0 rounded-lg"
              />

              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold text-stone-800">
                  {item.best_recipe_name ?? "Tidak dikenali"}
                </p>
                <p className="text-xs text-stone-500">
                  {formatDate(item.created_at)}
                </p>
              </div>

              <div className="text-right">
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${STATUS_STYLE[item.status]}`}
                >
                  {STATUS_LABEL[item.status]}
                </span>
                <p className="mt-1 text-xs font-semibold text-stone-500">
                  {Math.round(item.confidence * 100)}%
                </p>
              </div>
            </Link>
          ))}
        </div>

        {hasMore && (
          <button
            onClick={loadMore}
            disabled={loadingMore}
            className="mt-4 w-full rounded-xl border border-stone-200 bg-white py-2.5 text-sm font-semibold text-stone-600 disabled:opacity-60"
          >
            {loadingMore ? "Memuat..." : "Muat lebih banyak"}
          </button>
        )}
      </main>
    </div>
  );
}