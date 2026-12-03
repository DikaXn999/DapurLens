import { Role, User, ViewerRole } from "@/types/user";
import { Food } from "@/types/food";

// PENTING: fungsi di file ini hanya menentukan apa yang DITAMPILKAN (lencana,
// tombol muncul/sembunyi). Penolakan yang sebenarnya dilakukan backend (403).
// Fungsi lain (canCreateRecipe, canManageRecipe) menyusul di tahap Kreator.

export const ROLE_LABELS: Record<ViewerRole, string> = {
  GUEST: "Tamu",
  PENGGUNA: "Pengguna",
  KREATOR: "Kreator",
  ADMIN: "Admin",
};

export function getViewerRole(user: User | null): ViewerRole {
  return user ? user.role : "GUEST";
}

export function hasRole(user: User | null, ...roles: Role[]): boolean {
  return !!user && roles.includes(user.role);
}

// Pengguna & Kreator boleh mengunggah resep. Admin tidak (fokusnya moderasi).
export function canCreateRecipe(user: User | null): boolean {
  return hasRole(user, "PENGGUNA", "KREATOR");
}

// Admin: semua resep. Selain itu: hanya pemilik resep itu sendiri.
// Harus selalu sama dengan can_manage_food di backend/app/auth.py.
export function canManageRecipe(user: User | null, food: Pick<Food, "ownerId">): boolean {
  if (!user) return false;
  if (user.role === "ADMIN") return true;
  return food.ownerId !== null && food.ownerId === user.id;
}