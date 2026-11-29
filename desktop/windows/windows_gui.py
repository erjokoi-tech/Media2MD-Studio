#!/usr/bin/env python3
"""
Media2MD Studio - Giao diện Desktop cho Windows 10/11 (Tkinter + TTK)
Hỗ trợ chuyển đổi Link YouTube/TikTok/Facebook/Reels (bao gồm Quét cả kênh),
Video, Audio và Tài liệu (PDF, DOCX, XLSX, PPTX, HTML, CSV, SRT...) sang .md và .txt.
"""

import os
import re
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

APP_DIR = Path(__file__).resolve().parent
CORE_SCRIPT = APP_DIR / "converter_core.py"
DEFAULT_OUTPUT = APP_DIR / "_converted_output"

WHISPER_MODELS = [
    "large-v3-turbo",
    "large-v3",
    "medium",
    "small",
    "base",
]


def resolve_worker_python() -> str:
    candidates = [
        APP_DIR / ".venv" / "Scripts" / "python.exe",
        APP_DIR / ".venv" / "bin" / "python",
        Path(sys.executable),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return sys.executable


class Media2MDWindowsApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Media2MD Studio (Windows) — Video, Audio, Tài liệu & Link Kênh -> MD / TXT")
        self.root.geometry("900x690")
        self.root.minsize(780, 600)

        self.input_paths: list[str] = []
        self.process: subprocess.Popen | None = None
        self.worker_python = resolve_worker_python()
        self._logo_photo = None

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 12, "pady": 6}

        # Header
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=12, pady=(12, 4))

        logo_path = APP_DIR / "logo-duonglv8x.jpg"
        if logo_path.exists():
            try:
                from PIL import Image, ImageTk

                img = Image.open(logo_path).resize((42, 42))
                self._logo_photo = ImageTk.PhotoImage(img)
                ttk.Label(header, image=self._logo_photo).pack(side="left", padx=(0, 10))
            except Exception:
                pass

        title_col = ttk.Frame(header)
        title_col.pack(side="left", fill="x", expand=True)
        ttk.Label(title_col, text="Media2MD Studio", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(
            title_col,
            text="Chuyển Link YouTube/TikTok/Reels, Video, Audio & Tài liệu (PDF & PDF Scan OCR/DOCX/XLSX/PPTX/HTML/CSV/SRT) sang .md & .txt",
            foreground="#555555",
        ).pack(anchor="w")

        # 1. Nguồn đầu vào
        src_frame = ttk.LabelFrame(self.root, text="1. File, Thư mục hoặc Link Video / Kênh Online")
        src_frame.pack(fill="both", expand=False, **pad)

        url_row = ttk.Frame(src_frame)
        url_row.pack(fill="x", padx=8, pady=(8, 4))
        self.url_var = tk.StringVar()
        url_entry = ttk.Entry(url_row, textvariable=self.url_var)
        url_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        url_entry.bind("<Return>", lambda _e: self.add_online_links())

        ttk.Button(url_row, text="Dán", width=6, command=self.paste_clipboard).pack(side="left", padx=(0, 4))
        self.add_link_btn = ttk.Button(url_row, text="+ Thêm Link", command=self.add_online_links)
        self.add_link_btn.pack(side="left", padx=(0, 4))
        self.scan_btn = ttk.Button(url_row, text="Quét cả kênh", command=self.scan_channel_links)
        self.scan_btn.pack(side="left", padx=(0, 4))

        self.limit_var = tk.StringVar(value="50 link")
        ttk.Combobox(
            url_row,
            textvariable=self.limit_var,
            values=["20 link", "50 link", "100 link", "200 link", "Tất cả"],
            state="readonly",
            width=9,
        ).pack(side="left")

        btn_row = ttk.Frame(src_frame)
        btn_row.pack(fill="x", padx=8, pady=4)
        ttk.Button(btn_row, text="+ Thêm File...", command=self.add_files).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="+ Thêm Thư mục...", command=self.add_folder).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Lưu DS Link", command=self.export_links).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Xoá mục chọn", command=self.remove_selected).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Xoá tất cả", command=self.clear_inputs).pack(side="left")
        self.count_var = tk.StringVar(value="0 mục")
        ttk.Label(btn_row, textvariable=self.count_var, foreground="#666666").pack(side="right")

        list_wrap = ttk.Frame(src_frame)
        list_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.listbox = tk.Listbox(list_wrap, height=6, selectmode=tk.EXTENDED, font=("Consolas", 10))
        sb = ttk.Scrollbar(list_wrap, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # 2. Tuỳ chọn đầu ra
        opt_frame = ttk.LabelFrame(self.root, text="2. Tuỳ chọn chuyển đổi")
        opt_frame.pack(fill="x", **pad)

        out_row = ttk.Frame(opt_frame)
        out_row.pack(fill="x", padx=8, pady=6)
        ttk.Label(out_row, text="Thư mục lưu:").pack(side="left")
        self.output_var = tk.StringVar(value=str(DEFAULT_OUTPUT))
        ttk.Entry(out_row, textvariable=self.output_var).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(out_row, text="Chọn...", command=self.choose_output_dir).pack(side="left", padx=(0, 4))
        ttk.Button(out_row, text="Mở Thư mục", command=self.open_output_dir).pack(side="left")

        grid = ttk.Frame(opt_frame)
        grid.pack(fill="x", padx=8, pady=(2, 6))

        ttk.Label(grid, text="Định dạng:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.format_var = tk.StringVar(value="both")
        ttk.Combobox(grid, textvariable=self.format_var, values=["both", "md", "txt"], state="readonly", width=10).grid(
            row=0, column=1, sticky="w", padx=(0, 16)
        )

        ttk.Label(grid, text="Ngôn ngữ:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        self.lang_var = tk.StringVar(value="vi")
        ttk.Combobox(grid, textvariable=self.lang_var, values=["vi", "en", "auto"], state="readonly", width=8).grid(
            row=0, column=3, sticky="w", padx=(0, 16)
        )

        ttk.Label(grid, text="Model Whisper:").grid(row=0, column=4, sticky="w", padx=(0, 6))
        self.model_var = tk.StringVar(value=WHISPER_MODELS[0])
        ttk.Combobox(grid, textvariable=self.model_var, values=WHISPER_MODELS, state="readonly", width=20).grid(
            row=0, column=5, sticky="w"
        )

        chk_row = ttk.Frame(opt_frame)
        chk_row.pack(fill="x", padx=8, pady=(0, 8))
        self.captions_var = tk.BooleanVar(value=True)
        self.timestamps_var = tk.BooleanVar(value=True)
        self.frontmatter_var = tk.BooleanVar(value=True)
        self.overwrite_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(chk_row, text="Ưu tiên phụ đề YouTube", variable=self.captions_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(chk_row, text="Mốc thời gian", variable=self.timestamps_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(chk_row, text="YAML Frontmatter", variable=self.frontmatter_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(chk_row, text="Ghi đè file cũ", variable=self.overwrite_var).pack(side="left")

        # 3. Điều khiển & Tiến trình
        ctrl = ttk.Frame(self.root)
        ctrl.pack(fill="x", padx=12, pady=6)
        self.run_btn = ttk.Button(ctrl, text="Bắt đầu chuyển đổi", command=self.start_conversion)
        self.run_btn.pack(side="left", padx=(0, 8))
        self.stop_btn = ttk.Button(ctrl, text="Dừng", command=self.stop_conversion, state="disabled")
        self.stop_btn.pack(side="left", padx=(0, 12))

        self.status_var = tk.StringVar(value="Sẵn sàng")
        ttk.Label(ctrl, textvariable=self.status_var).pack(side="left")

        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=12, pady=(0, 6))

        # 4. Nhật ký
        log_frame = ttk.LabelFrame(self.root, text="3. Nhật ký xử lý thời gian thực")
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.log_text = scrolledtext.ScrolledText(log_frame, height=11, state="disabled", font=("Consolas", 10))
        self.log_text.pack(fill="both", expand=True, padx=6, pady=6)

    def _update_count(self):
        self.count_var.set(f"{len(self.input_paths)} mục")

    def _append_log(self, text: str):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _parse_limit(self) -> int:
        val = self.limit_var.get()
        m = re.match(r"(\d+)", val)
        return int(m.group(1)) if m else 0

    def paste_clipboard(self):
        try:
            clip = self.root.clipboard_get().strip()
            if clip:
                self.url_var.set(clip)
        except Exception:
            self._append_log("Clipboard hiện đang trống.")

    def add_online_links(self):
        raw = self.url_var.get().strip()
        tokens = [t.strip() for t in re.split(r"\s+", raw) if t.strip().lower().startswith(("http://", "https://"))]
        if not tokens:
            self._append_log("Cảnh báo: Hãy dán link bắt đầu bằng https:// (YouTube, TikTok, Facebook...).")
            return
        for link in tokens:
            if link not in self.input_paths:
                self.input_paths.append(link)
                self.listbox.insert("end", "[LINK] " + link)
        self.url_var.set("")
        self._update_count()

    def scan_channel_links(self):
        raw = self.url_var.get().strip()
        if not raw.lower().startswith(("http://", "https://")):
            self._append_log("Cảnh báo: Hãy dán link kênh YouTube, TikTok, Reels hoặc Playlist vào ô link trước khi quét.")
            return
        max_items = self._parse_limit()
        self.scan_btn.configure(state="disabled")
        self.run_btn.configure(state="disabled")
        self.status_var.set("Đang quét danh sách link từ kênh...")
        self._append_log(f"=== ĐANG QUÉT KÊNH: {raw} ===")

        cmd = [self.worker_python, str(CORE_SCRIPT), raw, "--list-links", "--max-items", str(max_items)]

        def _worker():
            added = 0
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1)
                self.process = proc
                for line in proc.stdout:
                    s = line.strip()
                    if s.startswith("LINK\t"):
                        link = s[5:].strip()
                        if link:
                            added += 1
                            self.root.after(0, self._add_scanned_link, link, added)
                    elif s.startswith("ERR\t"):
                        self.root.after(0, self._append_log, "LỖI QUÉT KÊNH: " + s[4:])
                    elif s.startswith("DONE\t"):
                        self.root.after(0, self._append_log, f"Quét xong kênh: tìm thấy {s[5:]} video.")
                proc.wait()
            except Exception as exc:
                self.root.after(0, self._append_log, f"LỖI QUÉT KÊNH: {exc}")
            finally:
                self.process = None
                self.root.after(0, self._finish_scan, added)

        threading.Thread(target=_worker, daemon=True).start()

    def _add_scanned_link(self, link: str, count: int):
        if link not in self.input_paths:
            self.input_paths.append(link)
            self.listbox.insert("end", "[LINK] " + link)
            self._update_count()
        self.status_var.set(f"Đã quét được {count} link...")

    def _finish_scan(self, added: int):
        self.scan_btn.configure(state="normal")
        self.run_btn.configure(state="normal")
        self.url_var.set("")
        self.status_var.set(f"Quét xong kênh ({added} link)")

    def export_links(self):
        links = [x for x in self.input_paths if x.lower().startswith(("http://", "https://"))]
        if not links:
            messagebox.showinfo("Chưa có link", "Danh sách hiện chưa có link online nào để lưu.")
            return
        path = filedialog.asksaveasfilename(
            title="Lưu danh sách link video",
            defaultextension=".txt",
            initialfile="danh_sach_link_kenh.txt",
            filetypes=[("Text file", "*.txt")],
        )
        if path:
            Path(path).write_text("\n".join(links) + "\n", encoding="utf-8")
            self._append_log(f"Đã lưu {len(links)} link vào: {path}")

    def add_files(self):
        files = filedialog.askopenfilenames(title="Chọn file Video, Audio hoặc Tài liệu")
        for f in files:
            if f and f not in self.input_paths:
                self.input_paths.append(f)
                self.listbox.insert("end", f)
        self._update_count()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Chọn thư mục chứa file cần chuyển đổi")
        if folder and folder not in self.input_paths:
            self.input_paths.append(folder)
            self.listbox.insert("end", "[THƯ MỤC] " + folder)
            self._update_count()

    def remove_selected(self):
        for idx in reversed(list(self.listbox.curselection())):
            self.listbox.delete(idx)
            del self.input_paths[idx]
        self._update_count()

    def clear_inputs(self):
        self.listbox.delete(0, "end")
        self.input_paths.clear()
        self._update_count()

    def choose_output_dir(self):
        folder = filedialog.askdirectory(title="Chọn thư mục lưu file .md / .txt")
        if folder:
            self.output_var.set(folder)

    def open_output_dir(self):
        out = Path(self.output_var.get()).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(str(out))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(out)])
        else:
            subprocess.Popen(["xdg-open", str(out)])

    def start_conversion(self):
        if not self.input_paths:
            messagebox.showwarning("Chưa chọn nguồn", "Hãy thêm ít nhất 1 file, thư mục hoặc link video trước khi chạy.")
            return

        out_dir = self.output_var.get().strip() or str(DEFAULT_OUTPUT)
        cmd = [
            self.worker_python,
            str(CORE_SCRIPT),
            *self.input_paths,
            "-o",
            out_dir,
            "-f",
            self.format_var.get(),
            "-l",
            self.lang_var.get(),
            "--model",
            self.model_var.get(),
        ]
        if not self.timestamps_var.get():
            cmd.append("--no-timestamps")
        if not self.frontmatter_var.get():
            cmd.append("--no-frontmatter")
        if not self.captions_var.get():
            cmd.append("--no-captions")
        if self.overwrite_var.get():
            cmd.append("--force")

        self.run_btn.configure(state="disabled")
        self.scan_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.progress["value"] = 0
        self.status_var.set("Đang chuyển đổi...")
        self._append_log("=== BẮT ĐẦU CHUYỂN ĐỔI ===")
        self._append_log("Thư mục lưu: " + out_dir)

        def _worker():
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            try:
                env["PYTHONIOENCODING"] = "utf-8"
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1, env=env)
                self.process = proc
                for raw_line in proc.stdout:
                    self.root.after(0, self._handle_log_line, raw_line.rstrip("\n"))
                rc = proc.wait()
                self.root.after(0, self._on_finished, rc)
            except Exception as exc:
                self.root.after(0, self._append_log, f"LỖI KHỞI CHẠY: {exc}")
                self.root.after(0, self._on_finished, 1)

        threading.Thread(target=_worker, daemon=True).start()

    def _handle_log_line(self, line: str):
        self._append_log(line)
        m = re.match(r"^\[(\d+)/(\d+)\]", line)
        if m:
            cur, total = int(m.group(1)), int(m.group(2))
            if total > 0:
                self.progress["value"] = (cur / total) * 100
                self.status_var.set(f"Đang xử lý {cur}/{total}...")

    def _on_finished(self, rc: int):
        self.process = None
        self.run_btn.configure(state="normal")
        self.scan_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        if rc == 0:
            self.progress["value"] = 100
            self.status_var.set("Hoàn tất chuyển đổi!")
            self._append_log("=== HOÀN TẤT ===\n")
        else:
            self.status_var.set(f"Đã dừng hoặc gặp lỗi (mã {rc})")
            self._append_log(f"=== KẾT THÚC (mã {rc}) ===\n")

    def stop_conversion(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self._append_log("Đã gửi yêu cầu dừng tiến trình.")


def main():
    root = tk.Tk()
    Media2MDWindowsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
