import { notFound } from "next/navigation";
import Link from "next/link";
import { getFoodBySlug } from "@/lib/api";
import RecipeActions from "@/components/RecipeActions";

type Props = { params: Promise<{ slug: string }> };

export const dynamic = "force-dynamic";

export default async function RecipeDetailPage({ params }: Props) {
  const { slug } = await params;
  const food = await getFoodBySlug(slug);

  if (!food) {
    notFound();
  }

  return (
    <div className="min-h-screen bg-stone-50 pb-10">
      <main className="mx-auto w-full max-w-md px-4 pt-4 md:max-w-3xl md:px-6 lg:max-w-6xl">
        <div className="mb-4 flex items-center justify-between">
          <Link href="/" className="inline-flex items-center gap-1 text-sm font-semibold text-[#C1272D]">
            &larr; Kembali ke jelajah resep
          </Link>
          <RecipeActions slug={food.slug} ownerId={food.ownerId} />
        </div>

        <div
          className="mb-4 flex h-40 items-center justify-center rounded-2xl text-6xl shadow-md"
          style={{ background: `linear-gradient(135deg, ${food.gradientFrom}, ${food.gradientTo})` }}
        >
          {food.emoji}
        </div>

        <div className="mb-1 flex flex-wrap gap-1.5">
          {food.tags.map((tag) => (
            <span
              key={tag}
              className={`rounded-full px-2.5 py-1 text-xs font-bold ${
                tag === "viral" ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-800"
              }`}
            >
              {tag === "viral" ? "Viral" : "Khas daerah"}
            </span>
          ))}
        </div>

        <h1 className="mt-2 font-serif text-2xl font-bold text-stone-900">{food.name}</h1>
        <p className="mb-1 text-sm text-stone-500">{food.region}</p>
        <p className="mb-6 text-sm text-stone-600">{food.description}</p>

        <section className="mb-6">
          <h2 className="mb-2 flex items-center gap-1.5 text-base font-bold text-stone-900">
            <span className="h-4 w-1 rounded-full bg-[#C1272D]" /> Bahan-bahan
          </h2>
          <ul className="list-disc space-y-1 pl-5 text-sm text-stone-700">
            {food.ingredients.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        </section>

        <section>
          <h2 className="mb-2 flex items-center gap-1.5 text-base font-bold text-stone-900">
            <span className="h-4 w-1 rounded-full bg-[#C1272D]" /> Langkah Memasak
          </h2>
          <ol className="list-decimal space-y-2 pl-5 text-sm text-stone-700">
            {food.steps.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
        </section>
      </main>
    </div>
  );
}
