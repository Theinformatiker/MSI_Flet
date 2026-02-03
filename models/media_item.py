import datetime
import uuid

class MediaItem:
    def __init__(
        self,
        title,
        src,
        storage_type="local",
        item_id=None,
        created_at=None, 
        src_base64=None,
        lat=None,
        lon=None,
    ):
        self.id = item_id if item_id else str(uuid.uuid4())
        self.title = title
        self.src = src
        self.storage_type = storage_type
        
        self.created_at = created_at if created_at else datetime.datetime.now().strftime("%d.%m.%Y")
        self.src_base64 = src_base64

        # --- HIER IST DER FIX ---
        # Wir erzwingen SOFORT float(), damit der "Bruch" verschwindet.
        # Wir nutzen eine kleine Hilfsfunktion intern, um Abstürze zu vermeiden.
        self.lat = self._safe_float(lat, 52.5200)
        self.lon = self._safe_float(lon, 13.4050)

    def _safe_float(self, value, default):
        """Wandelt alles (Brüche, Strings, etc.) sicher in Float um"""
        try:
            if value is None:
                return default
            return float(value)
        except Exception:
            # Falls GPS-Daten extrem komisch sind (z.B. Tupel), nehmen wir den Standard
            return default

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "src": self.src,
            "src_base64": self.src_base64,
            "storage_type": self.storage_type,
            "created_at": self.created_at,
            "lat": self.lat, # Ist jetzt garantiert float
            "lon": self.lon  # Ist jetzt garantiert float
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            title=data.get("title"),
            src=data.get("src"),
            storage_type=data.get("storage_type", "local"),
            item_id=data.get("id"),
            created_at=data.get("created_at") or data.get("added"),
            src_base64=data.get("src_base64"),
            lat=data.get("lat"),
            lon=data.get("lon")
        )