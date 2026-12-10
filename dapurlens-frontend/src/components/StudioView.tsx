"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { getFoods } from "@/lib/api";
import { getRole } from "@/lib/nav";
import { Food } from "@/types/food";
import FoodListItem from "./FoodListItem";

const WRAP = "mx-auto w-full max-w-md px-5 pb-6 pt-6 md:max-w-3xl md:px-6";

export default function StudioView() {
  const { user, loading } = useAuth();
  const role = getRole(user);
  const [foods, setFoods] = useState<Food[] | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    getFoods()
      .then((list) => {
        if (!cancelled) setFoods(list);
      })
      .catch(() => {
        if (!cancelled) setError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  if (loading) {
    return (
      <main className={WRAP}>
        <div className="h-40 animate-pulse rounded-3xl bg-stone-200" />
      </main>
    );
  }

  if (!user) {
    return (
      <main className={WRAP}>
        <div className="rounded-3xl border border-stone-200 bg-white p-6 text-center">
          <p className="text-4xl">👩‍🍳</p>
          <h1 className="mt-3 text-lg font-extrabold text-stone-900">Masuk untuk membagikan resep</h1>
          <p className="mt-1 text-sm text-stone-500">Resep yang kamu unggah akan muncul di sini.</p>
          <Link href="/login" className="mt-4 inline-block rounded-full bg-brand px-6 py-2.5 text-sm font-bold text-white">
            Masuk
          </Link>
        </div>
      </main>
    );
  }

  if (role === "admin") {
    return (
      <main className={WRAP}>
        <div className="rounded-3xl border border-stone-200 bg-white p-6 text-center">
          <p className="text-4xl">🛡️</p>
          <h1 className="mt-3 text-lg font-extrabold text-stone-900">Studio untuk Kreator</h1>
          <p className="mt-1 text-sm text-stone-500">
            Admin fokus pada moderasi. Panel Admin akan tersedia segera.
          </p>
        </div>
      </main>
    );
  }

  const mine = (foods ?? []).filter((f) => f.ownerId === user.id);
  const hasViews = mine.some((f) => typeof f.view_count === "number");
  const totalViews = mine.reduce((sum, f) => sum + (f.view_count ?? 0), 0);
  const title = role === "kreator" ? "Studio Kreator" : "Resep Saya";

  return (
    <main className={WRAP}>
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-2xl font-extrabold text-stone-900">{title}</h1>
        <Link
          href="/resep/baru"
          className="rounded-full bg-brand px-4 py-2 text-sm font-bold text-white transition hover:bg-brand-dark"
        >
          + Tambah resep
        </Link>
      </div>

      {/* Ringkasan */}
      <div className="mt-4 grid grid-cols-2 gap-3">
        <div className="rounded-2xl border border-stone-200 bg-white p-4">
          <p className="text-xs font-semibold text-stone-500">Resep dibagikan</p>
          <p className="mt-1 text-3xl font-extrabold text-stone-900">{foods === null ? "–" : mine.length}</p>
        </div>
        <div className="rounded-2xl border border-stone-200 bg-white p-4">
          <p className="text-xs font-semibold text-stone-500">Total dilihat</p>
          {hasViews ? (
            <p className="mt-1 text-3xl font-extrabold text-stone-900">{totalViews}</p>
          ) : (
            <p className="mt-2 text-sm font-bold text-stone-400">Segera hadir</p>
          )}
        </div>
      </div>

      {/* Daftar resep */}
      <h2 className="mb-3 mt-7 text-sm font-bold text-stone-900">Resep milikmu</h2>

      {error ? (
        <p className="rounded-2xl bg-red-50 p-4 text-sm text-red-700">
          Resepmu belum bisa dimuat. Pastikan backend berjalan, lalu muat ulang halaman.
        </p>
      ) : foods === null ? (
        <div className="space-y-3">
          <div className="h-28 animate-pulse rounded-2xl bg-stone-200" />
          <div className="h-28 animate-pulse rounded-2xl bg-stone-200" />
        </div>
      ) : mine.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-stone-300 bg-white p-8 text-center">
          <p className="text-4xl">🍳</p>
          <p className="mt-3 text-sm font-bold text-stone-800">Belum ada resep</p>
          <p className="mt-1 text-xs text-stone-500">
            {role === "kreator"
              ? "Tambahkan resep berikutnya untuk dibagikan."
              : "Unggah satu resep dan kamu otomatis menjadi Kreator."}
          </p>
          <Link
            href="/resep/baru"
            className="mt-4 inline-block rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white"
          >
            Tambah resep pertama
          </Link>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {mine.map((f) => (
            <div key={f.slug}>
              <FoodListItem food={f} />
              <div className="mt-1.5 flex justify-end px-1">
                <Link
                  href={`/resep/${f.slug}/edit`}
                  className="rounded-full border border-stone-300 px-3.5 py-1 text-xs font-bold text-stone-700 transition hover:bg-stone-50"
                >
                  Edit
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}