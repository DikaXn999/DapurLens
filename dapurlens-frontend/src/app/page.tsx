import { getFoods } from "@/lib/api";
import HomeView from "@/components/HomeView";

export const dynamic = "force-dynamic";

export default async function Home() {
  const foods = await getFoods();

  // Resep pilihan berganti tiap hari: urutannya diputar berdasarkan hari ke-berapa dalam setahun.
  const now = new Date();
  const dayOfYear = Math.floor((now.getTime() - Date.UTC(now.getUTCFullYear(), 0, 0)) / 86_400_000);
  const featured = foods.length > 0 ? foods[dayOfYear % foods.length] : null;

  return <HomeView foods={foods} featured={featured} />;
}