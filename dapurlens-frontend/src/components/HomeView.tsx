"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { getGuestScanQuota } from "@/lib/api";
import { getRole, Role } from "@/lib/nav";
import { Food } from "@/types/food";
import FoodTile from "./FoodTile";
import Icon from "./nav/icons";

function greetingFor(hour: number) {
  if (hour >= 4 && hour < 11) return "Selamat Pagi";
  if (hour >= 11 && hour < 15) return "Selamat Siang";
  if (hour >= 15 && hour < 18) return "Selamat Sore";
  return "Selamat Malam";
}

// Kartu ajakan di bawah, isinya berbeda untuk tiap peran.
const ROLE_CARD: Record<Role, { title: string; text: string; href: string; cta: string }> = {
  guest: {
    title: "Punya resep andalan?",
    text: "Daftar gratis untuk membagikan resepmu dan memindai foto tanpa batas.",
    href: "/register",
    cta: "Daftar sekarang",
  },
  pengguna: {
    title: "Bagikan resep andalanmu",
    text: "Unggah satu resep dan kamu otomatis menjadi Kreator.",
    href: "/resep/baru",
    cta: "Tambah resep",
  },
  kreator: {
    title: "Studio Kreator",
    text: "Tambah resep baru atau kelola resep milikmu.",
    href: "/resep/baru",
    cta: "Tambah resep",
  },
  admin: {
    title: "Panel Admin",
    text: "Moderasi resep dan kelola akun pengguna.",
    href: "/admin",
    cta: "Buka panel",
  },
};

function Section({ title, href, foods }: { title: string; href: string; foods: Food[] }) {
  if (foods.length === 0) return null;
  return (
    <section className="mt-8">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-extrabold text-stone-900">{title}</h2>
        <Link href={href} className="text-sm font-bold text-brand">
          Lihat semua →
        </Link>
      </div>
      <div className="-mx-5 flex snap-x gap-3 overflow-x-auto px-5 pb-1 [scrollbar-width:none] md:mx-0 md:grid md:grid-cols-3 md:overflow-visible md:px-0 lg:grid-cols-4 [&::-webkit-scrollbar]:hidden">
        {foods.map((f) => (
          <FoodTile key={f.slug} food={f} />
        ))}
      </div>
    </section>
  );
}

export default function HomeView({ foods, featured }: { foods: Food[]; featured: Food | null }) {
  const { user, loading } = useAuth();
  const role = getRole(user);
  const [greeting, setGreeting] = useState("Halo");
  const [quota, setQuota] = useState<{ limit: number; remaining: number } | null>(null);

  // Jam dibaca di browser supaya mengikuti zona waktu pengguna, bukan server.
  useEffect(() => {
    setGreeting(greetingFor(new Date().getHours()));
  }, []);

  // Sisa jatah pindai hanya relevan untuk guest.
  useEffect(() => {
    if (loading || user) return;
    let cancelled = false;
    getGuestScanQuota()
      .then((q) => {
        if (!cancelled) setQuota(q);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [loading, user]);

  const firstName = user?.name.split(" ")[0];
  const viral = foods.filter((f) => f.tags.includes("viral")).slice(0, 8);
  const regional = foods.filter((f) => f.tags.includes("daerah")).slice(0, 8);

  let heroText = "Pindai foto makanan, kami carikan resepnya.";
  if (!loading) {
    if (role !== "guest") heroText = "Pindai sebanyak yang kamu mau.";
    else if (quota) {
      heroText =
        quota.remaining > 0
          ? `Sisa ${quota.remaining} dari ${quota.limit} pindai gratis.`
          : "Jatah pindai gratis habis. Daftar untuk lanjut.";
    } else heroText = "Coba pindai gratis tanpa perlu daftar.";
  }

  const card = ROLE_CARD[role];

  return (
    <main className="mx-auto w-full max-w-md px-5 pb-6 pt-6 md:max-w-3xl md:px-6 lg:max-w-6xl">
      {/* Sapaan */}
      <header>
        <h1 className="text-2xl font-extrabold text-stone-900">
          {greeting}
          {firstName ? `, ${firstName}` : "!"}
        </h1>
        <div className="mt-0.5 flex items-center gap-2">
          <p className="text-sm text-stone-500">Mau masak apa hari ini?</p>
          {(role === "kreator" || role === "admin") && (
            <span className="rounded-full bg-brand-soft px-2 py-0.5 text-[10px] font-bold uppercase text-brand">
              {role}
            </span>
          )}
        </div>
      </header>

      {/* Kolom cari (di laptop sudah ada di header) */}
      <Link
        href="/cari"
        className="mt-4 flex items-center gap-2 rounded-full border border-stone-200 bg-white px-4 py-3 text-sm text-stone-400 shadow-sm md:hidden"
      >
        <Icon name="search" size={18} />
        Cari nama masakan atau daerah...
      </Link>

      {/* Banner pindai + pilihan hari ini */}
      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        <section
          className="relative overflow-hidden rounded-3xl p-5 text-white lg:col-span-2 lg:p-8"
          style={{ background: "linear-gradient(135deg,#c1272d,#7a1418)" }}
        >
          <p className="text-xs font-bold uppercase tracking-wide text-white/70">Pindai makanan</p>
          <h2 className="mt-1 text-xl font-extrabold leading-tight lg:text-3xl">
            Lihat makanannya,
            <br />
            temukan resepnya
          </h2>
          <p className="mt-1.5 max-w-64 text-sm text-white/80">{heroText}</p>
          <Link
            href="/pindai"
            className="mt-4 inline-flex items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-brand"
          >
            <Icon name="scan" size={16} />
            Pindai sekarang
          </Link>
          <span aria-hidden="true" className="pointer-events-none absolute -bottom-3 -right-1 text-8xl opacity-90">
            📷
          </span>
        </section>

        {featured && (
          <Link
            href={`/resep/${featured.slug}`}
            className="flex items-center gap-4 rounded-3xl p-4 text-white"
            style={{ background: `linear-gradient(135deg, ${featured.gradientFrom}, ${featured.gradientTo})` }}
          >
            <span className="text-6xl">{featured.emoji}</span>
            <span className="min-w-0">
              <span className="text-[10px] font-bold uppercase tracking-wide text-white/80">Pilihan hari ini</span>
              <span className="block truncate text-lg font-extrabold">{featured.name}</span>
              <span className="block text-xs text-white/85">{featured.region}</span>
              <span className="mt-1 line-clamp-2 block text-xs text-white/80">{featured.description}</span>
            </span>
          </Link>
        )}
      </div>

      <Section title="Resep Viral" href="/cari?tag=viral" foods={viral} />
      <Section title="Khas Daerah" href="/cari?tag=daerah" foods={regional} />

      {/* Ajakan sesuai peran */}
      <section className="mt-8 flex items-center justify-between gap-4 rounded-3xl border border-stone-200 bg-white p-5">
        <div className="min-w-0">
          <h2 className="font-extrabold text-stone-900">{card.title}</h2>
          <p className="mt-0.5 text-sm text-stone-500">{card.text}</p>
        </div>
        <Link
          href={card.href}
          className="shrink-0 rounded-full bg-brand px-4 py-2 text-sm font-bold text-white transition hover:bg-brand-dark"
        >
          {card.cta}
        </Link>
      </section>
    </main>
  );
}