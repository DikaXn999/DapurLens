export type DetectionStatus = "MATCHED" | "UNCERTAIN" | "NOT_RECOGNIZED";

export interface FoodBrief {
  slug: string;
  name: string;
  region?: string;
  emoji?: string;
  gradientFrom?: string;
  gradientTo?: string;
}

export interface HistoryCandidate {
  food: FoodBrief;
  confidence: number;
}

export interface HistoryItem {
  id: number;
  image_id?: number;
  status: DetectionStatus;
  confidence: number;
  createdAt: string;
  best_recipe_slug?: string | null;
  best_recipe_name?: string | null;
  food: FoodBrief | null;
  candidates: HistoryCandidate[];
}