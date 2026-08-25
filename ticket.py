"""Data models and business logic for the helpdesk ticket system."""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional
import uuid


@dataclass
class Ticket:
    """Represents a single support ticket."""
    
    name: str
    contact: str
    description: str
    category: str
    priority: str  # Low, Medium, High, Critical
    status: str = "Open"  # Open, In Progress, Resolved, Closed
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8].upper())
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]
    VALID_STATUSES = ["Open", "In Progress", "Resolved", "Closed"]
    VALID_CATEGORIES = [
        "Hardware", "Software", "Network", "Account", 
        "Billing", "General", "Security", "Other"
    ]
    
    def __post_init__(self):
        """Validate fields after initialization."""
        if self.priority not in self.VALID_PRIORITIES:
            raise ValueError(f"Priority must be one of: {', '.join(self.VALID_PRIORITIES)}")
        if self.status not in self.VALID_STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(self.VALID_STATUSES)}")
        if self.category not in self.VALID_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(self.VALID_CATEGORIES)}")
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "Ticket":
        """Create instance from dictionary."""
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        return cls(**filtered)
    
    def __str__(self) -> str:
        return f"[{self.id}] {self.name} — {self.category} ({self.priority}, {self.status})"


class TicketSystem:
    """Main controller for ticket management."""
    
    def __init__(self, storage):
        self.storage = storage
        self._tickets: List[Ticket] = []
        self._load()
    
    def _load(self) -> None:
        """Load tickets from storage."""
        self._tickets = self.storage.load_all()
    
    def _save(self) -> None:
        """Persist current state."""
        self.storage.save_all(self._tickets)
    
    def create(self, ticket: Ticket) -> Ticket:
        """Create a new ticket."""
        self._tickets.append(ticket)
        self._save()
        return ticket
    
    def list_all(self) -> List[Ticket]:
        """Return all tickets."""
        return list(self._tickets)
    
    def get(self, ticket_id: str) -> Optional[Ticket]:
        """Find a ticket by ID (case-insensitive)."""
        ticket_id = ticket_id.upper()
        for ticket in self._tickets:
            if ticket.id == ticket_id:
                return ticket
        return None
    
    def update_status(self, ticket_id: str, new_status: str) -> bool:
        """Update ticket status."""
        if new_status not in Ticket.VALID_STATUSES:
            raise ValueError(f"Invalid status. Choose from: {', '.join(Ticket.VALID_STATUSES)}")
        
        ticket = self.get(ticket_id)
        if not ticket:
            return False
        
        ticket.status = new_status
        ticket.updated_at = datetime.now().isoformat()
        self._save()
        return True
    
    def update_priority(self, ticket_id: str, new_priority: str) -> bool:
        """Update ticket priority."""
        if new_priority not in Ticket.VALID_PRIORITIES:
            raise ValueError(f"Invalid priority. Choose from: {', '.join(Ticket.VALID_PRIORITIES)}")
        
        ticket = self.get(ticket_id)
        if not ticket:
            return False
        
        ticket.priority = new_priority
        ticket.updated_at = datetime.now().isoformat()
        self._save()
        return True
    
    def add_note(self, ticket_id: str, note: str) -> bool:
        """Add a note to an existing ticket."""
        ticket = self.get(ticket_id)
        if not ticket:
            return False
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        if ticket.description and not ticket.description.endswith("\n\n"):
            ticket.description += "\n\n"
        ticket.description += f"[NOTE {timestamp}]: {note}"
        ticket.updated_at = datetime.now().isoformat()
        self._save()
        return True
    
    def delete(self, ticket_id: str) -> bool:
        """Delete a ticket by ID."""
        ticket = self.get(ticket_id)
        if not ticket:
            return False
        self._tickets.remove(ticket)
        self._save()
        return True
    
    def search(self, query: str) -> List[Ticket]:
        """Search across name, contact, description, and category."""
        query = query.lower()
        results = []
        for ticket in self._tickets:
            if (query in ticket.name.lower() or
                query in ticket.contact.lower() or
                query in ticket.description.lower() or
                query in ticket.category.lower() or
                query in ticket.id.lower()):
                results.append(ticket)
        return results
    
    def filter_by(self, **kwargs) -> List[Ticket]:
        """Filter tickets by field values."""
        results = self._tickets
        for key, value in kwargs.items():
            results = [t for t in results if getattr(t, key, None) == value]
        return results
    
    def stats(self) -> dict:
        """Return summary statistics."""
        total = len(self._tickets)
        by_status = {}
        by_priority = {}
        by_category = {}
        
        for ticket in self._tickets:
            by_status[ticket.status] = by_status.get(ticket.status, 0) + 1
            by_priority[ticket.priority] = by_priority.get(ticket.priority, 0) + 1
            by_category[ticket.category] = by_category.get(ticket.category, 0) + 1
        
        open_count = by_status.get("Open", 0) + by_status.get("In Progress", 0)
        critical_count = by_priority.get("Critical", 0)
        
        return {
            "total": total,
            "open": open_count,
            "critical": critical_count,
            "by_status": by_status,
            "by_priority": by_priority,
            "by_category": by_category
        }