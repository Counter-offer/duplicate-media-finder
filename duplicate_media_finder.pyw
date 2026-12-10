import ctypes
import hashlib
import json
import locale
import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".heif"}
VIDEO_EXTENSIONS = {".3gp", ".avi", ".m2ts", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".mpg", ".mts", ".ts", ".webm", ".wmv"}
MEDIA_EXTENSIONS = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
MAX_FOLDERS = 5


def detect_ui_language():
    """Use the current Windows user-interface language; default to English."""
    if os.name == "nt":
        try:
            language_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "ko" if language_id & 0x3FF == 0x12 else "en"
        except Exception:
            pass
    try:
        language = locale.getlocale()[0] or ""
        return "ko" if language.lower().startswith("ko") else "en"
    except Exception:
        return "en"


TRANSLATIONS = {
    "ko": {},
    "en": {
        "이미지": "Image",
        "영상": "Video",
        "오류": "Error",
        "중복 미디어 탐색기": "Duplicate Media Finder",
        "여러 폴더를 한 번에 비교하고, 중복 후보를 확인한 뒤 휴지통으로 정리하세요.": "Compare multiple folders, review duplicate candidates, and move selected files to the Recycle Bin.",
        "분석할 폴더": "Folders to scan",
        "＋ 폴더 추가": "＋ Add folder",
        "선택 제거": "Remove selected",
        "하위 폴더 포함": "Include subfolders",
        "분석 옵션": "Scan options",
        "유사 이미지 비교": "Compare similar images",
        "영상 주요 장면 비교": "Compare key video frames",
        "이미지 민감도": "Image sensitivity",
        "낮음": "Lower",
        "영상 민감도": "Video sensitivity",
        "민감도를 높이면 더 넓게 후보를 찾습니다.": "Higher sensitivity finds more potential matches.",
        "분석 결과": "Scan results",
        "폴더를 추가하고 분석을 시작하세요.": "Add folders and start a scan.",
        "중복 그룹 / 파일": "Duplicate group / file",
        "구분": "Recommendation",
        "유형": "Type",
        "크기": "Size",
        "메타데이터": "Metadata",
        "경로": "Path",
        "준비됨": "Ready",
        "🔎  중복 탐색": "🔎  Find duplicates",
        "후보 자동 선택": "Select recommendations",
        "선택 항목 휴지통으로": "Move selected to Recycle Bin",
        "파일 열기": "Open file",
        "FFmpeg 미설치: 영상 길이/장면 비교 제한": "FFmpeg not found: video duration/frame comparison is limited",
        "Pillow 미설치: 이미지/영상 유사 비교 제한": "Pillow not found: visual similarity checks are limited",
        "폴더 제한": "Folder limit",
        "최대 {count}개 폴더까지 선택할 수 있습니다.": "You can select up to {count} folders.",
        "분석할 폴더 선택": "Select a folder to scan",
        "폴더 선택": "Select folders",
        "먼저 분석할 폴더를 하나 이상 추가해 주세요.": "Add at least one folder before starting a scan.",
        "파일을 찾고 메타데이터를 분석하는 중…": "Finding media and analyzing metadata…",
        "분석 중": "Scanning",
        "분석 완료 · 그룹을 펼쳐 파일과 메타데이터를 확인하세요.": "Scan complete · Expand a group to review its files and metadata.",
        "분석 중 오류가 발생했습니다.": "An error occurred while scanning.",
        "분석 오류": "Scan error",
        "완전 일치": "Exact duplicate",
        "유사 후보": "Similar candidate",
        "약 {size} 절약": "~{size} recoverable",
        "보관 추천": "Recommended to keep",
        "정리 후보": "Candidate to remove",
        "각 그룹의 첫 파일을 보관하고 나머지 후보를 선택했습니다.": "Selected all candidates while keeping the first file in each group.",
        "선택 항목": "Selection",
        "휴지통으로 보낼 파일을 선택해 주세요.": "Select files to move to the Recycle Bin.",
        "휴지통으로 이동": "Move to Recycle Bin",
        "선택한 {count}개 파일({size})을 휴지통으로 이동할까요?\n\n폴더 안의 파일을 직접 검토한 뒤 진행해 주세요.": "Move {count} selected file(s) ({size}) to the Recycle Bin?\n\nReview the files in the folder before continuing.",
        "일부 파일을 이동하지 못했습니다": "Some files could not be moved",
        "{count}개 파일을 휴지통으로 이동했습니다. 남은 분석 결과를 갱신했습니다.": "Moved {count} file(s) to the Recycle Bin. Updated the remaining results.",
        "휴지통 이동 실패 (코드 {result})": "Could not move to Recycle Bin (code {result})",
        "휴지통 이동은 Windows에서만 지원합니다.": "Moving files to the Recycle Bin is supported on Windows only.",
    },
}


def tool_path(name):
    return shutil.which(name) or shutil.which(name + ".exe")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_hash(image):
    """Return a 64-bit difference hash, or None when Pillow cannot decode it."""
    try:
        from PIL import Image, ImageOps
        if isinstance(image, (str, Path)):
            with Image.open(image) as source:
                image = ImageOps.exif_transpose(source).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        else:
            image = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = list(image.getdata())
        bits = 0
        for y in range(8):
            for x in range(8):
                bits = (bits << 1) | int(pixels[y * 9 + x] > pixels[y * 9 + x + 1])
        return bits
    except Exception:
        return None


def hamming(a, b):
    return (a ^ b).bit_count()


def format_size(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024


def format_duration(seconds):
    if seconds is None:
        return "-"
    seconds = max(0, int(round(seconds)))
    hours, rem = divmod(seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}" if hours else f"{minutes:02}:{seconds:02}"


def video_metadata(path):
    ffprobe = tool_path("ffprobe")
    if not ffprobe:
        return None, "FFprobe 미설치"
    try:
        result = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,duration", "-of", "json", str(path)],
            capture_output=True, text=True, timeout=25, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        data = json.loads(result.stdout or "{}")
        streams = data.get("streams", [])
        video = next((s for s in streams if s.get("codec_type") == "video"), {})
        duration = data.get("format", {}).get("duration") or video.get("duration")
        return {"duration": float(duration) if duration else None, "width": video.get("width"), "height": video.get("height"), "codec": video.get("codec_name", "")}, None
    except Exception as exc:
        return None, str(exc)


def extract_video_hashes(path, duration):
    ffmpeg = tool_path("ffmpeg")
    if not ffmpeg or duration is None:
        return []
    try:
        from PIL import Image
    except ImportError:
        return []
    times = sorted(set(min(max(0.15, duration * fraction), max(0.15, duration - 0.15)) for fraction in (0.08, 0.25, 0.5, 0.75, 0.92)))
    hashes = []
    for stamp in times:
        try:
            result = subprocess.run(
                [ffmpeg, "-v", "error", "-ss", f"{stamp:.3f}", "-i", str(path), "-frames:v", "1", "-vf", "scale=9:8:force_original_aspect_ratio=increase,crop=9:8", "-f", "image2pipe", "-vcodec", "png", "-"],
                capture_output=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode == 0 and result.stdout:
                from io import BytesIO
                hashes.append(image_hash(Image.open(BytesIO(result.stdout))))
        except Exception:
            continue
    return [value for value in hashes if value is not None]


def image_metadata(path):
    try:
        from PIL import Image, ExifTags
        with Image.open(path) as img:
            width, height = img.size
            fmt = img.format or ""
            exif = img.getexif()
            date = ""
            if exif:
                names = {v: k for k, v in ExifTags.TAGS.items()}
                date = str(exif.get(names.get("DateTimeOriginal", -1), exif.get(names.get("DateTime", -1), "")))
            return {"width": width, "height": height, "format": fmt, "exif_date": date}
    except Exception:
        return {}


def scan_media(folders, recursive, image_threshold, video_threshold, callback, stop_event):
    files = []
    for folder in folders:
        root = Path(folder)
        iterator = root.rglob("*") if recursive else root.iterdir()
        try:
            for path in iterator:
                if path.is_file() and path.suffix.lower() in MEDIA_EXTENSIONS:
                    files.append(path)
        except (PermissionError, OSError):
            continue
    files = sorted(set(files), key=lambda p: str(p).lower())
    records = []
    total = len(files)
    for index, path in enumerate(files, 1):
        if stop_event.is_set():
            return [], []
        try:
            stat = path.stat()
            kind = "영상" if path.suffix.lower() in VIDEO_EXTENSIONS else "이미지"
            record = {"path": path, "kind": kind, "size": stat.st_size, "mtime": stat.st_mtime, "sha": None, "phash": None, "frames": [], "meta": {}, "duration": None}
            record["sha"] = sha256_file(path)
            if kind == "이미지":
                record["meta"] = image_metadata(path)
                record["phash"] = image_hash(path)
            else:
                meta, error = video_metadata(path)
                if meta:
                    record["meta"] = meta
                    record["duration"] = meta.get("duration")
                    record["frames"] = extract_video_hashes(path, record["duration"])
                elif error:
                    record["meta_error"] = error
            records.append(record)
        except (PermissionError, OSError) as exc:
            records.append({"path": path, "kind": "오류", "size": 0, "mtime": 0, "error": str(exc)})
        callback("progress", (index, total, path.name))

    # Build groups from exact content first, then perceptual similarity.
    parent = list(range(len(records)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_sha = {}
    for i, rec in enumerate(records):
        if rec.get("sha"):
            key = (rec["kind"], rec["sha"])
            if key in by_sha:
                union(i, by_sha[key])
            else:
                by_sha[key] = i

    images = [(i, r) for i, r in enumerate(records) if r.get("kind") == "이미지" and r.get("phash") is not None]
    for pos, (i, a) in enumerate(images):
        for j, b in images[pos + 1:]:
            if a["sha"] != b["sha"] and hamming(a["phash"], b["phash"]) <= image_threshold:
                union(i, j)

    videos = [(i, r) for i, r in enumerate(records) if r.get("kind") == "영상" and r.get("frames") and r.get("duration")]
    for pos, (i, a) in enumerate(videos):
        for j, b in videos[pos + 1:]:
            if a["sha"] == b["sha"]:
                continue
            da, db = a["duration"], b["duration"]
            if abs(da - db) > max(2.0, min(da, db) * 0.04):
                continue
            pair_distances = [min(hamming(x, y) for y in b["frames"]) for x in a["frames"]]
            close_count = sum(distance <= video_threshold for distance in pair_distances)
            required = min(3, len(a["frames"]), len(b["frames"]))
            if close_count >= required and sum(pair_distances) / len(pair_distances) <= video_threshold + 2:
                union(i, j)

    groups = {}
    for i in range(len(records)):
        groups.setdefault(find(i), []).append(i)
    matches = []
    for indexes in groups.values():
        if len(indexes) < 2:
            continue
        members = [records[i] for i in indexes]
        exact = len({r.get("sha") for r in members}) == 1
        matches.append({"records": sorted(members, key=lambda r: (str(r["path"]).lower(), r["size"])), "exact": exact})
    matches.sort(key=lambda group: str(group["records"][0]["path"]).lower())
    return records, matches


def send_to_recycle_bin(path, language="ko"):
    if os.name == "nt":
        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_wchar_p), ("pTo", ctypes.c_wchar_p), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", ctypes.c_bool), ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_wchar_p)]
        op = SHFILEOPSTRUCTW(None, 3, str(path) + "\0\0", None, 0x0040 | 0x0010, False, None, None)
        result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if result != 0 or op.fAnyOperationsAborted:
            message = f"Recycle Bin move failed (code {result})" if language == "en" else f"휴지통 이동 실패 (코드 {result})"
            raise OSError(message)
    else:
        message = "Moving files to the Recycle Bin is supported on Windows only." if language == "en" else "휴지통 이동은 Windows에서만 지원합니다."
        raise OSError(message)


class ToggleChip(tk.Label):
    def __init__(self, parent, text, variable, colors):
        self.label_text = text
        self.variable = variable
        self.colors = colors
        super().__init__(parent, padx=14, pady=10, font=("Segoe UI", 11, "bold"), cursor="hand2", takefocus=True)
        self.bind("<Button-1>", self.toggle)
        self.bind("<space>", self.toggle)
        self.bind("<Return>", self.toggle)
        self.variable.trace_add("write", lambda *_: self.refresh())
        self.bind("<Enter>", lambda _e: self.configure(highlightbackground=self.colors["accent"]))
        self.bind("<Leave>", lambda _e: self.refresh())
        self.refresh()

    def toggle(self, _event=None):
        self.variable.set(not self.variable.get())
        return "break"

    def refresh(self):
        active = self.variable.get()
        self.configure(
            text=f"✓  {self.label_text}" if active else f"○  {self.label_text}",
            bg="#342D54" if active else self.colors["surface2"],
            fg=self.colors["text"] if active else self.colors["muted"],
            highlightthickness=1,
            highlightbackground=self.colors["accent"] if active else self.colors["border"],
            highlightcolor=self.colors["accent"],
        )


class ValueSlider(tk.Canvas):
    def __init__(self, parent, variable, minimum, maximum, colors, **kwargs):
        self.variable = variable
        self.minimum = minimum
        self.maximum = maximum
        self.colors = colors
        super().__init__(parent, height=36, width=180, bg=colors["surface"], highlightthickness=0, **kwargs)
        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Button-1>", self.move_to)
        self.bind("<B1-Motion>", self.move_to)
        self.bind("<Enter>", lambda _e: self.configure(cursor="hand2"))
        self.variable.trace_add("write", lambda *_: self.redraw())
        self.redraw()

    def move_to(self, event):
        left, right = 9, max(10, self.winfo_width() - 9)
        ratio = min(1.0, max(0.0, (event.x - left) / (right - left)))
        self.variable.set(round(self.minimum + ratio * (self.maximum - self.minimum)))

    def redraw(self):
        self.delete("all")
        width = max(self.winfo_width(), 100)
        left, right, center_y = 10, width - 10, 18
        ratio = (self.variable.get() - self.minimum) / (self.maximum - self.minimum)
        knob_x = left + ratio * (right - left)
        self.create_line(left, center_y, right, center_y, fill="#303847", width=7, capstyle=tk.ROUND)
        self.create_line(left, center_y, knob_x, center_y, fill=self.colors["accent"], width=7, capstyle=tk.ROUND)
        self.create_oval(knob_x - 9, center_y - 9, knob_x + 9, center_y + 9, fill=self.colors["accent"], outline="#E9E2FF", width=2)


class DuplicateMediaFinder:
    def __init__(self, root):
        self.root = root
        self.language = detect_ui_language()
        self.root.title(self.tr("중복 미디어 탐색기"))
        self.root.geometry("1280x880")
        self.root.minsize(1100, 760)
        self.folders = []
        self.records = []
        self.groups = []
        self.queue = queue.Queue()
        self.stop_event = threading.Event()
        self.running = False
        self.item_records = {}
        self._style()
        self._build()
        self.root.after(120, self._poll)

    def tr(self, text, **values):
        translated = TRANSLATIONS.get(self.language, {}).get(text, text)
        return translated.format(**values) if values else translated

    def _style(self):
        self.colors = {"bg": "#10131A", "surface": "#191E28", "surface2": "#222936", "field": "#131821", "border": "#303847", "text": "#F2F4F8", "muted": "#9AA5B5", "accent": "#8B6CFF", "teal": "#5DE0C2", "warn": "#FFB86B"}
        self.root.configure(bg=self.colors["bg"])
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("App.TFrame", background=self.colors["bg"])
        style.configure("App.TLabel", background=self.colors["bg"], foreground=self.colors["text"], font=("Segoe UI", 11))
        style.configure("Muted.TLabel", background=self.colors["bg"], foreground=self.colors["muted"], font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=self.colors["surface"], foreground=self.colors["text"], font=("Segoe UI", 11))
        style.configure("Title.TLabel", background=self.colors["bg"], foreground=self.colors["text"], font=("Segoe UI", 23, "bold"))
        style.configure("TButton", background=self.colors["surface2"], foreground=self.colors["text"], borderwidth=0, padding=(14, 11), font=("Segoe UI", 10, "bold"))
        style.map("TButton", background=[("active", self.colors["border"])])
        style.configure("Accent.TButton", background=self.colors["accent"], foreground="#FFFFFF", borderwidth=0, padding=(18, 13), font=("Segoe UI", 11, "bold"))
        style.map("Accent.TButton", background=[("active", "#7654F6")])
        style.configure("Dark.TCheckbutton", background=self.colors["surface"], foreground=self.colors["text"], indicatorcolor=self.colors["field"], focuscolor=self.colors["surface"], padding=(7, 6), font=("Segoe UI", 10))
        style.map(
            "Dark.TCheckbutton",
            background=[("active", self.colors["surface"])],
            foreground=[("disabled", self.colors["muted"]), ("active", self.colors["text"])],
            indicatorcolor=[("selected", self.colors["accent"]), ("pressed", self.colors["accent"]), ("!selected", self.colors["field"])],
        )
        style.configure("Dark.Horizontal.TScale", background=self.colors["surface"], troughcolor="#303847", sliderlength=18, sliderthickness=16, borderwidth=0, relief="flat")
        style.map("Dark.Horizontal.TScale", background=[("active", self.colors["surface"])])
        style.configure("Treeview", background=self.colors["surface"], fieldbackground=self.colors["surface"], foreground=self.colors["text"], rowheight=34, borderwidth=0, font=("Segoe UI", 11))
        style.configure("Treeview.Heading", background=self.colors["surface2"], foreground=self.colors["muted"], relief="flat", font=("Segoe UI", 10, "bold"), padding=(8, 9))
        style.map("Treeview", background=[("selected", "#393254")], foreground=[("selected", "#FFFFFF")])
        style.configure("Horizontal.TProgressbar", troughcolor=self.colors["surface"], background=self.colors["teal"])

    def _build(self):
        frame = ttk.Frame(self.root, style="App.TFrame", padding=(30, 26, 30, 22))
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(5, weight=1)
        ttk.Label(frame, text="MEDIA LIBRARY TOOLS", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(frame, text=self.tr("중복 미디어 탐색기"), style="Title.TLabel").grid(row=1, column=0, sticky="w", pady=(2, 3))
        ttk.Label(frame, text=self.tr("여러 폴더를 한 번에 비교하고, 중복 후보를 확인한 뒤 휴지통으로 정리하세요."), style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 15))

        folder_card = tk.Frame(frame, bg=self.colors["surface"], padx=19, pady=16, highlightthickness=1, highlightbackground=self.colors["border"])
        folder_card.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        folder_card.columnconfigure(0, weight=1)
        header = ttk.Frame(folder_card, style="App.TFrame")
        header.configure(style="Card.TLabel")
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(header, text=self.tr("분석할 폴더"), bg=self.colors["surface"], fg=self.colors["text"], font=("Segoe UI", 12, "bold")).pack(side="left")
        self.folder_count = tk.Label(header, text="0 / 5", bg=self.colors["surface2"], fg=self.colors["teal"], font=("Segoe UI", 10, "bold"), padx=11, pady=5)
        self.folder_count.pack(side="right")
        self.folder_list = tk.Listbox(folder_card, height=3, bg=self.colors["field"], fg=self.colors["text"], selectbackground="#393254", relief="flat", borderwidth=0, highlightthickness=0, font=("Segoe UI", 11), activestyle="none")
        self.folder_list.grid(row=1, column=0, rowspan=2, sticky="ew", pady=(8, 0), padx=(0, 10))
        buttons = ttk.Frame(folder_card, style="App.TFrame")
        buttons.grid(row=1, column=1, sticky="ne", pady=(8, 0))
        ttk.Button(buttons, text=self.tr("＋ 폴더 추가"), command=self.add_folder).pack(fill="x", pady=(0, 6))
        ttk.Button(buttons, text=self.tr("선택 제거"), command=self.remove_folder).pack(fill="x")
        self.recursive = tk.BooleanVar(value=True)
        ToggleChip(folder_card, self.tr("하위 폴더 포함"), self.recursive, self.colors).grid(row=3, column=0, sticky="w", pady=(8, 0))

        options = tk.Frame(frame, bg=self.colors["surface"], padx=19, pady=16, highlightthickness=1, highlightbackground=self.colors["border"])
        options.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        tk.Label(options, text=self.tr("분석 옵션"), bg=self.colors["surface"], fg=self.colors["text"], font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 22))
        self.similar_images = tk.BooleanVar(value=True)
        self.similar_videos = tk.BooleanVar(value=True)
        ToggleChip(options, self.tr("유사 이미지 비교"), self.similar_images, self.colors).grid(row=0, column=1, sticky="w", padx=(0, 12))
        ToggleChip(options, self.tr("영상 주요 장면 비교"), self.similar_videos, self.colors).grid(row=0, column=2, sticky="w", padx=(0, 12))
        tk.Label(options, text=self.tr("이미지 민감도"), bg=self.colors["surface"], fg=self.colors["muted"], font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.image_threshold = tk.IntVar(value=8)
        ValueSlider(options, self.image_threshold, 2, 18, self.colors).grid(row=1, column=1, sticky="w", pady=(9, 0))
        tk.Label(options, text=self.tr("낮음"), bg=self.colors["surface"], fg=self.colors["muted"], font=("Segoe UI", 9)).grid(row=1, column=2, sticky="w", pady=(12, 0))
        tk.Label(options, text=self.tr("영상 민감도"), bg=self.colors["surface"], fg=self.colors["muted"], font=("Segoe UI", 10)).grid(row=1, column=3, sticky="w", padx=(28, 0), pady=(12, 0))
        self.video_threshold = tk.IntVar(value=10)
        ValueSlider(options, self.video_threshold, 3, 20, self.colors).grid(row=1, column=4, sticky="w", pady=(9, 0))
        tk.Label(options, text=self.tr("민감도를 높이면 더 넓게 후보를 찾습니다."), bg=self.colors["surface"], fg=self.colors["muted"], font=("Segoe UI", 10)).grid(row=2, column=1, columnspan=4, sticky="w", pady=(9, 0))

        result_header = ttk.Frame(frame, style="App.TFrame")
        result_header.grid(row=5, column=0, sticky="ew", pady=(1, 7))
        result_header.columnconfigure(0, weight=1)
        ttk.Label(result_header, text=self.tr("분석 결과"), style="App.TLabel", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w")
        self.summary = tk.Label(result_header, text=self.tr("폴더를 추가하고 분석을 시작하세요."), bg=self.colors["bg"], fg=self.colors["muted"], font=("Segoe UI", 10))
        self.summary.grid(row=0, column=1, sticky="e")

        table_card = tk.Frame(frame, bg=self.colors["surface"], padx=1, pady=1, highlightthickness=1, highlightbackground=self.colors["border"])
        table_card.grid(row=6, column=0, sticky="nsew")
        frame.rowconfigure(6, weight=1)
        table_card.rowconfigure(0, weight=1)
        table_card.columnconfigure(0, weight=1)
        columns = ("role", "kind", "size", "details", "path")
        self.tree = ttk.Treeview(table_card, columns=columns, show="tree headings", selectmode="extended")
        self.tree.heading("#0", text=self.tr("중복 그룹 / 파일"))
        self.tree.heading("role", text=self.tr("구분"))
        self.tree.heading("kind", text=self.tr("유형"))
        self.tree.heading("size", text=self.tr("크기"))
        self.tree.heading("details", text=self.tr("메타데이터"))
        self.tree.heading("path", text=self.tr("경로"))
        self.tree.column("#0", width=310, minwidth=230)
        self.tree.column("role", width=125, anchor="center")
        self.tree.column("kind", width=90, anchor="center")
        self.tree.column("size", width=110, anchor="e")
        self.tree.column("details", width=270)
        self.tree.column("path", width=500)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll = ttk.Scrollbar(table_card, orient="horizontal", command=self.tree.xview)
        xscroll.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.bind("<Double-1>", lambda _e: self.open_selected())

        bottom = ttk.Frame(frame, style="App.TFrame")
        bottom.grid(row=7, column=0, sticky="ew", pady=(10, 0))
        bottom.columnconfigure(0, weight=1)
        self.status = tk.StringVar(value=self.tr("준비됨"))
        ttk.Label(bottom, textvariable=self.status, style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        self.progress = ttk.Progressbar(bottom, mode="determinate", length=220, style="Horizontal.TProgressbar")
        self.progress.grid(row=0, column=1, sticky="e", padx=(8, 10))
        self.scan_button = ttk.Button(bottom, text=self.tr("🔎  중복 탐색"), style="Accent.TButton", command=self.start_scan)
        self.scan_button.grid(row=0, column=2, padx=(0, 7))
        ttk.Button(bottom, text=self.tr("후보 자동 선택"), command=self.select_recommended).grid(row=0, column=3, padx=(0, 7))
        ttk.Button(bottom, text=self.tr("선택 항목 휴지통으로"), command=self.delete_selected).grid(row=0, column=4, padx=(0, 7))
        ttk.Button(bottom, text=self.tr("파일 열기"), command=self.open_selected).grid(row=0, column=5)
        deps = []
        if not tool_path("ffmpeg") or not tool_path("ffprobe"):
            deps.append(self.tr("FFmpeg 미설치: 영상 길이/장면 비교 제한"))
        try:
            import PIL  # noqa: F401
        except ImportError:
            deps.append(self.tr("Pillow 미설치: 이미지/영상 유사 비교 제한"))
        if deps:
            self.status.set(" · ".join(deps))

    def add_folder(self):
        if len(self.folders) >= MAX_FOLDERS:
            messagebox.showinfo(self.tr("폴더 제한"), self.tr("최대 {count}개 폴더까지 선택할 수 있습니다.", count=MAX_FOLDERS))
            return
        folder = filedialog.askdirectory(title=self.tr("분석할 폴더 선택"))
        if not folder:
            return
        folder = str(Path(folder).resolve())
        if folder in self.folders:
            return
        self.folders.append(folder)
        self.folder_list.insert(tk.END, folder)
        self.folder_count.configure(text=f"{len(self.folders)} / {MAX_FOLDERS}")

    def remove_folder(self):
        indexes = list(self.folder_list.curselection())
        for index in reversed(indexes):
            self.folder_list.delete(index)
            del self.folders[index]
        self.folder_count.configure(text=f"{len(self.folders)} / {MAX_FOLDERS}")

    def start_scan(self):
        if self.running:
            return
        if not self.folders:
            messagebox.showwarning(self.tr("폴더 선택"), self.tr("먼저 분석할 폴더를 하나 이상 추가해 주세요."))
            return
        self.running = True
        self.stop_event.clear()
        self.scan_button.configure(state="disabled")
        self.progress.configure(value=0, maximum=1)
        self.status.set(self.tr("파일을 찾고 메타데이터를 분석하는 중…"))
        self.summary.configure(text=self.tr("분석 중"))
        self.tree.delete(*self.tree.get_children())
        folders = list(self.folders)
        recursive = self.recursive.get()
        image_threshold = round(self.image_threshold.get()) if self.similar_images.get() else -1
        video_threshold = round(self.video_threshold.get()) if self.similar_videos.get() else -1
        def worker():
            try:
                records, groups = scan_media(folders, recursive, image_threshold, video_threshold, lambda *args: self.queue.put(args), self.stop_event)
                self.queue.put(("done", (records, groups)))
            except Exception as exc:
                self.queue.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def _poll(self):
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "progress":
                    index, total, name = payload
                    self.progress.configure(maximum=max(total, 1), value=index)
                    self.status.set(f"{self.tr('분석 중')} {index:,} / {total:,} · {name}")
                elif kind == "done":
                    self.records, self.groups = payload
                    self._show_groups()
                    self.running = False
                    self.scan_button.configure(state="normal")
                    duplicate_files = sum(len(group["records"]) - 1 for group in self.groups)
                    self.summary.configure(text=self._summary_text(duplicate_files))
                    self.status.set(self.tr("분석 완료 · 그룹을 펼쳐 파일과 메타데이터를 확인하세요."))
                    self.progress.configure(value=self.progress["maximum"])
                elif kind == "error":
                    self.running = False
                    self.scan_button.configure(state="normal")
                    self.status.set(self.tr("분석 중 오류가 발생했습니다."))
                    messagebox.showerror(self.tr("분석 오류"), payload)
        except queue.Empty:
            pass
        self.root.after(120, self._poll)

    def _show_groups(self):
        self.tree.delete(*self.tree.get_children())
        self.item_records.clear()
        for group_index, group in enumerate(self.groups, 1):
            members = group["records"]
            reclaim = sum(item["size"] for item in members[1:])
            label = self.tr("완전 일치") if group["exact"] else self.tr("유사 후보")
            group_title = f"Group {group_index:03}" if self.language == "en" else f"그룹 {group_index:03}"
            group_id = self.tree.insert("", "end", text=f"{group_title} · {label} · {len(members)}", values=(self.tr("약 {size} 절약", size=format_size(reclaim)), "", "", ""), open=True)
            for index, rec in enumerate(members):
                if rec["kind"] == "이미지":
                    details = f"{rec['meta'].get('width', '?')} × {rec['meta'].get('height', '?')} · {rec['meta'].get('format', '')}"
                    if rec["meta"].get("exif_date"):
                        details += f" · {rec['meta']['exif_date']}"
                else:
                    details = f"{format_duration(rec.get('duration'))} · {rec['meta'].get('width', '?')} × {rec['meta'].get('height', '?')} · {rec['meta'].get('codec', '')}"
                role = self.tr("보관 추천") if index == 0 else self.tr("정리 후보")
                item_id = self.tree.insert(group_id, "end", text=rec["path"].name, values=(role, self.tr(rec["kind"]), format_size(rec["size"]), details, str(rec["path"])))
                self.item_records[item_id] = rec

    def select_recommended(self):
        self.tree.selection_remove(self.tree.selection())
        for group_id in self.tree.get_children(""):
            children = self.tree.get_children(group_id)
            for child in children[1:]:
                self.tree.selection_add(child)
        self.status.set(self.tr("각 그룹의 첫 파일을 보관하고 나머지 후보를 선택했습니다."))

    def selected_records(self):
        selected = []
        for item_id in self.tree.selection():
            if item_id in self.item_records:
                selected.append(self.item_records[item_id])
            else:
                selected.extend(self.item_records[c] for c in self.tree.get_children(item_id) if c in self.item_records)
        unique = {}
        for rec in selected:
            unique[str(rec["path"])] = rec
        return list(unique.values())

    def delete_selected(self):
        records = self.selected_records()
        if not records:
            messagebox.showinfo(self.tr("선택 항목"), self.tr("휴지통으로 보낼 파일을 선택해 주세요."))
            return
        total_size = sum(rec["size"] for rec in records)
        confirm = self.tr("선택한 {count}개 파일({size})을 휴지통으로 이동할까요?\n\n폴더 안의 파일을 직접 검토한 뒤 진행해 주세요.", count=len(records), size=format_size(total_size))
        if not messagebox.askyesno(self.tr("휴지통으로 이동"), confirm):
            return
        moved, failures = [], []
        for rec in records:
            try:
                send_to_recycle_bin(rec["path"], self.language)
                moved.append(str(rec["path"]))
            except Exception as exc:
                failures.append(f"{rec['path']} · {exc}")
        if failures:
            messagebox.showwarning(self.tr("일부 파일을 이동하지 못했습니다"), "\n".join(failures[:8]))
        if moved:
            moved_paths = set(moved)
            self.records = [rec for rec in self.records if str(rec["path"]) not in moved_paths]
            updated_groups = []
            for group in self.groups:
                remaining = [rec for rec in group["records"] if str(rec["path"]) not in moved_paths]
                if len(remaining) >= 2:
                    updated_groups.append({"records": remaining, "exact": group["exact"]})
            self.groups = updated_groups
            self._show_groups()
            duplicate_files = sum(len(group["records"]) - 1 for group in self.groups)
            self.summary.configure(text=self._summary_text(duplicate_files))
            self.status.set(self.tr("{count}개 파일을 휴지통으로 이동했습니다. 남은 분석 결과를 갱신했습니다.", count=len(moved)))

    def open_selected(self):
        records = self.selected_records()
        if not records:
            selection = self.tree.focus()
            if selection in self.item_records:
                records = [self.item_records[selection]]
        if not records:
            return
        try:
            os.startfile(str(records[0]["path"]))
        except Exception as exc:
            messagebox.showerror(self.tr("파일 열기"), str(exc))

    def _summary_text(self, duplicate_files):
        if self.language == "en":
            return f"{len(self.records):,} media · {len(self.groups):,} groups · {duplicate_files:,} candidates"
        return f"미디어 {len(self.records):,}개 · 중복 그룹 {len(self.groups):,}개 · 후보 {duplicate_files:,}개"


if __name__ == "__main__":
    root = tk.Tk()
    app = DuplicateMediaFinder(root)
    root.mainloop()
