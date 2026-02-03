import flet as ft

class HomeView:
    def __init__(
        self,
        page: ft.Page,
        items,
        on_click_item,
        on_edit_item,
        on_request_delete,
        on_add_item,
        # on_open_map wird nicht mehr benötigt (macht jetzt der Drawer)
    ):
        self.page = page
        self.items = items
        self.on_click_item = on_click_item
        self.on_edit_item = on_edit_item
        self.on_request_delete = on_request_delete
        self.on_add_item = on_add_item

        # Filter-Status
        self.filter_mode = "all"  # all | local | remote

        # Die Liste (nimmt den meisten Platz ein)
        self.list_view = ft.ListView(
            expand=True,
            spacing=10,
            padding=20,
        )

        # Filter Footer (unten)
        self.filter_button = ft.Button(
            content=ft.Text("Alle"),
            icon=ft.Icons.FILTER_LIST,
            on_click=self.toggle_filter,
        )

        self.footer = ft.Container(
            padding=10,
            content=ft.Row(
                controls=[self.filter_button],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=ft.Colors.BLUE_50,
        )

        # Layout: Liste oben, Footer unten
        self.content = ft.Column(
            controls=[
                self.list_view,
                self.footer,
            ],
            expand=True,
            spacing=0,
        )

        # View Definition
        self.view = ft.View(
    route="/",
    bgcolor=ft.Colors.WHITE,
    padding=0,
    appbar=ft.AppBar(
        title=ft.Text("Medien", color=ft.Colors.WHITE),
        center_title=True,
        bgcolor=ft.Colors.BLUE_400,
        actions=[
            ft.IconButton(
                icon=ft.Icons.MAP,
                tooltip="Karte öffnen",
                icon_color=ft.Colors.WHITE,
                on_click=lambda e: self.page.go("/map"),
            ),
            ft.IconButton(
                icon=ft.Icons.ADD,
                tooltip="Hinzufügen",
                icon_color=ft.Colors.WHITE,
                on_click=lambda e: self.on_add_item(),
            ),
        ],
    ),
    controls=[self.content],
)


        # Liste initial füllen
        self.render_list()

    # ---------- FILTER LOGIK ----------
    def toggle_filter(self, e):
        if self.filter_mode == "all":
            self.filter_mode = "local"
            self.filter_button.content.value = "Nur lokal"
        elif self.filter_mode == "local":
            self.filter_mode = "remote"
            self.filter_button.content.value = "Nur remote"
        else:
            self.filter_mode = "all"
            self.filter_button.content.value = "Alle"

        self.render_list()
        self.page.update()

    # ---------- LISTE RENDERN (Hier war der fehlende Teil!) ----------
    def render_list(self):
        self.list_view.controls.clear()

        # 1. Filtern
        if self.filter_mode == "all":
            visible_items = self.items
        else:
            visible_items = [
                i for i in self.items if i.storage_type == self.filter_mode
            ]

        # 2. Leere Liste abfangen
        if not visible_items:
            self.list_view.controls.append(
                ft.Container(
                    content=ft.Text("Keine Medien vorhanden", size=16, color=ft.Colors.GREY),
                    alignment=ft.Alignment(0, 0),
                    padding=20
                )
            )
            self.page.update()
            return

        # 3. Items bauen
        for item in visible_items:
            # Cloud/Lokal Icon
            storage_icon = (
                ft.Icon(ft.Icons.CLOUD, color=ft.Colors.BLUE, size=16)
                if item.storage_type == "remote"
                else ft.Icon(ft.Icons.FOLDER, color=ft.Colors.GREEN, size=16)
            )

            # Vorschaubild
            thumbnail = ft.Image(
                src=item.src,
                width=50,
                height=50,
                fit="cover",
                border_radius=6,
                error_content=ft.Icon(ft.Icons.BROKEN_IMAGE),
            )

            # Klick auf Bild -> Detailansicht
            image_click = ft.GestureDetector(
                content=thumbnail,
                on_tap=lambda e, i=item: self.on_click_item(i),
            )

            # Menü (mit Titel als Header!)
            menu = ft.PopupMenuButton(
                items=[
                    # Titel als Header (nicht klickbar)
                    ft.PopupMenuItem(
                        content=ft.Text(item.title, weight=ft.FontWeight.BOLD),
                        disabled=True, 
                    ),
                    ft.PopupMenuItem(), # Trennlinie
                    
                    # Aktionen
                    ft.PopupMenuItem(
                        content=ft.Row([ft.Icon(ft.Icons.EDIT), ft.Text("Editieren")]),
                        on_click=lambda e, i=item: self.on_edit_item(i),
                    ),
                    ft.PopupMenuItem(
                        content=ft.Row([ft.Icon(ft.Icons.DELETE), ft.Text("Löschen")]),
                        on_click=lambda e, i=item: self.on_request_delete(i),
                    ),
                ]
            )

            # Datum holen
            date_text = getattr(item, "created_at", "Datum unbekannt")

            # Zeile zur Liste hinzufügen
            self.list_view.controls.append(
                ft.ListTile(
                    leading=image_click,
                    title=ft.Row(
                        controls=[
                            ft.Text(item.title, weight=ft.FontWeight.BOLD),
                            storage_icon,
                        ],
                        spacing=10,
                    ),
                    subtitle=ft.Text(date_text, size=12, color=ft.Colors.GREY_700),
                    trailing=menu,
                    bgcolor=ft.Colors.WHITE,
                )
            )
        
        self.page.update()