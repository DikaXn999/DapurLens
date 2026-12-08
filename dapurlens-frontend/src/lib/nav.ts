import { User } from "@/types/user";

export type Role = "guest" | "pengguna" | "kreator" | "admin";

// Belum login = guest. Kalau backend belum mengirim role, anggap pengguna.
export function getRole(user?: { role?: string } | null): Role {
  const normalized = user?.role?.toLowerCase();
  if (normalized === "pengguna" || normalized === "kreator" || normalized === "admin") {
    return normalized;
  }
  return "guest";
}

export type NavIcon = "home" | "search" | "history" | "user";

// Empat tab utama, sama untuk semua peran (sesuai Figma).
export const NAV_ITEMS: { href: string; label: string; icon: NavIcon }[] = [
  { href: "/", label: "Beranda", icon: "home" },
  { href: "/cari", label: "Cari", icon: "search" },
  { href: "/riwayat", label: "Riwayat", icon: "history" },
  { href: "/saya", label: "Saya", icon: "user" },
];

// Tautan tambahan di header desktop. Di HP, menu ini ada di halaman Saya.
export function extraLinks(role: Role): { href: string; label: string }[] {
  if (role === "kreator") return [{ href: "/studio", label: "Studio" }];
  if (role === "admin") return [{ href: "/admin", label: "Admin" }];
  return [];
}

export function isActive(pathname: string, href: string): boolean {
  return href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(href + "/");
}