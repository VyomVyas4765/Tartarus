"""File type, metadata and readable text, using file, ExifTool and strings.

Each tool is its own analyzer, so one failing tool never hides what the others
found. Set FLAG_REGEX in the environment or .env to look for another flag format.
"""

from __future__ import annotations

import json
import logging
import re
from abc import abstractmethod
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.analyzers.base import (
    AnalyzerContext,
    AnalyzerResult,
    AnalyzerStatus,
    BaseAnalyzer,
    normalize_mime,
)
from app.analyzers.registry import register_analyzer
from app.utils.runner import RunResult, run_tool

logger = logging.getLogger(__name__)

DEFAULT_FLAG_REGEX = r"[A-Za-z0-9_]{2,10}\{[^}]{3,100}\}"
_URL_RE = re.compile(r"\b(?:https?|ftp)://[^\s\"'<>]+", re.IGNORECASE)
_HEX_RE = re.compile(r"[0-9A-Fa-f]{32,}")
# The same, but not as part of a longer word: the hash in "img/<hash>/a".
_HEX_WORD_RE = re.compile(r"(?<![A-Za-z0-9])[0-9A-Fa-f]{32,}(?![A-Za-z0-9])")
# Hex digits are also base64 characters, so one pattern finds both kinds.
_BLOB_RE = re.compile(r"([A-Za-z0-9+/]{32,})={0,2}")
# Every standard JPEG holds a 32 character run (CDEFGHIJSTUVWXYZcdefghijstuvwxyz)
# in its Huffman tables, so shorter base64 would be reported for normal photos.
MIN_BASE64_CHARS = 40
_MIME_RE = re.compile(r"[\w.+-]+/[\w.+-]+")

SUSPICIOUS_FIELDS = frozenset(
    {"comment", "usercomment", "xpcomment", "imagedescription", "artist"}
)

MAX_OUTPUT_LINES = 200
MAX_FIELDS = 500
MAX_NAME_CHARS = 100
MAX_VALUE_CHARS = 500
MAX_HIGHLIGHTS_PER_GROUP = 50
MAX_METADATA_BYTES = 32 * 1024 * 1024

# Highlights are returned in this order, most useful first.
_GROUPS = ("likely flag", "field", "weak flag", "url", "hex", "base64")


class FlagSettings(BaseSettings):
    """Reads FLAG_REGEX the same way app.config reads its settings."""

    flag_regex: str = DEFAULT_FLAG_REGEX

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


def load_flag_regex() -> re.Pattern[str]:
    """Compile the configured flag pattern, or the default if it is unusable."""
    pattern = FlagSettings().flag_regex.strip() or DEFAULT_FLAG_REGEX
    try:
        return re.compile(pattern)
    except (re.error, OverflowError, RecursionError):
        logger.warning("FLAG_REGEX is not a valid pattern, using the default")
        return re.compile(DEFAULT_FLAG_REGEX)


def _clip(text: str, limit: int = MAX_VALUE_CHARS) -> str:
    """Make text safe to store and show: one line, printable, limited length."""
    short = "".join(char if char.isprintable() else " " for char in text[:limit])
    return f"{short}..." if len(text) > limit else short


def _looks_deliberate(flag: str) -> bool:
    """Tell a written flag from compressed bytes that happen to match the pattern.

    Random data gives matches like ``ww{;F}``: a short prefix or mostly symbols.
    """
    prefix, brace, rest = flag.partition("{")
    if not brace:
        return True
    inside = rest.removesuffix("}")
    symbols = sum(not (char.isalnum() or char in "_- ") for char in inside)
    return len(prefix) >= 3 and symbols * 4 <= len(inside)


def _find_blobs(text: str) -> Iterator[tuple[str, int, int]]:
    """Yield the kind, start and end of each long hex or base64 run in the text.

    A run made only of hex digits is hex, unless it ends in correct base64 padding.
    Any other character means the whole run is base64, even if part looks like hex.
    """
    for run in _BLOB_RE.finditer(text):
        start, end = run.span(1)
        if _HEX_RE.fullmatch(text, start, end):
            if run.end() > end and (run.end() - start) % 4 == 0:
                yield "base64", start, run.end()
            else:
                yield "hex", start, end
            continue
        hex_re = _HEX_RE
        if end - start >= MIN_BASE64_CHARS:
            yield "base64", start, run.end()
            hex_re = _HEX_WORD_RE
        for match in hex_re.finditer(text, start, end):
            yield "hex", match.start(), match.end()


class Highlights:
    """Collects interesting text, storing a limited number and counting the rest."""

    def __init__(self) -> None:
        self._flag_re = load_flag_regex()
        self._groups: dict[str, dict[str, dict[str, Any]]] = {g: {} for g in _GROUPS}
        self.counts: Counter[str] = Counter()

    def add(self, group: str, value: str, source: str, line: int | None = None) -> None:
        kind = group.split()[-1]
        self.counts[kind] += 1
        stored = self._groups[group]
        if len(stored) >= MAX_HIGHLIGHTS_PER_GROUP:
            return
        item: dict[str, Any] = {
            "kind": kind,
            "value": _clip(value),
            "source": _clip(source, MAX_NAME_CHARS),
        }
        if kind == "flag":
            item["confidence"] = "high" if group == "likely flag" else "low"
        if line is not None:
            item["line"] = line
        # Fields can share a value; other text is only worth listing once.
        key = item["source"] if kind == "field" else item["value"]
        stored.setdefault(key, item)

    def scan(self, text: str, source: str, line: int | None = None) -> None:
        """Look for flags, URLs and long hex or base64 blobs in one piece of text."""
        for match in self._flag_re.finditer(text):
            flag = match.group()
            if flag:
                group = "likely flag" if _looks_deliberate(flag) else "weak flag"
                self.add(group, flag, source, line)

        if "://" in text:
            for match in _URL_RE.finditer(text):
                self.add("url", match.group(), source, line)

        # A blob inside a flag or URL was already reported with it. Both searches run
        # through the text in order, so nothing is copied or kept for this check.
        searches = [self._flag_re.finditer(text), _URL_RE.finditer(text)]
        nearest: list[re.Match[str] | None] = []
        for kind, start, end in _find_blobs(text):
            nearest = nearest or [next(search, None) for search in searches]
            for index, search in enumerate(searches):
                while (match := nearest[index]) and match.end() < end:
                    nearest[index] = next(search, None)
            if not any(match and match.start() <= start for match in nearest):
                self.add(kind, text[start:end], source, line)

    def items(self) -> list[dict[str, Any]]:
        return [item for group in _GROUPS for item in self._groups[group].values()]

    def best_flag(self) -> dict[str, Any] | None:
        return next((item for item in self.items() if item["kind"] == "flag"), None)

    def to_meta(self) -> dict[str, Any]:
        return {"highlights": self.items(), "highlight_counts": dict(self.counts)}


def _tool_problem(tool: str, proc: RunResult) -> tuple[AnalyzerStatus, str] | None:
    """Return the status and reason when a tool did not finish cleanly."""
    if proc.timed_out:
        return "timeout", f"{tool} timed out"
    if proc.returncode != 0:
        return "error", f"{tool} exited with code {proc.returncode}"
    if proc.truncated:
        return "error", f"{tool} printed more output than allowed"
    return None


def _error_text(proc: RunResult, path: Path) -> str:
    """Return the tool's own error message without the server's folder names."""
    return _clip(proc.stderr.replace(str(path), path.name))


def _flag_summary(flag: dict[str, Any], where: str) -> str:
    text = _clip(flag["value"], 150)
    if flag["confidence"] == "high":
        return f"Flag-like text in {where}: {text}"
    return f"Weak flag match in {where}, may be random data: {text}"


class _ToolAnalyzer(BaseAnalyzer):
    """Shared checks for the analyzers below. Abstract, so it is not registered."""

    supported_mimes = frozenset({"image/*"})
    timeout = 30.0

    def run(self, ctx: AnalyzerContext) -> AnalyzerResult:
        # run_tool() starts tools in a temporary folder, so the path must be absolute.
        path = ctx.file_path.resolve()
        if not path.is_file():
            return AnalyzerResult(status="error", summary="Uploaded file not found")
        try:
            return self.inspect(path, ctx)
        except FileNotFoundError:
            return AnalyzerResult(
                status="error", summary=f"{self.name} is not installed"
            )

    @abstractmethod
    def inspect(self, path: Path, ctx: AnalyzerContext) -> AnalyzerResult:
        """Run the tool on an existing file and return its result."""


@register_analyzer
class FileTypeAnalyzer(_ToolAnalyzer):
    """Reports the type found from the file's own bytes."""

    name = "file"
    label = "File type"
    timeout = 10.0

    def inspect(self, path: Path, ctx: AnalyzerContext) -> AnalyzerResult:
        proc = run_tool(["file", "--mime-type", "-b", str(path)], timeout=8.0)
        problem = _tool_problem("file", proc)
        if problem:
            status, reason = problem
            return AnalyzerResult(
                status=status, summary=reason, output=_error_text(proc, path)
            )

        # For an unreadable file, file prints an error here and still exits with 0.
        mime = _clip(proc.stdout.strip(), MAX_NAME_CHARS)
        if not _MIME_RE.fullmatch(mime):
            return AnalyzerResult(
                status="error", summary="file could not read the upload"
            )
        matches = normalize_mime(mime) == ctx.normalized_mime
        summary = f"File type: {mime}"
        if not matches:
            summary += f" (uploaded as {_clip(ctx.normalized_mime, MAX_NAME_CHARS)})"
        return AnalyzerResult(
            status="nothing",
            summary=summary,
            output=f"{mime}\n",
            meta={"mime": mime, "matches_upload": matches},
        )


def _as_text(value: Any) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, list):
        return ", ".join(_as_text(item) for item in value)
    return str(value)


def parse_metadata(stdout: str) -> dict[str, str]:
    """Turn ``exiftool -json`` output into field names and text values.

    ExifTool prints number-like text without quotes. Keeping it as text stops
    values such as ``1.10`` from changing.
    """
    fields = json.loads(stdout, parse_int=str, parse_float=str)[0]
    fields.pop("SourceFile", None)  # the server's own path
    fields.pop("ExifTool:ExifToolVersion", None)
    return {name: _as_text(value) for name, value in fields.items()}


def is_suspicious_field(name: str) -> bool:
    """Match a field with or without its group, copy number or language suffix.

    For example ``PNG:Copy1:Comment`` and ``XMP:UserComment-fr``.
    """
    tag = name.rsplit(":", 1)[-1].split("-", 1)[0].lower()
    return tag in SUSPICIOUS_FIELDS or tag.startswith("gps")


@register_analyzer
class ExifToolAnalyzer(_ToolAnalyzer):
    """Lists every metadata field and points out the ones that often hide flags."""

    name = "exiftool"
    label = "Metadata"

    def inspect(self, path: Path, ctx: AnalyzerContext) -> AnalyzerResult:
        # -G0:4 numbers repeated fields. Without it, -json keeps only one Comment
        # when an image has several. -u adds unknown tags, and --System:all leaves
        # out the server's file name, folder and dates.
        proc = run_tool(
            ["exiftool", "-json", "-G0:4", "-u", "--System:all", str(path)],
            timeout=25.0,
            max_output_bytes=MAX_METADATA_BYTES,
        )
        problem = _tool_problem("exiftool", proc)
        try:
            fields = parse_metadata(proc.stdout)
        except (ValueError, LookupError, AttributeError, TypeError):
            status, reason = problem or ("error", "exiftool returned unreadable output")
            return AnalyzerResult(
                status=status, summary=reason, output=_error_text(proc, path)
            )

        highlights = Highlights()
        for name, value in fields.items():
            highlights.scan(value, name)
            if is_suspicious_field(name) and value.strip():
                highlights.add("field", value, name)

        shown = list(fields.items())[:MAX_FIELDS]
        output = "".join(
            f"{_clip(name, MAX_NAME_CHARS)}: {_clip(value)}\n" for name, value in shown
        )
        meta = {
            "field_count": len(fields),
            "shown_fields": len(shown),
            **highlights.to_meta(),
        }
        # ExifTool explains damaged files here, often while still exiting normally.
        message = fields.get("ExifTool:Error") or fields.get("ExifTool:Warning")
        if message:
            meta["warning"] = _clip(message, 200)
        elif problem:
            meta["warning"] = problem[1]

        flag = highlights.best_flag()
        has_fields = highlights.counts["field"] > 0
        status: AnalyzerStatus = "found"
        # A weak match must not hide a suspicious field in the summary.
        if flag and (flag["confidence"] == "high" or not has_fields):
            summary = _flag_summary(flag, flag["source"])
        elif has_fields:
            names = [i["source"] for i in highlights.items() if i["kind"] == "field"]
            summary = f"Suspicious metadata: {', '.join(names[:4])}"
            if highlights.counts["field"] > 4:
                summary += f" and {highlights.counts['field'] - 4} more"
        elif problem:
            status = problem[0]
            summary = f"exiftool: {meta['warning']}" if message else problem[1]
        else:
            status = "nothing"
            summary = f"{len(fields)} metadata fields, no flag or suspicious field"
            if message:
                summary += f" (warning: {meta['warning']})"
        return AnalyzerResult(status=status, summary=summary, output=output, meta=meta)


def _lines(text: str) -> Iterator[str]:
    """Yield one line at a time, unlike splitlines(), which copies all of them."""
    start = 0
    while start < len(text):
        end = text.find("\n", start)
        end = len(text) if end == -1 else end
        yield text[start:end]
        start = end + 1


@register_analyzer
class StringsAnalyzer(_ToolAnalyzer):
    """Lists readable ASCII and UTF-16 text and searches all of it for flags."""

    name = "strings"
    label = "Readable text"
    timeout = 60.0  # searching 20 MB of text can take a while

    def inspect(self, path: Path, ctx: AnalyzerContext) -> AnalyzerResult:
        # The text can't be longer than the file (plus one final line break), so
        # with this limit the saved list is always complete.
        limit = path.stat().st_size + 1
        saved = ctx.result_dir / self.name / "strings.txt"
        highlights = Highlights()
        counts: Counter[str] = Counter()
        preview: list[str] = []
        problem: tuple[AnalyzerStatus, str] | None = None

        # UTF-16 text is rare, so it goes first instead of after the 200 line cut.
        for source, options in (("utf16", ["-e", "l"]), ("ascii", ["-n", "6"])):
            proc = run_tool(
                ["strings", *options, str(path)], timeout=10.0, max_output_bytes=limit
            )
            problem = problem or _tool_problem("strings", proc)
            if proc.stdout:
                self._save(proc.stdout, saved, append=counts.total() > 0)
            for text in _lines(proc.stdout):
                counts[source] += 1
                highlights.scan(text, source, counts.total())
                if len(preview) < MAX_OUTPUT_LINES:
                    preview.append(_clip(text))
            # Free this output before the next run, so only one is held at a time.
            del proc

        total = counts.total()
        files = [f"{self.name}/{saved.name}"] if total else []
        flag = highlights.best_flag()
        status: AnalyzerStatus = "found"
        if flag:
            summary = _flag_summary(flag, f"line {flag['line']} of {total}")
        elif problem:
            status, summary = problem
        else:
            status = "nothing"
            summary = f"{total} lines of readable text, no flag-like text"

        meta = {
            "total_lines": total,
            "shown_lines": len(preview),
            "ascii_lines": counts["ascii"],
            "utf16_lines": counts["utf16"],
            **highlights.to_meta(),
        }
        if problem:
            meta["warning"] = problem[1]
        return AnalyzerResult(
            status=status,
            summary=summary,
            output="".join(f"{line}\n" for line in preview),
            files=files,
            meta=meta,
        )

    @staticmethod
    def _save(text: str, target: Path, append: bool) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a" if append else "w", encoding="utf-8") as full_list:
            full_list.write(text)
            # A timeout can cut the last line short.
            if not text.endswith("\n"):
                full_list.write("\n")
