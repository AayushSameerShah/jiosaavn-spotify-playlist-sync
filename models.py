from dataclasses import dataclass, field


@dataclass
class Track:
    title: str
    artists: list[str] = field(default_factory=list)
    album: str = ""
    duration_ms: int = 0
    source_id: str = ""
    uri: str = ""

    @property
    def primary_artist(self) -> str:
        return self.artists[0] if self.artists else ""
