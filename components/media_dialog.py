import flet as ft

class MediaDialog:
    def __init__(self, page: ft.Page, on_save, on_delete):
        self.page = page
        self.on_save = on_save
        self.on_delete = on_delete
        self.item = None
        self._backup = None

        # ---------- FELDER ----------
        self.title = ft.TextField(label="Titel")

        # Feld 1: Lokale Datei (File Picker)
        self.path = ft.TextField(label="Lokaler Bild-Pfad", expand=True, read_only=True)
        self.pick_btn = ft.IconButton(
            icon=ft.Icons.FOLDER_OPEN,
            tooltip="Datei auswählen",
            on_click=self.pick_file,
        )

        # Feld 2: URL Eingabe (Nur sichtbar bei Remote)
        self.remote_url = ft.TextField(
            label="ODER: Bild-URL eingeben (https://...)",
            visible=False, # Standardmäßig unsichtbar
            prefix_icon=ft.Icons.LINK
        )

        # Schalter
        self.storage_switch = ft.Switch(
            label="Remote speichern (Upload / URL)",
            value=False,
            active_color=ft.Colors.GREEN,
            on_change=self._on_storage_change # Reagiert auf Klick
        )

        self.local_row = ft.Row(
            controls=[self.path, self.pick_btn],
            visible=True,
        )

        self.preview = ft.Image(src=None, width=450, height=450, fit="contain", visible=False)

        # ---------- DIALOG ----------
        self.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Medium"),
            content=ft.Column(
                controls=[
                    self.title,
                    self.storage_switch,
                    self.local_row,   # Datei-Auswahl
                    self.remote_url,  # URL-Feld
                    self.preview,
                ],
                tight=True,
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=self.close),
                ft.TextButton("Speichern", on_click=self.save),
            ],
        )

        self.page.overlay.append(self.dialog)

    # ---------- LOGIK FÜR SCHALTER ----------
    def _on_storage_change(self, e):
        is_remote = self.storage_switch.value
        # URL Feld nur anzeigen, wenn Remote aktiv ist
        self.remote_url.visible = is_remote
        self.page.update()

    # ---------- FILE PICKER ----------
    async def pick_file(self, e):
        files = await ft.FilePicker().pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)
        if files:
            self.path.value = files[0].path
            self.preview.src = files[0].path
            self.preview.visible = True
            if not self.title.value:
                self.title.value = files[0].name
            self.page.update()

    # ---------- OPEN ----------
    def open(self, item=None):
        self.item = item
        self._backup = {
            "title": self.title.value, "path": self.path.value, 
            "remote": self.remote_url.value, "preview": self.preview.src
        }

        if item:
            self.dialog.title = ft.Text(f"Bearbeiten: {item.title}")
            self.title.value = item.title
            
            is_remote = (item.storage_type == "remote")
            self.storage_switch.value = is_remote
            self.storage_switch.disabled = True 

            # Logik: Ist es eine URL oder ein lokaler Pfad?
            if is_remote and item.src.startswith("http"):
                self.remote_url.value = item.src
                self.path.value = ""
            else:
                self.path.value = item.src
                self.remote_url.value = ""

            self.preview.src = item.src
            self.preview.visible = True
            
        else:
            self.dialog.title = ft.Text("Neues Medium")
            self.title.value = ""
            self.path.value = ""
            self.remote_url.value = ""
            self.storage_switch.value = False
            self.storage_switch.disabled = False
            self.preview.visible = False

        # UI Update aufrufen um Felder korrekt anzuzeigen
        self._on_storage_change(None)
        self.dialog.open = True
        self.page.update()
        
        if self.page: self.page.run_task(self.title.focus)

    # ---------- CLOSE ----------
    def close(self, e=None):
        if self._backup:
            self.title.value = self._backup["title"]
            self.path.value = self._backup["path"]
            self.remote_url.value = self._backup["remote"]
            self.preview.src = self._backup["preview"]
        self.dialog.open = False
        self.page.update()

    # ---------- SAVE ----------
    def save(self, e):
        # Wir holen beide Werte
        path_val = self.path.value
        url_val = self.remote_url.value
        is_remote = self.storage_switch.value
        
        # Entscheidung: Was ist die Quelle?
        src = ""
        if is_remote:
            # Bei Remote: Nimm URL wenn da, sonst nimm Datei (für Upload)
            if url_val:
                src = url_val
            else:
                src = path_val
        else:
            # Bei Lokal: Nimm immer Datei
            src = path_val

        # Validierung
        if not self.title.value or not src:
            self.page.snack_bar = ft.SnackBar(
                ft.Text("Titel und Bild/Datei fehlen!"),
                bgcolor="red",
            )
            self.page.snack_bar.open = True
            self.page.update()
            return

        storage_type = "remote" if is_remote else "local"
        self.on_save(self.item, self.title.value, src, storage_type)
        self.close()