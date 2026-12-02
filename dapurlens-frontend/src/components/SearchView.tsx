"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Food, FoodTag } from "@/types/food";
import FoodListItem from "./FoodListItem";
import Icon from "./nav/icons";

export type TagFilter = "all" | FoodTag;
type Sort = "default" | "az" | "za";

const RECENT_KEY = "dapurlens_recent_searches";

const TAG_OPTIONS: { value: TagFilter; label: string }[] = [
  { value: "all", label: "Semua" },
  { value: "viral", label: "Viral" },
  { value: "daerah", label: "Khas daerah" },
];

const SORT_OPTIONS: { value: Sort; label: string }[] = [
  { value: "default", label: "Terkait" },
  { value: "az", label: "Nama A–Z" },
  { value: "za", label: "Nama Z–A" },
];

function Chip({ active, onClick, children }: { active?: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`shrink-0 rounded-full border px-3.5 py-1.5 text-sm font-semibold transition ${
        active ? "border-brand bg-brand text-white" : "border-stone-200 bg-white text-stone-700"
      }`}
    >
      {children}
    </button>
  );
}

export default function SearchView({
  foods,
  initialQuery,
  initialTag,
}: {
  foods: Food[];
  initialQuery: string;
  initialTag: TagFilter;
}) {
  const router = useRouter();
  const [query, setQuery] = useState(initialQuery);
  const [tag, setTag] = useState<TagFilter>(initialTag);
  const [sort, setSort] = useState<Sort>("default");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [recent, setRecent] = useState<string[]>([]);

  // localStorage hanya ada di browser, jadi dibaca setelah komponen tampil.
  useEffect(() => {
    try {
      const raw = localStorage.getItem(RECENT_KEY);
      if (raw) setRecent(JSON.parse(raw));
    } catch {
      /* abaikan: penyimpanan tidak tersedia */
    }
  }, []);

  function saveRecent(term: string) {
    const t = term.trim();
    if (!t) return;
    const next = [t, ...recent.filter((r) => r.toLowerCase() !== t.toLowerCase())].slice(0, 8);
    setRecent(next);
    try {
      localStorage.setItem(RECENT_KEY, JSON.stringify(next));
    } catch {
      /* abaikan */
    }
  }

  function clearRecent() {
    setRecent([]);
    try {
      localStorage.removeItem(RECENT_KEY);
    } catch {
      /* abaikan */
    }
  }

  function goBack() {
    if (window.history.length > 1) router.back();
    else router.push("/");
  }

  const q = query.trim().toLowerCase();
  const searching = q !== "" || tag !== "all";
  const activeFilters = (tag !== "all" ? 1 : 0) + (sort !== "default" ? 1 : 0);

  const results = useMemo(() => {
    const list = foods.filter(
      (f) =>
        (tag === "all" || f.tags.includes(tag)) &&
        (q === "" || f.name.toLowerCase().includes(q) || f.region.toLowerCase().includes(q)),
    );
    if (sort === "az") return [...list].sort((a, b) => a.name.localeCompare(b.name, "id"));
    if (sort === "za") return [...list].sort((a, b) => b.name.localeCompare(a.name, "id"));
    return list;
  }, [foods, q, tag, sort]);

  // Saran diambil dari data asli, bukan teks karangan.
  const popular = useMemo(
    () => foods.filter((f) => f.tags.includes("viral")).slice(0, 6).map((f) => f.name),
    [foods],
  );
  const regions = useMemo(() => Array.from(new Set(foods.map((f) => f.region))).slice(0, 10), [foods]);

  return (
    <div className="pb-6">
      {/* Baris atas: Kembali + kolom cari */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={goBack}
          aria-label="Kembali"
          className="flex shrink-0 items-center gap-1 text-sm font-bold text-stone-900 md:hidden"
        >
          <span aria-hidden="true">←</span> Kembali
        </button>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            saveRecent(query);
          }}
          className="flex flex-1 items-center gap-2 rounded-full border border-stone-200 bg-white px-4 py-3 shadow-sm"
        >
          <span className="text-stone-400">
            <Icon name="search" size={18} />
          </span>
          <input
            type="search"
            enterKeyHint="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Cari nama masakan atau daerah..."
            className="w-full bg-transparent text-sm text-stone-900 outline-none placeholder:text-stone-400"
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery("")}
              aria-label="Hapus kata kunci"
              className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-stone-200 text-sm text-stone-600"
            >
              ×
            </button>
          )}
        </form>
      </div>

      {!searching ? (
        /* ---------- Keadaan 1: belum mengetik ---------- */
        <div className="mt-6 space-y-7">
          {recent.length > 0 && (
            <section>
              <div className="mb-2.5 flex items-center justify-between">
                <h2 className="text-sm font-bold text-stone-900">Pencarian terakhir</h2>
                <button type="button" onClick={clearRecent} className="text-xs font-bold text-brand">
                  Hapus
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {recent.map((r) => (
                  <Chip key={r} onClick={() => setQuery(r)}>
                    {r}
                  </Chip>
                ))}
              </div>
            </section>
          )}

          {popular.length > 0 && (
            <section>
              <h2 className="mb-2.5 text-sm font-bold text-stone-900">Pencarian populer</h2>
              <ul className="divide-y divide-stone-200 rounded-2xl border border-stone-200 bg-white">
                {popular.map((name, i) => (
                  <li key={name}>
                    <button
                      type="button"
                      onClick={() => setQuery(name)}
                      className="flex w-full items-center gap-3 px-4 py-3 text-left text-sm text-stone-800"
                    >
                      <span className="w-5 text-xs font-bold text-brand">{i + 1}</span>
                      {name}
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section>
            <h2 className="mb-2.5 text-sm font-bold text-stone-900">Jelajahi kategori</h2>
            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => setTag("viral")}
                className="flex-1 rounded-2xl p-4 text-left text-white"
                style={{ background: "linear-gradient(135deg,#E23744,#7A1418)" }}
              >
                <span className="text-2xl">🔥</span>
                <span className="mt-2 block font-bold">Resep Viral</span>
                <span className="text-xs text-white/80">Lagi ramai dibicarakan</span>
              </button>
              <button
                type="button"
                onClick={() => setTag("daerah")}
                className="flex-1 rounded-2xl p-4 text-left text-white"
                style={{ background: "linear-gradient(135deg,#F59E0B,#B45309)" }}
              >
                <span className="text-2xl">🗺️</span>
                <span className="mt-2 block font-bold">Khas Daerah</span>
                <span className="text-xs text-white/80">Cita rasa nusantara</span>
              </button>
            </div>
          </section>

          {regions.length > 0 && (
            <section>
              <h2 className="mb-2.5 text-sm font-bold text-stone-900">Cari berdasarkan daerah</h2>
              <div className="flex flex-wrap gap-2">
                {regions.map((r) => (
                  <Chip key={r} onClick={() => setQuery(r)}>
                    {r}
                  </Chip>
                ))}
              </div>
            </section>
          )}
        </div>
      ) : (
        /* ---------- Keadaan 2-4: hasil ---------- */
        <div className="mt-5">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-sm font-bold text-stone-900">{results.length} resep ditemukan</p>
            <button
              type="button"
              onClick={() => setSheetOpen(true)}
              className="flex items-center gap-1.5 text-sm font-bold text-stone-900"
            >
              Filter
              {activeFilters > 0 && (
                <span className="flex h-5 w-5 items-center justify-center rounded-full bg-brand text-[10px] text-white">
                  {activeFilters}
                </span>
              )}
            </button>
          </div>

          {tag !== "all" && (
            <button
              type="button"
              onClick={() => setTag("all")}
              className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-brand-soft px-3 py-1 text-xs font-bold text-brand"
            >
              {tag === "viral" ? "Viral" : "Khas daerah"} <span aria-hidden="true">×</span>
            </button>
          )}

          {results.length === 0 ? (
            <div className="py-14 text-center">
              <p className="text-4xl">🍽️</p>
              <p className="mt-3 text-sm font-semibold text-stone-800">Resepnya belum ketemu</p>
              <p className="mt-1 text-xs text-stone-500">Coba kata kunci lain, atau foto makanannya saja.</p>
              <Link
                href="/pindai"
                className="mt-4 inline-block rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white"
              >
                Pindai dari foto
              </Link>
            </div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
              {results.map((food) => (
                <FoodListItem key={food.slug} food={food} onClick={() => saveRecent(query)} />
              ))}
            </div>
          )}
        </div>
      )}

      {/* ---------- Lembar Filter & Urutkan ---------- */}
      {sheetOpen && (
        <div
          className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 md:items-center"
          onClick={() => setSheetOpen(false)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Filter dan urutkan"
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md rounded-t-3xl bg-white p-5 pb-8 md:rounded-3xl"
          >
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-base font-bold text-stone-900">Filter & urutkan</h2>
              <button type="button" onClick={() => setSheetOpen(false)} className="text-sm font-bold text-stone-500">
                Tutup
              </button>
            </div>

            <p className="mb-2 text-xs font-bold uppercase tracking-wide text-stone-500">Kategori</p>
            <div className="mb-5 flex flex-wrap gap-2">
              {TAG_OPTIONS.map((o) => (
                <Chip key={o.value} active={tag === o.value} onClick={() => setTag(o.value)}>
                  {o.label}
                </Chip>
              ))}
            </div>

            <p className="mb-2 text-xs font-bold uppercase tracking-wide text-stone-500">Urutkan</p>
            <div className="mb-6 flex flex-wrap gap-2">
              {SORT_OPTIONS.map((o) => (
                <Chip key={o.value} active={sort === o.value} onClick={() => setSort(o.value)}>
                  {o.label}
                </Chip>
              ))}
            </div>

            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => {
                  setTag("all");
                  setSort("default");
                }}
                className="flex-1 rounded-full border border-stone-300 py-3 text-sm font-bold text-stone-700"
              >
                Atur ulang
              </button>
              <button
                type="button"
                onClick={() => setSheetOpen(false)}
                className="flex-1 rounded-full bg-brand py-3 text-sm font-bold text-white"
              >
                Lihat {results.length} resep
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}