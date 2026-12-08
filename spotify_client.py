import time
import requests
from spotipy.oauth2 import SpotifyOAuth
from models import Track


class SpotifyClient:
    BASE_URL = "https://api.spotify.com/v1"
    SCOPES = (
        "playlist-read-private "
        "playlist-read-collaborative "
        "playlist-modify-public "
        "playlist-modify-private"
    )

    def __init__(
        self,
        client_id: str = "",
        client_secret: str = "",
        redirect_uri: str = "",
        access_token: str = "",
        show_dialog: bool = False,
    ):
        self._static_token = access_token.strip()
        self.auth = (
            None
            if self._static_token
            else SpotifyOAuth(
                client_id=client_id,
                client_secret=client_secret,
                redirect_uri=redirect_uri,
                scope=self.SCOPES,
                cache_path=".cache",
                show_dialog=show_dialog,
                open_browser=True,
            )
        )
        self.session = requests.Session()

    def _headers(self) -> dict:
        if self._static_token:
            access_token = self._static_token
        else:
            token_info = self.auth.get_access_token()
            access_token = token_info["access_token"] if isinstance(token_info, dict) else token_info
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, **kwargs) -> dict:
        url = f"{self.BASE_URL}{path}" if path.startswith("/") else path
        max_attempts = 5
        for attempt in range(max_attempts):
            resp = self.session.request(
                method, url, headers=self._headers(), timeout=15, **kwargs
            )
            if resp.status_code == 429:
                retry_after = float(resp.headers.get("Retry-After", 2))
                wait = max(1, int(retry_after) + 1)
                print(
                    f"[rate-limit] Spotify 429 on {method} {path}; waiting {wait}s "
                    f"(attempt {attempt + 1}/{max_attempts})...",
                    flush=True,
                )
                time.sleep(wait)
                continue
            if resp.status_code == 401 and self._static_token:
                raise RuntimeError(
                    "Temporary SPOTIFY_ACCESS_TOKEN was rejected (401: expired or missing scopes)."
                )
            if not resp.ok:
                print(f"[spotify {resp.status_code}] {resp.text}", flush=True)
                resp.raise_for_status()
            return resp.json() if resp.text else {}
        raise RuntimeError(f"Spotify rate-limited repeatedly on {method} {path}")

    def search_tracks(self, query: str, limit: int = 5) -> list[Track]:
        # Feb 2026 Spotify Web API caps search limit at 10
        data = self._request(
            "GET",
            "/search",
            params={"q": query, "type": "track", "limit": min(limit, 10)},
        )
        results: list[Track] = []
        for item in (data.get("tracks") or {}).get("items") or []:
            results.append(
                Track(
                    title=item.get("name", ""),
                    artists=[a["name"] for a in item.get("artists") or []],
                    album=(item.get("album") or {}).get("name", ""),
                    duration_ms=int(item.get("duration_ms") or 0),
                    source_id=item.get("id", ""),
                    uri=item.get("uri", ""),
                )
            )
        return results

    def create_playlist(self, name: str, public: bool = False, description: str = "") -> tuple[str, str]:
        data = self._request(
            "POST",
            "/me/playlists",
            json={"name": name, "public": public, "description": description},
        )
        return data["id"], data.get("external_urls", {}).get("spotify", "")

    def get_playlist_track_uris(self, playlist_id: str) -> set[str]:
        uris: set[str] = set()
        next_url: str | None = f"/playlists/{playlist_id}/items?limit=100"

        while next_url:
            data = self._request("GET", next_url)
            for entry in data.get("items") or []:
                # Feb 2026 renamed entry['track'] -> entry['item']
                obj = entry.get("item") or entry.get("track")
                if obj and obj.get("uri"):
                    uris.add(obj["uri"])
            next_url = data.get("next")
        return uris

    def add_tracks(self, playlist_id: str, uris: list[str]) -> int:
        existing = self.get_playlist_track_uris(playlist_id)
        to_add = [u for u in dict.fromkeys(uris) if u not in existing]

        for i in range(0, len(to_add), 100):
            batch = to_add[i : i + 100]
            self._request("POST", f"/playlists/{playlist_id}/items", json={"uris": batch})
        return len(to_add)
