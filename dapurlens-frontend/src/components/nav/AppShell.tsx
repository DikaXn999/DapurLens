"use client";

import { ReactNode } from "react";
import { usePathname } from "next/navigation";
import TopNav from "./TopNav";
import BottomNav from "./BottomNav";

// Halaman ini tampil penuh tanpa navigasi (sesuai desain Login/Register di Figma).
const NO_NAV = ["/login", "/register"];

export default function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const hideNav = NO_NAV.some((p) => pathname === p || pathname.startsWith(p + "/"));

  if (hideNav) return <>{children}</>;

  return (
    <>
      <TopNav />
      {/* pb-28 di HP supaya konten tidak tertutup navbar melayang */}
      <div className="flex-1 pb-28 md:pb-10">{children}</div>
      <BottomNav />
    </>
  );
}