"use client";

import Link from "next/link";
import { useAuth } from "@/context/AuthContext";
import { canManageRecipe } from "@/lib/permissions";
import DeleteButton from "./DeleteButton";

type Props = { slug: string; ownerId: number | null };

export default function RecipeActions({ slug, ownerId }: Props) {
  const { user, loading } = useAuth();

  // Selagi AuthContext masih mengecek token tersimpan, jangan render apa-apa
  // dulu, supaya tombol tidak "berkedip" muncul-hilang.
  // Tombol hanya muncul untuk Admin atau pemilik resep. Ini cuma soal tampilan;
  // backend tetap menolak (403) kalau ada yang memanggil API langsung.
  if (loading || !canManageRecipe(user, { ownerId })) return null;

  return (
    <div className="flex gap-2">
      <Link
        href={`/resep/${slug}/edit`}
        className="rounded-xl border border-stone-200 bg-white px-3 py-2 text-xs font-bold text-stone-700"
      >
        Edit
      </Link>
      <DeleteButton slug={slug} />
    </div>
  );
}