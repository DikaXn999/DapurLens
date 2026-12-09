"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { ApiError, getHistory } from "@/lib/api";
import { DetectionStatus, HistoryItem } from "@/types/history";

const RECENT_KEY = "dapurlens_recent_searches";

type Tab = "pindai" | "pencarian";
type Filter = "all" | DetectionStatus;

const FILTERS: { value: Filter; label: string }[] = [
  { value: "all", label: "Semua" },
  { value: "MATCHED", label: "Cocok" },
  { value: "UNCERTAIN", label: "Ragu-ragu" },
  { value: "NOT_RECOGNIZED", label: "Tidak dikenali" },
];

const timeFmt = new Intl.DateTimeFormat("id-ID", { hour: "2-digit", minute: "2-digit" });
const dateFmt = new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "long", year: "numeric" });

function dayLabel(d: Date): string {
  const startOf = (x: Date) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diff = Math.round((startOf(new Date()) - startOf(d)) / 86_400_000);
  if (diff <= 0) return "Hari ini";
  if (diff === 1) return "Kemarin";
  return dateFmt.format(d);
}

const pct = (n: number) => `${Math.round(n * 100)}%`;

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

function ScanCard({ item }: { item: HistoryItem }) {
  const time = timeFmt.format(new Date(item.createdAt));

  if (item.status === "MATCHED") {
    if (!item.food) {
      return (
        <div className="flex items-center gap-3.5 rounded-2xl border border-stone-200 bg-white p-2.5 opacity-70">
          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl bg-stone-100 text-3xl">🗑️</div>
          <div className="min-w-0 flex-1">
            <p className="font-bold text-stone-700">Resep sudah dihapus</p>
            <p className="text-xs text-stone-500">Cocok {pct(item.confidence)}</p>
          </div>
          <span className="text-xs text-stone-400">{time}</span>
        </div>
      );
    }
    const f = item.food;
    return (
      <Link
        href={`/resep/${f.slug}`}
        className="flex items-center gap-3.5 rounded-2xl border border-stone-200 bg-white p-2.5 transition hover:shadow-md"
      >
        <div
          className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl text-3xl"
          style={{ background: `linear-gradient(135deg, ${f.gradientFrom}, ${f.gradientTo})` }}
        >
          {f.emoji}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate font-bold text-stone-900">{f.name}</p>
          <p className="truncate text-xs text-stone-500">{f.region}</p>
          <span className="mt-1 inline-block rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
            Cocok · {pct(item.confidence)}
          </span>
        </div>
        <span className="text-xs text-stone-400">{time}</span>
      </Link>
    );
  }

  if (item.status === "UNCERTAIN") {
    return (
      <div className="rounded-2xl border border-stone-200 bg-white p-2.5">
        <div className="flex items-center gap-3.5">
          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl bg-amber-50 text-3xl">🤔</div>
          <div className="min-w-0 flex-1">
            <p className="font-bold text-stone-900">Ragu-ragu</p>
            <p className="text-xs text-stone-500">Kemungkinannya, ketuk untuk membuka resep:</p>
          </div>
          <span className="text-xs text-stone-400">{time}</span>
        </div>
        {item.candidates.length > 0 && (
          <div className="mt-2.5 flex flex-wrap gap-2">
            {item.candidates.map((c) => (
              <Link
                key={c.food.slug}
                href={`/resep/${c.food.slug}`}
                className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-900"
              >
                {c.food.emoji} {c.food.name} · {pct(c.confidence)}
              </Link>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="flex items-center gap-3.5 rounded-2xl border border-stone-200 bg-white p-2.5">
      <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl bg-stone-100 text-3xl">❓</div>
      <div className="min-w-0 flex-1">
        <p className="font-bold text-stone-900">Tidak dikenali</p>
        <p className="text-xs text-stone-500">Coba foto dari sudut lain atau cahaya lebih baik.</p>
        <Link href="/pindai" className="mt-1 inline-block text-xs font-bold text-brand">
          Pindai lagi →
        </Link>
      </div>
      <span className="text-xs text-stone-400">{time}</span>
    </div>
  );
}

export default function RiwayatView() {
  const { user, token, loading } = useAuth();
  const [tab, setTab] = useState<Tab>("pindai");
  const [filter, setFilter] = useState<Filter>("all");
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [recent, setRecent] = useState<string[]>([]);

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    getHistory(token)
      .then((list) => {
        if (!cancelled) setItems(list);
      })
      .catch((e) => {
        if (cancelled) return;
        setError(
          e instanceof ApiError && e.status === 401
            ? "Sesimu sudah habis. Silakan masuk lagi."
            : "Riwayat belum bisa dimuat. Pastikan backend berjalan, lalu muat ulang halaman.",
        );
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  // Pencarian terakhir disimpan oleh halaman Cari di perangkat ini.
  useEffect(() => {
    try {
      const raw = localStorage.getItem(RECENT_KEY);
      if (raw) setRecent(JSON.parse(raw));
    } catch {
      /* abaikan: penyimpanan tidak tersedia */
    }
  }, []);

  function clearRecent() {
    setRecent([]);
    try {
      localStorage.removeItem(RECENT_KEY);
    } catch {
      /* abaikan */
    }
  }

  const groups = useMemo(() => {
    const list = (items ?? []).filter((i) => filter === "all" || i.status === filter);
    const out: { label: string; items: HistoryItem[] }[] = [];
    for (const it of list) {
      const label = dayLabel(new Date(it.createdAt));
      const last = out[out.length - 1];
      if (last && last.label === label) last.items.push(it);
      else out.push({ label, items: [it] });
    }
    return out;
  }, [items, filter]);

  return (
    <main className="mx-auto w-full max-w-md px-5 pb-6 pt-6 md:max-w-2xl md:px-6">
      <h1 className="text-2xl font-extrabold text-stone-900">Riwayat</h1>

      {/* Tab */}
      <div className="mt-4 grid grid-cols-2 rounded-full bg-stone-200 p-1">
        {(["pindai", "pencarian"] as Tab[]).map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`rounded-full py-2 text-sm font-bold transition ${
              tab === t ? "bg-white text-stone-900 shadow-sm" : "text-stone-500"
            }`}
          >
            {t === "pindai" ? "Pindai" : "Pencarian"}
          </button>
        ))}
      </div>

      {tab === "pindai" ? (
        loading ? (
          <div className="mt-5 space-y-3">
            <div className="h-20 animate-pulse rounded-2xl bg-stone-200" />
            <div className="h-20 animate-pulse rounded-2xl bg-stone-200" />
          </div>
        ) : !user ? (
          <div className="mt-5 rounded-3xl border border-stone-200 bg-white p-6 text-center">
            <p className="text-4xl">🕘</p>
            <h2 className="mt-3 text-lg font-extrabold text-stone-900">Masuk untuk melihat riwayat</h2>
            <p className="mt-1 text-sm text-stone-500">
              Hasil pindai sebagai tamu tidak disimpan. Masuk agar setiap pindai tercatat di sini.
            </p>
            <div className="mt-4 flex justify-center gap-3">
              <Link href="/login" className="rounded-full bg-brand px-5 py-2 text-sm font-bold text-white">
                Masuk
              </Link>
              <Link href="/register" className="rounded-full border border-brand px-5 py-2 text-sm font-bold text-brand">
                Daftar
              </Link>
            </div>
          </div>
        ) : error ? (
          <p className="mt-5 rounded-2xl bg-red-50 p-4 text-sm text-red-700">{error}</p>
        ) : items === null ? (
          <div className="mt-5 space-y-3">
            <div className="h-20 animate-pulse rounded-2xl bg-stone-200" />
            <div className="h-20 animate-pulse rounded-2xl bg-stone-200" />
            <div className="h-20 animate-pulse rounded-2xl bg-stone-200" />
          </div>
        ) : items.length === 0 ? (
          <div className="mt-5 rounded-3xl border border-dashed border-stone-300 bg-white p-8 text-center">
            <p className="text-4xl">📷</p>
            <p className="mt-3 text-sm font-bold text-stone-800">Belum ada riwayat pindai</p>
            <p className="mt-1 text-xs text-stone-500">Pindai foto makanan, hasilnya akan tercatat di sini.</p>
            <Link
              href="/pindai"
              className="mt-4 inline-block rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white"
            >
              Pindai sekarang
            </Link>
          </div>
        ) : (
          <>
            <div className="-mx-5 mt-4 flex gap-2 overflow-x-auto px-5 pb-1 [scrollbar-width:none] md:mx-0 md:px-0 [&::-webkit-scrollbar]:hidden">
              {FILTERS.map((f) => (
                <Chip key={f.value} active={filter === f.value} onClick={() => setFilter(f.value)}>
                  {f.label}
                </Chip>
              ))}
            </div>

            {groups.length === 0 ? (
              <p className="py-10 text-center text-sm text-stone-500">Tidak ada hasil dengan status ini.</p>
            ) : (
              groups.map((g) => (
                <section key={g.label} className="mt-5">
                  <h2 className="mb-2 text-xs font-bold uppercase tracking-wide text-stone-500">{g.label}</h2>
                  <div className="space-y-2.5">
                    {g.items.map((item) => (
                      <ScanCard key={item.id} item={item} />
                    ))}
                  </div>
                </section>
              ))
            )}
          </>
        )
      ) : recent.length === 0 ? (
        <div className="mt-5 rounded-3xl border border-dashed border-stone-300 bg-white p-8 text-center">
          <p className="text-4xl">🔎</p>
          <p className="mt-3 text-sm font-bold text-stone-800">Belum ada pencarian</p>
          <p className="mt-1 text-xs text-stone-500">Kata kunci yang kamu cari akan muncul di sini.</p>
          <Link href="/cari" className="mt-4 inline-block rounded-full bg-brand px-5 py-2.5 text-sm font-bold text-white">
            Mulai mencari
          </Link>
        </div>
      ) : (
        <section className="mt-5">
          <div className="mb-2.5 flex items-center justify-between">
            <h2 className="text-sm font-bold text-stone-900">Pencarian terakhir</h2>
            <button type="button" onClick={clearRecent} className="text-xs font-bold text-brand">
              Hapus semua
            </button>
          </div>
          <ul className="divide-y divide-stone-200 overflow-hidden rounded-2xl border border-stone-200 bg-white">
            {recent.map((r) => (
              <li key={r}>
                <Link
                  href={`/cari?q=${encodeURIComponent(r)}`}
                  className="flex items-center gap-3 px-4 py-3 text-sm text-stone-800 transition hover:bg-stone-50"
                >
                  <span aria-hidden="true">🔎</span>
                  <span className="flex-1">{r}</span>
                  <span aria-hidden="true" className="text-stone-400">
                    ›
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}