"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV_ITEMS, isActive } from "@/lib/nav";
import Icon from "./icons";

export default function BottomNav() {
  const pathname = usePathname();
  const left = NAV_ITEMS.slice(0, 2);
  const right = NAV_ITEMS.slice(2);

  const renderItem = (item: (typeof NAV_ITEMS)[number]) => {
    const active = isActive(pathname, item.href);
    return (
      <Link
        key={item.href}
        href={item.href}
        aria-current={active ? "page" : undefined}
        className={`flex min-w-14 flex-col items-center gap-0.5 rounded-xl px-2.5 py-1.5 text-[10px] font-semibold transition ${
          active ? "bg-brand-soft text-brand" : "text-stone-500"
        }`}
      >
        <Icon name={item.icon} size={22} />
        {item.label}
      </Link>
    );
  };

  return (
    <nav
      aria-label="Navigasi utama"
      className="fixed inset-x-0 bottom-0 z-40 px-8 pb-[max(1rem,env(safe-area-inset-bottom))] md:hidden"
    >
      <div className="relative mx-auto flex h-16 max-w-sm items-center justify-between rounded-full border border-stone-200 bg-white/90 px-3 shadow-lg shadow-black/10 backdrop-blur">
        {left.map(renderItem)}

        {/* Ruang kosong di tengah untuk tombol pindai */}
        <div className="w-16" />

        <Link
          href="/pindai"
          aria-label="Pindai makanan dari foto"
          className={`absolute -top-5 left-1/2 flex h-14 w-14 -translate-x-1/2 items-center justify-center rounded-full text-white shadow-lg shadow-brand/40 ring-4 ring-[#f7f5f5] transition active:scale-95 ${
            isActive(pathname, "/pindai") ? "bg-brand-dark" : "bg-brand"
          }`}
        >
          <Icon name="scan" size={28} />
        </Link>

        {right.map(renderItem)}
      </div>
    </nav>
  );
}