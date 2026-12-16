"""Read Claude JSONL totals, caching complete records from append-only transcripts."""

import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


COUNTS = ("messages", "read", "edit", "bash", "write", "tools", "errors")
TOOL_NAMES = {"Read": "read", "Edit": "edit", "Bash": "bash", "Write": "write"}
USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def signature(stream, offset):
    """Check both ends of the cached prefix for truncation followed by rewriting."""
    stream.seek(0)
    first = stream.read(min(offset, 4096))
    stream.seek(max(0, offset - 4096))
    last = stream.read(min(offset, 4096))
    return hashlib.sha256(first + last).hexdigest()


def load_cache(path, stream, stat):
    try:
        entry = json.loads(path.read_text())
        offset = entry["offset"]
        if (
            entry["version"] == 1
            and entry["identity"] == [stat.st_dev, stat.st_ino]
            and 0 <= offset <= entry["size"] <= stat.st_size
            and (entry["size"] != stat.st_size or entry["mtime"] == stat.st_mtime_ns)
            and entry["signature"] == signature(stream, offset)
        ):
            totals = entry["totals"]
            if all(type(totals[key]) is int for key in (*COUNTS, *USAGE)):
                return offset, totals, set(entry["files"])
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return 0, dict.fromkeys((*COUNTS, *USAGE), 0), set()


def add_record(line, totals, files):
    record = json.loads(line)
    totals["messages"] += record.get("type") in ("user", "assistant")
    totals["errors"] += b'"tool_use_error"' in line
    message = record.get("message") or {}
    content = message.get("content")
    if not isinstance(content, (list, dict)):
        content = []
    for item in content.values() if isinstance(content, dict) else content:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if name in TOOL_NAMES:
            totals[TOOL_NAMES[name]] += 1
        totals["tools"] += item.get("type") == "tool_use"
        if name in ("Edit", "Write"):
            files.add((item.get("input") or {}).get("file_path"))
    usage = message.get("usage") or {}
    for key in USAGE:
        value = usage.get(key) or 0
        if type(value) is not int:
            raise ValueError("Unexpected transcript usage value")
        totals[key] += value


def save_cache(cache, entry):
    cache.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=cache.parent, prefix=".transcript-")
    try:
        with os.fdopen(handle, "w") as stream:
            json.dump(entry, stream, separators=(",", ":"))
        os.replace(name, cache)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def transcript_metrics(path, cache_dir):
    cache = cache_dir / (hashlib.sha256(os.fsencode(path.resolve())).hexdigest() + ".json")
    with path.open("rb") as stream:
        stat = os.fstat(stream.fileno())
        offset, totals, files = load_cache(cache, stream, stat)
        stream.seek(offset)
        remaining = stat.st_size - offset
        while remaining:
            line = stream.readline(remaining)
            if not line:
                raise OSError("Transcript changed while being read")
            remaining -= len(line)
            if line.strip():
                add_record(line, totals, files)
            if not line.endswith(b"\n"):
                # The full parser counts a valid final record, even before its newline arrives.
                return totals, files
        if offset != stat.st_size:
            entry = {
                "version": 1, "identity": [stat.st_dev, stat.st_ino], "offset": stat.st_size,
                "size": stat.st_size, "mtime": stat.st_mtime_ns, "signature": signature(stream, stat.st_size),
                "totals": totals, "files": list(files),
            }
            if os.fstat(stream.fileno()).st_mtime_ns == stat.st_mtime_ns:
                try:
                    save_cache(cache, entry)
                except OSError:
                    pass
        return totals, files


if __name__ == "__main__":
    try:
        totals, files = transcript_metrics(Path(sys.argv[1]), Path(sys.argv[2]))
        print("\t".join(map(str, [*(totals[key] for key in COUNTS), len(files), *(totals[key] for key in USAGE)])))
    except (OSError, ValueError, TypeError, AttributeError):
        sys.exit(1)
