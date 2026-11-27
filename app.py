from __future__ import annotations

import codecs
import json
import os
import re
import shutil
import stat
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk


APP_NAME = "PHEA_QIA_Converter"
MODULE_PATTERN = re.compile(r"^(P\d{3}-(?:16|18))(?:\.TXT)?$", re.IGNORECASE)


def settings_file() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / APP_NAME / "settings.json"


def load_settings() -> dict[str, str]:
    try:
        data = json.loads(settings_file().read_text(encoding="utf-8"))
        directory = data.get("directory", "") if isinstance(data, dict) else ""
        return {"directory": directory if isinstance(directory, str) else ""}
    except (OSError, json.JSONDecodeError):
        return {"directory": ""}


def save_settings(directory: str) -> None:
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"directory": directory}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def decode_text(raw: bytes) -> tuple[str, bytes, str]:
    """Decode a text file while retaining its BOM and original encoding."""
    if raw.startswith(codecs.BOM_UTF32_LE):
        return raw[4:].decode("utf-32-le"), codecs.BOM_UTF32_LE, "utf-32-le"
    if raw.startswith(codecs.BOM_UTF32_BE):
        return raw[4:].decode("utf-32-be"), codecs.BOM_UTF32_BE, "utf-32-be"
    if raw.startswith(codecs.BOM_UTF8):
        return raw[3:].decode("utf-8"), codecs.BOM_UTF8, "utf-8"
    if raw.startswith(codecs.BOM_UTF16_LE):
        return raw[2:].decode("utf-16-le"), codecs.BOM_UTF16_LE, "utf-16-le"
    if raw.startswith(codecs.BOM_UTF16_BE):
        return raw[2:].decode("utf-16-be"), codecs.BOM_UTF16_BE, "utf-16-be"

    try:
        return raw.decode("utf-8"), b"", "utf-8"
    except UnicodeDecodeError:
        try:
            return raw.decode("cp1252"), b"", "cp1252"
        except UnicodeDecodeError:
            # Latin-1 provides a lossless fallback for otherwise unusual text files.
            return raw.decode("latin-1"), b"", "latin-1"


def encode_text(text: str, bom: bytes, encoding: str) -> bytes:
    return bom + text.encode(encoding)


def create_backup_path(source: Path) -> Path:
    first_choice = source.with_name(source.name + ".bak")
    if not first_choice.exists():
        return first_choice

    index = 1
    while True:
        candidate = source.with_name(f"{source.name}.bak.{index}")
        if not candidate.exists():
            return candidate
        index += 1


def replace_file_atomically(target: Path, contents: bytes) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{target.stem}.",
            suffix=".tmp",
            dir=target.parent,
            delete=False,
        ) as temporary_file:
            temporary_file.write(contents)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
            temporary_path = Path(temporary_file.name)

        os.chmod(temporary_path, stat.S_IMODE(target.stat().st_mode))
        os.replace(temporary_path, target)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


class PheaQiaApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Remplacement PHEA → QIA")
        self.root.geometry("570x340")
        self.root.resizable(False, False)
        self.root.configure(bg="#f3f5f8")

        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("App.TFrame", background="#f3f5f8")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Title.TLabel", background="#f3f5f8", foreground="#182230", font=("Segoe UI", 17, "bold"))
        style.configure("Subtitle.TLabel", background="#f3f5f8", foreground="#667085", font=("Segoe UI", 9))
        style.configure("Card.TLabel", background="#ffffff", foreground="#344054", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#f3f5f8", foreground="#667085", font=("Segoe UI", 9))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9), background="#176b55", foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#125640"), ("disabled", "#a8b7b1")], foreground=[("disabled", "#ffffff")])
        style.configure("Settings.TButton", font=("Segoe UI", 9), padding=(4, 3))

        saved = load_settings()
        self.directory_var = tk.StringVar(value=saved["directory"])
        self.module_var = tk.StringVar()
        self.directory_summary_var = tk.StringVar()
        self.directory_visible = False

        self.container = ttk.Frame(root, style="App.TFrame", padding=(22, 18))
        self.container.pack(fill="both", expand=True)

        ttk.Label(self.container, text="Remplacement PHEA → QIA", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            self.container,
            text="Modifiez le fichier texte d’un module à partir de son nom scanné.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(3, 14))

        settings_header = ttk.Frame(self.container, style="App.TFrame")
        settings_header.pack(fill="x", pady=(0, 8))
        self.settings_button = ttk.Button(
            settings_header,
            text="Paramètres du dossier  ▾",
            style="Settings.TButton",
            command=self.toggle_directory_settings,
        )
        self.settings_button.pack(side="left")
        ttk.Label(settings_header, textvariable=self.directory_summary_var, style="Muted.TLabel").pack(
            side="left", padx=(8, 0)
        )
        self.directory_var.trace_add("write", self.update_directory_summary)
        self.update_directory_summary()

        self.settings_panel = ttk.Frame(self.container, style="App.TFrame")
        ttk.Label(self.settings_panel, text="Dossier contenant les fichiers .txt", style="Muted.TLabel").grid(
            row=0, column=0, sticky="w", columnspan=2, pady=(0, 4)
        )
        self.directory_entry = ttk.Entry(self.settings_panel, textvariable=self.directory_var, width=48)
        self.directory_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(self.settings_panel, text="Parcourir…", command=self.choose_directory).grid(row=1, column=1)
        self.settings_panel.columnconfigure(0, weight=1)
        self.directory_entry.bind("<FocusOut>", self.persist_directory)

        self.card = ttk.Frame(self.container, style="Card.TFrame", padding=(16, 14))
        self.card.pack(fill="x", pady=(8, 10))
        ttk.Label(self.card, text="Nom du module", style="Card.TLabel").pack(anchor="w")
        ttk.Label(
            self.card,
            text="Exemple : P204-18  (le fichier ciblé sera P204-18.txt)",
            style="Card.TLabel",
        ).pack(anchor="w", pady=(2, 7))
        self.module_entry = ttk.Entry(self.card, textvariable=self.module_var, font=("Segoe UI", 12))
        self.module_entry.pack(fill="x", ipady=5)
        self.module_entry.bind("<Return>", self.process)

        self.process_button = ttk.Button(
            self.container,
            text="Remplacer PHEA par QIA",
            style="Primary.TButton",
            command=self.process,
        )
        self.process_button.pack(fill="x")

        self.status_label = tk.Label(
            self.container,
            text="",
            bg="#f3f5f8",
            fg="#667085",
            font=("Segoe UI", 9),
            justify="left",
            anchor="w",
            wraplength=525,
        )
        self.status_label.pack(fill="x", pady=(10, 0))

        if not self.directory_var.get():
            self.show_status("Choisissez le dossier des fichiers dans les paramètres.", "#9a6700")
        self.root.after(100, self.module_entry.focus_set)

    def update_directory_summary(self, *_args: object) -> None:
        value = self.directory_var.get().strip()
        if len(value) > 42:
            value = "…" + value[-39:]
        self.directory_summary_var.set(value if value else "Aucun dossier sélectionné")

    def toggle_directory_settings(self) -> None:
        self.directory_visible = not self.directory_visible
        if self.directory_visible:
            self.settings_panel.pack(fill="x", pady=(0, 8), before=self.card)
            self.settings_button.configure(text="Paramètres du dossier  ▴")
            self.root.geometry("570x395")
        else:
            self.settings_panel.pack_forget()
            self.settings_button.configure(text="Paramètres du dossier  ▾")
            self.root.geometry("570x340")

    def choose_directory(self) -> None:
        current = self.directory_var.get().strip()
        initial_dir = current if current and Path(current).is_dir() else str(Path.home())
        selected = filedialog.askdirectory(
            title="Sélectionner le dossier des fichiers texte",
            initialdir=initial_dir,
            mustexist=True,
        )
        if selected:
            self.directory_var.set(selected)
            self.persist_directory()
            self.module_entry.focus_set()

    def persist_directory(self, _event: object | None = None) -> None:
        try:
            save_settings(self.directory_var.get().strip())
        except OSError:
            self.show_status("Impossible d’enregistrer le dossier par défaut.", "#b42318")

    def show_status(self, message: str, color: str = "#344054") -> None:
        self.status_label.configure(text=message, fg=color)

    def process(self, _event: object | None = None) -> None:
        self.persist_directory()
        module_input = self.module_var.get().strip()
        match = MODULE_PATTERN.fullmatch(module_input)
        if not match:
            self.show_status("Nom invalide. Scannez un code du type P204-18 ou P204-16.", "#b42318")
            self.module_entry.focus_set()
            self.module_entry.selection_range(0, tk.END)
            return

        module_name = match.group(1).upper()
        directory_text = self.directory_var.get().strip()
        if not directory_text:
            self.show_status("Sélectionnez d’abord le dossier des fichiers dans les paramètres.", "#b42318")
            self.toggle_directory_settings()
            return

        directory = Path(directory_text).expanduser()
        if not directory.is_dir():
            self.show_status("Le dossier sélectionné n’existe pas ou n’est pas accessible.", "#b42318")
            self.toggle_directory_settings()
            return

        target = directory / f"{module_name}.txt"
        if not target.is_file():
            self.show_status(f"Fichier introuvable : {target.name}", "#b42318")
            self.module_entry.focus_set()
            self.module_entry.selection_range(0, tk.END)
            return

        try:
            original = target.read_bytes()
            text, bom, encoding = decode_text(original)
            count = text.count("PHEA")
            if count == 0:
                self.show_status(
                    f"Aucune occurrence « PHEA » trouvée dans {target.name}. Aucun changement effectué.",
                    "#9a6700",
                )
                self.module_entry.focus_set()
                self.module_entry.selection_range(0, tk.END)
                return

            updated = encode_text(text.replace("PHEA", "QIA"), bom, encoding)
            backup = create_backup_path(target)
            shutil.copy2(target, backup)
            replace_file_atomically(target, updated)
        except (OSError, UnicodeError) as error:
            self.show_status(f"Échec de la modification : {error}", "#b42318")
            self.module_entry.focus_set()
            self.module_entry.selection_range(0, tk.END)
            return

        self.show_status(
            f"Terminé : {count} occurrence(s) remplacée(s). Sauvegarde créée : {backup.name}",
            "#176b55",
        )
        self.module_entry.focus_set()
        self.module_entry.selection_range(0, tk.END)


def main() -> None:
    root = tk.Tk()
    PheaQiaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
