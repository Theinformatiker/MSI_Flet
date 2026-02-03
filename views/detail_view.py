import flet as ft

def build_detail_view(page: ft.Page, item, on_delete):
    # --------------------------------------------------
    # Titel
    # --------------------------------------------------
    title = ft.Text(
        item.title,
        size=22,
        weight="bold",
        text_align=ft.TextAlign.CENTER,
    )

    # --------------------------------------------------
    # NEU: Standort anzeigen (für MAP2 Punkte)
    # --------------------------------------------------
    location_info = ft.Container()
    
    # Wir prüfen, ob Koordinaten vorhanden sind (und nicht 0.0 sind)
    if item.lat is not None and item.lon is not None and item.lat != 0.0:
        location_info = ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.PIN_DROP, color=ft.Colors.RED),
                ft.Text(f"Standort: {item.lat:.4f}, {item.lon:.4f}", size=16, weight="bold")
            ], alignment=ft.MainAxisAlignment.CENTER),
            padding=10,
            bgcolor=ft.Colors.BLUE_50,
            border_radius=8,
            margin=ft.margin.only(bottom=10)
        )

    # --------------------------------------------------
    # Bild-Quelle ermitteln
    # --------------------------------------------------
    if getattr(item, "src_base64", None):
        img_src = f"data:image/png;base64,{item.src_base64}"
    else:
        img_src = item.src

    # --------------------------------------------------
    # Zoom-Funktion via InteractiveViewer
    # --------------------------------------------------
    # Erlaubt Zoomen (Pinch-to-zoom oder Mausrad) und Verschieben
    image_display = ft.InteractiveViewer(
        min_scale=1.0,
        max_scale=5.0,
        content=ft.Image(
            align= ft.Alignment(0.0, 0.0),
            src=img_src,
            width=1000,
            height=800,
            fit="ft.ImageFit.CONTAIN",
            border_radius=8,
        ),
    )

    # --------------------------------------------------
    # Inhalt zusammensetzen (Ohne Map)
    # --------------------------------------------------
    controls = [
        title,
        location_info,
        image_display,
    ]

    # --------------------------------------------------
    # View
    # --------------------------------------------------
    return ft.View(
        route="/detail",
        appbar=ft.AppBar(
            title=ft.Text("Details"),
            center_title=True,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        ),
        controls=[
            ft.Column(
                controls=controls,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                scroll=ft.ScrollMode.AUTO,
            )
        ],
    )