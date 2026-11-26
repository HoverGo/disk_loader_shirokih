"""Графический интерфейс Windows для демонстрации лабораторной."""

from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from . import __version__, fat_ops, iso_ops, ntfs_ops

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples" / "images"

FORMATS = {
    "Флоппи (FAT12, .img)": "floppy",
    "CD/DVD (ISO 9660, .iso)": "iso",
    "HDD VHD + FAT": "vhd-fat",
    "HDD VHD + NTFS": "vhd-ntfs",
}

FORMAT_HINTS = {
    "floppy": "1.44 МБ · FAT12 · .img",
    "iso": "ISO 9660 + Joliet · .iso",
    "vhd-fat": "VHD · FAT · обычно 16-64 МБ",
    "vhd-ntfs": "VHD · NTFS · запись может нуждаться в правах админа",
}

DEFAULT_CREATE_NAMES = {
    "floppy": "floppy.img",
    "iso": "disk.iso",
    "vhd-fat": "disk_fat.vhd",
    "vhd-ntfs": "disk_ntfs.vhd",
}

DEFAULT_LABELS = {
    "floppy": "FLOPPY",
    "iso": "DISKLAB",
    "vhd-fat": "VHDFAT",
    "vhd-ntfs": "VHDNTFS",
}

DEFAULT_SIZES = {
    "floppy": "1",
    "iso": "1",
    "vhd-fat": "64",
    "vhd-ntfs": "100",
}

EXT_FILTERS = {
    "floppy": [("Образы флоппи", "*.img *.ima"), ("Все файлы", "*.*")],
    "iso": [("ISO образы", "*.iso"), ("Все файлы", "*.*")],
    "vhd-fat": [("VHD образы", "*.vhd"), ("Все файлы", "*.*")],
    "vhd-ntfs": [("VHD образы", "*.vhd"), ("Все файлы", "*.*")],
}

DEFAULT_EXT = {
    "floppy": ".img",
    "iso": ".iso",
    "vhd-fat": ".vhd",
    "vhd-ntfs": ".vhd",
}

BG = "#f3f4f6"
SURFACE = "#ffffff"
BORDER = "#cbd5e1"
TEXT = "#0f172a"
MUTED = "#64748b"
ACCENT = "#0f766e"
ACCENT_DARK = "#115e59"
DANGER = "#b91c1c"
DANGER_DARK = "#991b1b"


def enable_windows_dpi() -> None:
    """Убирает «мыльную» картинку на масштабах Windows 125%/150%."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class DiskLoaderApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Disk Loader - работа с образами  v{__version__}")
        self.minsize(1000, 720)
        self.geometry("1100x760")
        self.configure(bg=BG)

        self._queue: queue.Queue = queue.Queue()
        self._busy = False
        self._action_buttons: list[tk.Button] = []
        self._suppress_format_reset = True

        self._build_style()
        self._build_ui()
        self._suppress_format_reset = False
        self._on_format(reset_fields=True)
        self.after(100, self._poll_queue)

    def _build_style(self) -> None:
        style = ttk.Style(self)
        # vista/xpnative резче на Windows, чем кастомный clam
        for theme in ("vista", "xpnative", "winnative", "clam"):
            try:
                style.theme_use(theme)
                break
            except tk.TclError:
                continue

        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE)
        style.configure("Header.TFrame", background=SURFACE)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Card.TLabel", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=SURFACE, foreground=TEXT, font=("Segoe UI", 16, "bold"))
        style.configure("Sub.TLabel", background=SURFACE, foreground=MUTED, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=SURFACE, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Hint.TLabel", background=SURFACE, foreground=ACCENT, font=("Segoe UI", 9))
        style.configure("Section.TLabel", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10, "bold"))
        style.configure("Status.TLabel", background="#e2e8f0", foreground=TEXT, font=("Segoe UI", 9))
        style.configure("TLabelframe", background=SURFACE)
        style.configure("TLabelframe.Label", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10, "bold"))
        style.configure("TRadiobutton", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TCheckbutton", background=SURFACE, foreground=TEXT, font=("Segoe UI", 9))
        style.configure("TEntry", font=("Segoe UI", 10))

    def _tk_button(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        *,
        kind: str = "primary",
    ) -> tk.Button:
        """Обычный tk.Button - ttk-стили на Windows часто «съедают» кнопки."""
        if kind == "danger":
            bg, active, fg = DANGER, DANGER_DARK, "#ffffff"
        elif kind == "secondary":
            bg, active, fg = "#e2e8f0", "#cbd5e1", TEXT
        else:
            bg, active, fg = ACCENT, ACCENT_DARK, "#ffffff"

        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=("Segoe UI", 9, "bold" if kind != "secondary" else "normal"),
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=fg,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            highlightthickness=0,
        )
        return btn

    def _build_ui(self) -> None:
        header = ttk.Frame(self, style="Header.TFrame", padding=(18, 12))
        header.pack(fill="x")
        ttk.Label(header, text="Disk Loader", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Работа с образами: создать · список · извлечь · добавить · заменить · удалить",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        body = ttk.Frame(self, padding=(14, 10, 14, 6))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # ----- слева: тип / параметры -----
        left = tk.Frame(body, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=12)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 10))

        ttk.Label(left, text="Тип образа", style="Section.TLabel").pack(anchor="w")
        self.format_hint = ttk.Label(left, text="", style="Hint.TLabel", wraplength=220)
        self.format_hint.pack(anchor="w", pady=(2, 8))

        self.format_var = tk.StringVar(value=list(FORMATS.keys())[0])
        for label in FORMATS:
            ttk.Radiobutton(
                left,
                text=label,
                value=label,
                variable=self.format_var,
                command=self._on_format,
            ).pack(anchor="w", pady=2)

        ttk.Separator(left).pack(fill="x", pady=12)
        ttk.Label(left, text="Параметры создания", style="Section.TLabel").pack(anchor="w")

        opts = ttk.Frame(left, style="Card.TFrame")
        opts.pack(fill="x", pady=(6, 0))
        opts.columnconfigure(0, weight=1)

        ttk.Label(opts, text="Метка тома", style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        self.label_var = tk.StringVar(value="DISKLAB")
        ttk.Entry(opts, textvariable=self.label_var).grid(row=1, column=0, sticky="ew", pady=(2, 8))

        self.size_label = ttk.Label(opts, text="Размер VHD, МБ", style="Muted.TLabel")
        self.size_label.grid(row=2, column=0, sticky="w")
        self.size_var = tk.StringVar(value="64")
        self.size_entry = ttk.Entry(opts, textvariable=self.size_var)
        self.size_entry.grid(row=3, column=0, sticky="ew", pady=(2, 8))

        self.ntfs_no_format = tk.BooleanVar(value=True)
        self.ntfs_check = ttk.Checkbutton(
            opts,
            text="NTFS: только контейнер (без format)",
            variable=self.ntfs_no_format,
        )
        self.ntfs_check.grid(row=4, column=0, sticky="w")

        # ----- справа -----
        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(4, weight=1)

        # Образ (только открытие существующего)
        img_box = ttk.LabelFrame(right, text="Файл образа", padding=10)
        img_box.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(
            img_box,
            text="Существующий образ для list / extract / add / replace / delete",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 4))
        img_row = ttk.Frame(img_box, style="Card.TFrame")
        img_row.pack(fill="x")
        self.image_var = tk.StringVar()
        ttk.Entry(img_row, textvariable=self.image_var).pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._tk_button(img_row, "Обзор...", self._browse_image, kind="secondary").pack(side="left")


        # Локальный путь
        file_box = ttk.LabelFrame(right, text="Локальный файл / папка извлечения", padding=10)
        file_box.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(
            file_box,
            text="Файл - для add/replace; папка - для извлечения",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 4))
        file_row = ttk.Frame(file_box, style="Card.TFrame")
        file_row.pack(fill="x")
        self.local_var = tk.StringVar()
        ttk.Entry(file_row, textvariable=self.local_var).pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._tk_button(file_row, "Файл...", self._browse_local_file, kind="secondary").pack(
            side="left", padx=(0, 6)
        )
        self._tk_button(file_row, "Папка...", self._browse_local_dir, kind="secondary").pack(side="left")

        # Имя
        name_box = ttk.LabelFrame(right, text="Имя внутри образа (add / replace / delete)", padding=10)
        name_box.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        name_row = ttk.Frame(name_box, style="Card.TFrame")
        name_row.pack(fill="x")
        self.name_var = tk.StringVar()
        ttk.Entry(name_row, textvariable=self.name_var).pack(side="left", fill="x", expand=True)

        # Операции - сетка 2x3
        ops_box = ttk.LabelFrame(right, text="Операции", padding=10)
        ops_box.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        ops_grid = tk.Frame(ops_box, bg=SURFACE)
        ops_grid.pack(fill="x")
        for col in range(3):
            ops_grid.columnconfigure(col, weight=1, uniform="ops")

        buttons = [
            ("Создать новый образ", self.op_create_new, "primary"),
            ("Список файлов", self.op_list, "primary"),
            ("Извлечь всё", self.op_extract, "primary"),
            ("Добавить файл", self.op_add, "primary"),
            ("Заменить файл", self.op_replace, "primary"),
            ("Удалить файл", self.op_delete, "danger"),
        ]
        for i, (text, cmd, kind) in enumerate(buttons):
            btn = self._tk_button(ops_grid, text, cmd, kind=kind)
            btn.grid(row=i // 3, column=i % 3, sticky="ew", padx=4, pady=3)
            self._action_buttons.append(btn)

        # Список файлов
        list_box = ttk.LabelFrame(right, text="Содержимое образа", padding=10)
        list_box.grid(row=4, column=0, sticky="nsew", pady=(0, 8))
        list_wrap = ttk.Frame(list_box, style="Card.TFrame")
        list_wrap.pack(fill="both", expand=True)
        self.file_list = tk.Listbox(
            list_wrap,
            font=("Consolas", 11),
            activestyle="dotbox",
            borderwidth=1,
            relief="solid",
            highlightthickness=0,
            selectbackground=ACCENT,
            selectforeground="#ffffff",
            background="#ffffff",
            foreground=TEXT,
        )
        scroll = ttk.Scrollbar(list_wrap, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scroll.set)
        self.file_list.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")
        self.file_list.bind("<<ListboxSelect>>", self._on_select_file)
        self.file_list.bind("<Double-Button-1>", self._on_select_file)
        self.empty_list_hint = ttk.Label(
            list_box,
            text="Список пуст - укажите образ и нажмите «Список файлов»",
            style="Muted.TLabel",
        )
        self.empty_list_hint.pack(anchor="w", pady=(6, 0))

        # Журнал
        log_box = ttk.LabelFrame(right, text="Журнал", padding=8)
        log_box.grid(row=5, column=0, sticky="ew")
        log_wrap = ttk.Frame(log_box, style="Card.TFrame")
        log_wrap.pack(fill="x")
        self.log = tk.Text(
            log_wrap,
            height=5,
            font=("Consolas", 9),
            wrap="word",
            state="disabled",
            borderwidth=1,
            relief="solid",
            background="#f8fafc",
            foreground=TEXT,
        )
        log_scroll = ttk.Scrollbar(log_wrap, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=log_scroll.set)
        self.log.pack(side="left", fill="x", expand=True)
        log_scroll.pack(side="left", fill="y")
        self._tk_button(log_box, "Очистить журнал", self._clear_log, kind="secondary").pack(
            anchor="e", pady=(6, 0)
        )

        status_bar = tk.Frame(self, bg="#e2e8f0", padx=14, pady=6)
        status_bar.pack(fill="x", side="bottom")
        self.status = tk.Label(status_bar, text="Готово", bg="#e2e8f0", fg=TEXT, font=("Segoe UI", 9), anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        tk.Label(status_bar, text=f"v{__version__}", bg="#e2e8f0", fg=MUTED, font=("Segoe UI", 9)).pack(
            side="right"
        )

    # --- helpers ---

    def _fmt(self) -> str:
        return FORMATS[self.format_var.get()]

    def _reset_workspace(self) -> None:
        self.image_var.set("")
        self.local_var.set("")
        self.name_var.set("")
        self.file_list.delete(0, "end")
        self.empty_list_hint.configure(
            text="Список пуст - укажите образ и нажмите «Список файлов»"
        )

    def _update_format_controls(self) -> None:
        fmt = self._fmt()
        self.format_hint.configure(text=FORMAT_HINTS[fmt])
        self.label_var.set(DEFAULT_LABELS[fmt])
        self.size_var.set(DEFAULT_SIZES[fmt])

        show_size = fmt in ("vhd-fat", "vhd-ntfs")
        show_ntfs = fmt == "vhd-ntfs"
        if show_size:
            self.size_label.grid()
            self.size_entry.grid()
        else:
            self.size_label.grid_remove()
            self.size_entry.grid_remove()
        if show_ntfs:
            self.ntfs_check.grid()
        else:
            self.ntfs_check.grid_remove()

    def _on_format(self, reset_fields: bool | None = None) -> None:
        if reset_fields is None:
            reset_fields = not self._suppress_format_reset
        self._update_format_controls()
        if reset_fields:
            self._reset_workspace()
            label = self.format_var.get()
            self._log(f"Тип образа: {label} - поля сброшены")
            self.status.configure(text=f"Выбран формат: {label}")

    def _browse_image(self) -> None:
        initial = SAMPLES if SAMPLES.is_dir() else ROOT
        path = filedialog.askopenfilename(
            title="Открыть образ",
            initialdir=str(initial),
            filetypes=EXT_FILTERS[self._fmt()],
        )
        if path:
            self.image_var.set(path)
            self.file_list.delete(0, "end")
            self.name_var.set("")
            self.empty_list_hint.configure(text="Образ выбран - нажмите «Список файлов»")

    def _browse_local_file(self) -> None:
        initial = ROOT / "samples"
        path = filedialog.askopenfilename(initialdir=str(initial if initial.is_dir() else ROOT))
        if path:
            self.local_var.set(path)
            self.name_var.set(Path(path).name)

    def _browse_local_dir(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.local_var.set(path)

    def _on_select_file(self, _event=None) -> None:
        sel = self.file_list.curselection()
        if sel:
            self.name_var.set(self.file_list.get(sel[0]))

    def _clear_log(self) -> None:
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def _log(self, msg: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_list(self, names: list[str]) -> None:
        self.file_list.delete(0, "end")
        for name in names:
            self.file_list.insert("end", name)
        if names:
            self.empty_list_hint.configure(text=f"Файлов: {len(names)} · клик - подставить имя")
        else:
            self.empty_list_hint.configure(text="В образе нет файлов")

    def _set_busy(self, busy: bool, title: str = "") -> None:
        self._busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        for btn in self._action_buttons:
            btn.configure(state=state)
        if busy:
            self.status.configure(text=f"Выполняется: {title}...")
        elif not title:
            self.status.configure(text="Готово")

    def _require_image(self) -> Optional[str]:
        path = self.image_var.get().strip()
        if not path:
            messagebox.showwarning("Нет образа", "Укажите файл образа через «Обзор...».")
            return None
        return path

    def _run_async(self, title: str, func: Callable[[], object]) -> None:
        if self._busy:
            messagebox.showinfo("Занято", "Дождитесь завершения текущей операции.")
            return
        self._set_busy(True, title)
        self._log(f"→ {title}")

        def worker() -> None:
            try:
                result = func()
                self._queue.put(("ok", title, result))
            except Exception as exc:
                self._queue.put(("err", title, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, title, payload = self._queue.get_nowait()
                self._set_busy(False)
                if kind == "ok":
                    self.status.configure(text=f"Готово: {title}")
                    if isinstance(payload, list):
                        self._set_list(payload)
                        self._log(f"✓ {title}: {len(payload)} элемент(ов)")
                    elif isinstance(payload, dict) and "list" in payload:
                        self._set_list(payload["list"])
                        self._log(f"✓ {title}: {payload.get('msg', 'ok')}")
                    else:
                        self._log(f"✓ {title}: {payload}")
                else:
                    self.status.configure(text=f"Ошибка: {title}")
                    self._log(f"✗ {title}: {payload}")
                    messagebox.showerror(title, payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    # --- operations ---

    def op_create_new(self) -> None:
        """Отдельное окно: папка и имя файла, без использования полей текущего образа."""
        fmt = self._fmt()
        demos = ROOT / "demos"
        demos.mkdir(parents=True, exist_ok=True)

        dlg = tk.Toplevel(self)
        dlg.title("Создать новый образ")
        dlg.transient(self)
        dlg.grab_set()
        dlg.resizable(False, False)
        dlg.configure(bg=SURFACE)

        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text=f"Тип: {self.format_var.get()}", style="Muted.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 10)
        )

        ttk.Label(frame, text="Папка:", style="Card.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 8))
        folder_var = tk.StringVar(value=str(demos))
        ttk.Entry(frame, textvariable=folder_var, width=48).grid(row=1, column=1, sticky="ew")

        def browse_folder() -> None:
            path = filedialog.askdirectory(parent=dlg, initialdir=folder_var.get() or str(demos))
            if path:
                folder_var.set(path)

        self._tk_button(frame, "Выбрать...", browse_folder, kind="secondary").grid(
            row=1, column=2, padx=(8, 0)
        )

        ttk.Label(frame, text="Имя файла:", style="Card.TLabel").grid(
            row=2, column=0, sticky="w", padx=(0, 8), pady=(10, 0)
        )
        name_var = tk.StringVar(value=DEFAULT_CREATE_NAMES[fmt])
        ttk.Entry(frame, textvariable=name_var, width=48).grid(
            row=2, column=1, sticky="ew", pady=(10, 0)
        )
        ttk.Label(frame, text=DEFAULT_EXT[fmt], style="Muted.TLabel").grid(
            row=2, column=2, sticky="w", padx=(8, 0), pady=(10, 0)
        )

        ttk.Label(
            frame,
            text="Метка и размер VHD берутся из панели слева. Поля текущего образа не меняются.",
            style="Muted.TLabel",
            wraplength=420,
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 0))

        btns = ttk.Frame(frame)
        btns.grid(row=4, column=0, columnspan=3, sticky="e", pady=(16, 0))

        def do_create() -> None:
            folder = folder_var.get().strip()
            name = name_var.get().strip()
            if not folder:
                messagebox.showwarning("Папка", "Укажите папку для нового образа.", parent=dlg)
                return
            if not name:
                messagebox.showwarning("Имя", "Укажите имя файла образа.", parent=dlg)
                return
            if not name.lower().endswith(DEFAULT_EXT[fmt]):
                name = name + DEFAULT_EXT[fmt]
                name_var.set(name)

            folder_path = Path(folder)
            if not folder_path.is_dir():
                messagebox.showerror("Папка", f"Папка не найдена:\n{folder}", parent=dlg)
                return

            target = str((folder_path / name).resolve())
            label = self.label_var.get().strip() or "DISKLAB"
            try:
                size_mb = int(self.size_var.get().strip() or "64")
            except ValueError:
                messagebox.showerror("Ошибка", "Размер VHD должен быть целым числом (МБ).", parent=dlg)
                return

            dlg.destroy()

            def job():
                if fmt == "floppy":
                    path = fat_ops.create_floppy(target, label=label)
                elif fmt == "iso":
                    path = iso_ops.create_iso(target, vol_ident=label, files=[])
                elif fmt == "vhd-fat":
                    path = fat_ops.create_vhd_fat(target, size_mb=size_mb, label=label)
                else:
                    path = ntfs_ops.create_vhd_ntfs(
                        target,
                        size_mb=size_mb,
                        label=label,
                        format_now=not self.ntfs_no_format.get(),
                    )
                return f"создан {path}"

            self._run_async("Создание нового образа", job)

        self._tk_button(btns, "Создать", do_create, kind="primary").pack(side="left", padx=(0, 8))
        self._tk_button(btns, "Отмена", dlg.destroy, kind="secondary").pack(side="left")

        dlg.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - dlg.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{max(0, x)}+{max(0, y)}")

    def op_list(self) -> None:
        image = self._require_image()
        if not image:
            return
        if not Path(image).exists():
            messagebox.showwarning("Нет файла", f"Образ не найден:\n{image}")
            return
        fmt = self._fmt()

        def job():
            if fmt in ("floppy", "vhd-fat"):
                return fat_ops.list_files(image)
            if fmt == "iso":
                return iso_ops.list_files(image)
            return ntfs_ops.list_files(image)

        self._run_async("Список файлов", job)

    def op_extract(self) -> None:
        image = self._require_image()
        if not image:
            return
        dest = self.local_var.get().strip()
        if not dest or Path(dest).is_file():
            dest = filedialog.askdirectory(title="Куда извлечь файлы?")
            if not dest:
                return
            self.local_var.set(dest)
        fmt = self._fmt()

        def job():
            if fmt in ("floppy", "vhd-fat"):
                out = fat_ops.extract_all(image, dest)
            elif fmt == "iso":
                out = iso_ops.extract_all(image, dest)
            else:
                out = ntfs_ops.extract_all(image, dest)
            return f"извлечено в {out}"

        self._run_async("Извлечение", job)

    def op_add(self) -> None:
        image = self._require_image()
        local = self.local_var.get().strip()
        if not image or not local:
            messagebox.showwarning("Данные", "Укажите образ и локальный файл.")
            return
        if not Path(local).is_file():
            messagebox.showwarning("Данные", "Для добавления нужен локальный файл, а не папка.")
            return
        name = self.name_var.get().strip() or None
        fmt = self._fmt()

        def job():
            if fmt in ("floppy", "vhd-fat"):
                fat_ops.add_file(image, local, name)
                return {"msg": "добавлено", "list": fat_ops.list_files(image)}
            if fmt == "iso":
                iso_ops.add_file(image, local, name)
                return {"msg": "добавлено", "list": iso_ops.list_files(image)}
            ntfs_ops.add_file(image, local, name)
            return {"msg": "добавлено", "list": ntfs_ops.list_files(image)}

        self._run_async("Добавление файла", job)

    def op_replace(self) -> None:
        image = self._require_image()
        local = self.local_var.get().strip()
        if not image or not local:
            messagebox.showwarning("Данные", "Укажите образ и локальный файл.")
            return
        if not Path(local).is_file():
            messagebox.showwarning("Данные", "Для замены нужен локальный файл, а не папка.")
            return
        name = self.name_var.get().strip() or None
        fmt = self._fmt()

        def job():
            if fmt in ("floppy", "vhd-fat"):
                fat_ops.replace_file(image, local, name)
                return {"msg": "заменено", "list": fat_ops.list_files(image)}
            if fmt == "iso":
                iso_ops.replace_file(image, local, name)
                return {"msg": "заменено", "list": iso_ops.list_files(image)}
            ntfs_ops.replace_file(image, local, name)
            return {"msg": "заменено", "list": ntfs_ops.list_files(image)}

        self._run_async("Замена файла", job)

    def op_delete(self) -> None:
        image = self._require_image()
        name = self.name_var.get().strip()
        if not image or not name:
            messagebox.showwarning("Данные", "Укажите образ и имя файла внутри образа.")
            return
        if not messagebox.askyesno("Удаление", f"Удалить «{name}» из образа?"):
            return
        fmt = self._fmt()

        def job():
            if fmt in ("floppy", "vhd-fat"):
                fat_ops.delete_file(image, name)
                return {"msg": "удалено", "list": fat_ops.list_files(image)}
            if fmt == "iso":
                iso_ops.delete_file(image, name)
                return {"msg": "удалено", "list": iso_ops.list_files(image)}
            ntfs_ops.delete_file(image, name)
            return {"msg": "удалено", "list": ntfs_ops.list_files(image)}

        self._run_async("Удаление файла", job)


def main() -> None:
    enable_windows_dpi()
    app = DiskLoaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
