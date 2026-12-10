import { getFoods } from "@/lib/api";
import SearchView from "@/components/SearchView";

export const dynamic = "force-dynamic";

export default async function CariPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; tag?: string }>;
}) {
  const { q, tag } = await searchParams;
  const foods = await getFoods();
  const initialTag = tag === "viral" || tag === "daerah" ? tag : "all";

  return (
    <main className="mx-auto w-full max-w-md px-5 pt-6 md:max-w-3xl md:px-6 lg:max-w-6xl">
      <SearchView foods={foods} initialQuery={q ?? ""} initialTag={initialTag} />
    </main>
  );
}