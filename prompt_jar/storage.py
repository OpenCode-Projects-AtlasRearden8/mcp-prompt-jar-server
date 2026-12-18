import json
import os
import fcntl
from pathlib import Path
from typing import Optional

from prompt_jar.schema import PromptJar


class Storage:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock_path = self.path.parent / f".{self.path.name}.lock"

    def load(self) -> PromptJar:
        if not self.path.exists():
            return PromptJar()
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return PromptJar.import_json(data)

    def save(self, jar: PromptJar) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock_fd = open(self._lock_path, "w")
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            tmp_path = self.path.with_suffix(".tmp")
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(jar.export_json(), f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.path)
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            lock_fd.close()