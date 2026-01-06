# bot/models/movie.py
"""Movie model for storing movie information."""

from dataclasses import dataclass


@dataclass
class Movie:
    """Represents a movie with post link and description."""

    id: int  # Auto-increment ID for numbering
    post_link: str  # Telegram channel post link
    description: str  # Movie description/info

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "post_link": self.post_link,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Movie":
        """Create from dictionary."""
        return cls(
            id=data.get("id"),
            post_link=data.get("post_link"),
            description=data.get("description"),
        )
