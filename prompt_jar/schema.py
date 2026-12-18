from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class PromptVersion(BaseModel):
    version: int = Field(ge=1, description="Version number, starting at 1")
    content: str = Field(min_length=1, description="The prompt content")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="ISO timestamp")
    message: Optional[str] = Field(default=None, description="Optional version message")


class Prompt(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$", description="Lowercase alphanumeric ID with hyphens")
    name: str = Field(min_length=1, max_length=100, description="Human-readable name")
    description: Optional[str] = Field(default=None, max_length=500, description="Optional description")
    tags: list[str] = Field(default_factory=list, description="List of tags for categorization")
    versions: list[PromptVersion] = Field(default_factory=list, description="Version history")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, v):
        if isinstance(v, str):
            return [t.strip().lower() for t in v.split(",") if t.strip()]
        if isinstance(v, list):
            return [t.strip().lower() for t in v if t.strip()]
        return []

    @property
    def current_version(self) -> Optional[PromptVersion]:
        return self.versions[-1] if self.versions else None

    @property
    def latest_content(self) -> Optional[str]:
        return self.current_version.content if self.current_version else None

    def add_version(self, content: str, message: Optional[str] = None) -> PromptVersion:
        next_version = len(self.versions) + 1
        version = PromptVersion(version=next_version, content=content, message=message)
        self.versions.append(version)
        self.updated_at = datetime.utcnow()
        return version


class PromptJar(BaseModel):
    prompts: dict[str, Prompt] = Field(default_factory=dict)

    def add_prompt(self, prompt: Prompt) -> None:
        if prompt.id in self.prompts:
            raise ValueError(f"Prompt with id '{prompt.id}' already exists")
        self.prompts[prompt.id] = prompt

    def get_prompt(self, prompt_id: str) -> Optional[Prompt]:
        return self.prompts.get(prompt_id)

    def update_prompt(self, prompt_id: str, **kwargs) -> Optional[Prompt]:
        prompt = self.prompts.get(prompt_id)
        if not prompt:
            return None
        for key, value in kwargs.items():
            if hasattr(prompt, key) and key not in ("id", "versions", "created_at"):
                setattr(prompt, key, value)
        prompt.updated_at = datetime.utcnow()
        return prompt

    def delete_prompt(self, prompt_id: str) -> bool:
        if prompt_id in self.prompts:
            del self.prompts[prompt_id]
            return True
        return False

    def search(self, query: str, tags: Optional[list[str]] = None) -> list[Prompt]:
        query_lower = query.lower()
        tag_set = set(t.lower() for t in tags) if tags else None

        results = []
        for prompt in self.prompts.values():
            match = False

            if query_lower in prompt.name.lower():
                match = True
            elif prompt.description and query_lower in prompt.description.lower():
                match = True
            elif prompt.current_version and query_lower in prompt.current_version.content.lower():
                match = True

            if match and tag_set:
                prompt_tags = set(prompt.tags)
                if not tag_set.issubset(prompt_tags):
                    match = False

            if match:
                results.append(prompt)

        return results

    def list_all(self) -> list[Prompt]:
        return list(self.prompts.values())

    def export_json(self) -> dict:
        return {
            "version": 1,
            "exported_at": datetime.utcnow().isoformat(),
            "prompts": {
                pid: prompt.model_dump(mode="json") for pid, prompt in self.prompts.items()
            }
        }

    @classmethod
    def import_json(cls, data: dict) -> "PromptJar":
        jar = cls()
        for pid, pdata in data.get("prompts", {}).items():
            versions = [
                PromptVersion(**v) for v in pdata.get("versions", [])
            ]
            prompt = Prompt(
                id=pdata["id"],
                name=pdata["name"],
                description=pdata.get("description"),
                tags=pdata.get("tags", []),
                versions=versions,
                created_at=datetime.fromisoformat(pdata["created_at"]),
                updated_at=datetime.fromisoformat(pdata["updated_at"]),
            )
            jar.prompts[pid] = prompt
        return jar