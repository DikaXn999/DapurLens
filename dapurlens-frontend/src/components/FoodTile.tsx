"use client";

import { useState } from "react";
import Link from "next/link";
import { Food } from "@/types/food";

// Kartu persegi untuk baris geser di Home (bukan daftar horizontal seperti di Search).
export default function FoodTile({ food }: { food: Food }) {
  const [imgIdx, setImgIdx] = useState(0);

  const imageCandidates = [
    `/images/foods/${food.slug}.jpg`,
    `/images/foods/${food.slug}.jpeg`,
    `/images/foods/${food.slug}.png`,
  ];

  const hasMoreImages = imgIdx < imageCandidates.length;

  return (
    <Link href={`/resep/${food.slug}`} className="group block w-40 shrink-0 snap-start md:w-auto">
      <div
        className="relative flex aspect-square w-full items-center justify-center overflow-hidden rounded-2xl text-5xl transition group-hover:shadow-md"
        style={{ background: `linear-gradient(135deg, ${food.gradientFrom}, ${food.gradientTo})` }}
      >
        {hasMoreImages ? (
          <img
            src={imageCandidates[imgIdx]}
            alt={food.name}
            onError={() => setImgIdx((prev) => prev + 1)}
            className="h-full w-full object-cover text-xs text-transparent transition duration-300 group-hover:scale-105"
          />
        ) : (
          <span>{food.emoji}</span>
        )}

        {food.tags.includes("viral") && (
          <span className="absolute left-2 top-2 z-10 rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-brand">
            Viral
          </span>
        )}
      </div>
      <h3 className="mt-2 truncate text-sm font-bold text-stone-900">{food.name}</h3>
      <p className="truncate text-xs text-stone-500">{food.region}</p>
    </Link>
  );
}