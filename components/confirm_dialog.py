import flet as ft


class ConfirmDeleteDialog:
    def __init__(self, page: ft.Page, on_confirm):
        self.page = page
        self.on_confirm = on_confirm
        self.item = None

        self.text = ft.Text()

        self.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Medium löschen"),
            content=self.text,
            actions=[
                ft.TextButton("Abbrechen", on_click=self.close),
                ft.TextButton("Löschen", on_click=self._confirm),
            ],
        )

        # 🔑 EINMAL ins Overlay einfügen
        self.page.overlay.append(self.dialog)

    def open(self, item):
        print("🟥 Dialog offen für:", item.title)
        self.item = item
        self.text.value = f"„{item.title}“ wirklich löschen?"
        self.dialog.open = True
        self.page.update()

    def close(self, e=None):
        self.dialog.open = False
        self.page.update()

    def _confirm(self, e):
        print("🔥 CONFIRM gedrückt:", self.item.title)
        self.dialog.open = False
        self.page.update()
        self.on_confirm(self.item)
