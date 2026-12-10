import { Food, FoodInput, RecognitionResult } from "@/types/food";
import { DetectionDetail, DetectionSummary } from "@/types/detection";
import { AuthResponse, User } from "@/types/user";
import { HistoryItem } from "@/types/history";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type ListParams = { tag?: string; q?: string };

// Error yang membawa kode status HTTP, supaya UI bisa membedakan
// 401 (sesi habis) dan 429 (jatah pindai guest habis).
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

// Validasi file pindai
export const MAX_IMAGE_SIZE = 5 * 1024 * 1024;

export const ALLOWED_IMAGE_TYPES = [
  "image/jpeg",
  "image/png",
  "image/webp",
] as const;

export function validateScanFile(file: File): string | null {
  if (
    !ALLOWED_IMAGE_TYPES.includes(
      file.type as (typeof ALLOWED_IMAGE_TYPES)[number]
    )
  ) {
    return "Format gambar harus JPEG, PNG, atau WebP.";
  }

  if (file.size > MAX_IMAGE_SIZE) {
    return "Ukuran gambar maksimal 5 MB.";
  }

  if (file.size === 0) {
    return "File gambar tidak boleh kosong.";
  }

  return null;
}

async function errorFrom(res: Response, fallback: string): Promise<ApiError> {
  const body = await res.json().catch(() => null);
  // Error validasi FastAPI (422) berbentuk array, bukan teks -> pakai fallback.
  const detail = typeof body?.detail === "string" ? body.detail : fallback;
  return new ApiError(detail, res.status);
}

// --- Identitas guest (untuk kuota pindai gratis) ---

const GUEST_ID_KEY = "dapurlens_guest_id";

// Id acak per browser, dikirim ke backend lewat header X-Guest-Id. Angka
// kuotanya sendiri disimpan di server, bukan di sini.
export function getGuestId(): string {
  let id = localStorage.getItem(GUEST_ID_KEY);
  if (!id) {
    // crypto.randomUUID hanya ada di konteks aman (https / localhost). Saat
    // dites dari HP lewat IP jaringan lokal (http) fungsinya tidak ada.
    id =
      typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
        ? crypto.randomUUID()
        : `g-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
    localStorage.setItem(GUEST_ID_KEY, id);
  }
  return id;
}

export async function getGuestScanQuota(): Promise<{ limit: number; remaining: number }> {
  const res = await fetch(`${API_URL}/api/guest/scan-quota`, {
    headers: { "X-Guest-Id": getGuestId() },
  });
  if (!res.ok) throw await errorFrom(res, "Gagal mengambil sisa jatah pindai");
  return res.json();
}

// --- Kuota guest di localStorage (3x per browser) ---

export const GUEST_QUOTA_LIMIT = 3;
const GUEST_QUOTA_REMAINING_KEY = "dapurlens_guest_quota_remaining";

export function getLocalGuestQuotaRemaining(): number {
  if (typeof window === "undefined") return GUEST_QUOTA_LIMIT;

  const raw = localStorage.getItem(GUEST_QUOTA_REMAINING_KEY);
  if (raw === null) {
    localStorage.setItem(GUEST_QUOTA_REMAINING_KEY, String(GUEST_QUOTA_LIMIT));
    return GUEST_QUOTA_LIMIT;
  }

  const parsed = Number.parseInt(raw, 10);
  if (Number.isNaN(parsed) || parsed < 0) {
    localStorage.setItem(GUEST_QUOTA_REMAINING_KEY, String(GUEST_QUOTA_LIMIT));
    return GUEST_QUOTA_LIMIT;
  }

  return parsed;
}

export function setLocalGuestQuotaRemaining(remaining: number): number {
  const clamped = Math.max(0, Math.min(GUEST_QUOTA_LIMIT, remaining));
  if (typeof window !== "undefined") {
    localStorage.setItem(GUEST_QUOTA_REMAINING_KEY, String(clamped));
  }
  return clamped;
}

export function decrementLocalGuestQuota(): number {
  const current = getLocalGuestQuotaRemaining();
  return setLocalGuestQuotaRemaining(current - 1);
}

// token ada -> user login: tanpa batas pindai.
// token null -> guest: dibatasi (backend membalas 429 kalau jatah habis).
export async function recognizeFood(
  file: File,
  token: string | null = null
): Promise<RecognitionResult> {
  const validationError = validateScanFile(file);

  if (validationError) {
    throw new Error(validationError);
  }

  const formData = new FormData();
  formData.append("image", file);

  const res = await fetch(`${API_URL}/api/vision/recognize`, {
    method: "POST",
    headers: token
      ? { Authorization: `Bearer ${token}` }
      : { "X-Guest-Id": getGuestId() },
    body: formData,
  });

  if (!res.ok) throw await errorFrom(res, "Gagal memindai foto");
  return res.json();
}

export async function getFoods(params: ListParams = {}): Promise<Food[]> {
  try {
    const url = new URL("/api/foods", API_URL);
    if (params.tag) url.searchParams.set("tag", params.tag);
    if (params.q) url.searchParams.set("q", params.q);
    const res = await fetch(url.toString(), { cache: "no-store" });
    if (!res.ok) return [];
    const data = await res.json();
    return Array.isArray(data) ? data : [];
  } catch {
    // Backend sedang tidak online / tidak terjangkau -> kembalikan list kosong agar halaman tidak crash
    return [];
  }
}

export async function getFoodBySlug(slug: string): Promise<Food | null> {
  try {
    const res = await fetch(`${API_URL}/api/foods/${slug}`, { cache: "no-store" });
    if (res.status === 404 || !res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

// Fungsi-fungsi di bawah ini dipanggil dari CLIENT COMPONENT (browser),
// bukan dari server component seperti getFoods/getFoodBySlug di atas.
// Tiga fungsi mutasi (create/update/delete) sekarang WAJIB menerima "token"
// -- tanpa itu, backend akan menolak dengan 401 (lihat perubahan main.py).

export async function createFood(input: FoodInput, token: string): Promise<Food> {
  const res = await fetch(`${API_URL}/api/foods`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(input),
  });
  if (!res.ok) throw new Error("Gagal menyimpan resep baru");
  return res.json();
}

export async function updateFood(slug: string, input: FoodInput, token: string): Promise<Food> {
  const res = await fetch(`${API_URL}/api/foods/${slug}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(input),
  });
  if (!res.ok) throw new Error("Gagal memperbarui resep");
  return res.json();
}

export async function deleteFood(slug: string, token: string): Promise<void> {
  const res = await fetch(`${API_URL}/api/foods/${slug}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Gagal menghapus resep");
}

// --- Auth ---

export async function registerUser(email: string, name: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_URL}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, name, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? "Gagal mendaftar");
  }
  return res.json();
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? "Gagal masuk");
  }
  return res.json();
}

export async function getMe(token: string): Promise<User> {
  const res = await fetch(`${API_URL}/api/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Token tidak valid");
  return res.json();
}

// --- Riwayat pindai (wajib login) ---

export async function getDetections(
  token: string,
  limit = 20,
  offset = 0
): Promise<DetectionSummary[]> {
  const url = new URL("/api/food-detections", API_URL);
  url.searchParams.set("limit", String(limit));
  url.searchParams.set("offset", String(offset));

  const res = await fetch(url.toString(), {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw await errorFrom(res, "Gagal mengambil riwayat pindai");
  return res.json();
}

export async function getDetection(
  id: number,
  token: string
): Promise<DetectionDetail> {
  const res = await fetch(`${API_URL}/api/food-detections/${id}`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw await errorFrom(res, "Gagal mengambil detail riwayat");
  return res.json();
}

// Foto butuh header Authorization, jadi tidak bisa dipasang langsung di <img src>.
export async function getImageBlob(
  imageId: number,
  token: string
): Promise<Blob> {
  const res = await fetch(`${API_URL}/api/images/${imageId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw await errorFrom(res, "Gagal mengambil foto");
  return res.blob();
}

// --- Riwayat pindai (khusus pengguna login) ---
export async function getHistory(token: string): Promise<HistoryItem[]> {
  const res = await fetch(`${API_URL}/api/food-detections`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw await errorFrom(res, "Gagal mengambil riwayat");

  const data = await res.json();
  if (!Array.isArray(data)) return [];

  return data.map((item: any) => ({
    id: item.id,
    image_id: item.image_id,
    status: item.status,
    confidence: item.confidence ?? 0,
    createdAt: item.createdAt ?? item.created_at ?? new Date().toISOString(),
    best_recipe_slug: item.best_recipe_slug ?? null,
    best_recipe_name: item.best_recipe_name ?? null,
    food:
      item.food ??
      (item.best_recipe_slug && item.status !== "NOT_RECOGNIZED"
        ? {
            slug: item.best_recipe_slug,
            name: item.best_recipe_name ?? item.best_recipe_slug,
            region: "",
            emoji: "🍽️",
            gradientFrom: "#f97316",
            gradientTo: "#ef4444",
          }
        : null),
    candidates: Array.isArray(item.candidates) ? item.candidates : [],
  }));
}