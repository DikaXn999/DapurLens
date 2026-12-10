export type FoodTag = "viral" | "daerah" | "western";

export interface Food {
  slug: string;
  name: string;
  region: string;
  tags: FoodTag[];
  emoji: string;
  description: string;
  gradientFrom: string;
  gradientTo: string;
  ingredients: string[];
  steps: string[];
  ownerId: number | null;
  view_count?: number;
}

// Data yang dikirim form saat membuat/mengubah resep. Slug dibuat backend,
// sedangkan emoji dan warna gradien dikirim dari form.
export type FoodInput = Omit<Food, "slug" | "ownerId">;

export interface RecognitionCandidate {
  slug: string;
  name: string;
  confidence: number;
}

export interface RecognitionResult {
  status: "MATCHED" | "UNCERTAIN" | "NOT_RECOGNIZED";	
  matched: boolean;
  food: Food | null;
  confidence: number;
  candidates: RecognitionCandidate[];
  message: string;
  // Sisa jatah pindai gratis; hanya terisi untuk guest (null = user login, tanpa batas).
  guestRemaining: number | null;
}

