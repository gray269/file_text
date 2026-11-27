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
ADMIN_USERNAME = "ADMIN"
ADMIN_PASSWORD = "EOL"
PLATEAU_PATTERN = re.compile(r"^(P\d{3}-(?:16|18))(?:\.TXT)?$", re.IGNORECASE)
DEFAULT_SETTINGS = {
    "directory": "",
    "search_text": "PHEA",
    "replacement_text": "QIA",
}
COLORS = {
    "header": "#064354",
    "teal": "#006b84",
    "teal_dark": "#00566c",
    "body": "#d1d1d1",
    "panel": "#f5f5f5",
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
    except (OSError, json.JSONDecodeError):
        data = {}

    if not isinstance(data, dict):
        data = {}
    return {
        key: data.get(key, default) if isinstance(data.get(key, default), str) else default
        for key, default in DEFAULT_SETTINGS.items()
    }


def save_settings(settings: dict[str, str]) -> None:
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")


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
    """Replace the target without leaving a .bak file or a partial write."""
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
        self.root.title("EXOSENS — Traitement des plateaux")
        self.root.geometry("760x470")
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["body"])

        self.config = load_settings()
        self.authenticated = False

        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("App.TFrame", background=COLORS["body"])
        style.configure("App.TLabel", background=COLORS["body"], foreground=COLORS["text"], font=("Segoe UI", 9))
        style.configure("Group.TLabelframe", background=COLORS["body"], borderwidth=1, relief="groove")
        style.configure("Group.TLabelframe.Label", background=COLORS["body"], foreground=COLORS["text"], font=("Segoe UI", 9, "bold"))
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 9), background=COLORS["teal"], foreground=COLORS["white"])
        style.map("Action.TButton", background=[("active", COLORS["teal_dark"])], foreground=[("active", COLORS["white"])])
        style.configure("Browse.TButton", font=("Segoe UI", 9), padding=(9, 6))
        style.configure("TNotebook", background=COLORS["body"], borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 9), padding=(16, 7), background="#e4e4e4")
        style.map("TNotebook.Tab", background=[("selected", COLORS["teal"])], foreground=[("selected", COLORS["white"])])

        self._build_header()
        self._build_notebook()
        self._build_footer()
        self.root.after(120, self.plateau_entry.focus_set)

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=COLORS["header"], height=58)
        header.pack(fill="x")
        header.pack_propagate(False)

        try:
            self.wordmark_image = tk.PhotoImage(file=str(resource_path("assets/exosens_wordmark.png")))
            tk.Label(header, image=self.wordmark_image, bg=COLORS["header"], borderwidth=0).pack(
                side="left", padx=(14, 18), pady=13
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
            text="TRAITEMENT DES PLATEAUX",
            bg=COLORS["header"],
            fg=COLORS["white"],
            font=("Segoe UI", 10, "bold"),
        ).pack(side="right", padx=18)

    def _build_notebook(self) -> None:
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(10, 8))

        self.usage_tab = ttk.Frame(self.notebook, style="App.TFrame", padding=(18, 18))
        self.settings_tab = ttk.Frame(self.notebook, style="App.TFrame", padding=(18, 18))
        self.notebook.add(self.usage_tab, text="Utilisation")
        self.notebook.add(self.settings_tab, text="Paramètres")

        self._build_usage_tab()
        self._build_login_view()
        self._build_settings_view()

    def _build_usage_tab(self) -> None:
        plateau_group = ttk.LabelFrame(
            self.usage_tab,
            text="Plateau",
            style="Group.TLabelframe",
            padding=(10, 10),
        )
        plateau_group.pack(anchor="nw", fill="x")

        self.plateau_var = tk.StringVar()
        tk.Label(
            plateau_group,
            text="Numéro",
            bg=COLORS["teal"],
            fg=COLORS["white"],
            width=12,
            font=("Segoe UI", 9),
            pady=7,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 2))
        self.plateau_entry = ttk.Entry(plateau_group, textvariable=self.plateau_var, width=22, font=("Segoe UI", 11))
        self.plateau_entry.grid(row=0, column=1, sticky="ew", ipady=4)
        self.plateau_entry.bind("<Return>", self.process)
        ttk.Button(plateau_group, text="VALIDER", style="Action.TButton", command=self.process).grid(
            row=0, column=2, rowspan=2, sticky="ns", padx=(10, 0)
        )
        ttk.Label(
            plateau_group,
            text="Scanner le QR code (P204-18 ou P204-16)",
            style="App.TLabel",
            foreground=COLORS["muted"],
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))

        self.usage_status = tk.Label(
            self.usage_tab,
            text="",
            bg=COLORS["body"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
            wraplength=690,
        )
        self.usage_status.pack(fill="x", anchor="nw", pady=(14, 0))
        self.plateau_entry.focus_set()

    def _build_login_view(self) -> None:
        self.login_frame = ttk.Frame(self.settings_tab, style="App.TFrame")
        self.login_frame.pack(anchor="nw", fill="x")

        login_group = ttk.LabelFrame(
            self.login_frame,
            text="Connexion aux paramètres",
            style="Group.TLabelframe",
            padding=(14, 12),
        )
        login_group.pack(anchor="nw")

        self.username_var = tk.StringVar(value="ADMIN")
        self.password_var = tk.StringVar()
        ttk.Label(login_group, text="Utilisateur", style="App.TLabel").grid(row=0, column=0, sticky="w", pady=4)
        self.username_entry = ttk.Entry(login_group, textvariable=self.username_var, width=26)
        self.username_entry.grid(row=0, column=1, padx=(12, 0), pady=4)
        ttk.Label(login_group, text="Mot de passe", style="App.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        self.password_entry = ttk.Entry(login_group, textvariable=self.password_var, width=26, show="*")
        self.password_entry.grid(row=1, column=1, padx=(12, 0), pady=4)
        self.password_entry.bind("<Return>", self.connect_to_settings)
        ttk.Button(login_group, text="CONNEXION", style="Action.TButton", command=self.connect_to_settings).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0)
        )

        self.login_status = tk.Label(
            self.login_frame,
            text="",
            bg=COLORS["body"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.login_status.pack(fill="x", pady=(8, 0))

    def _build_settings_view(self) -> None:
        self.settings_frame = ttk.Frame(self.settings_tab, style="App.TFrame")

        session_bar = ttk.Frame(self.settings_frame, style="App.TFrame")
        session_bar.pack(fill="x", pady=(0, 12))
        ttk.Label(session_bar, text="Paramètres de l’application", style="App.TLabel", font=("Segoe UI", 11, "bold")).pack(side="left")
        ttk.Label(session_bar, text="Session active : ADMIN", style="App.TLabel", foreground=COLORS["success"]).pack(side="left", padx=(14, 0))
        ttk.Button(session_bar, text="DÉCONNEXION", command=self.disconnect_from_settings).pack(side="right")

        replacement_group = ttk.LabelFrame(
            self.settings_frame,
            text="Remplacement dans le fichier texte",
            style="Group.TLabelframe",
            padding=(10, 10),
        )
        replacement_group.pack(fill="x", pady=(0, 12))

        self.search_var = tk.StringVar(value=self.config["search_text"])
        self.replacement_var = tk.StringVar(value=self.config["replacement_text"])
        ttk.Label(replacement_group, text="Texte recherché", style="App.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(replacement_group, textvariable=self.search_var, width=20).grid(row=0, column=1, sticky="ew", padx=(0, 16))
        ttk.Label(replacement_group, text="Texte de remplacement", style="App.TLabel").grid(row=0, column=2, sticky="w", padx=(0, 8))
        ttk.Entry(replacement_group, textvariable=self.replacement_var, width=20).grid(row=0, column=3, sticky="ew")
        replacement_group.columnconfigure(1, weight=1)
        replacement_group.columnconfigure(3, weight=1)

        directory_group = ttk.LabelFrame(
            self.settings_frame,
            text="Dossier source",
            style="Group.TLabelframe",
            padding=(10, 10),
        )
        directory_group.pack(fill="x")
        self.directory_var = tk.StringVar(value=self.config["directory"])
        ttk.Entry(directory_group, textvariable=self.directory_var, width=70).pack(
            side="left", fill="x", expand=True, padx=(0, 8), ipady=5
        )
        ttk.Button(directory_group, text="CHOISIR…", style="Browse.TButton", command=self.choose_directory).pack(side="right")

        bottom = ttk.Frame(self.settings_frame, style="App.TFrame")
        bottom.pack(fill="x", pady=(14, 0))
        ttk.Button(bottom, text="ENREGISTRER LES PARAMÈTRES", style="Action.TButton", command=self.save_configuration).pack(side="right")
        self.settings_status = tk.Label(
            self.settings_frame,
            text="",
            bg=COLORS["body"],
            fg=COLORS["muted"],
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.settings_status.pack(fill="x", pady=(8, 0))

    def _build_footer(self) -> None:
        footer = tk.Frame(self.root, bg=COLORS["header"], height=28)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(
            footer,
            text="EXOSENS  •  Traitement des plateaux",
            bg=COLORS["header"],
            fg=COLORS["white"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=12, pady=3)

    def connect_to_settings(self, _event: object | None = None) -> None:
        username = self.username_var.get().strip().upper()
        password = self.password_var.get()
        if username != ADMIN_USERNAME or password != ADMIN_PASSWORD:
            self.login_status.configure(text="Identifiants incorrects.", fg=COLORS["error"])
            self.password_var.set("")
            self.password_entry.focus_set()
            return

        self.authenticated = True
        self.login_status.configure(text="")
        self.login_frame.pack_forget()
        self.settings_frame.pack(fill="both", expand=True)
        self.password_var.set("")
        self.search_var.set(self.config["search_text"])
        self.replacement_var.set(self.config["replacement_text"])
        self.directory_var.set(self.config["directory"])

    def disconnect_from_settings(self) -> None:
        self.authenticated = False
        self.settings_frame.pack_forget()
        self.login_frame.pack(anchor="nw", fill="x")
        self.username_var.set("ADMIN")
        self.password_var.set("")
        self.login_status.configure(text="Session fermée.", fg=COLORS["muted"])
        self.notebook.select(self.usage_tab)
        self.plateau_entry.focus_set()

    def choose_directory(self) -> None:
        if not self.authenticated:
            return
        current = self.directory_var.get().strip()
        initial_dir = current if current and Path(current).is_dir() else str(Path.home())
        selected = filedialog.askdirectory(
            title="Sélectionner le dossier source des fichiers texte",
            initialdir=initial_dir,
            mustexist=True,
        )
        if selected:
            self.directory_var.set(selected)
            self.settings_status.configure(
                text="Dossier sélectionné. Cliquez sur Enregistrer les paramètres pour confirmer.",
                fg=COLORS["muted"],
            )

    def save_configuration(self) -> None:
        if not self.authenticated:
            return

        directory = self.directory_var.get().strip()
        if directory and not Path(directory).expanduser().is_dir():
            self.settings_status.configure(text="Le dossier source n’existe pas ou n’est pas accessible.", fg=COLORS["error"])
            return

        search_text = self.search_var.get()
        if not search_text:
            self.settings_status.configure(text="Le texte recherché ne peut pas être vide.", fg=COLORS["error"])
            return

        updated = {
            "directory": directory,
            "search_text": search_text,
            "replacement_text": self.replacement_var.get(),
        }
        try:
            save_settings(updated)
        except OSError as error:
            self.settings_status.configure(text=f"Impossible d’enregistrer : {error}", fg=COLORS["error"])
            return

        self.config = updated
        self.settings_status.configure(text="Paramètres enregistrés.", fg=COLORS["success"])

    def show_usage_status(self, message: str, kind: str) -> None:
        self.usage_status.configure(text=message, fg=COLORS.get(kind, COLORS["muted"]))

    def focus_plateau(self) -> None:
        self.plateau_entry.focus_set()
        self.plateau_entry.selection_range(0, tk.END)

    def process(self, _event: object | None = None) -> None:
        plateau_input = self.plateau_var.get().strip()
        match = PLATEAU_PATTERN.fullmatch(plateau_input)
        if not match:
            self.show_usage_status("Numéro invalide. Scannez un code du type P204-18 ou P204-16.", "error")
            self.focus_plateau()
            return

        directory_text = self.config["directory"].strip()
        if not directory_text:
            self.show_usage_status("Le dossier source n’est pas défini. Configurez-le dans l’onglet Paramètres.", "error")
            self.focus_plateau()
            return

        directory = Path(directory_text).expanduser()
        if not directory.is_dir():
            self.show_usage_status("Le dossier source n’existe pas ou n’est pas accessible.", "error")
            self.focus_plateau()
            return

        plateau_name = match.group(1).upper()
        target = directory / f"{plateau_name}.txt"
        if not target.is_file():
            self.show_usage_status(f"Fichier introuvable : {target.name}", "error")
            self.focus_plateau()
            return

        search_text = self.config["search_text"]
        replacement_text = self.config["replacement_text"]
        try:
            original = target.read_bytes()
            text, bom, encoding = decode_text(original)
            count = text.count(search_text)
            if count == 0:
                self.show_usage_status(
                    f"Aucune occurrence « {search_text} » trouvée dans {target.name}. Aucun changement effectué.",
                    "warning",
                )
                self.focus_plateau()
                return

            updated = encode_text(text.replace(search_text, replacement_text), bom, encoding)
            replace_file_atomically(target, updated)
        except (OSError, UnicodeError) as error:
            self.show_usage_status(f"Échec de la modification : {error}", "error")
            self.focus_plateau()
            return

        self.show_usage_status(
            f"Terminé : {count} remplacement(s) appliqué(s) dans {target.name}.",
            "success",
        )
        self.focus_plateau()


def main() -> None:
    root = tk.Tk()
    PheaQiaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
