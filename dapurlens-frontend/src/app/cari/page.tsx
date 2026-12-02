import { getFoods } from "@/lib/api";
import SearchView from "@/components/SearchView";

export const dynamic = "force-dynamic";

export default async function CariPage({ searchParams }: { searchParams: Promise<{ q?: string }> }) {
  const { q } = await searchParams;
  const foods = await getFoods();

  return (
    <main className="mx-auto w-full max-w-md px-5 pt-6 md:max-w-3xl md:px-6 lg:max-w-6xl">
      <SearchView foods={foods} initialQuery={q ?? ""} />
    </main>
  );
}