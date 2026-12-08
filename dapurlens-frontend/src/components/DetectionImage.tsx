"use client";

import { useEffect, useState } from "react";
import { getImageBlob } from "@/lib/api";

type Props = {
  imageId: number;
  token: string;
  className?: string;
};

export default function DetectionImage({ imageId, token, className }: Props) {
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let objectUrl: string | null = null;
    let cancelled = false;

    getImageBlob(imageId, token)
      .then((blob) => {
        if (cancelled) return;
        objectUrl = URL.createObjectURL(blob);
        setSrc(objectUrl);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });

    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [imageId, token]);

  if (failed) {
    return (
      <div
        className={`flex items-center justify-center bg-stone-100 text-xs text-stone-400 ${className ?? ""}`}
      >
        Foto tidak tersedia
      </div>
    );
  }

  if (!src) {
    return <div className={`animate-pulse bg-stone-200 ${className ?? ""}`} />;
  }

  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={src} alt="Foto pindai" className={`object-cover ${className ?? ""}`} />
  );
}