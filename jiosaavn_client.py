import html
import re
from urllib.parse import urlparse
import requests
from models import Track


class JioSaavnClient:
    BASE_URL = "https://www.jiosaavn.com/api.php"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
    }

    def __init__(self, cookie: str = ""):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        if cookie:
            self.session.headers["Cookie"] = cookie

    def _extract_identifier(self, url_or_id: str) -> tuple[str, str]:
        """Returns ('listid', id) for numeric IDs or ('token', token) for share URLs."""
        cleaned = url_or_id.strip().rstrip("/")
        if cleaned.isdigit():
            return "listid", cleaned

        parsed = urlparse(cleaned)
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            raise ValueError(f"Could not parse JioSaavn playlist URL: {url_or_id}")

        last_segment = parts[-1]
        if last_segment.isdigit():
            return "listid", last_segment
        return "token", last_segment

    def _parse_song(self, raw: dict) -> Track:
        title = html.unescape(raw.get("title") or raw.get("song") or "").strip()
        more = raw.get("more_info") or {}

        # Extract primary artists cleanly
        artists: list[str] = []
        artist_map = more.get("artistMap") or {}
        for a in artist_map.get("primary_artists") or []:
            name = html.unescape(a.get("name", "")).strip()
            if name and name not in artists:
                artists.append(name)

        if not artists:
            fallback = more.get("singers") or raw.get("subtitle") or ""
            for name in re.split(r",\s*", html.unescape(fallback)):
                name = name.strip()
                if name and name not in artists:
                    artists.append(name)

        album = html.unescape(more.get("album") or raw.get("album") or "").strip()
        duration_sec = int(more.get("duration") or raw.get("duration") or 0)

        return Track(
            title=title,
            artists=artists,
            album=album,
            duration_ms=duration_sec * 1000,
            source_id=str(raw.get("id", "")),
        )

    def get_playlist(self, url_or_id: str) -> tuple[str, list[Track]]:
        """Fetch playlist title and all tracks from a public JioSaavn playlist."""
        id_type, value = self._extract_identifier(url_or_id)
        tracks: list[Track] = []
        seen_ids: set[str] = set()
        playlist_name = "JioSaavn Playlist"
        page = 1
        page_size = 50

        while True:
            if id_type == "token":
                params = {
                    "__call": "webapi.get",
                    "token": value,
                    "type": "playlist",
                    "p": page,
                    "n": page_size,
                    "includeMetaTags": 0,
                    "ctx": "web6dot0",
                    "api_version": 4,
                    "_format": "json",
                    "_marker": 0,
                }
            else:
                params = {
                    "__call": "playlist.getDetails",
                    "listid": value,
                    "p": page,
                    "n": page_size,
                    "ctx": "web6dot0",
                    "api_version": 4,
                    "_format": "json",
                    "_marker": 0,
                }

            resp = self.session.get(self.BASE_URL, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            if page == 1:
                playlist_name = html.unescape(
                    data.get("title") or data.get("listname") or playlist_name
                ).strip()

            raw_songs = data.get("list") or data.get("songs") or []
            if not raw_songs:
                break

            added_this_page = 0
            for raw in raw_songs:
                track = self._parse_song(raw)
                key = track.source_id or f"{track.title}-{track.primary_artist}"
                if key not in seen_ids:
                    seen_ids.add(key)
                    tracks.append(track)
                    added_this_page += 1

            total = int(data.get("list_count") or 0)
            if added_this_page == 0 or (total and len(tracks) >= total):
                break
            page += 1

        return playlist_name, tracks

    # --- Phase 2 (Spotify -> JioSaavn) hooks ---
    def create_playlist(self, name: str) -> str:
        raise NotImplementedError("Phase 2: wire JioSaavn write endpoint via DevTools cURL.")

    def add_tracks(self, playlist_id: str, song_ids: list[str]) -> None:
        raise NotImplementedError("Phase 2: wire JioSaavn write endpoint via DevTools cURL.")
