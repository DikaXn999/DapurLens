"use client";

import { useState } from "react";
import Link from "next/link";
import { Food } from "@/types/food";

type Props = { food: Food };

export default function FoodCard({ food }: Props) {
  const [imgIdx, setImgIdx] = useState(0);

  const badgeLabel = food.tags.includes("viral")
    ? "Viral"
    : food.tags.includes("daerah")
      ? "Khas daerah"
      : null;
  const badgeColor = food.tags.includes("viral")
    ? "bg-amber-100 text-amber-800"
    : "bg-emerald-100 text-emerald-800";

  const imageCandidates = [
    `/images/foods/${food.slug}.jpg`,
    `/images/foods/${food.slug}.jpeg`,
    `/images/foods/${food.slug}.png`,
  ];

  const currentSrc = imageCandidates[imgIdx];

  return (
    <Link
      href={`/resep/${food.slug}`}
      className="group block overflow-hidden rounded-2xl border border-stone-200 bg-white transition hover:-translate-y-0.5 hover:shadow-lg"
    >
      <div
        className="relative flex h-28 w-full items-center justify-center overflow-hidden text-4xl"
        style={{ background: `linear-gradient(135deg, ${food.gradientFrom}, ${food.gradientTo})` }}
      >
        {badgeLabel && (
          <span
            className={`absolute left-2 top-2 z-10 rounded-full px-2.5 py-1 text-xs font-bold ${badgeColor}`}
          >
            {badgeLabel}
          </span>
        )}

        {currentSrc ? (
          <img
            src={currentSrc}
            alt={food.name}
            onError={() => setImgIdx((prev) => prev + 1)}
            className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
          />
        ) : (
          <span>{food.emoji}</span>
        )}
      </div>

      <div className="p-3">
        <h3 className="font-semibold text-stone-900">{food.name}</h3>
        <p className="mb-1.5 text-xs text-stone-500">{food.region}</p>
        <p className="mb-2 line-clamp-2 text-xs text-stone-500">{food.description}</p>
        <span className="text-xs font-bold text-red-600">Lihat resep</span>
      </div>
    </Link>
  );
}