import { Food, RecognitionCandidate } from "@/types/food";

export type DetectionStatus = "MATCHED" | "UNCERTAIN" | "NOT_RECOGNIZED";

export interface DetectionSummary {
  id: number;
  image_id: number;
  status: DetectionStatus;
  confidence: number;
  best_recipe_slug: string | null;
  best_recipe_name: string | null;
  created_at: string | null;
}

export interface DetectionDetail {
  id: number;
  image_id: number;
  status: DetectionStatus;
  confidence: number;
  best_recipe: Food | null;
  candidates: RecognitionCandidate[];
  message: string;
  created_at: string | null;
}

export const STATUS_LABEL: Record<DetectionStatus, string> = {
  MATCHED: "Dikenali",
  UNCERTAIN: "Belum pasti",
  NOT_RECOGNIZED: "Tidak dikenali",
};

export const STATUS_STYLE: Record<DetectionStatus, string> = {
  MATCHED: "bg-emerald-50 text-emerald-700",
  UNCERTAIN: "bg-amber-50 text-amber-800",
  NOT_RECOGNIZED: "bg-stone-100 text-stone-600",
};

export function formatDate(value: string | null): string {
  if (!value) return "-";
  return new Date(value).toLocaleString("id-ID", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}