import re
from rapidfuzz import fuzz
from models import Track


JUNK_PATTERNS = [
    r"\(from\s+[\"'].*?[\"']\)",
    r"\(from\s+.*?\)",
    r"\b(feat\.?|ft\.?|featuring)\b.*",
    r"\(original motion picture soundtrack\)",
]


def clean_title(title: str) -> str:
    text = title.lower().strip()
    for pat in JUNK_PATTERNS:
        text = re.sub(pat, "", text, flags=re.IGNORECASE)
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def score_candidate(source: Track, candidate: Track) -> float:
    src_title = clean_title(source.title)
    cand_title = clean_title(candidate.title)
    title_score = fuzz.token_sort_ratio(src_title, cand_title)

    # Artist overlap
    src_artists = " ".join(source.artists).lower()
    cand_artists = " ".join(candidate.artists).lower()
    artist_score = fuzz.token_set_ratio(src_artists, cand_artists) if src_artists else 70.0

    # Duration similarity (within ~4 seconds gets full credit)
    if source.duration_ms > 0 and candidate.duration_ms > 0:
        diff_sec = abs(source.duration_ms - candidate.duration_ms) / 1000.0
        if diff_sec <= 4:
            dur_score = 100.0
        elif diff_sec <= 10:
            dur_score = 70.0
        elif diff_sec <= 20:
            dur_score = 40.0
        else:
            dur_score = 0.0
    else:
        dur_score = 70.0

    return (0.55 * title_score) + (0.30 * artist_score) + (0.15 * dur_score)


def match_track(source: Track, search_fn, threshold: float = 75.0) -> tuple[Track | None, float]:
    cleaned = clean_title(source.title)
    queries = []
    if source.primary_artist:
        queries.append(f"{cleaned} {source.primary_artist}")
    queries.append(cleaned)

    best_match: Track | None = None
    best_score = 0.0

    for query in queries:
        candidates = search_fn(query, limit=5)
        for cand in candidates:
            score = score_candidate(source, cand)
            if score > best_score:
                best_score = score
                best_match = cand
        if best_score >= threshold:
            break

    if best_match and best_score >= threshold:
        return best_match, best_score
    return None, best_score
