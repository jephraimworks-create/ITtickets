"""Persistence layer for helpdesk tickets."""

import json
from pathlib import Path
from typing import List

from ticket import Ticket


DEFAULT_DATA_PATH = Path(__file__).parent / "tickets.json"


class Storage:
    """Handles JSON file I/O for tickets."""
    
    def __init__(self, filepath: Path = DEFAULT_DATA_PATH):
        self.filepath = Path(filepath)
        self._ensure_file_exists()
    
    def _ensure_file_exists(self) -> None:
        """Create the data file if it doesn't exist."""
        if not self.filepath.exists():
            self.filepath.write_text("[]", encoding="utf-8")
    
    def load_all(self) -> List[Ticket]:
        """Load all tickets from JSON."""
        try:
            raw = json.loads(self.filepath.read_text(encoding="utf-8"))
            return [Ticket.from_dict(item) for item in raw]
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def save_all(self, tickets: List[Ticket]) -> None:
        """Save all tickets to JSON."""
        data = [ticket.to_dict() for ticket in tickets]
        self.filepath.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )