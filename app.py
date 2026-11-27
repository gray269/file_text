from __future__ import annotations

import codecs
import json
import os
import re
import stat
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk


APP_NAME = "PHEA_QIA_Converter"
MODULE_PATTERN = re.compile(r"^(P\d{3}-(?:16|18))(?:\.TXT)?$", re.IGNORECASE)
COLORS = {
    "header": "#064354",
    "header_dark": "#063744",
    "toolbar": "#4d5559",
    "toolbar_active": "#ffffff",
    "teal": "#006b84",
    "teal_dark": "#00566c",
    "body": "#d1d1d1",
    "panel": "#f5f5f5",
    "border": "#6b777b",
    "text": "#102f39",
    "muted": "#53636a",
    "white": "#ffffff",
    "success": "#086b4f",
    "warning": "#9a6700",
    "error": "#b42318",
}


def resource_path(relative_path: str) -> Path:
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return bundle_dir / relative_path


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
    """Decode text while preserving its BOM, encoding, and original line endings."""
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
            return raw.decode("latin-1"), b"", "latin-1"


def encode_text(text: str, bom: bytes, encoding: str) -> bytes:
    return bom + text.encode(encoding)


def replace_file_atomically(target: Path, contents: bytes) -> None:
    """Write beside the target, then replace it without leaving a backup file."""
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
        self.root.title("EXOSENS — Remplacement PHEA / QIA")
        self.root.geometry("820x440")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["body"])

        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "Action.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 9),
            background=COLORS["teal"],
            foreground=COLORS["white"],
        )
        style.map(
            "Action.TButton",
            background=[("active", COLORS["teal_dark"])],
            foreground=[("active", COLORS["white"])],
        )
        style.configure("Browse.TButton", font=("Segoe UI", 9), padding=(9, 6))

        self.directory_var = tk.StringVar(value=load_settings()["directory"])
        self.module_var = tk.StringVar()

        self._build_header()
        self._build_menu_band()
        self._build_main_area()
        self._build_footer()
        self.update_directory_label()

        if not self.directory_var.get():
            self.show_status("Choisissez le dossier des fichiers via Fichier > Dossier source.", "warning")
        self.root.after(120, self.module_entry.focus_set)

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=COLORS["header"], height=62)
        header.pack(fill="x")
        header.pack_propagate(False)

        try:
            self.wordmark_image = tk.PhotoImage(file=str(resource_path("assets/exosens_wordmark.png")))
            tk.Label(header, image=self.wordmark_image, bg=COLORS["header"], borderwidth=0).pack(
                side="left", padx=(14, 18), pady=14
            )
        except tk.TclError:
            tk.Label(
                header,
                text="EXOSENS",
                bg=COLORS["header"],
                fg=COLORS["white"],
                font=("Segoe UI", 20, "bold"),
            ).pack(side="left", padx=16)

        try:
            self.window_icon = tk.PhotoImage(file=str(resource_path("assets/exosens_icon.png")))
            self.root.iconphoto(True, self.window_icon)
        except tk.TclError:
            self.window_icon = None

        tk.Label(
            header,
            text="Remplacement PHEA / QIA",
            bg=COLORS["header"],
            fg=COLORS["white"],
            font=("Segoe UI", 12, "bold"),
        ).pack(side="right", padx=18)

    def _build_menu_band(self) -> None:
        band = tk.Frame(self.root, bg=COLORS["toolbar"], height=32)
        band.pack(fill="x")
        band.pack_propagate(False)

        self.file_menu = tk.Menu(self.root, tearoff=False, font=("Segoe UI", 9))
        self.file_menu.add_command(label="Choisir le dossier source…", command=self.choose_directory)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Quitter", command=self.root.destroy)

        self.file_button = tk.Menubutton(
            band,
            text="Fichier",
            menu=self.file_menu,
            bg=COLORS["toolbar"],
            fg=COLORS["white"],
            activebackground="#626c70",
            activeforeground=COLORS["white"],
            relief="flat",
            padx=12,
            font=("Segoe UI", 9),
        )
        self.file_button.pack(side="left", fill="y")

        self.home_button = tk.Button(
            band,
            text="Accueil",
            command=self.focus_module,
            bg=COLORS["toolbar"],
            fg=COLORS["white"],
            activebackground="#626c70",
            activeforeground=COLORS["white"],
            relief="flat",
            padx=12,
            font=("Segoe UI", 9, "bold"),
            bd=0,
        )
        self.home_button.pack(side="left", fill="y")
        tk.Frame(band, bg=COLORS["white"], height=2).place(x=73, rely=1.0, relwidth=0.10, anchor="sw")

    def _build_main_area(self) -> None:
        main = tk.Frame(self.root, bg=COLORS["body"], padx=18, pady=16)
        main.pack(fill="both", expand=True)

        top = tk.Frame(main, bg=COLORS["body"])
        top.pack(fill="x")

        module_group = tk.LabelFrame(
            top,
            text="Module",
            bg=COLORS["body"],
            fg=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="groove",
            bd=1,
            padx=8,
            pady=8,
        )
        module_group.pack(side="left", fill="y", padx=(0, 12))

        tk.Label(
            module_group,
            text="Numéro",
            bg=COLORS["teal"],
            fg=COLORS["white"],
            width=12,
            font=("Segoe UI", 9),
            pady=5,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 1))
        self.module_entry = ttk.Entry(module_group, textvariable=self.module_var, width=20, font=("Segoe UI", 11))
        self.module_entry.grid(row=0, column=1, ipady=3, sticky="ew")
        self.module_entry.bind("<Return>", self.process)
        ttk.Button(module_group, text="VALIDER", style="Action.TButton", command=self.process).grid(
            row=0, column=2, rowspan=2, sticky="ns", padx=(10, 0)
        )
        tk.Label(
            module_group,
            text="Scanner le QR code (P204-18 ou P204-16)",
            bg=COLORS["body"],
            fg=COLORS["muted"],
            font=("Segoe UI", 8),
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))

        source_group = tk.LabelFrame(
            top,
            text="Dossier source",
            bg=COLORS["body"],
            fg=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="groove",
            bd=1,
            padx=8,
            pady=8,
        )
        source_group.pack(side="left", fill="both", expand=True)

        self.directory_label = tk.Label(
            source_group,
            text="",
            bg=COLORS["white"],
            fg=COLORS["text"],
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
            wraplength=370,
            relief="sunken",
            bd=1,
            padx=7,
            pady=7,
        )
        self.directory_label.pack(side="left", fill="both", expand=True, padx=(0, 8))
        ttk.Button(
            source_group,
            text="CHOISIR…",
            style="Browse.TButton",
            command=self.choose_directory,
        ).pack(side="right")

        replacement = tk.LabelFrame(
            main,
            text="Remplacement dans le fichier texte",
            bg=COLORS["body"],
            fg=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            relief="groove",
            bd=1,
            padx=12,
            pady=10,
        )
        replacement.pack(fill="x", pady=(14, 0))

        row = tk.Frame(replacement, bg=COLORS["body"])
        row.pack(fill="x")
        tk.Label(row, text="Texte recherché", bg=COLORS["teal"], fg=COLORS["white"], width=18, pady=6).pack(
            side="left"
        )
        tk.Label(row, text="PHEA", bg=COLORS["panel"], fg=COLORS["text"], width=14, pady=6).pack(
            side="left", padx=(1, 18)
        )
        tk.Label(row, text="Texte de remplacement", bg=COLORS["teal"], fg=COLORS["white"], width=22, pady=6).pack(
            side="left"
        )
        tk.Label(row, text="QIA", bg=COLORS["panel"], fg=COLORS["text"], width=14, pady=6).pack(
            side="left", padx=(1, 0)
        )

        self.status_label = tk.Label(
            main,
            text="",
            bg=COLORS["body"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
            justify="left",
            anchor="w",
            wraplength=760,
        )
        self.status_label.pack(fill="x", pady=(12, 0))

    def _build_footer(self) -> None:
        footer = tk.Frame(self.root, bg=COLORS["header"], height=30)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(
            footer,
            text="PHEA → QIA   •   Mode application",
            bg=COLORS["header"],
            fg=COLORS["white"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=12, pady=4)
        tk.Label(
            footer,
            text="EXOSENS",
            bg=COLORS["header"],
            fg="#c6dce2",
            font=("Segoe UI", 8, "bold"),
        ).pack(side="right", padx=12, pady=4)

    def update_directory_label(self) -> None:
        value = self.directory_var.get().strip()
        self.directory_label.configure(text=value if value else "Aucun dossier sélectionné")

    def choose_directory(self) -> None:
        current = self.directory_var.get().strip()
        initial_dir = current if current and Path(current).is_dir() else str(Path.home())
        selected = filedialog.askdirectory(
            title="Sélectionner le dossier des fichiers texte",
            initialdir=initial_dir,
            mustexist=True,
        )
        if not selected:
            return

        self.directory_var.set(selected)
        self.update_directory_label()
        try:
            save_settings(selected)
        except OSError as error:
            self.show_status(f"Le dossier est sélectionné mais n’a pas pu être mémorisé : {error}", "error")
            return

        self.show_status("Dossier source enregistré pour les prochaines utilisations.", "success")
        self.focus_module()

    def focus_module(self) -> None:
        self.module_entry.focus_set()
        self.module_entry.selection_range(0, tk.END)

    def show_status(self, message: str, kind: str = "muted") -> None:
        self.status_label.configure(text=message, fg=COLORS.get(kind, COLORS["muted"]))

    def process(self, _event: object | None = None) -> None:
        module_input = self.module_var.get().strip()
        match = MODULE_PATTERN.fullmatch(module_input)
        if not match:
            self.show_status("Nom invalide. Scannez un code du type P204-18 ou P204-16.", "error")
            self.focus_module()
            return

        directory_text = self.directory_var.get().strip()
        if not directory_text:
            self.show_status("Choisissez d’abord le dossier source dans le menu Fichier.", "error")
            return

        directory = Path(directory_text).expanduser()
        if not directory.is_dir():
            self.show_status("Le dossier source n’existe pas ou n’est pas accessible.", "error")
            return

        module_name = match.group(1).upper()
        target = directory / f"{module_name}.txt"
        if not target.is_file():
            self.show_status(f"Fichier introuvable : {target.name}", "error")
            self.focus_module()
            return

        try:
            original = target.read_bytes()
            text, bom, encoding = decode_text(original)
            count = text.count("PHEA")
            if count == 0:
                self.show_status(
                    f"Aucune occurrence « PHEA » trouvée dans {target.name}. Aucun changement effectué.",
                    "warning",
                )
                self.focus_module()
                return

            updated = encode_text(text.replace("PHEA", "QIA"), bom, encoding)
            replace_file_atomically(target, updated)
        except (OSError, UnicodeError) as error:
            self.show_status(f"Échec de la modification : {error}", "error")
            self.focus_module()
            return

        self.show_status(f"Terminé : {count} occurrence(s) remplacée(s) dans {target.name}.", "success")
        self.focus_module()


def main() -> None:
    root = tk.Tk()
    PheaQiaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
