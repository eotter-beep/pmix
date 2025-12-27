## PMix
# Mixes Python and Bash scripts into a single .pm file, making it easy to use for programmers that don't want to know the filetypes

import os
import subprocess
import sys
import tempfile


def _run_script(script: str) -> int:
    bash_result = subprocess.run(
        ["bash", "-s"],
        input=script,
        check=False,
        capture_output=True,
        text=True,
    )
    if bash_result.returncode == 0:
        if bash_result.stdout:
            sys.stdout.write(bash_result.stdout)
        if bash_result.stderr:
            sys.stderr.write(bash_result.stderr)
        return 0

    py_result = subprocess.run(
        ["python3", "-"],
        input=script,
        check=False,
        capture_output=True,
        text=True,
    )
    if py_result.returncode == 0:
        if py_result.stdout:
            sys.stdout.write(py_result.stdout)
        if py_result.stderr:
            sys.stderr.write(py_result.stderr)
        return 0

    if bash_result.stderr:
        sys.stderr.write(bash_result.stderr)
    if py_result.stderr:
        sys.stderr.write(py_result.stderr)
    return py_result.returncode


def _parse_blocks(script: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    current_lang: str | None = None
    current_lines: list[str] = []
    saw_marker = False

    for line in script.splitlines(keepends=True):
        stripped = line.strip()
        if stripped == "#pmix:bash":
            if current_lang is not None:
                blocks.append((current_lang, "".join(current_lines)))
                current_lines = []
            current_lang = "bash"
            saw_marker = True
            continue
        if stripped == "#pmix:python":
            if current_lang is not None:
                blocks.append((current_lang, "".join(current_lines)))
                current_lines = []
            current_lang = "python"
            saw_marker = True
            continue
        if stripped == "#pmix:lua":
            if current_lang is not None:
                blocks.append((current_lang, "".join(current_lines)))
                current_lines = []
            current_lang = "lua"
            saw_marker = True
            continue
        if stripped == "#pmix:js":
            if current_lang is not None:
                blocks.append((current_lang, "".join(current_lines)))
                current_lines = []
            current_lang = "js"
            saw_marker = True
            continue

        if current_lang is None:
            if stripped and not stripped.startswith("#"):
                raise ValueError("Non-empty content outside pmix blocks.")
            continue
        current_lines.append(line)

    if current_lang is not None:
        blocks.append((current_lang, "".join(current_lines)))
    if saw_marker:
        return blocks
    return []


def _run_blocks(blocks: list[tuple[str, str]]) -> int:
    temp_paths: list[str] = []
    try:
        for lang, content in blocks:
            if lang == "bash":
                suffix = ".sh"
            elif lang == "python":
                suffix = ".py"
            elif lang == "lua":
                suffix = ".lua"
            else:
                suffix = ".js"
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=suffix,
                delete=False,
                encoding="utf-8",
            ) as handle:
                handle.write(content)
                temp_paths.append(handle.name)
                temp_path = handle.name

            if lang == "bash":
                result = subprocess.run(["bash", temp_path], check=False)
            elif lang == "python":
                result = subprocess.run(["python3", temp_path], check=False)
            elif lang == "lua":
                result = subprocess.run(["lua", temp_path], check=False)
            else:
                result = subprocess.run(["node", temp_path], check=False)

            if result.returncode != 0:
                return result.returncode
        return 0
    finally:
        for path in temp_paths:
            try:
                os.remove(path)
            except OSError:
                pass


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: pmix '<script>' | pmix <file.pm>")
        return 2

    first_arg = sys.argv[1]
    if os.path.isfile(first_arg):
        with open(first_arg, "r", encoding="utf-8") as handle:
            script = handle.read()
        try:
            blocks = _parse_blocks(script)
        except ValueError as exc:
            print(f"pmix error: {exc}", file=sys.stderr)
            return 2
        if blocks:
            return _run_blocks(blocks)
        return _run_script(script)

    script = " ".join(sys.argv[1:])
    return _run_script(script)


if __name__ == "__main__":
    raise SystemExit(main())
