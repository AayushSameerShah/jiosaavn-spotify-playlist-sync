import argparse
import csv
import os
import time
from pathlib import Path
from dotenv import load_dotenv

from jiosaavn_client import JioSaavnClient
from spotify_client import SpotifyClient
from matcher import match_track


def save_unmatched(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["title", "artists", "album", "best_score"]
        )
        writer.writeheader()
        writer.writerows(rows)


def sync_jiosaavn_to_spotify(args: argparse.Namespace) -> None:
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

    if not client_id or not client_secret:
        raise SystemExit("Missing SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET in .env")

    saavn = JioSaavnClient(cookie=os.getenv("JIOSAAVN_COOKIE", ""))
    spotify = SpotifyClient(client_id, client_secret, redirect_uri)

    print(f"Fetching JioSaavn playlist: {args.url}")
    playlist_name, tracks = saavn.get_playlist(args.url)
    target_name = args.name or playlist_name
    print(f"Found {len(tracks)} tracks in '{playlist_name}'\n")

    matched_uris: list[str] = []
    unmatched: list[dict] = []

    for idx, track in enumerate(tracks, 1):
        match, score = match_track(track, spotify.search_tracks, threshold=args.threshold)
        if match:
            matched_uris.append(match.uri)
            print(f"[{idx}/{len(tracks)}] MATCH ({score:.0f}) | {track.title} -> {match.title} ({match.primary_artist})")
        else:
            unmatched.append(
                {
                    "title": track.title,
                    "artists": ", ".join(track.artists),
                    "album": track.album,
                    "best_score": f"{score:.1f}",
                }
            )
            print(f"[{idx}/{len(tracks)}] MISS  ({score:.0f}) | {track.title} - {track.primary_artist}")
        time.sleep(0.15)  # Light pacing

    print(f"\nMatched: {len(matched_uris)}/{len(tracks)} | Missed: {len(unmatched)}")

    if unmatched:
        log_file = Path("logs/unmatched.csv")
        save_unmatched(unmatched, log_file)
        print(f"Unmatched tracks saved to {log_file}")

    if args.dry_run:
        print("\nDry run complete — nothing was created or modified on Spotify.")
        return

    if not matched_uris:
        print("No tracks matched — skipping Spotify playlist creation.")
        return

    if args.playlist_id:
        playlist_id = args.playlist_id
        playlist_url = f"https://open.spotify.com/playlist/{playlist_id}"
    else:
        playlist_id, playlist_url = spotify.create_playlist(
            name=target_name,
            public=args.public,
            description="Synced from JioSaavn",
        )

    added = spotify.add_tracks(playlist_id, matched_uris)
    print(f"\nDone! Added {added} new tracks to '{target_name}'")
    print(f"Link: {playlist_url}")


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Local JioSaavn <-> Spotify Playlist Sync")
    parser.add_argument("--from", dest="src", choices=["jiosaavn", "spotify"], required=True)
    parser.add_argument("--to", dest="dst", choices=["jiosaavn", "spotify"], required=True)
    parser.add_argument("--url", required=True, help="Source playlist URL or ID")
    parser.add_argument("--name", help="Custom destination playlist name")
    parser.add_argument("--playlist-id", help="Existing destination playlist ID to update")
    parser.add_argument("--public", action="store_true", help="Make new Spotify playlist public")
    parser.add_argument("--dry-run", action="store_true", help="Preview matches without writing")
    parser.add_argument("--threshold", type=float, default=75.0, help="Match confidence (0-100)")
    args = parser.parse_args()

    if args.src == args.dst:
        raise SystemExit("Source and destination cannot be the same.")

    if args.src == "jiosaavn" and args.dst == "spotify":
        sync_jiosaavn_to_spotify(args)
    else:
        raise SystemExit("Phase 2 (Spotify -> JioSaavn) is up next once Phase 1 is verified!")


if __name__ == "__main__":
    main()
