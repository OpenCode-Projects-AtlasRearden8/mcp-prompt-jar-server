import json
import tempfile
import subprocess
import time
from pathlib import Path

import pytest


@pytest.fixture
def temp_prompts_file():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        f.write('{"version": 1, "exported_at": "2024-01-01T00:00:00", "prompts": {}}')
        fname = f.name
    yield fname
    Path(fname).unlink(missing_ok=True)


@pytest.fixture
def server_process(temp_prompts_file):
    proc = subprocess.Popen(
        [sys.executable, "-m", "prompt_jar.server", temp_prompts_file],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(0.2)
    yield proc
    proc.terminate()
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()


def send_cmd(proc: subprocess.Popen, cmd: dict) -> dict:
    proc.stdin.write(json.dumps(cmd) + "\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    while line.strip() and not line.strip().startswith("{"):
        line = proc.stdout.readline()
    return json.loads(line)


def test_list_empty(server_process):
    resp = send_cmd(server_process, {"id": "1", "cmd": "list_prompts"})
    assert resp["id"] == "1"
    assert "result" in resp
    assert resp["result"]["prompts"] == []


def test_add_and_get_prompt(server_process):
    add_resp = send_cmd(server_process, {
        "id": "2",
        "cmd": "add_prompt",
        "prompt": {
            "id": "test-prompt-1",
            "name": "Explain Like Five",
            "description": "Simple explanation with example",
            "tags": ["education", "beginner"],
            "content": "Explain {{topic}} like I'm five years old. Give a step-by-step example and a practice exercise."
        }
    })
    assert add_resp["id"] == "2"
    assert add_resp["result"]["status"] == "added"
    assert add_resp["result"]["prompt_id"] == "test-prompt-1"

    get_resp = send_cmd(server_process, {"id": "3", "cmd": "get_prompt", "prompt_id": "test-prompt-1"})
    assert get_resp["id"] == "3"
    prompt = get_resp["result"]["prompt"]
    assert prompt["id"] == "test-prompt-1"
    assert prompt["name"] == "Explain Like Five"
    assert "education" in prompt["tags"]
    assert "beginner" in prompt["tags"]
    assert len(prompt["versions"]) == 1
    assert prompt["versions"][0]["version"] == 1
    assert "Explain" in prompt["versions"][0]["content"]


def test_update_prompt(server_process):
    send_cmd(server_process, {"id": "4", "cmd": "add_prompt", "prompt": {
        "id": "upd-1", "name": "Old Name", "tags": [], "content": "First version"
    }})

    upd_resp = send_cmd(server_process, {
        "id": "5",
        "cmd": "update_prompt",
        "prompt_id": "upd-1",
        "prompt": {
            "name": "New Name",
            "tags": ["tag1"],
            "content": "Second version",
            "version_message": "Updated content"
        }
    })
    assert upd_resp["id"] == "5"
    assert upd_resp["result"]["status"] == "updated"
    cv = upd_resp["result"]["current_version"]
    assert cv["version"] == 2
    assert cv["content"] == "Second version"
    assert cv["message"] == "Updated content"

    get_resp = send_cmd(server_process, {"id": "6", "cmd": "get_prompt", "prompt_id": "upd-1"})
    prompt = get_resp["result"]["prompt"]
    assert prompt["name"] == "New Name"
    assert prompt["tags"] == ["tag1"]
    assert len(prompt["versions"]) == 2
    assert prompt["versions"][0]["content"] == "First version"
    assert prompt["versions"][1]["content"] == "Second version"


def test_search_prompts(server_process):
    send_cmd(server_process, {"id": "7", "cmd": "add_prompt", "prompt": {
        "id": "search-1", "name": "Python Helper", "tags": ["coding", "python"], "content": "Write Python code for {{task}}"
    }})
    send_cmd(server_process, {"id": "8", "cmd": "add_prompt", "prompt": {
        "id": "search-2", "name": "JS Helper", "tags": ["coding", "javascript"], "content": "Write JS code for {{task}}"
    }})
    send_cmd(server_process, {"id": "9", "cmd": "add_prompt", "prompt": {
        "id": "search-3", "name": "Explain Python", "tags": ["education"], "content": "Explain {{concept}} in Python"
    }})

    search_all = send_cmd(server_process, {"id": "10", "cmd": "search_prompts", "query": "code"})
    assert len(search_all["result"]["results"]) == 2

    search_python = send_cmd(server_process, {"id": "11", "cmd": "search_prompts", "query": "Python"})
    assert len(search_python["result"]["results"]) == 2

    search_tag = send_cmd(server_process, {"id": "12", "cmd": "search_prompts", "query": "", "tags": ["coding"]})
    assert len(search_tag["result"]["results"]) == 2

    search_both = send_cmd(server_process, {"id": "13", "cmd": "search_prompts", "query": "code", "tags": ["python"]})
    assert len(search_both["result"]["results"]) == 1
    assert search_both["result"]["results"][0]["id"] == "search-1"


def test_delete_prompt(server_process):
    send_cmd(server_process, {"id": "14", "cmd": "add_prompt", "prompt": {
        "id": "del-1", "name": "To Delete", "tags": [], "content": "Delete me"
    }})

    del_resp = send_cmd(server_process, {"id": "15", "cmd": "delete_prompt", "prompt_id": "del-1"})
    assert del_resp["id"] == "15"
    assert del_resp["result"]["status"] == "deleted"
    
    get_resp = send_cmd(server_process, {"id": "16", "cmd": "get_prompt", "prompt_id": "del-1"})
    assert "error" in get_resp
    assert "not found" in get_resp["error"]


def test_export_json(server_process):
    send_cmd(server_process, {"id": "17", "cmd": "add_prompt", "prompt": {
        "id": "exp-1", "name": "Export Test", "tags": ["test"], "content": "Content here"
    }})

    exp_resp = send_cmd(server_process, {"id": "18", "cmd": "export", "format": "json"})
    assert exp_resp["id"] == "18"
    data = exp_resp["result"]
    assert data["version"] == 1
    assert "prompts" in data
    assert "exp-1" in data["prompts"]
    assert data["prompts"]["exp-1"]["name"] == "Export Test"


def test_auto_id_generation(server_process):
    resp1 = send_cmd(server_process, {"id": "19", "cmd": "add_prompt", "prompt": {
        "name": "First Auto", "tags": [], "content": "Content 1"
    }})
    assert resp1["result"]["prompt_id"] == "p-1"

    resp2 = send_cmd(server_process, {"id": "20", "cmd": "add_prompt", "prompt": {
        "name": "Second Auto", "tags": [], "content": "Content 2"
    }})
    assert resp2["result"]["prompt_id"] == "p-2"

    resp3 = send_cmd(server_process, {"id": "21", "cmd": "add_prompt", "prompt": {
        "id": "custom-id", "name": "Custom", "tags": [], "content": "Content 3"
    }})
    assert resp3["result"]["prompt_id"] == "custom-id"

    resp4 = send_cmd(server_process, {"id": "22", "cmd": "add_prompt", "prompt": {
        "name": "Third Auto", "tags": [], "content": "Content 4"
    }})
    assert resp4["result"]["prompt_id"] == "p-3"


def test_duplicate_id_error(server_process):
    send_cmd(server_process, {"id": "23", "cmd": "add_prompt", "prompt": {
        "id": "dup-1", "name": "Original", "tags": [], "content": "First"
    }})
    resp = send_cmd(server_process, {"id": "24", "cmd": "add_prompt", "prompt": {
        "id": "dup-1", "name": "Duplicate", "tags": [], "content": "Second"
    }})
    assert "error" in resp
    assert "already exists" in resp["error"]


def test_invalid_commands(server_process):
    resp = send_cmd(server_process, {"id": "25", "cmd": "unknown_command"})
    assert "error" in resp
    assert "unknown command" in resp["error"]

    resp = send_cmd(server_process, {"id": "26", "cmd": "add_prompt", "prompt": {"name": "No Content"}})
    assert "error" in resp
    assert "content is required" in resp["error"]

    resp = send_cmd(server_process, {"id": "27", "cmd": "get_prompt"})
    assert "error" in resp
    assert "prompt_id is required" in resp["error"]


def test_persistence_across_restarts(temp_prompts_file):
    proc1 = subprocess.Popen(
        [sys.executable, "-m", "prompt_jar.server", temp_prompts_file],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    time.sleep(0.2)
    send_cmd(proc1, {"id": "1", "cmd": "add_prompt", "prompt": {
        "id": "persist-1", "name": "Persisted", "tags": ["test"], "content": "Should persist"
    }})
    proc1.terminate()
    proc1.wait(timeout=2)

    proc2 = subprocess.Popen(
        [sys.executable, "-m", "prompt_jar.server", temp_prompts_file],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    time.sleep(0.2)
    get_resp = send_cmd(proc2, {"id": "2", "cmd": "get_prompt", "prompt_id": "persist-1"})
    assert get_resp["result"]["prompt"]["name"] == "Persisted"
    assert "test" in get_resp["result"]["prompt"]["tags"]
    proc2.terminate()
    proc2.wait(timeout=2)


import sys
if __name__ == "__main__":
    pytest.main([__file__, "-v"])