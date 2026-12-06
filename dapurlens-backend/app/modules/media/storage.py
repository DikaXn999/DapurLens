
from abc import ABC, abstractmethod
from pathlib import Path
from uuid import uuid4


class StorageAdapter(ABC):
    """Kontrak untuk penyimpanan file."""

    @abstractmethod
    def put(self, file_bytes: bytes, content_type: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def get(self, storage_key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        raise NotImplementedError


class LocalStorageAdapter(StorageAdapter):
    """Implementasi penyimpanan file pada server lokal."""

    EXTENSIONS = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }

    def __init__(self, base_dir: Path | None = None):
        self.base_dir = base_dir or (
            Path(__file__).resolve().parents[3]
            / "storage"
            / "uploads"
        )

    def put(self, file_bytes: bytes, content_type: str) -> str:
        extension = self.EXTENSIONS.get(content_type)

        if extension is None:
            raise ValueError("Format gambar tidak didukung")

        if not file_bytes:
            raise ValueError("File gambar kosong")

        self.base_dir.mkdir(parents=True, exist_ok=True)

        storage_key = f"{uuid4().hex}{extension}"
        file_path = self.base_dir / storage_key
        file_path.write_bytes(file_bytes)

        return storage_key

    def get(self, storage_key: str) -> bytes:
        file_path = (self.base_dir / storage_key).resolve()

        if file_path.parent != self.base_dir.resolve():
            raise ValueError("Storage key tidak valid")

        if not file_path.is_file():
            raise FileNotFoundError("File gambar tidak ditemukan")

        return file_path.read_bytes()

    def delete(self, storage_key: str) -> None:
        file_path = (self.base_dir / storage_key).resolve()

        if file_path.parent != self.base_dir.resolve():
            raise ValueError("Storage key tidak valid")

        file_path.unlink(missing_ok=True)
