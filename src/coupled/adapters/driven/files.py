"""Reading and writing files on the local disk."""

from pathlib import Path
from typing import final


@final
class LocalFiles:
    def read(self, path: str) -> str | None:
        try:
            return Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None

    def write(self, path: str, content: str) -> None:
        """Writes the file at path, making the directories above it that aren't there."""
        file = Path(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        _ = file.write_text(content, encoding="utf-8")
