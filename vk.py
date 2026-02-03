import flet as ft
import shutil
import os
import time
import traceback
from tinydb import TinyDB, Query
from models.media_item import MediaItem
from views.home_view import HomeView
from views.detail_view import push_detail_view
from components.media_dialog import MediaDialog

def main(page: ft.Page):
    page.title = "Media App"
    page.bgcolor = ft.Colors.BLUE_300 

    # --- KONFIGURATION ---
    # Wir nutzen relative Pfade. Das ist am sichersten.
    # Das Skript geht davon aus, dass der Ordner "assets" direkt neben main.py liegt.
    ASSETS_FOLDER = "assets"
    DB_FILENAME = "medien.json"

    # Sicherstellen, dass assets existiert
    if not os.path.exists(ASSETS_FOLDER):
        os.makedirs(ASSETS_FOLDER)

    db = TinyDB(DB_FILENAME)
    MediaTable = Query()

    # --- FILE PICKER ---
    def on_file_result(e):
        if dialog: dialog.handle_file_picked(e)

    file_picker = ft.FilePicker(on_result=on_file_result)
    page.overlay.append(file_picker)

    # --- DATEN LADEN ---
    def load_items_from_db():
        try:
            return [MediaItem.from_dict(d) for d in db.all()]
        except:
            return []

    items = load_items_from_db()

    # --- HELPER: SNACKBAR ANZEIGEN ---
    def show_snack(message, color=ft.Colors.WHITE, bg=ft.Colors.BLACK):
        # Neue Syntax für Flet (löst die Deprecation Warning)
        snack = ft.SnackBar(ft.Text(message, color=color), bgcolor=bg)
        page.overlay.append(snack)
        snack.open = True
        page.update()

    # --- LÖSCHEN ---
    def confirm_delete(item):
        def close_dlg(e):
            page.dialog.open = False
            page.update()

        def delete_confirmed(e):
            try:
                if item in items: items.remove(item)
                db.remove(MediaTable.id == item.id)
                page.dialog.open = False
                home_view.render_list()
                show_snack("Gelöscht!")
            except Exception as ex:
                print(f"Fehler Löschen: {ex}")

        confirm_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Löschen bestätigen"),
            content=ft.Text(f"Möchten Sie '{item.title}' wirklich löschen?"),
            actions=[
                ft.TextButton("Abbrechen", on_click=close_dlg),
                ft.TextButton("Löschen", on_click=delete_confirmed, style=ft.ButtonStyle(color=ft.Colors.ERROR)),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.dialog = confirm_dialog
        confirm_dialog.open = True
        page.update()

    # --- SPEICHERN ---
    def on_save_item(item, title, path_input):
        try:
            final_src = path_input 

            # Prüfen ob lokale Datei kopiert werden muss
            if path_input and os.path.exists(path_input) and not path_input.startswith("http"):
                # Dateiendung
                ext = os.path.splitext(path_input)[1]
                # Neuer Name mit Zeitstempel (macht Datei einzigartig -> kein Cache Problem!)
                new_filename = f"img_{int(time.time())}{ext}"
                
                # Zielpfad (relativ zu main.py)
                dest_path = os.path.join(ASSETS_FOLDER, new_filename)
                
                # Kopieren
                shutil.copy(path_input, dest_path)
                
                # Flet braucht den Pfad mit / am Anfang
                # WICHTIG: Kein ?v=... mehr, das verwirrt Windows manchmal
                final_src = f"/{new_filename}"

                print(f"DEBUG: Saved to {dest_path}, Link is {final_src}")
            
            if item:
                item.title = title
                if final_src: item.src = final_src
                db.update({"title": title, "src": item.src}, MediaTable.id == item.id)
                msg = "Aktualisiert!"
            else:
                if not final_src: final_src = "https://picsum.photos/200"
                new_item = MediaItem(title, final_src)
                items.append(new_item)
                db.insert(new_item.to_dict())
                msg = "Erstellt!"
            
            home_view.render_list()
            show_snack(msg)

        except Exception as e:
            print(f"Fehler Speichern: {e}")
            traceback.print_exc()
            show_snack("Fehler beim Speichern!", color=ft.Colors.WHITE, bg=ft.Colors.RED)

    # --- COMPONENTS ---
    dialog = MediaDialog(page, on_save_item, confirm_delete, file_picker)

    def on_click_item(item):
        push_detail_view(page, item, confirm_delete)

    home_view = HomeView(
        page, items, on_click_item, 
        lambda item: dialog.open(item), 
        confirm_delete, 
        lambda: dialog.open(None)
    )

    def view_pop(view):
        page.views.pop()
        if len(page.views) > 0: page.go(page.views[-1].route)

    page.on_view_pop = view_pop
    page.views.append(home_view.view)
    home_view.render_list() 
    page.update()

if __name__ == "__main__":
    # WICHTIG: Wir nutzen einfach nur "assets". 
    # Flet sucht dann automatisch im Ordner "assets" neben der main.py
    ft.app(target=main, assets_dir="assets")