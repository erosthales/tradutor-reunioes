"""Exporta transcrição e notas da reunião (Markdown, Word e legendas SRT)."""
import shutil
import time
from pathlib import Path

from .config import LANGS


def session_dir(base: str, transcript) -> Path:
    d = Path(base) / transcript.started.strftime("%Y-%m-%d_%H%M")
    d.mkdir(parents=True, exist_ok=True)
    return d


def transcript_md(transcript) -> str:
    out = [f"# Transcrição — {transcript.started:%d/%m/%Y %H:%M}", ""]
    with transcript.lock:
        for l in transcript.lines:
            out.append(f"**[{l.ts:%H:%M:%S}] {l.speaker}** ({LANGS.get(l.lang, l.lang)}): {l.original}")
            if l.translation:
                out.append(f"> {l.translation}")
            out.append("")
    return "\n".join(out)


def transcript_srt(transcript) -> str:
    out = []
    with transcript.lock:
        lines = list(transcript.lines)
    t0 = transcript.started
    for i, l in enumerate(lines, 1):
        start = (l.ts - t0).total_seconds()
        end = (lines[i].ts - t0).total_seconds() if i < len(lines) else start + 4
        out += [str(i), f"{_srt(start)} --> {_srt(max(end, start + 1))}", l.translation or l.original, ""]
    return "\n".join(out)


def _srt(s: float) -> str:
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{sec:02},{ms:03}"


def save_transcript(base: str, transcript) -> Path:
    d = session_dir(base, transcript)
    (d / "transcricao.md").write_text(transcript_md(transcript), encoding="utf-8")
    (d / "legendas.srt").write_text(transcript_srt(transcript), encoding="utf-8")
    return d


def save_notes(base: str, transcript, notes_md: str) -> Path:
    d = save_transcript(base, transcript)
    title = f"# Notas da reunião — {transcript.started:%d/%m/%Y %H:%M}\n\n"
    (d / "notas.md").write_text(title + notes_md, encoding="utf-8")
    _docx(d / "notas.docx", title + notes_md, transcript)
    return d


def _docx(path: Path, md: str, transcript) -> None:
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    table_rows: list[list[str]] = []

    def flush_table():
        rows = [r for r in table_rows if not set("".join(r)) <= set("-: ")]
        if rows:
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.style = "Light Grid Accent 1"
            for i, r in enumerate(rows):
                for j, c in enumerate(r[:len(rows[0])]):
                    t.cell(i, j).text = c
        table_rows.clear()

    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("|"):
            table_rows.append([c.strip() for c in line.strip("|").split("|")])
            continue
        flush_table()
        if line.startswith("# "):
            doc.add_heading(line[2:], 0)
        elif line.startswith("## "):
            doc.add_heading(line[3:], 1)
        elif line.startswith("### "):
            doc.add_heading(line[4:], 2)
        elif line.lstrip().startswith(("- ", "* ")):
            _rich(doc.add_paragraph(style="List Bullet"), line.lstrip()[2:])
        elif line:
            _rich(doc.add_paragraph(), line)
    flush_table()

    doc.add_page_break()
    doc.add_heading("Transcrição", 1)
    with transcript.lock:
        for l in transcript.lines:
            p = doc.add_paragraph()
            p.add_run(f"[{l.ts:%H:%M:%S}] {l.speaker}: ").bold = True
            p.add_run(l.original)
            if l.translation:
                doc.add_paragraph(l.translation).runs[0].italic = True
    doc.save(path)


def _rich(p, text: str) -> None:
    """Aplica **negrito** do Markdown."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if part:
            p.add_run(part).bold = i % 2 == 1


def cleanup_old(base: str, days: int) -> int:
    """Apaga pastas de reunião (AAAA-MM-DD_HHMM) mais antigas que `days`. Retorna quantas apagou."""
    if not days or days <= 0:
        return 0
    root = Path(base)
    if not root.is_dir():
        return 0
    limit = time.time() - days * 86400
    removed = 0
    for d in root.iterdir():
        name = d.name
        is_meeting = d.is_dir() and len(name) == 15 and name[4] == "-" and name[10] == "_"
        if is_meeting and d.stat().st_mtime < limit:
            shutil.rmtree(d, ignore_errors=True)
            removed += 1
    return removed
