from pathlib import Path

from fastapi import UploadFile

from app.settings import settings


class FileManager:
    def __init__(self):
        self.directory = settings.upload_directory
        self.directory.mkdir(parents=True, exist_ok=True)

    async def save(self, file: UploadFile) -> Path:
        destination = self.directory / Path(file.filename).name

        try:
            with destination.open("xb") as saved_file:
                saved_file.write(await file.read())
        except FileExistsError:
            raise
        except Exception:
            destination.unlink(missing_ok=True)
            raise

        return destination

    def read(self, file_path: Path) -> str:
        return file_path.read_text(encoding="utf-8-sig")

    def read_lines(self, file_path: Path) -> list[str]:
        return self.read(file_path).splitlines()

    def delete(self, file_path: Path) -> None:
        file_path.unlink(missing_ok=True)
