import flet as ft
import os, shutil, time, base64, mimetypes
import requests
from tinydb import TinyDB, Query
from PIL import Image, ExifTags

from models.media_item import MediaItem
from views.home_view import HomeView
from views.map_view import MapView
from views.detail_view import build_detail_view
from components.media_dialog import MediaDialog
from components.confirm_dialog import ConfirmDeleteDialog

print("🚀 App gestartet")


# --------------------------------------------------
# GPS-Hilfsfunktion
# --------------------------------------------------
def get_exif_location(image_path: str):
    """Liest Lat/Lon aus Bild-Metadaten aus."""
    try:
        img = Image.open(image_path)
        exif = img._getexif()
        if not exif:
            return None, None

        exif_data = {ExifTags.TAGS.get(k): v for k, v in exif.items()}
        gps = exif_data.get("GPSInfo")
        if not gps:
            return None, None

        def conv(v):
            d, m, s = v
            return d + m / 60 + s / 3600

        lat = conv(gps[2])
        lon = conv(gps[4])

        if gps[1] == "S":
            lat = -lat
        if gps[3] == "W":
            lon = -lon

        return lat, lon
    except Exception as e:
        print("⚠️ Kein GPS:", e)
        return None, None


# --------------------------------------------------
# Drawer Factory
# --------------------------------------------------
def create_drawer(page: ft.Page, current_route: str):
    # print(f"📂 create_drawer() für Route {current_route}")

    async def on_change(e: ft.Event[ft.NavigationDrawer]):
        try:
            idx = e.control.selected_index
            target = "/" if idx == 0 else "/map"
            # print(f"🧭 Drawer Auswahl: idx={idx} -> {target}")
            await page.close_drawer()
            await page.push_route(target)
        except Exception as ex:
            print("❌ Drawer on_change Fehler:", ex)

    return ft.NavigationDrawer(
        selected_index=0 if current_route == "/" else 1,
        on_change=on_change,
        controls=[
            ft.Container(height=12),
            ft.NavigationDrawerDestination(
                label="Medien",
                icon=ft.Icons.LIST,
                selected_icon=ft.Icons.LIST_ALT,
            ),
            ft.NavigationDrawerDestination(
                label="Karte",
                icon=ft.Icons.MAP_OUTLINED,
                selected_icon=ft.Icons.MAP,
            ),
        ],
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------
def main(page: ft.Page):
    page.title = "Media App"
    page.padding = 0

    ASSETS = "assets"
    DB_FILE = "medien.json"
    os.makedirs(ASSETS, exist_ok=True)

    db = TinyDB(DB_FILE)
    MediaTable = Query()
    items = [MediaItem.from_dict(d) for d in db.all()]

    current_detail_item = None
    last_main_route = "/"

    # ----------------------------------------------
    # Drawer Helper
    # ----------------------------------------------
    async def show_drawer_async():
        if page.drawer is None:
            return
        await page.show_drawer()

    # ----------------------------------------------
    # Navigation Callbacks
    # ----------------------------------------------
    def on_click_item(item):
        nonlocal current_detail_item
        print(f"🖱️ Item geklickt: {getattr(item, 'title', item)}")
        current_detail_item = item
        page.run_task(page.push_route, "/detail")

    # --- FIX: ON DELETE mit UI-Update ---
    def on_delete(item):
        nonlocal last_main_route
        print(f"🗑️ Lösche: {item.title}")
        
        # 1. Daten löschen
        if item in items:
            items.remove(item)
        db.remove(MediaTable.id == item.id)
        
        # 2. WICHTIG: Liste neu rendern, damit das Item sofort verschwindet
        home.render_list()
        
        # 3. Navigation
        if page.route == "/detail":
            page.run_task(page.push_route, last_main_route)
        else:
            # Wir sind schon auf der Liste -> nur Seite updaten
            page.update()

    # --------------------------------------------------
    # ON SAVE (FIX: Korrekter Upload für Java-Server)
    # --------------------------------------------------
    def on_save(item, title, src, storage_type):
        print(f"💾 Prozess Start: '{title}' -> '{storage_type}'")

        lat, lon = None, None
        final_src = src
        
        # --- FALL 1: LOKAL SPEICHERN ---
        if storage_type == "local" and os.path.exists(src):
            lat, lon = get_exif_location(src)
            ext = os.path.splitext(src)[1]
            name = f"img_{int(time.time())}{ext}"
            dest_path = os.path.join(ASSETS, name)
            try:
                shutil.copy(src, dest_path)
                final_src = name
                print(f"📂 Lokal kopiert nach: {dest_path}")
            except Exception as e:
                print("⚠️ Fehler beim lokalen Kopieren:", e)

        # --- FALL 2: REMOTE SPEICHERN (Upload) ---
        elif storage_type == "remote" and os.path.exists(src) and not src.startswith("http"):
            lat, lon = get_exif_location(src)
            
            base_url = "http://localhost:7077"
            api_url = f"{base_url}/api/upload"
            print(f"☁️ Upload läuft zu: {api_url} ...")
            
            try:
                # 1. Dateinamen und MIME-Type ermitteln (WICHTIG für den Server!)
                filename = os.path.basename(src)
                mime_type, _ = mimetypes.guess_type(src)
                if mime_type is None:
                    mime_type = 'application/octet-stream'

                with open(src, 'rb') as f:
                    # 2. Wir senden ein Tuple: (Dateiname, Datei-Objekt, Mime-Type)
                    files = {'filedata': (filename, f, mime_type)}
                    
                    response = requests.post(api_url, files=files)
                
                # Status prüfen
                if response.status_code == 200:
                    try:
                        json_response = response.json()
                        print(f"✅ Server Antwort: {json_response}")

                        # Pfad extrahieren (verschiedene Varianten prüfen)
                        data_block = json_response.get("data", {})
                        rel_path = data_block.get("upload") or data_block.get("filedata") or data_block.get("path")
                        
                        if rel_path:
                            # URL zusammenbauen
                            final_src = f"{base_url}/{rel_path.lstrip('/')}"
                            print(f"✅ Final URL: {final_src}")
                        else:
                            print(f"⚠️ Pfad nicht gefunden im JSON. Fallback auf lokal.")
                            final_src = src 
                    except ValueError:
                        print("❌ Server antwortete mit 200, aber keinem JSON!")
                        if len(response.text) < 500:
                            print("Inhalt:", response.text)
                        else:
                            print("(Inhalt zu lang/binär)")
                        final_src = src
                else:
                    print(f"❌ Upload Fehler: Status {response.status_code}")
                    if len(response.text) < 200:
                        print(f"❌ Server Nachricht: {response.text}")
                    final_src = src 

            except requests.exceptions.ConnectionError:
                print("❌ VERBINDUNGSFEHLER: Ist der Server (localhost:7077) gestartet?")
                page.snack_bar = ft.SnackBar(ft.Text("Fehler: Server nicht erreichbar!"), bgcolor="red")
                page.snack_bar.open = True
                page.update()
                return 
            except Exception as e:
                print(f"❌ Unerwarteter Fehler: {e}")
                final_src = src

        # --- DB UPDATE / INSERT ---
        if item:
            item.title = title
            item.src = final_src
            item.storage_type = storage_type
            if lat is not None: 
                item.lat = lat
                item.lon = lon
            db.update(item.to_dict(), MediaTable.id == item.id)
        else:
            new_item = MediaItem(
                title=title,
                src=final_src,
                storage_type=storage_type,
                lat=lat,
                lon=lon,
                src_base64=None 
            )
            items.append(new_item)
            db.insert(new_item.to_dict())

        # --- REFRESH ---
        try:
            home.items = items
            home.render_list()
            page.update()
            
            page.snack_bar = ft.SnackBar(ft.Text(f"Gespeichert als {storage_type}!"))
            page.snack_bar.open = True
            page.update()
        except Exception as e:
            print("⚠️ Refresh Fehler:", e)

    # ----------------------------------------------
    # DIALOGE & VIEWS
    # ----------------------------------------------
    confirm_delete = ConfirmDeleteDialog(page, on_delete)
    dialog = MediaDialog(page, on_save, on_delete)

    home = HomeView(
        page,
        items,
        on_click_item,
        lambda i: dialog.open(i),
        lambda i: confirm_delete.open(i),
        lambda: dialog.open(),
    )

    # ----------------------------------------------
    # ROUTER
    # ----------------------------------------------
    def route_change(e):
        nonlocal last_main_route
        # print("🔀 Route gewechselt:", page.route)

        if page.route in ["/", "/map"]:
            last_main_route = page.route

        page.views.clear()
        
        drawer = create_drawer(page, page.route)

        if page.route == "/":
            hv = home.view
            hv.appbar.leading = ft.IconButton(
                icon=ft.Icons.MENU,
                on_click=lambda e: page.run_task(show_drawer_async),
            )
            page.views.append(hv)

        elif page.route == "/map":
            mv = MapView(page, items, on_click_item).view
            mv.appbar.leading = ft.IconButton(
                icon=ft.Icons.MENU,
                on_click=lambda e: page.run_task(show_drawer_async),
            )
            page.views.append(mv)

        elif page.route == "/detail" and current_detail_item:
            dv = build_detail_view(
                page,
                current_detail_item,
                lambda i: confirm_delete.open(i),
            )
            dv.appbar.leading = ft.IconButton(
                icon=ft.Icons.ARROW_BACK,
                on_click=lambda e: page.run_task(page.push_route, last_main_route),
            )
            if dv.appbar.actions is None:
                dv.appbar.actions = []
            dv.appbar.actions.insert(
                0,
                ft.IconButton(
                    icon=ft.Icons.MENU,
                    on_click=lambda e: page.run_task(show_drawer_async),
                ),
            )
            page.views.append(dv)

        page.drawer = drawer
        page.update()

    page.on_route_change = route_change
    page.route = "/"
    route_change(None)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")