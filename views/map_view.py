import flet as ft
import flet_map as fmap
from collections import defaultdict


class MapView:
    def __init__(self, page: ft.Page, items, on_click_item):
        self.page = page
        self.items = items
        self.on_click_item = on_click_item

        # Standard-Zentrum (Berlin)
        center = fmap.MapLatitudeLongitude(52.5200, 13.4050)

        # Items nach Koordinaten gruppieren
        grouped = defaultdict(list)
        for it in items:
            if it.lat is not None and it.lon is not None:
                grouped[(it.lat, it.lon)].append(it)

        markers = []
        for (lat, lon), group in grouped.items():
            # Farbe: Rot bei einem Bild, Orange bei mehreren
            color = ft.Colors.RED if len(group) == 1 else ft.Colors.ORANGE

            markers.append(
                fmap.Marker(
                    coordinates=fmap.MapLatitudeLongitude(lat, lon),
                    content=ft.GestureDetector(
                        # mouse_cursor für besseres Feedback am PC
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=lambda e, g=group: self.open_marker_dialog(g),
                        content=ft.Container(
                            # Container stellt sicher, dass die Klick-Fläche groß genug ist
                            content=ft.Stack(
                                controls=[
                                    ft.Icon(ft.Icons.LOCATION_ON, color=color, size=40),
                                    ft.Container(
                                        content=ft.Text(
                                            str(len(group)),
                                            size=10,
                                            color="white",
                                            weight="bold",
                                        ),
                                        bgcolor="black",
                                        padding=3,
                                        border_radius=10,
                                        visible=len(group) > 1,
                                        right=0,
                                        top=0,
                                    ),
                                ]
                            ),
                            width=40,
                            height=40,
                        ),
                    ),
                )
            )

        # Zurück zur Liste (push_route ist async → run_task!)
        def go_home(e):
            self.page.run_task(self.page.push_route, "/")

        self.view = ft.View(
            route="/map",
            appbar=ft.AppBar(
                title=ft.Text("Karte"),
                center_title=True,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                actions=[
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        tooltip="Zurück zur Liste",
                        on_click=go_home,
                    )
                ],
            ),
            controls=[
                fmap.Map(
                    expand=True,
                    initial_center=center,
                    initial_zoom=12,
                    # InteractionFlag.ALL stellt sicher, dass Taps durchgereicht werden
                    interaction_configuration=fmap.InteractionConfiguration(
                        flags=fmap.InteractionFlag.ALL
                    ),
                    layers=[
                        fmap.TileLayer(
                            url_template="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                        ),
                        fmap.MarkerLayer(markers=markers),
                    ],
                )
            ],
        )

    # =====================================================
    # Dialog / Galerie
    # =====================================================
    def open_marker_dialog(self, group):
        idx = [0]

        # Platzhalter für Bild und Titel
        img = ft.Image(src="", width=280, height=200, fit="contain", border_radius=8)
        title = ft.Text("Medien an diesem Standort", weight="bold", size=16)
        counter = ft.Text("", size=12, color="grey")

        btn_prev = ft.IconButton(icon=ft.Icons.CHEVRON_LEFT)
        btn_next = ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT)

        def update_ui():
            item = group[idx[0]]
            # Bildquelle ermitteln (Base64 oder URL)
            if getattr(item, "src_base64", None):
                img.src = f"data:image/png;base64,{item.src_base64}"
            elif getattr(item, "src", None):
                img.src = item.src
            else:
                img.src = "https://via.placeholder.com/300x200?text=Kein+Bild"

            title.value = item.title
            counter.value = f"Bild {idx[0] + 1} von {len(group)}"

            btn_prev.disabled = idx[0] == 0
            btn_next.disabled = idx[0] == len(group) - 1
            self.page.update()

        def prev(e):
            if idx[0] > 0:
                idx[0] -= 1
                update_ui()

        def next_(e):
            if idx[0] < len(group) - 1:
                idx[0] += 1
                update_ui()

        # Dialog-Variable initialisieren, um sie in den Aktionen zu schließen
        marker_dialog = ft.AlertDialog(
            title=ft.Column([title, counter], alignment=ft.MainAxisAlignment.CENTER),
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    img,
                    ft.Row(
                        controls=[btn_prev, btn_next],
                        alignment=ft.MainAxisAlignment.CENTER,
                        visible=len(group) > 1,
                    ),
                ],
            ),
        )

        def close_dialog(e):
            marker_dialog.open = False
            self.page.update()

        def open_detail(e):
            marker_dialog.open = False
            self.page.update()
            # Callback zur Hauptansicht
            self.on_click_item(group[idx[0]])

        # Buttons zuweisen
        btn_prev.on_click = prev
        btn_next.on_click = next_
        
        # Aktionen hinzufügen
        marker_dialog.actions = [
            ft.TextButton("Abbrechen", on_click=close_dialog),
            ft.FilledButton("Öffnen", on_click=open_detail),
        ]

        # WICHTIG: Overlay nutzen, damit der Dialog über der View liegt
        self.page.overlay.append(marker_dialog)
        update_ui()
        marker_dialog.open = True
        self.page.update()