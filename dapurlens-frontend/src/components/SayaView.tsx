"use client";

import { ReactNode, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { getRole, Role } from "@/lib/nav";

const ROLE_LABEL: Record<Role, string> = {
  guest: "Tamu",
  pengguna: "Pengguna",
  kreator: "Kreator",
  admin: "Admin",
};

type RowProps = {
  icon: string;
  label: string;
  hint?: string;
  href?: string;
  onClick?: () => void;
  soon?: boolean; // halamannya belum dibuat
  danger?: boolean;
};

function Row({ icon, label, hint, href, onClick, soon, danger }: RowProps) {
  const inner = (
    <>
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-stone-100 text-lg">{icon}</span>
      <span className="min-w-0 flex-1 text-left">
        <span className={`block text-sm font-bold ${danger ? "text-brand" : "text-stone-900"}`}>{label}</span>
        {hint && <span className="block truncate text-xs text-stone-500">{hint}</span>}
      </span>
      {soon ? (
        <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[10px] font-bold uppercase text-stone-500">
          Segera
        </span>
      ) : (
        <span aria-hidden="true" className="text-xl text-stone-400">
          ›
        </span>
      )}
    </>
  );

  const base = "flex w-full items-center gap-3 px-4 py-3";
  if (soon) return <div className={`${base} opacity-60`}>{inner}</div>;
  if (href)
    return (
      <Link href={href} className={`${base} transition hover:bg-stone-50`}>
        {inner}
      </Link>
    );
  return (
    <button type="button" onClick={onClick} className={`${base} transition hover:bg-stone-50`}>
      {inner}
    </button>
  );
}

function Group({ children }: { children: ReactNode }) {
  return (
    <div className="mt-4 divide-y divide-stone-100 overflow-hidden rounded-2xl border border-stone-200 bg-white">
      {children}
    </div>
  );
}

export default function SayaView() {
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const role = getRole(user);
  const [aboutOpen, setAboutOpen] = useState(false);

  function handleLogout() {
    logout();
    router.push("/");
  }

  const about = (
    <>
      <Row
        icon="ℹ️"
        label="Tentang Aplikasi"
        hint="DapurLens versi demo"
        onClick={() => setAboutOpen((v) => !v)}
      />
      {aboutOpen && (
        <p className="bg-stone-50 px-4 py-3 text-xs leading-relaxed text-stone-600">
          DapurLens mengenali makanan viral dan khas daerah dari foto, lalu mengarahkanmu ke resep yang lengkap
          dengan bahan dan langkahnya. Dibuat oleh Kelompok 2, Program Studi Informatika, Universitas Jambi.
        </p>
      )}
    </>
  );

  return (
    <main className="mx-auto w-full max-w-md px-5 pb-6 pt-6 md:max-w-xl md:px-6">
      <h1 className="text-2xl font-extrabold text-stone-900">Akun</h1>

      {loading ? (
        <div className="mt-4 h-24 animate-pulse rounded-3xl bg-stone-200" />
      ) : user ? (
        <>
          {/* Kartu profil */}
          <section className="mt-4 flex items-center gap-4 rounded-3xl bg-white p-4 border border-stone-200">
            <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-brand text-xl font-extrabold text-white">
              {user.name.charAt(0).toUpperCase()}
            </span>
            <div className="min-w-0">
              <p className="truncate text-lg font-extrabold text-stone-900">{user.name}</p>
              <p className="truncate text-sm text-stone-500">{user.email}</p>
              <span className="mt-1 inline-block rounded-full bg-brand-soft px-2.5 py-0.5 text-[10px] font-bold uppercase text-brand">
                {ROLE_LABEL[role]}
              </span>
            </div>
          </section>

          <Group>
            <Row icon="➕" label="Tambah Resep" hint="Bagikan resep andalanmu" href="/resep/baru" />
            <Row icon="🕘" label="Riwayat Pindai" hint="Hasil pindai fotomu" href="/riwayat" />
                        {role !== "admin" && (
              <Row
                icon="📊"
                label={role === "kreator" ? "Studio Kreator" : "Resep Saya"}
                hint="Resep milikmu dan statistiknya"
                href="/studio"
              />
            )}
            {role === "admin" && (
              <Row icon="🛡️" label="Panel Admin" hint="Moderasi resep dan kelola akun" soon />
            )}
          </Group>

          <Group>{about}</Group>

          <Group>
            <Row icon="🚪" label="Keluar" onClick={handleLogout} danger />
          </Group>
        </>
      ) : (
        <>
          {/* Guest */}
          <section
            className="mt-4 rounded-3xl p-5 text-white"
            style={{ background: "linear-gradient(135deg,#c1272d,#7a1418)" }}
          >
            <h2 className="text-lg font-extrabold">Masuk untuk pengalaman penuh</h2>
            <p className="mt-1 text-sm text-white/80">
              Pindai tanpa batas, simpan riwayat, dan bagikan resepmu sendiri.
            </p>
            <div className="mt-4 flex gap-3">
              <Link href="/login" className="rounded-full bg-white px-5 py-2 text-sm font-bold text-brand">
                Masuk
              </Link>
              <Link
                href="/register"
                className="rounded-full border border-white/70 px-5 py-2 text-sm font-bold text-white"
              >
                Daftar
              </Link>
            </div>
          </section>

          <Group>{about}</Group>
        </>
      )}
    </main>
  );
}