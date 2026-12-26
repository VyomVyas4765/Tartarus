"""Tests for the file, exiftool and strings analyzers.

Tests marked with ``needs(...)`` run the real tool and are skipped without it.
"""

from __future__ import annotations

import json
import shutil
import struct
import tracemalloc
import zlib
from pathlib import Path

import pytest
from PIL import Image

from app.analyzers import exif_strings
from app.analyzers.base import AnalyzerContext, AnalyzerResult
from app.analyzers.exif_strings import (
    DEFAULT_FLAG_REGEX,
    MAX_FIELDS,
    MAX_HIGHLIGHTS_PER_GROUP,
    MAX_OUTPUT_LINES,
    MAX_VALUE_CHARS,
    ExifToolAnalyzer,
    FileTypeAnalyzer,
    Highlights,
    StringsAnalyzer,
    is_suspicious_field,
    load_flag_regex,
    parse_metadata,
)
from app.analyzers.registry import get_default_registry, run_analyzer
from app.utils.runner import RunResult

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
EXIF_SAMPLES = [
    "exif/ValaJay7.jpeg",
    "exif/astinel-prime.png",
    "exif/nitishgautam48.jpg",
    "exif/sameergera-pro.png",
]
PNG_TEXT_SAMPLES = [
    "png-chunk/SHASHWAT2208.png",
    "png-chunk/bamanjaynil.png",
    "png-chunk/raghul-2403.png",
]
APPENDED_ZIP_SAMPLES = ["zip/Taskmaster-afk.jpg", "zip/tejasv01.png"]
MIMES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def needs(tool: str) -> pytest.MarkDecorator:
    return pytest.mark.skipif(
        shutil.which(tool) is None, reason=f"{tool} is not installed"
    )


def _ctx(tmp_path: Path, image: Path, mime: str | None = None) -> AnalyzerContext:
    result_dir = tmp_path / "results"
    result_dir.mkdir(exist_ok=True)
    return AnalyzerContext(
        file_path=image,
        result_dir=result_dir,
        mime=mime or MIMES.get(image.suffix, "image/png"),
    )


def _sample_flag(sample: str) -> str:
    answer = (SAMPLES / sample).with_suffix(".json")
    return json.loads(answer.read_text(encoding="utf-8"))["flag"]


def _values(result: AnalyzerResult, kind: str) -> list[str]:
    return [h["value"] for h in result.meta["highlights"] if h["kind"] == kind]


def _png(path: Path, *chunks: tuple[bytes, bytes]) -> Path:
    """Write a 1x1 PNG with extra chunks before IEND."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    body = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    body += chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00"))
    body += b"".join(chunk(kind, data) for kind, data in chunks)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + body + chunk(b"IEND", b""))
    return path


def _ran(stdout: str = "", **changes: object) -> RunResult:
    values: dict[str, object] = {
        "returncode": 0,
        "stdout": stdout,
        "stderr": "",
        "truncated": False,
        "timed_out": False,
    }
    return RunResult(**(values | changes))  # type: ignore[arg-type]


def _fake_tool(monkeypatch: pytest.MonkeyPatch, *results: RunResult) -> list[list[str]]:
    """Replace run_tool() with prepared results and return the commands it received."""
    commands: list[list[str]] = []
    queue = list(results)

    def fake(argv: list[str], **_kwargs: object) -> RunResult:
        commands.append(argv)
        return queue.pop(0)

    monkeypatch.setattr(exif_strings, "run_tool", fake)
    return commands


def _metadata(fields: dict[str, object]) -> RunResult:
    return _ran(json.dumps([{"SourceFile": "/app/uploads/x.bin", **fields}]))


# --- plugin contract ---


def test_analyzers_are_discovered_and_skip_other_file_types(tmp_path: Path) -> None:
    get_default_registry.cache_clear()
    registry = get_default_registry()
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"), mime="application/pdf")
    for name in ("file", "exiftool", "strings"):
        assert name in registry
        assert run_analyzer(registry.get(name), ctx).status == "skipped"


@pytest.mark.parametrize(
    "analyzer", [FileTypeAnalyzer(), ExifToolAnalyzer(), StringsAnalyzer()]
)
def test_missing_file_and_missing_tool_are_errors(
    analyzer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = analyzer.run(_ctx(tmp_path, tmp_path / "gone.png"))
    assert missing.status == "error"

    def not_installed(*_args: object, **_kwargs: object) -> RunResult:
        raise FileNotFoundError

    monkeypatch.setattr(exif_strings, "run_tool", not_installed)
    result = analyzer.run(_ctx(tmp_path, _png(tmp_path / "a.png")))
    assert result.status == "error"
    assert result.summary == f"{analyzer.name} is not installed"


@pytest.mark.parametrize(
    "analyzer", [FileTypeAnalyzer(), ExifToolAnalyzer(), StringsAnalyzer()]
)
def test_tool_timeout_and_failure_are_reported(
    analyzer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"))
    late = _ran(returncode=-15, timed_out=True)
    _fake_tool(monkeypatch, late, late)
    assert analyzer.run(ctx).status == "timeout"

    broken = _ran(returncode=1, stderr=f"bad file: {ctx.file_path.resolve()}")
    _fake_tool(monkeypatch, broken, broken)
    result = analyzer.run(ctx)
    assert result.status == "error"
    assert tmp_path.name not in result.model_dump_json()


def test_tools_get_the_commands_from_the_issue_and_an_absolute_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image = _png(tmp_path / "a.png")
    monkeypatch.chdir(tmp_path)
    ctx = _ctx(tmp_path, Path("a.png"))
    full = str(image.resolve())

    commands = _fake_tool(monkeypatch, _ran("image/png\n"))
    FileTypeAnalyzer().run(ctx)
    assert commands == [["file", "--mime-type", "-b", full]]

    commands = _fake_tool(monkeypatch, _metadata({}))
    ExifToolAnalyzer().run(ctx)
    assert commands[0][:2] == ["exiftool", "-json"]
    assert commands[0][-1] == full

    commands = _fake_tool(monkeypatch, _ran(), _ran())
    StringsAnalyzer().run(ctx)
    assert sorted(commands) == [
        ["strings", "-e", "l", full],
        ["strings", "-n", "6", full],
    ]


# --- highlights ---


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("x TARTARUS{hidden_in_plain_sight} y", ["TARTARUS{hidden_in_plain_sight}"]),
        ("CTF{abc}", ["CTF{abc}"]),
        ("HTB{$m@rt_c00kie!}", ["HTB{$m@rt_c00kie!}"]),
        ("a CTF{one} b CTF{two} c", ["CTF{one}", "CTF{two}"]),
        ("CTF{" + "a" * 100 + "}", ["CTF{" + "a" * 100 + "}"]),
        ("CTF{" + "a" * 101 + "}", []),
        ("CTF{ab}", []),
        ("CTF{}", []),
        ("CTF{never closed", []),
    ],
)
def test_default_flag_pattern(text: str, expected: list[str]) -> None:
    found = Highlights()
    found.scan(text, "test")
    flags = [h["value"] for h in found.items() if h["kind"] == "flag"]
    assert flags == expected


def test_random_looking_matches_are_kept_but_ranked_last() -> None:
    found = Highlights()
    # Both weak matches come from the compressed pixels of real samples.
    for text in ("ww{wws}", "f8{;FBu}", "TARTARUS{real_one}"):
        found.scan(text, "ascii")
    flags = [(h["value"], h["confidence"]) for h in found.items()]
    assert flags == [
        ("TARTARUS{real_one}", "high"),
        ("ww{wws}", "low"),
        ("f8{;FBu}", "low"),
    ]


def test_urls_and_long_blobs_are_highlighted_once() -> None:
    base64_text = "VEFSVEFSVVN7dGhpc19pc19hX2xvbmdfYmFzZTY0X2ZsYWd9"
    hex_text = "deadbeef" * 6
    found = Highlights()
    found.scan(f"see https://example.com/{'a' * 50} now", "test")
    found.scan(f"{base64_text} {hex_text}", "test")
    found.scan("CTF{" + "c0ffee00" * 6 + "}", "test")
    assert [(h["kind"], h["value"][:20]) for h in found.items()] == [
        ("flag", "CTF{c0ffee00c0ffee00"),
        ("url", "https://example.com/"),
        ("hex", hex_text[:20]),
        ("base64", base64_text[:20]),
    ]


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("A" * 32 + "aGVsbG8gd29ybGQh", "base64"),
        ("aGVsbG8gd29ybGQh" + "A" * 32, "base64"),
        ("aGVsbG8g" + "0" * 40 + "d29ybGQh", "base64"),
        ("deadbeef" * 5 + "AA==", "base64"),
        ("deadbeef" * 5, "hex"),
    ],
)
def test_base64_with_long_hex_runs_is_kept_whole(text: str, kind: str) -> None:
    found = Highlights()
    found.scan(f"data: {text} end", "test")
    assert [(h["kind"], h["value"]) for h in found.items()] == [(kind, text)]


def test_hash_in_a_long_path_is_still_reported() -> None:
    digest = "0123456789abcdef" * 2
    found = Highlights()
    found.scan(f"static/images/{digest}/preview", "test")
    assert digest in [h["value"] for h in found.items() if h["kind"] == "hex"]


def test_jpeg_huffman_table_text_is_not_base64() -> None:
    found = Highlights()
    found.scan("%&'()*456789:CDEFGHIJSTUVWXYZcdefghijstuvwxyz", "ascii")
    assert found.items() == []


def test_highlights_are_limited_but_all_counted() -> None:
    found = Highlights()
    for number in range(1000):
        found.scan(f"CTF{{flag_{number}}}", "ascii", number)
    assert len(found.items()) == MAX_HIGHLIGHTS_PER_GROUP
    assert found.counts["flag"] == 1000


def test_flag_pattern_is_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FLAG_REGEX", r"KEY-\d{4}")
    found = Highlights()
    found.scan("KEY-2026 and CTF{ignored}", "test")
    assert [h["value"] for h in found.items()] == ["KEY-2026"]

    for unusable in ("CTF{(", "  ", "a{99999999999999}", "(" * 5000):
        monkeypatch.setenv("FLAG_REGEX", unusable)
        assert load_flag_regex().pattern == DEFAULT_FLAG_REGEX


# --- file ---


def test_file_type_mismatch_is_pointed_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_tool(monkeypatch, _ran("application/zip\n"))
    result = FileTypeAnalyzer().run(_ctx(tmp_path, _png(tmp_path / "a.png")))
    assert result.status == "nothing"
    assert result.summary == "File type: application/zip (uploaded as image/png)"
    assert result.meta == {"mime": "application/zip", "matches_upload": False}

    # An unreadable file gives this text with exit code 0.
    _fake_tool(monkeypatch, _ran("cannot open `/app/uploads/x' (No such file)\n"))
    result = FileTypeAnalyzer().run(_ctx(tmp_path, tmp_path / "a.png"))
    assert result.status == "error"
    assert "/app/uploads" not in result.model_dump_json()


@needs("file")
@pytest.mark.parametrize("sample", ["exif/ValaJay7.jpeg", "exif/astinel-prime.png"])
def test_file_type_of_samples(sample: str, tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SAMPLES / sample)
    result = FileTypeAnalyzer().run(ctx)
    assert result.output == f"{ctx.mime}\n"
    assert result.meta["matches_upload"] is True


# --- exiftool ---


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("Comment", True),
        ("PNG:Comment", True),
        ("PNG:Copy1:Comment", True),
        ("EXIF:XPComment", True),
        ("XMP:UserComment-fr", True),
        ("EXIF:ImageDescription", True),
        ("EXIF:Artist", True),
        ("EXIF:GPSLatitude", True),
        ("Composite:GPSPosition", True),
        ("PNG:Commentary", False),
        ("ICC_Profile:ProfileDescription", False),
        ("File:ImageWidth", False),
    ],
)
def test_suspicious_field_names(field: str, expected: bool) -> None:
    assert is_suspicious_field(field) is expected


def test_metadata_values_are_kept_as_written() -> None:
    stdout = (
        '[{"SourceFile": "/app/uploads/x.bin", "ExifTool:ExifToolVersion": 13.25,'
        ' "PNG:Comment": 1.10, "PNG:Title": true, "XMP:Subject": ["a", 2]}]'
    )
    assert parse_metadata(stdout) == {
        "PNG:Comment": "1.10",
        "PNG:Title": "true",
        "XMP:Subject": "a, 2",
    }


def test_flag_in_an_ordinary_field_is_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_tool(monkeypatch, _metadata({"PNG:Software": "CTF{not_in_a_comment}"}))
    result = ExifToolAnalyzer().run(_ctx(tmp_path, _png(tmp_path / "a.png")))
    assert result.status == "found"
    assert result.summary == "Flag-like text in PNG:Software: CTF{not_in_a_comment}"
    assert "/app/uploads" not in result.model_dump_json()


def test_suspicious_field_counts_unless_it_is_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"))
    _fake_tool(monkeypatch, _metadata({"EXIF:Artist": "someone"}))
    found = ExifToolAnalyzer().run(ctx)
    assert found.status == "found"
    assert found.meta["highlights"] == [
        {"kind": "field", "value": "someone", "source": "EXIF:Artist"}
    ]

    # A random-looking match elsewhere must not hide the field in the summary.
    _fake_tool(monkeypatch, _metadata({"EXIF:Artist": "someone", "EXIF:X": "ww{wws}"}))
    assert ExifToolAnalyzer().run(ctx).summary == "Suspicious metadata: EXIF:Artist"

    # Many phones write an empty UserComment into every photo.
    _fake_tool(monkeypatch, _metadata({"EXIF:UserComment": "   "}))
    assert ExifToolAnalyzer().run(ctx).status == "nothing"


def test_huge_metadata_is_limited(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fields: dict[str, object] = {f"PNG:Tag{i}": "é" * 5000 for i in range(5000)}
    fields["PNG:" + "N" * 100_000] = "x"
    fields["PNG:Last"] = "a" * 5000 + " CTF{after_the_cut}"
    _fake_tool(monkeypatch, _metadata(fields))
    result = ExifToolAnalyzer().run(_ctx(tmp_path, _png(tmp_path / "a.png")))
    assert result.status == "found"
    assert _values(result, "flag") == ["CTF{after_the_cut}"]
    assert len(result.output.splitlines()) == MAX_FIELDS
    assert result.meta["field_count"] == 5002
    # The worker rejects results above 2 MB.
    assert len(result.model_dump_json().encode()) < 2 * 1024 * 1024


def test_unreadable_exiftool_output_is_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"))
    for stdout in ("", "[]", '[{"SourceFile": "x"', "[1]", "null"):
        _fake_tool(monkeypatch, _ran(stdout))
        assert ExifToolAnalyzer().run(ctx).status == "error"


@needs("exiftool")
@pytest.mark.parametrize("sample", EXIF_SAMPLES + PNG_TEXT_SAMPLES)
def test_exiftool_finds_sample_flags(sample: str, tmp_path: Path) -> None:
    result = run_analyzer(ExifToolAnalyzer(), _ctx(tmp_path, SAMPLES / sample))
    assert result.status == "found"
    assert _sample_flag(sample) in _values(result, "flag")
    assert _sample_flag(sample) in result.output
    assert str(SAMPLES) not in result.model_dump_json()


@needs("exiftool")
def test_exiftool_reports_nothing_for_a_plain_image(tmp_path: Path) -> None:
    result = ExifToolAnalyzer().run(_ctx(tmp_path, _png(tmp_path / "plain.png")))
    assert result.status == "nothing"
    assert "ImageWidth" in result.output


@needs("exiftool")
def test_exiftool_keeps_repeated_comments_and_accents(tmp_path: Path) -> None:
    image = _png(
        tmp_path / "two.png",
        (b"tEXt", b"Comment\x00just a caf\xe9"),
        (b"tEXt", b"Comment\x00CTF{second_comment}"),
    )
    result = ExifToolAnalyzer().run(_ctx(tmp_path, image))
    assert _values(result, "flag") == ["CTF{second_comment}"]
    assert sorted(_values(result, "field")) == ["CTF{second_comment}", "just a café"]


@needs("exiftool")
def test_exiftool_reads_gps_and_windows_comments(tmp_path: Path) -> None:
    exif = Image.Exif()
    exif[0x9C9C] = "CTF{windows_comment}".encode("utf-16-le")  # XPComment
    exif.get_ifd(0x8825)[1] = "N"  # GPSLatitudeRef
    exif.get_ifd(0x8825)[2] = (25.0, 25.0, 48.0)  # GPSLatitude
    image = tmp_path / "photo.jpg"
    Image.new("RGB", (8, 8)).save(image, exif=exif)

    result = ExifToolAnalyzer().run(_ctx(tmp_path, image))
    assert _values(result, "flag") == ["CTF{windows_comment}"]
    names = [h["source"] for h in result.meta["highlights"] if h["kind"] == "field"]
    assert "EXIF:XPComment" in names
    assert any(name.endswith(":GPSLatitude") for name in names)


@needs("exiftool")
@pytest.mark.parametrize(
    ("data", "status", "message"),
    [
        (b"\xff\xd8\xff" + b"\x00" * 64, "nothing", "JPEG format error"),
        (b"\x00" * 64, "error", "Entire file is binary zeros"),
        (b"", "error", "File is empty"),
    ],
)
def test_exiftool_explains_a_corrupt_image(
    data: bytes, status: str, message: str, tmp_path: Path
) -> None:
    broken = tmp_path / "broken.jpg"
    broken.write_bytes(data)
    result = ExifToolAnalyzer().run(_ctx(tmp_path, broken))
    assert result.status == status
    assert message in result.summary
    assert message in result.meta["warning"]
    assert tmp_path.name not in result.model_dump_json()


# --- strings ---


def test_strings_output_is_capped_and_the_full_list_is_saved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = [f"line number {i}" for i in range(999)] + ["CTF{on_the_last_line}"]
    text = "".join(f"{line}\n" for line in lines)
    _fake_tool(monkeypatch, _ran(), _ran(text))
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"))
    result = StringsAnalyzer().run(ctx)

    assert result.output.splitlines() == lines[:MAX_OUTPUT_LINES]
    assert result.files == ["strings/strings.txt"]
    saved = (ctx.result_dir / result.files[0]).read_text(encoding="utf-8")
    assert saved.splitlines() == lines
    assert result.status == "found"
    assert result.summary == (
        "Flag-like text in line 1000 of 1000: CTF{on_the_last_line}"
    )


def test_very_long_line_is_shortened_but_searched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_tool(monkeypatch, _ran(), _ran("-" * 300_000 + " CTF{far_right}\n"))
    result = StringsAnalyzer().run(_ctx(tmp_path, _png(tmp_path / "a.png")))
    assert _values(result, "flag") == ["CTF{far_right}"]
    assert len(result.output) < MAX_VALUE_CHARS + 10


def test_partial_strings_output_still_reports_a_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cut_short = _ran("wide te", returncode=-15, timed_out=True)
    _fake_tool(monkeypatch, cut_short, _ran("CTF{after_the_timeout}\n"))
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"))
    result = StringsAnalyzer().run(ctx)
    assert result.status == "found"
    assert result.meta["warning"] == "strings timed out"
    # The cut line stays separate, so line numbers match the saved file.
    saved = (ctx.result_dir / result.files[0]).read_text(encoding="utf-8")
    assert saved.splitlines() == ["wide te", "CTF{after_the_timeout}"]


def test_strings_holds_one_output_at_a_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    size = 2 * 1024 * 1024

    def fake(argv: list[str], **_kwargs: object) -> RunResult:
        return _ran(("no flag " * 128 + "\n") * (size // 1025))

    monkeypatch.setattr(exif_strings, "run_tool", fake)
    ctx = _ctx(tmp_path, _png(tmp_path / "a.png"))
    tracemalloc.start()
    try:
        result = StringsAnalyzer().run(ctx)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    # One output, plus one encoded copy while it is written to the file.
    assert peak < 2.5 * size
    saved = (ctx.result_dir / result.files[0]).read_text(encoding="utf-8")
    assert len(saved.splitlines()) == result.meta["total_lines"] == 2 * (size // 1025)


def test_no_readable_text_is_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_tool(monkeypatch, _ran(), _ran())
    result = StringsAnalyzer().run(_ctx(tmp_path, _png(tmp_path / "a.png")))
    assert result.status == "nothing"
    assert result.files == []


@needs("strings")
@pytest.mark.parametrize(
    "sample", EXIF_SAMPLES + PNG_TEXT_SAMPLES + APPENDED_ZIP_SAMPLES
)
def test_strings_finds_sample_flags(sample: str, tmp_path: Path) -> None:
    ctx = _ctx(tmp_path, SAMPLES / sample)
    result = run_analyzer(StringsAnalyzer(), ctx)
    assert result.status == "found"
    assert result.meta["highlights"][0]["value"] == _sample_flag(sample)
    assert len(result.output.splitlines()) <= MAX_OUTPUT_LINES
    saved = (ctx.result_dir / result.files[0]).read_text(encoding="utf-8")
    assert len(saved.splitlines()) == result.meta["total_lines"]


@needs("strings")
def test_strings_reports_nothing_for_a_sample_without_readable_flag(
    tmp_path: Path,
) -> None:
    ctx = _ctx(tmp_path, SAMPLES / "lsb/kumarilakshita.png")
    assert StringsAnalyzer().run(ctx).status == "nothing"


@needs("strings")
def test_strings_finds_utf16_text(tmp_path: Path) -> None:
    image = tmp_path / "wide.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n" + "CTF{wide_characters}".encode("utf-16-le"))
    result = StringsAnalyzer().run(_ctx(tmp_path, image))
    assert result.status == "found"
    assert result.meta["highlights"][0]["value"] == "CTF{wide_characters}"
    assert result.meta["highlights"][0]["source"] == "utf16"
