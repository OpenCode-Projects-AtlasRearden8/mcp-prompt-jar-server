import json
import sys
from typing import Any

from prompt_jar.schema import Prompt, PromptJar
from prompt_jar.storage import Storage


class PromptJarMCPServer:
    def __init__(self, storage_path: str = "prompts.json"):
        self.storage = Storage(storage_path)
        self.jar: PromptJar = self.storage.load()
        self._cmd_handlers: dict[str, Any] = {
            "list_prompts": self._handle_list_prompts,
            "get_prompt": self._handle_get_prompt,
            "search_prompts": self._handle_search_prompts,
            "add_prompt": self._handle_add_prompt,
            "update_prompt": self._handle_update_prompt,
            "delete_prompt": self._handle_delete_prompt,
            "export": self._handle_export,
        }

    def run(self) -> None:
        print("Prompt Jar MCP Server running on stdio", flush=True)
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                cmd = json.loads(line)
            except json.JSONDecodeError:
                self._send_error(None, "invalid JSON")
                continue
            if not isinstance(cmd, dict):
                self._send_error(None, "command must be a JSON object")
                continue

            cmd_id = cmd.get("id")
            cmd_name = cmd.get("cmd")
            handler = self._cmd_handlers.get(cmd_name)
            if not handler:
                self._send_error(cmd_id, f"unknown command: {cmd_name}")
                continue

            try:
                result = handler(cmd)
                self._send_result(cmd_id, result)
            except Exception as e:
                self._send_error(cmd_id, str(e))

    def _handle_list_prompts(self, cmd: dict[str, Any]) -> dict:
        prompts = self.jar.list_all()
        return {"prompts": [p.model_dump(mode="json") for p in prompts]}

    def _handle_get_prompt(self, cmd: dict[str, Any]) -> dict:
        prompt_id = cmd.get("prompt_id")
        if not prompt_id:
            raise ValueError("prompt_id is required")
        prompt = self.jar.get_prompt(str(prompt_id))
        if prompt is None:
            raise ValueError(f"prompt '{prompt_id}' not found")
        return {"prompt": prompt.model_dump(mode="json")}

    def _handle_search_prompts(self, cmd: dict[str, Any]) -> dict:
        query = str(cmd.get("query", ""))
        tags = cmd.get("tags")
        if tags is not None and not isinstance(tags, list):
            raise ValueError("tags must be a list of strings")
        results = self.jar.search(query, tags)
        return {"results": [p.model_dump(mode="json") for p in results]}

    def _handle_add_prompt(self, cmd: dict[str, Any]) -> dict:
        pdata = cmd.get("prompt")
        if not isinstance(pdata, dict):
            raise ValueError("prompt object is required")
        if not pdata.get("name"):
            raise ValueError("prompt.name is required")

        prompt_id = pdata.get("id")
        if prompt_id and self.jar.get_prompt(str(prompt_id)):
            raise ValueError(f"prompt '{prompt_id}' already exists")

        content = pdata.get("content")
        if not content:
            raise ValueError("prompt.content is required")

        prompt = Prompt(
            id=str(prompt_id) if prompt_id else self._next_id(),
            name=str(pdata["name"]),
            description=pdata.get("description"),
            tags=pdata.get("tags", []),
        )
        prompt.add_version(content)
        self.jar.add_prompt(prompt)
        self.storage.save(self.jar)
        return {"prompt_id": prompt.id, "status": "added", "version": 1}

    def _handle_update_prompt(self, cmd: dict[str, Any]) -> dict:
        prompt_id = cmd.get("prompt_id")
        if not prompt_id:
            raise ValueError("prompt_id is required")
        prompt = self.jar.get_prompt(str(prompt_id))
        if prompt is None:
            raise ValueError(f"prompt '{prompt_id}' not found")

        pdata = cmd.get("prompt", {})
        if "name" in pdata and pdata["name"]:
            prompt.name = str(pdata["name"])
        if "description" in pdata:
            prompt.description = pdata["description"]
        if "tags" in pdata:
            tags = pdata["tags"]
            if not isinstance(tags, list):
                raise ValueError("tags must be a list of strings")
            prompt.tags = [str(t).strip().lower() for t in tags if str(t).strip()]

        content = pdata.get("content")
        if content:
            prompt.add_version(content, message=pdata.get("version_message"))

        prompt.updated_at = __import__("datetime").datetime.utcnow()
        self.storage.save(self.jar)
        cv = prompt.current_version
        return {"prompt_id": prompt.id, "status": "updated", "current_version": cv.model_dump(mode="json") if cv else None}

    def _handle_delete_prompt(self, cmd: dict[str, Any]) -> dict:
        prompt_id = cmd.get("prompt_id")
        if not prompt_id:
            raise ValueError("prompt_id is required")
        if self.jar.delete_prompt(str(prompt_id)):
            self.storage.save(self.jar)
            return {"prompt_id": str(prompt_id), "status": "deleted"}
        raise ValueError(f"prompt '{prompt_id}' not found")

    def _handle_export(self, cmd: dict[str, Any]) -> dict:
        fmt = str(cmd.get("format", "json"))
        if fmt != "json":
            raise ValueError(f"unsupported format: {fmt}")
        return self.jar.export_json()

    def _next_id(self) -> str:
        ids = []
        for pid in self.jar.prompts.keys():
            if pid.startswith("p-"):
                try:
                    ids.append(int(pid[2:]))
                except ValueError:
                    continue
        next_num = max(ids) + 1 if ids else 1
        return f"p-{next_num}"

    def _send_result(self, cmd_id: str | None, result: dict) -> None:
        out: dict[str, Any] = {"id": cmd_id, "result": result}
        print(json.dumps(out), flush=True)

    def _send_error(self, cmd_id: str | None, message: str) -> None:
        out: dict[str, Any] = {"id": cmd_id, "error": message}
        print(json.dumps(out), flush=True)


def main() -> None:
    storage_path = sys.argv[1] if len(sys.argv) > 1 else "prompts.json"
    server = PromptJarMCPServer(storage_path)
    server.run()


if __name__ == "__main__":
    main()