"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ApiError, getDetection } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import DetectionImage from "@/components/DetectionImage";
import {
  DetectionDetail,
  STATUS_LABEL,
  STATUS_STYLE,
  formatDate,
} from "@/types/detection";

export default function RiwayatDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const id = Number(params.id);
  const idValid = Number.isInteger(id) && id > 0;

  const { user, token, loading: authLoading, logout } = useAuth();

  const [detail, setDetail] = useState<DetectionDetail | null>(null);
  const [fetched, setFetched] = useState(false);
  const [fetchError, setFetchError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !user) router.replace("/login");
  }, [authLoading, user, router]);

  useEffect(() => {
    if (authLoading || !token || !idValid) return;

    let cancelled = false;

    getDetection(id, token)
      .then((data) => {
        if (!cancelled) setDetail(data);
      })
      .catch((err) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          logout();
          return;
        }
        setFetchError(
          err instanceof ApiError && err.status === 404
            ? "Riwayat tidak ditemukan"
            : err instanceof Error
              ? err.message
              : "Terjadi kesalahan"
        );
      })
      .finally(() => {
        if (!cancelled) setFetched(true);
      });

    return () => {
      cancelled = true;
    };
  }, [authLoading, token, id, idValid, logout]);

  if (authLoading || !user || !token) {
    return (
      <div className="min-h-screen bg-stone-50 px-4 py-8 text-sm text-stone-500">
        Memuat...
      </div>
    );
  }

  const error = idValid ? fetchError : "Riwayat tidak ditemukan";
  const loading = idValid && !fetched;

  return (
    <div className="min-h-screen bg-stone-50 px-4 py-8 text-stone-900 md:px-6">
      <main className="mx-auto w-full max-w-md md:max-w-3xl">
        <Link
          href="/riwayat"
          className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-[#C1272D]"
        >
          &larr; Riwayat
        </Link>

        {loading && (
          <p className="py-6 text-center text-sm text-stone-500">
            Memuat detail...
          </p>
        )}

        {error && (
          <p className="rounded-xl bg-red-50 p-3 text-sm text-red-600">
            {error}
          </p>
        )}

        {detail && (
          <>
            <div className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
              <DetectionImage
                imageId={detail.image_id}
                token={token}
                className="h-64 w-full"
              />
            </div>

            <div className="mt-4 flex items-center justify-between">
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${STATUS_STYLE[detail.status]}`}
              >
                {STATUS_LABEL[detail.status]} &middot;{" "}
                {Math.round(detail.confidence * 100)}%
              </span>
              <span className="text-xs text-stone-500">
                {formatDate(detail.created_at)}
              </span>
            </div>

            <p className="mt-3 text-sm text-stone-600">{detail.message}</p>

            {detail.best_recipe && (
              <Link
                href={`/resep/${detail.best_recipe.slug}`}
                className="mt-4 block overflow-hidden rounded-2xl border border-stone-200 bg-white"
              >
                <div
                  className="flex h-28 items-center justify-center text-5xl"
                  style={{
                    background: `linear-gradient(135deg, ${detail.best_recipe.gradientFrom}, ${detail.best_recipe.gradientTo})`,
                  }}
                >
                  {detail.best_recipe.emoji}
                </div>
                <div className="p-4">
                  <h2 className="font-serif text-lg font-bold text-stone-900">
                    {detail.best_recipe.name}
                  </h2>
                  <p className="text-sm text-stone-500">
                    {detail.best_recipe.region}
                  </p>
                  <p className="mt-2 text-xs font-bold text-[#C1272D]">
                    Lihat resep lengkap &rarr;
                  </p>
                </div>
              </Link>
            )}

            {detail.candidates.length > 0 && (
              <div className="mt-4">
                <p className="mb-2 text-xs font-bold uppercase tracking-wide text-stone-500">
                  Kandidat
                </p>
                <div className="space-y-2">
                  {detail.candidates.map((c) => (
                    <Link
                      key={c.slug}
                      href={`/resep/${c.slug}`}
                      className="flex items-center justify-between rounded-xl border border-stone-200 bg-white px-4 py-3"
                    >
                      <p className="text-sm font-semibold text-stone-800">
                        {c.name}
                      </p>
                      <span className="text-xs font-semibold text-stone-500">
                        {Math.round(c.confidence * 100)}%
                      </span>
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}