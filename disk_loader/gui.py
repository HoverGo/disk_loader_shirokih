"""Графический интерфейс Windows для демонстрации лабораторной."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

from . import __version__, fat_ops, iso_ops, ntfs_ops


FORMATS = {
    "Флоппи (FAT12, .img)": "floppy",
    "CD/DVD (ISO 9660, .iso)": "iso",
    "HDD VHD + FAT": "vhd-fat",
    "HDD VHD + NTFS": "vhd-ntfs",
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


class DiskLoaderApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Disk Loader Lab — работа с образами дисков  v{__version__}")
        self.minsize(920, 640)
        self.geometry("1000x700")

        self._queue: queue.Queue = queue.Queue()
        self._busy = False

        self._build_style()
        self._build_ui()
        self.after(100, self._poll_queue)

    def _build_style(self) -> None:
        self.configure(bg="#f0f2f5")
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except tk.TclError:
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#445")
        style.configure("Action.TButton", font=("Segoe UI", 10), padding=6)
        style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"))

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 8}

        header = ttk.Frame(self)
        header.pack(fill="x", **pad)
        ttk.Label(header, text="Комплекс работы с образами дисков", style="Title.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            header,
            text="Создание · просмотр · извлечение · добавление · замена · удаление файлов",
            style="Sub.TLabel",
        ).pack(anchor="w")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, **pad)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 10))

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        # --- формат ---
        fmt_box = ttk.LabelFrame(left, text="Формат образа")
        fmt_box.pack(fill="x", pady=(0, 8))
        self.format_var = tk.StringVar(value=list(FORMATS.keys())[0])
        for label in FORMATS:
            ttk.Radiobutton(
                fmt_box, text=label, value=label, variable=self.format_var, command=self._on_format
            ).pack(anchor="w", padx=8, pady=2)

        # --- параметры создания ---
        opts = ttk.LabelFrame(left, text="Параметры создания")
        opts.pack(fill="x", pady=(0, 8))
        ttk.Label(opts, text="Метка тома:").grid(row=0, column=0, sticky="w", padx=8, pady=4)
        self.label_var = tk.StringVar(value="DISKLAB")
        ttk.Entry(opts, textvariable=self.label_var, width=18).grid(row=0, column=1, padx=8, pady=4)
        ttk.Label(opts, text="Размер VHD, МБ:").grid(row=1, column=0, sticky="w", padx=8, pady=4)
        self.size_var = tk.StringVar(value="64")
        ttk.Entry(opts, textvariable=self.size_var, width=18).grid(row=1, column=1, padx=8, pady=4)
        self.ntfs_no_format = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            opts,
            text="NTFS: только контейнер\n(без format)",
            variable=self.ntfs_no_format,
        ).grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=4)

        # --- путь к образу ---
        img_box = ttk.LabelFrame(right, text="Файл образа")
        img_box.pack(fill="x", pady=(0, 8))
        self.image_var = tk.StringVar()
        ttk.Entry(img_box, textvariable=self.image_var).pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        ttk.Button(img_box, text="Обзор…", command=self._browse_image).pack(side="left", padx=2)
        ttk.Button(img_box, text="Сохранить как…", command=self._browse_save_image).pack(
            side="left", padx=(2, 8)
        )

        # --- локальный файл / каталог ---
        file_box = ttk.LabelFrame(right, text="Локальный файл / каталог назначения")
        file_box.pack(fill="x", pady=(0, 8))
        self.local_var = tk.StringVar()
        ttk.Entry(file_box, textvariable=self.local_var).pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        ttk.Button(file_box, text="Файл…", command=self._browse_local_file).pack(side="left", padx=2)
        ttk.Button(file_box, text="Папка…", command=self._browse_local_dir).pack(
            side="left", padx=(2, 8)
        )

        name_row = ttk.Frame(right)
        name_row.pack(fill="x", pady=(0, 8))
        ttk.Label(name_row, text="Имя внутри образа (для add/replace/delete):").pack(side="left")
        self.name_var = tk.StringVar()
        ttk.Entry(name_row, textvariable=self.name_var, width=28).pack(side="left", padx=8)

        # --- кнопки операций ---
        actions = ttk.LabelFrame(right, text="Операции")
        actions.pack(fill="x", pady=(0, 8))
        btn_row = ttk.Frame(actions)
        btn_row.pack(fill="x", padx=8, pady=8)
        buttons = [
            ("Создать образ", self.op_create),
            ("Список файлов", self.op_list),
            ("Извлечь всё", self.op_extract),
            ("Добавить файл", self.op_add),
            ("Заменить файл", self.op_replace),
            ("Удалить файл", self.op_delete),
        ]
        for i, (text, cmd) in enumerate(buttons):
            ttk.Button(btn_row, text=text, style="Action.TButton", command=cmd).grid(
                row=i // 3, column=i % 3, sticky="ew", padx=4, pady=4
            )
            btn_row.columnconfigure(i % 3, weight=1)

        # --- список файлов ---
        list_box = ttk.LabelFrame(right, text="Содержимое образа")
        list_box.pack(fill="both", expand=True, pady=(0, 8))
        self.file_list = tk.Listbox(list_box, font=("Consolas", 10), activestyle="dotbox")
        scroll = ttk.Scrollbar(list_box, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=scroll.set)
        self.file_list.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scroll.pack(side="left", fill="y", padx=(0, 8), pady=8)
        self.file_list.bind("<<ListboxSelect>>", self._on_select_file)

        # --- лог ---
        log_box = ttk.LabelFrame(self, text="Журнал")
        log_box.pack(fill="both", expand=False, padx=12, pady=(0, 12))
        self.log = tk.Text(log_box, height=8, font=("Consolas", 9), wrap="word", state="disabled")
        log_scroll = ttk.Scrollbar(log_box, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=log_scroll.set)
        self.log.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        log_scroll.pack(side="left", fill="y", padx=(0, 8), pady=8)

        self.status = ttk.Label(self, text="Готово", anchor="w")
        self.status.pack(fill="x", padx=12, pady=(0, 8))

        self._on_format()

    # --- helpers UI ---

    def _fmt(self) -> str:
        return FORMATS[self.format_var.get()]

    def _on_format(self) -> None:
        fmt = self._fmt()
        defaults = {
            "floppy": ("FLOPPY", "1"),
            "iso": ("DISKLAB", "1"),
            "vhd-fat": ("VHDFAT", "64"),
            "vhd-ntfs": ("VHDNTFS", "100"),
        }
        label, size = defaults[fmt]
        self.label_var.set(label)
        self.size_var.set(size)

    def _browse_image(self) -> None:
        path = filedialog.askopenfilename(filetypes=EXT_FILTERS[self._fmt()])
        if path:
            self.image_var.set(path)

    def _browse_save_image(self) -> None:
        fmt = self._fmt()
        path = filedialog.asksaveasfilename(
            defaultextension=DEFAULT_EXT[fmt],
            filetypes=EXT_FILTERS[fmt],
        )
        if path:
            self.image_var.set(path)

    def _browse_local_file(self) -> None:
        path = filedialog.askopenfilename()
        if path:
            self.local_var.set(path)
            if not self.name_var.get():
                self.name_var.set(Path(path).name)

    def _browse_local_dir(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.local_var.set(path)

    def _on_select_file(self, _event=None) -> None:
        sel = self.file_list.curselection()
        if sel:
            self.name_var.set(self.file_list.get(sel[0]))

    def _log(self, msg: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_list(self, names: list[str]) -> None:
        self.file_list.delete(0, "end")
        for name in names:
            self.file_list.insert("end", name)

    def _require_image(self) -> Optional[str]:
        path = self.image_var.get().strip()
        if not path:
            messagebox.showwarning("Нет образа", "Укажите путь к файлу образа.")
            return None
        return path

    def _run_async(self, title: str, func: Callable[[], object]) -> None:
        if self._busy:
            messagebox.showinfo("Занято", "Дождитесь завершения текущей операции.")
            return
        self._busy = True
        self.status.configure(text=f"Выполняется: {title}…")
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
                self._busy = False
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

    def op_create(self) -> None:
        image = self._require_image()
        if not image:
            return
        fmt = self._fmt()
        label = self.label_var.get().strip() or "DISKLAB"
        try:
            size_mb = int(self.size_var.get().strip() or "64")
        except ValueError:
            messagebox.showerror("Ошибка", "Размер VHD должен быть целым числом (МБ).")
            return

        def job():
            if fmt == "floppy":
                path = fat_ops.create_floppy(image, label=label)
            elif fmt == "iso":
                files = []
                local = self.local_var.get().strip()
                if local and Path(local).is_file():
                    files = [local]
                path = iso_ops.create_iso(image, vol_ident=label, files=files)
            elif fmt == "vhd-fat":
                path = fat_ops.create_vhd_fat(image, size_mb=size_mb, label=label)
            else:
                path = ntfs_ops.create_vhd_ntfs(
                    image,
                    size_mb=size_mb,
                    label=label,
                    format_now=not self.ntfs_no_format.get(),
                )
            return f"создан {path}"

        self._run_async("Создание образа", job)

    def op_list(self) -> None:
        image = self._require_image()
        if not image:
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
        if not dest:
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
    app = DiskLoaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
