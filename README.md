# JioSaavn → Spotify Playlist Sync

Local CLI tool to sync public JioSaavn playlists to your Spotify account using the 2026 Spotify Web API (`/me/playlists` and `/playlists/{id}/items`).

---

## 1. Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your app credentials:

```env
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

---

## 2. Spotify App Rules & Using a Friend's Client ID

Under Spotify's February 2026 Development Mode rules:
- **App owner needs Premium:** The Spotify account that created the app on [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) must have an active **Spotify Premium** subscription.
- **Up to 5 allowlisted users (Free works):** The app owner can add up to 5 users in **User Management**, and those users can be on **Spotify Free**.

### Allowlist Checklist (Done Once by the App Owner)
1. Open the app on [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) → **Settings** → **User Management**.
2. Add **your Name** and your **exact Spotify account email** (verify it at [spotify.com/account/overview](https://www.spotify.com/account/overview/)).
3. Click **Save**.

---

## 3. Connecting *Your* Spotify Account (Browser + "Agree" Flow)

`SPOTIFY_CLIENT_ID` only identifies the **app** — whichever Spotify account logs into the browser during OAuth receives the playlists (cached in `.cache`).

If the browser previously authorized your friend's account or auto-closes without asking:
1. Open your **default browser**, go to [accounts.spotify.com](https://accounts.spotify.com) (or [open.spotify.com](https://open.spotify.com)), **Log out** of your friend's account, and **Log in** to **your** Spotify account.
2. Run a command with `--reauth` (this clears `.cache` and forces Spotify's consent screen to stay open):
   ```powershell
   python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/galaxy-of-melody/Cl1fvi4eOhZ5084vKHRj2Q__" --reauth --dry-run
   ```
3. On the Spotify permission screen, verify it shows **your** account (click **"Not you?"** if it doesn't) and click **Agree**.
4. Spotipy saves your refresh token in `.cache`, so future runs will automatically use **your** account without `--reauth`.

---

## 4. Usage Examples

### Dry Run (Preview matches without creating a playlist)
```powershell
python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/galaxy-of-melody/Cl1fvi4eOhZ5084vKHRj2Q__" --dry-run
```

### Sync & Create a New Private Playlist
```powershell
python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/galaxy-of-melody/Cl1fvi4eOhZ5084vKHRj2Q__"
```

### Useful Optional Flags
- **Make playlist public + custom name:**
  ```powershell
  python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/galaxy-of-melody/Cl1fvi4eOhZ5084vKHRj2Q__" --public --name "Galaxy of Melody"
  ```
- **Append new tracks to an existing Spotify playlist (skips duplicates):**
  ```powershell
  python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/galaxy-of-melody/Cl1fvi4eOhZ5084vKHRj2Q__" --playlist-id YOUR_SPOTIFY_PLAYLIST_ID
  ```
- **Looser matching (default threshold is `75`):**
  ```powershell
  python sync.py --from jiosaavn --to spotify --url "https://www.jiosaavn.com/s/playlist/026f39ab5458242ad526d4e4916f84ce/galaxy-of-melody/Cl1fvi4eOhZ5084vKHRj2Q__" --threshold 70 --dry-run
  ```
- **Switch Spotify account anytime:** add `--reauth`
- **Temporary docs token fallback (no Client ID/Secret):** put `SPOTIFY_ACCESS_TOKEN=...` in `.env` and pass `--temp-token`

Unmatched tracks are saved to `logs/unmatched.csv`.

---

## 5. To-Dos / Roadmap

- [x] Phase 1: JioSaavn (public playlists) → Spotify sync CLI
- [x] `--reauth`, `--temp-token`, and visible `429` rate-limit retry logging
- [ ] Phase 2: Spotify → JioSaavn (`create_playlist` / `add_tracks` in `jiosaavn_client.py`)
- [ ] Optional: concurrent track search (`ThreadPoolExecutor`) for faster matching on large playlists
