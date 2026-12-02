"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { NAV_ITEMS, extraLinks, getRole, isActive } from "@/lib/nav";
import Icon from "./icons";

export default function TopNav() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading } = useAuth();
  const [query, setQuery] = useState("");

  const role = getRole(user);
  const links = [...NAV_ITEMS, ...extraLinks(role)];

  function handleSearch(e: FormEvent) {
    e.preventDefault();
    const q = query.trim();
    router.push(q ? `/cari?q=${encodeURIComponent(q)}` : "/cari");
  }

  return (
    <header className="sticky top-0 z-40 hidden border-b border-stone-200 bg-white/90 backdrop-blur md:block">
      <div className="mx-auto flex h-16 w-full max-w-6xl items-center gap-6 px-6">
        <Link href="/" className="font-serif text-xl font-bold text-stone-900">
          DapurLens<span className="text-brand">.</span>
        </Link>

        <nav aria-label="Navigasi utama" className="flex items-center gap-1">
          {links.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive(pathname, item.href) ? "page" : undefined}
              className={`rounded-full px-3.5 py-1.5 text-sm font-semibold transition ${
                isActive(pathname, item.href)
                  ? "bg-brand-soft text-brand"
                  : "text-stone-600 hover:text-stone-900"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <form onSubmit={handleSearch} className="ml-auto flex max-w-xs flex-1 items-center gap-2 rounded-full bg-stone-100 px-4 py-2">
          <Icon name="search" size={16} />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Cari resep atau daerah..."
            className="w-full bg-transparent text-sm text-stone-900 outline-none placeholder:text-stone-400"
          />
        </form>

        <Link
          href="/pindai"
          className="flex items-center gap-2 rounded-full bg-brand px-4 py-2 text-sm font-bold text-white transition hover:bg-brand-dark"
        >
          <Icon name="scan" size={16} />
          Pindai
        </Link>

        {!loading &&
          (user ? (
            <Link
              href="/saya"
              aria-label="Akun saya"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-soft text-sm font-bold text-brand"
            >
              {user.name.charAt(0).toUpperCase()}
            </Link>
          ) : (
            <div className="flex items-center gap-2">
              <Link href="/login" className="text-sm font-bold text-brand">
                Masuk
              </Link>
              <Link href="/register" className="rounded-full border border-brand px-3.5 py-1.5 text-sm font-bold text-brand">
                Daftar
              </Link>
            </div>
          ))}
      </div>
    </header>
  );
}