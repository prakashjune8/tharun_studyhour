r"""
ScholasticPulse V4 — Dedicated Tharun Study Vault Manager.
Manages a persistent, human-browsable Study Vault strictly outside _MEIPASS:
    D:\THARUN PROJECT\THARUN_VAULT\
      ├── 01_INBOX_INPUT\        (Raw drops: photos, PDFs, notes)
      ├── 02_DIARY_ENTRIES\      (School diary photos, PDFs, docs)
      ├── 03_TIMETABLE\          (School timetables & balanced schedules)
      ├── 04_TEXTBOOKS_PDF\      (Subject-wise Textbook PDFs & Model Papers)
      │     ├── Mathematics\
      │     ├── Physical_Science\
      │     ├── Biological_Science\
      │     ├── Social_Science\
      │     ├── Tamil\
      │     ├── English\
      │     └── Hindi\
      └── vault_index.json       (Mtime-cached reference text index for Question Framing)
"""

from __future__ import annotations

import datetime
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


OFFICIAL_SUBJECTS: List[Tuple[str, str]] = [
    ("Mathematics", "Mathematics"),
    ("Physical Science", "Physical_Science"),
    ("Biological Science", "Biological_Science"),
    ("Social Science", "Social_Science"),
    ("Tamil", "Tamil"),
    ("English", "English"),
    ("Hindi", "Hindi"),
]

SUBJECT_ALIASES: Dict[str, str] = {
    "math": "Mathematics",
    "maths": "Mathematics",
    "mathematics": "Mathematics",
    "phy": "Physical_Science",
    "physics": "Physical_Science",
    "chem": "Physical_Science",
    "chemistry": "Physical_Science",
    "physical science": "Physical_Science",
    "physical_science": "Physical_Science",
    "science": "Physical_Science",
    "bio": "Biological_Science",
    "biology": "Biological_Science",
    "biological science": "Biological_Science",
    "biological_science": "Biological_Science",
    "soc": "Social_Science",
    "social": "Social_Science",
    "history": "Social_Science",
    "geography": "Social_Science",
    "civics": "Social_Science",
    "social science": "Social_Science",
    "social_science": "Social_Science",
    "tamil": "Tamil",
    "eng": "English",
    "english": "English",
    "hindi": "Hindi",
}


def resolve_vault_root() -> Path:
    """Resolve persistent THARUN_VAULT directory strictly outside temporary _MEIPASS."""
    preferred = Path(r"D:\THARUN PROJECT\THARUN_VAULT")
    if preferred.parent.exists():
        return preferred
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "THARUN_VAULT"
    return Path(__file__).resolve().parent.parent / "THARUN_VAULT"


def normalize_subject_folder(subject: str) -> str:
    key = (subject or "Mathematics").strip().lower()
    if key in SUBJECT_ALIASES:
        return SUBJECT_ALIASES[key]
    for alias, folder in SUBJECT_ALIASES.items():
        if alias in key:
            return folder
    return "Mathematics"


def _extract_text_from_file(path: Path, max_pages: int = 12, max_chars: int = 8000) -> str:
    """Extract clean reference text from PDF, TXT/MD, or DOCX offline."""
    ext = path.suffix.lower()
    try:
        if ext in (".txt", ".md", ".csv", ".json"):
            return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]

        if ext == ".pdf":
            try:
                from pypdf import PdfReader

                reader = PdfReader(str(path))
                chunks = []
                total = 0
                for page in reader.pages[:max_pages]:
                    txt = (page.extract_text() or "").strip()
                    if txt:
                        chunks.append(txt)
                        total += len(txt)
                        if total >= max_chars:
                            break
                return "\n\n".join(chunks)[:max_chars]
            except Exception:
                return ""

        if ext == ".docx":
            try:
                import docx

                doc = docx.Document(str(path))
                txt = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
                return txt[:max_chars]
            except Exception:
                return ""
    except Exception:
        return ""
    return ""


class TharunVaultManager:
    """Dedicated Study Vault manager for Input, Diary, Timetable, and Subject Textbook PDFs."""

    CATEGORY_DIRS = {
        "input": "01_INBOX_INPUT",
        "diary": "02_DIARY_ENTRIES",
        "timetable": "03_TIMETABLE",
        "textbooks": "04_TEXTBOOKS_PDF",
    }

    def __init__(self, vault_root: Optional[Path] = None) -> None:
        self.root: Path = vault_root or resolve_vault_root()
        self.index_path: Path = self.root / "vault_index.json"
        self.ensure_structure()

    def ensure_structure(self) -> Path:
        """Create all dedicated vault folders and 7 official subject textbook folders."""
        self.root.mkdir(parents=True, exist_ok=True)
        for sub in self.CATEGORY_DIRS.values():
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        tb_root = self.root / self.CATEGORY_DIRS["textbooks"]
        for _, folder_name in OFFICIAL_SUBJECTS:
            (tb_root / folder_name).mkdir(parents=True, exist_ok=True)

        readme = self.root / "README_VAULT.txt"
        if not readme.exists():
            readme.write_text(
                "THARUN STUDY VAULT (ScholasticPulse V4)\n"
                "=======================================\n"
                "01_INBOX_INPUT   : Drop any raw photo, PDF, Word doc, or note here.\n"
                "02_DIARY_ENTRIES : School diary scans, homework photos, and diary docs.\n"
                "03_TIMETABLE     : School timetable PDFs/images and study schedules.\n"
                "04_TEXTBOOKS_PDF : Place subject Textbook PDFs inside each subject folder.\n"
                "                   Questions generated in Exam Studio automatically read\n"
                "                   these reference PDFs so every test matches Tharun's books!\n",
                encoding="utf-8",
            )
        return self.root

    def _load_index(self) -> Dict[str, Any]:
        if self.index_path.exists():
            try:
                return json.loads(self.index_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"updated_at": "", "files": {}}

    def _save_index(self, idx: Dict[str, Any]) -> None:
        idx["updated_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        tmp = self.index_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(idx, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.index_path)

    def add_file(self, category: str, src_path: str, subject: Optional[str] = None) -> Dict[str, Any]:
        """Copy a file into the right Vault category/subject folder and immediately index it."""
        src = Path(src_path)
        if not src.exists():
            raise FileNotFoundError(f"Source file not found: {src_path}")

        cat_folder = self.CATEGORY_DIRS.get(category, self.CATEGORY_DIRS["input"])
        if category == "textbooks":
            subj_folder = normalize_subject_folder(subject or "Mathematics")
            dest_dir = self.root / cat_folder / subj_folder
        else:
            subj_folder = ""
            dest_dir = self.root / cat_folder

        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)

        # Also mirror textbook PDFs into EXAM_SYSTEM_V3 so V3 Vault Library stays in sync
        if category == "textbooks" and dest.suffix.lower() == ".pdf":
            v3_tb = self.root.parent / "EXAM_SYSTEM_V3" / "02_UPLOADED_TEXTBOOKS_PDF"
            if v3_tb.exists():
                try:
                    shutil.copy2(dest, v3_tb / dest.name)
                except Exception:
                    pass

        rec = self.index_single_file(dest, category=category, subject_folder=subj_folder)
        return rec

    def index_single_file(self, file_path: Path, category: str, subject_folder: str = "") -> Dict[str, Any]:
        idx = self._load_index()
        rel = str(file_path.relative_to(self.root)).replace("\\", "/")
        st = file_path.stat()
        mtime = round(st.st_mtime, 2)
        existing = idx["files"].get(rel)

        if existing and existing.get("mtime") == mtime and existing.get("size") == st.st_size:
            return existing

        extracted = _extract_text_from_file(file_path)
        rec = {
            "rel_path": rel,
            "abs_path": str(file_path),
            "name": file_path.name,
            "category": category,
            "subject": subject_folder.replace("_", " ") if subject_folder else "",
            "subject_folder": subject_folder,
            "size": st.st_size,
            "mtime": mtime,
            "extracted_chars": len(extracted),
            "excerpt": extracted[:6000],
            "indexed_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        idx["files"][rel] = rec
        self._save_index(idx)
        return rec

    def scan_and_index_all(self) -> Dict[str, Any]:
        """Scan every Vault folder, index new/modified PDFs/docs, and prune deleted files."""
        self.ensure_structure()
        idx = self._load_index()
        seen = set()
        counts = {"input": 0, "diary": 0, "timetable": 0, "textbooks": 0}
        subject_counts = {disp: 0 for disp, _ in OFFICIAL_SUBJECTS}

        for cat, folder_name in self.CATEGORY_DIRS.items():
            base = self.root / folder_name
            for p in base.rglob("*"):
                if not p.is_file() or p.name.startswith("."):
                    continue
                rel = str(p.relative_to(self.root)).replace("\\", "/")
                seen.add(rel)
                subj_folder = ""
                if cat == "textbooks":
                    try:
                        subj_folder = p.relative_to(base).parts[0]
                    except Exception:
                        subj_folder = "Mathematics"
                    disp = subj_folder.replace("_", " ")
                    if disp in subject_counts:
                        subject_counts[disp] += 1
                counts[cat] += 1

                st = p.stat()
                mtime = round(st.st_mtime, 2)
                cur = idx["files"].get(rel)
                if not cur or cur.get("mtime") != mtime or cur.get("size") != st.st_size:
                    extracted = _extract_text_from_file(p)
                    idx["files"][rel] = {
                        "rel_path": rel,
                        "abs_path": str(p),
                        "name": p.name,
                        "category": cat,
                        "subject": subj_folder.replace("_", " ") if subj_folder else "",
                        "subject_folder": subj_folder,
                        "size": st.st_size,
                        "mtime": mtime,
                        "extracted_chars": len(extracted),
                        "excerpt": extracted[:6000],
                        "indexed_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }

        # Prune removed files
        for rel in list(idx["files"].keys()):
            if rel not in seen:
                del idx["files"][rel]

        self._save_index(idx)
        return {
            "vault_root": str(self.root),
            "counts": counts,
            "subject_counts": subject_counts,
            "total_files": sum(counts.values()),
            "files": sorted(idx["files"].values(), key=lambda r: (r.get("category", ""), r.get("subject", ""), r.get("name", ""))),
        }

    def extract_subject_reference_context(self, subject: str, max_chars: int = 5500) -> Dict[str, Any]:
        """
        Return grounded reference material for a specific subject from:
          1. 04_TEXTBOOKS_PDF/<Subject>/ (all indexed PDFs/DOCX/TXT)
          2. Recent diary tasks for that subject (from 02_DIARY_ENTRIES or tharun_diary_format.json)
          3. Timetable context (from 03_TIMETABLE)
        Used directly by GeminiQuestionArchitect so questions strictly follow Tharun's textbooks & diary.
        """
        self.scan_and_index_all()
        idx = self._load_index()
        target_folder = normalize_subject_folder(subject)
        target_disp = target_folder.replace("_", " ")

        textbook_chunks: List[str] = []
        filenames: List[str] = []
        total_len = 0

        for rec in idx.get("files", {}).values():
            if rec.get("category") == "textbooks" and rec.get("subject_folder") == target_folder:
                excerpt = (rec.get("excerpt") or "").strip()
                if excerpt:
                    header = f"--- TEXTBOOK REFERENCE: {rec['name']} ({target_disp}) ---\n"
                    chunk = header + excerpt
                    if total_len + len(chunk) > max_chars:
                        chunk = chunk[: max(200, max_chars - total_len)]
                    textbook_chunks.append(chunk)
                    filenames.append(rec["name"])
                    total_len += len(chunk)
                    if total_len >= max_chars:
                        break

        # Pull recent diary items for this subject for additional alignment
        diary_lines: List[str] = []
        for candidate in [
            self.root / "02_DIARY_ENTRIES" / "tharun_diary_format.json",
            self.root.parent / "VERSION_4_WORKPLACE" / "tharun_diary_format.json",
            self.root.parent / "VERSION_3_WORKPLACE" / "tharun_diary_format.json",
        ]:
            if candidate.exists():
                try:
                    d_json = json.loads(candidate.read_text(encoding="utf-8"))
                    for entry in d_json.get("diary_entries", [])[-10:]:
                        for it in entry.get("items", []):
                            if normalize_subject_folder(it.get("subject", "")) == target_folder:
                                diary_lines.append(f"[{entry.get('date', '')}] {it.get('task', '')}")
                    break
                except Exception:
                    continue

        combined = "\n\n".join(textbook_chunks)
        if diary_lines:
            diary_block = f"\n\n--- RECENT SCHOOL DIARY TASKS ({target_disp}) ---\n" + "\n".join(diary_lines[-8:])
            combined = (combined + diary_block).strip()

        return {
            "subject": target_disp,
            "filenames": filenames,
            "diary_task_count": len(diary_lines),
            "reference_text": combined[: max_chars + 1000],
            "has_textbook_pdf": len(filenames) > 0,
        }


if __name__ == "__main__":
    mgr = TharunVaultManager()
    summary = mgr.scan_and_index_all()
    print(f"Vault Root: {summary['vault_root']}")
    print(f"Counts: {summary['counts']}")
    print(f"Subject Textbook Counts: {summary['subject_counts']}")
