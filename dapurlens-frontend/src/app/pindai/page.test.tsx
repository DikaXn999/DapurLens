import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ScanPage from "@/app/pindai/page";
import * as api from "@/lib/api";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    ...props
  }: {
    href: string;
    children: React.ReactNode;
  }) => (
    <a href={href} {...props}>
      {children}
    </a>
  ),
}));

vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({
    user: { id: 1, name: "Tester", role: "PENGGUNA" },
    token: "dummy-token",
    loading: false,
    logout: vi.fn(),
  }),
}));

describe("ScanPage - tampilan hasil pindai", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    global.URL.createObjectURL = vi.fn(() => "blob:preview-url");
    global.URL.revokeObjectURL = vi.fn();
  });

  function uploadAndScan() {
    const file = new File(["dummy-image"], "rendang.jpg", {
      type: "image/jpeg",
    });
    const input = document.querySelector(
      'input[type="file"]'
    ) as HTMLInputElement;
    fireEvent.change(input, { target: { files: [file] } });
    fireEvent.click(screen.getByRole("button", { name: "Pindai" }));
  }

  it("menampilkan nama, keyakinan, dan tautan resep saat MATCHED", async () => {
    vi.spyOn(api, "recognizeFood").mockResolvedValueOnce({
      status: "MATCHED",
      matched: true,
      confidence: 0.94,
      message: "Cocok dengan resep",
      guestRemaining: null,
      candidates: [],
      food: {
        slug: "rendang-padang",
        name: "Rendang Padang",
        region: "Sumatera Barat",
        tags: ["daerah"],
        emoji: "🍖",
        description: "Masakan daging khas Minangkabau",
        gradientFrom: "#F3B6A8",
        gradientTo: "#E39C90",
        ingredients: ["Daging sapi", "Santan"],
        steps: ["Masak hingga kering"],
        ownerId: 1,
      },
    });

    render(<ScanPage />);
    uploadAndScan();

    await waitFor(() => {
      expect(screen.getByText("Rendang Padang")).toBeInTheDocument();
      expect(screen.getByText(/Cocok 94%/i)).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: /Rendang Padang/i })
      ).toHaveAttribute("href", "/resep/rendang-padang");
    });
  });

  it("menampilkan daftar alternatif yang bisa dibuka saat UNCERTAIN", async () => {
    vi.spyOn(api, "recognizeFood").mockResolvedValueOnce({
      status: "UNCERTAIN",
      matched: false,
      confidence: 0.52,
      message: "Beberapa makanan memiliki kemiripan visual.",
      guestRemaining: null,
      food: null,
      candidates: [
        { slug: "soto-ayam", name: "Soto Ayam", confidence: 0.52 },
        { slug: "soto-lamongan", name: "Soto Lamongan", confidence: 0.41 },
      ],
    });

    render(<ScanPage />);
    uploadAndScan();

    await waitFor(() => {
      expect(
        screen.getByText(/Hasil pengenalan belum pasti/i)
      ).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: /Soto Ayam/i })
      ).toHaveAttribute("href", "/resep/soto-ayam");
      expect(
        screen.getByRole("link", { name: /Soto Lamongan/i })
      ).toHaveAttribute("href", "/resep/soto-lamongan");
    });
  });

  it("menampilkan pesan dan tautan cari manual saat NOT_RECOGNIZED", async () => {
    vi.spyOn(api, "recognizeFood").mockResolvedValueOnce({
      status: "NOT_RECOGNIZED",
      matched: false,
      confidence: 0.1,
      message: "Objek pada foto bukan makanan yang dikenali.",
      guestRemaining: null,
      food: null,
      candidates: [],
    });

    render(<ScanPage />);
    uploadAndScan();

    await waitFor(() => {
      expect(
        screen.getByText("Makanan belum dikenali")
      ).toBeInTheDocument();
      expect(
        screen.getByText(/Objek pada foto bukan makanan yang dikenali/i)
      ).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: /Cari manual/i })
      ).toBeInTheDocument();
    });
  });

  it("menampilkan pesan khusus saat layanan gagal (503)", async () => {
    vi.spyOn(api, "recognizeFood").mockRejectedValueOnce(
      new api.ApiError("Layanan AI sedang sibuk", 503)
    );

    render(<ScanPage />);
    uploadAndScan();

    await waitFor(() => {
      expect(
        screen.getByText(/Layanan pemindaian gagal/i)
      ).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: /Coba Pindai Lagi/i })
      ).toBeInTheDocument();
    });
  });

  it("menampilkan modal khusus saat kuota habis (429)", async () => {
    vi.spyOn(api, "recognizeFood").mockRejectedValueOnce(
      new api.ApiError("Kuota habis", 429)
    );

    render(<ScanPage />);
    uploadAndScan();

    await waitFor(() => {
      expect(
        screen.getByText("Pindai gratis sudah habis")
      ).toBeInTheDocument();
    });
  });
});