import Link from "next/link";
import { Food } from "@/types/food";

type Props = { food: Food; onClick?: () => void };

// Kartu horizontal: gambar di kiri, teks di kanan (sesuai layar "Search page found").
export default function FoodListItem({ food, onClick }: Props) {
  const isViral = food.tags.includes("viral");
  const isRegional = food.tags.includes("daerah");

  return (
    <Link
      href={`/resep/${food.slug}`}
      onClick={onClick}
      className="flex gap-3.5 rounded-2xl border border-stone-200 bg-white p-2.5 transition hover:shadow-md"
    >
      <div
        className="flex h-24 w-24 shrink-0 items-center justify-center rounded-xl text-4xl"
        style={{ background: `linear-gradient(135deg, ${food.gradientFrom}, ${food.gradientTo})` }}
      >
        {food.emoji}
      </div>

      <div className="flex min-w-0 flex-1 flex-col py-0.5">
        <h3 className="truncate font-bold text-stone-900">{food.name}</h3>
        <p className="text-xs font-semibold text-brand">{food.region}</p>
        <p className="mt-1 line-clamp-2 text-xs text-stone-500">{food.description}</p>

        <div className="mt-auto flex gap-1.5 pt-1.5">
          {isViral && (
            <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">Viral</span>
          )}
          {isRegional && (
            <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
              Khas daerah
            </span>
          )}
        </div>
      </div>
    </Link>
  );
}