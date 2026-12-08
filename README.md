# 🎵 JioSaavn to Spotify Playlist Sync *(Spotify → JioSaavn coming soon!)*

> **100% free** — all you need is a **Spotify Premium** account (for creating the Spotify developer app), nothing else!

A fast, local Python CLI to migrate your **JioSaavn playlists to Spotify** — fuzzy-matched, deduplicated, and rate-limit safe.  
*(Vice versa — **Spotify to JioSaavn** — is up next on the roadmap! 🚧)*

---

## ⚡ Quick Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and drop in your Spotify app credentials:

```env
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

> **Note (Spotify's Feb 2026 Dev Mode rules):**  
> - The Spotify app owner needs **Spotify Premium** on [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard).  
> - Up to **5 allowlisted users** (Spotify Free works!) can be added under **Settings → User Management** using their exact Spotify account email.

---

## 🚀 Usage

### 1. Generic Template
```powershell
python sync.py --from jiosaavn --to spotify --url "<JIOSAAVN_PLAYLIST_URL>"
```

### 2. Real Example (featuring my *Sleepy Swift* playlist 😏)
Preview matches first with `--dry-run` (doesn't touch your Spotify):
```powershell
python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/sleepy-swift/ra0AX2CwulE14faDlWgB3A__" --dry-run
```

Ready to send it? Drop `--dry-run` to create a new private playlist:
```powershell
python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/sleepy-swift/ra0AX2CwulE14faDlWgB3A__"
```

---

## 🛠️ Handy Flags

| Flag | What it does |
| --- | --- |
| `--dry-run` | Preview track matches without creating/editing any playlist |
| `--public` | Make the newly created Spotify playlist public (default is private) |
| `--name "My Playlist"` | Give the Spotify playlist a custom name |
| `--playlist-id ID` | Append new tracks to an existing Spotify playlist (skips duplicates!) |
| `--threshold 70` | Loosen or tighten fuzzy match confidence (`0–100`, default `75`) |
| `--reauth` | Clear `.cache` and re-open Spotify login to switch accounts |
| `--temp-token` | Use `SPOTIFY_ACCESS_TOKEN` from `.env` instead of OAuth |

Any tracks that couldn't be matched are saved to `logs/unmatched.csv` so nothing gets silently lost. 📝

---

## 🔐 Switching Spotify Accounts

`SPOTIFY_CLIENT_ID` only identifies the **app** — whichever Spotify account logs in during OAuth gets the playlist (saved in `.cache`).  
To switch accounts: log out at [accounts.spotify.com](https://accounts.spotify.com), log into your account, and add `--reauth` once:

```powershell
python sync.py --from jiosaavn --to spotify --url "<JIOSAAVN_PLAYLIST_URL>" --reauth --dry-run
```

---

## 🗺️ Roadmap

- [x] **Phase 1:** JioSaavn (public playlists) → Spotify sync CLI
- [x] `--reauth`, `--temp-token`, and `429` rate-limit retry logging
- [ ] **Phase 2:** Spotify → JioSaavn sync *(coming soon!)*
- [ ] Concurrent track search (`ThreadPoolExecutor`) for huge playlists
