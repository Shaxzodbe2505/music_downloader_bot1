# bot/services/movie_storage.py
"""Movie storage service - JSON based simple database."""
import json
import logging
from pathlib import Path
from typing import List, Optional
from bot.models.movie import Movie

logger = logging.getLogger(__name__)


class MovieStorage:
    """Simple JSON-based movie storage."""

    def __init__(self, storage_path: str = "data/movies.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        # Load existing movies
        self.movies: List[Movie] = self._load_movies()

    def _load_movies(self) -> List[Movie]:
        """Load movies from JSON file."""
        if not self.storage_path.exists():
            return []

        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [Movie.from_dict(m) for m in data]
        except Exception as e:
            logger.error(f"Error loading movies: {e}")
            return []

    def _save_movies(self):
        """Save movies to JSON file."""
        try:
            with open(self.storage_path, 'w', encoding='utf-8') as f:
                data = [m.to_dict() for m in self.movies]
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Error saving movies: {e}")

    def _get_next_id(self) -> int:
        """Get next available ID."""
        if not self.movies:
            return 1

        # Get all valid IDs (filter out None)
        valid_ids = [m.id for m in self.movies if m.id is not None]
        if not valid_ids:
            return 1

        return max(valid_ids) + 1

    def add_movie(self, post_link: str, description: str) -> Movie:
        """Add new movie to storage."""
        # Check if link already exists
        if any(m.post_link == post_link for m in self.movies):
            logger.warning(f"Movie with this link already exists: {post_link}")
            return None

        movie = Movie(
            id=self._get_next_id(),
            post_link=post_link,
            description=description
        )

        self.movies.append(movie)
        self._save_movies()
        logger.info(f"Added movie #{movie.id}")
        return movie

    def remove_movie(self, movie_id: int) -> bool:
        """Remove movie by ID."""
        original_count = len(self.movies)
        self.movies = [m for m in self.movies if m.id != movie_id]

        if len(self.movies) < original_count:
            self._save_movies()
            logger.info(f"Removed movie #{movie_id}")
            return True

        return False

    def get_all_movies(self) -> List[Movie]:
        """Get all movies."""
        return self.movies.copy()

    def get_movie_by_id(self, movie_id: int) -> Optional[Movie]:
        """Get movie by ID."""
        for movie in self.movies:
            if movie.id == movie_id:
                return movie
        return None

    def get_total_count(self) -> int:
        """Get total number of movies."""
        return len(self.movies)


# Global instance
movie_storage = MovieStorage()
