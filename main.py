#!/usr/bin/env python3
"""Command-line interface for the helpdesk ticket system."""

import argparse
import sys

from ticket import Ticket, TicketSystem
from storage import Storage


def print_ticket(ticket: Ticket) -> None:
    """Pretty-print a single ticket."""
    priority_colors = {
        "Critical": "🔴",
        "High": "🟠",
        "Medium": "🟡",
        "Low": "🟢"
    }
    icon = priority_colors.get(ticket.priority, "⚪")
    
    print(f"""
┌─ Ticket {ticket.id} ───────────────────────────────┐
│ {icon} Priority:   {ticket.priority:<35}│
│ Status:     {ticket.status:<35}│
│ Category:   {ticket.category:<35}│
│ Name:       {ticket.name:<35}│
│ Contact:    {ticket.contact:<35}│
│ Created:    {ticket.created_at[:19]:<35}│
│ Updated:    {ticket.updated_at[:19]:<35}│
├─ Description ────────────────────────────────────┤
│ {ticket.description[:50]:<48}│
└──────────────────────────────────────────────────┘""")
    if len(ticket.description) > 50:
        remaining = ticket.description[50:]
        for i in range(0, len(remaining), 50):
            line = remaining[i:i+50]
            print(f"│ {line:<48}│")
        print("└──────────────────────────────────────────────────┘")


def safe_input(prompt: str, required: bool = True) -> str:
    """Get input from user, handling Ctrl+C and empty inputs."""
    try:
        value = input(prompt).strip()
        if required and not value:
            print("⚠️  This field is required. Please try again.")
            return safe_input(prompt, required)
        return value
    except (KeyboardInterrupt, EOFError):
        print("\n❌ Cancelled.")
        sys.exit(0)


def interactive_create() -> Ticket:
    """Interactive ticket creation with validation."""
    print("\n📝 Create New Ticket")
    print("-" * 40)
    
    name = safe_input("Name: ")
    contact = safe_input("Contact (email/phone): ")
    
    print("\nCategories: Hardware, Software, Network, Account, Billing, General, Security, Other")
    category = safe_input("Category: ")
    
    print("\nPriorities: Low, Medium, High, Critical")
    priority = safe_input("Priority: ")
    
    description = safe_input("Issue description: ")
    
    try:
        ticket = Ticket(
            name=name,
            contact=contact,
            description=description,
            category=category,
            priority=priority
        )
        return ticket
    except ValueError as e:
        print(f"\n❌ {e}")
        print("Please try again.\n")
        return interactive_create()


def cmd_create(args, system: TicketSystem) -> None:
    """Handle the create command."""
    if args.interactive:
        ticket = interactive_create()
    else:
        if not all([args.name, args.contact, args.description, args.category, args.priority]):
            print("❌ Missing required fields. Use --interactive or provide all required flags.")
            print("Required: --name, --contact, --description, --category, --priority")
            return
        
        try:
            ticket = Ticket(
                name=args.name,
                contact=args.contact,
                description=args.description,
                category=args.category,
                priority=args.priority
            )
        except ValueError as e:
            print(f"❌ {e}")
            return
    
    system.create(ticket)
    print(f"\n✅ Ticket created: {ticket.id}")
    print_ticket(ticket)


def cmd_list(args, system: TicketSystem) -> None:
    """Handle the list command."""
    tickets = system.list_all()
    
    if args.status:
        tickets = system.filter_by(status=args.status)
    if args.priority:
        tickets = system.filter_by(priority=args.priority)
    if args.category:
        tickets = system.filter_by(category=args.category)
    
    if not tickets:
        print("No tickets found.")
        return
    
    priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    tickets.sort(key=lambda t: (priority_order.get(t.priority, 4), t.created_at), reverse=False)
    
    print(f"\n{'ID':<10} {'Priority':<10} {'Status':<15} {'Category':<12} {'Name':<20}")
    print("-" * 75)
    for ticket in tickets:
        print(f"{ticket.id:<10} {ticket.priority:<10} {ticket.status:<15} "
              f"{ticket.category:<12} {ticket.name[:18]:<20}")
    print(f"\nTotal: {len(tickets)} ticket(s)")


def cmd_view(args, system: TicketSystem) -> None:
    """Handle the view command."""
    ticket = system.get(args.id)
    if not ticket:
        print(f"❌ No ticket found with ID: {args.id}")
        return
    print_ticket(ticket)


def cmd_search(args, system: TicketSystem) -> None:
    """Handle the search command."""
    results = system.search(args.query)
    if not results:
        print(f"No results for '{args.query}'.")
        return
    print(f"\n🔍 Found {len(results)} result(s) for '{args.query}':")
    for ticket in results:
        print(f"  [{ticket.id}] {ticket.name} — {ticket.category} ({ticket.priority})")


def cmd_update(args, system: TicketSystem) -> None:
    """Handle the update command."""
    updated = False
    
    if args.status:
        try:
            if system.update_status(args.id, args.status):
                print(f"✅ Updated status to '{args.status}' for ticket {args.id}")
                updated = True
            else:
                print(f"❌ No ticket found with ID: {args.id}")
                return
        except ValueError as e:
            print(f"❌ {e}")
            return
    
    if args.priority:
        try:
            if system.update_priority(args.id, args.priority):
                print(f"✅ Updated priority to '{args.priority}' for ticket {args.id}")
                updated = True
            else:
                if not updated:
                    print(f"❌ No ticket found with ID: {args.id}")
                return
        except ValueError as e:
            print(f"❌ {e}")
            return
    
    if args.note:
        if system.add_note(args.id, args.note):
            print(f"✅ Added note to ticket {args.id}")
            updated = True
        else:
            if not updated:
                print(f"❌ No ticket found with ID: {args.id}")
            return
    
    if not updated:
        print("⚠️  Nothing to update. Use --status, --priority, or --note.")


def cmd_delete(args, system: TicketSystem) -> None:
    """Handle the delete command."""
    if system.delete(args.id):
        print(f"🗑️  Deleted ticket {args.id}")
    else:
        print(f"❌ No ticket found with ID: {args.id}")


def cmd_stats(args, system: TicketSystem) -> None:
    """Handle the stats command."""
    stats = system.stats()
    print("\n📊 Ticket System Statistics")
    print("=" * 40)
    print(f"Total tickets: {stats['total']}")
    print(f"Open/In Progress: {stats['open']}")
    print(f"Critical priority: {stats['critical']}")
    
    print("\nBy Status:")
    for status, count in sorted(stats['by_status'].items()):
        print(f"  {status}: {count}")
    
    print("\nBy Priority:")
    for priority, count in sorted(stats['by_priority'].items(), 
                                   key=lambda x: ["Critical", "High", "Medium", "Low"].index(x[0])):
        print(f"  {priority}: {count}")
    
    print("\nBy Category:")
    for category, count in sorted(stats['by_category'].items(), key=lambda x: -x[1]):
        print(f"  {category}: {count}")


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="helpdesk",
        description="Simple helpdesk ticket system from the command line."
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # create
    create_parser = subparsers.add_parser("create", help="Create a new ticket")
    create_parser.add_argument("-i", "--interactive", action="store_true",
                               help="Interactive mode (prompts for each field)")
    create_parser.add_argument("--name", help="Requester name")
    create_parser.add_argument("--contact", help="Email or phone")
    create_parser.add_argument("--description", help="Issue description")
    create_parser.add_argument("--category", 
                               choices=Ticket.VALID_CATEGORIES,
                               help="Issue category")
    create_parser.add_argument("--priority", 
                               choices=Ticket.VALID_PRIORITIES,
                               help="Priority level")
    
    # list
    list_parser = subparsers.add_parser("list", help="List all tickets")
    list_parser.add_argument("--status", choices=Ticket.VALID_STATUSES,
                            help="Filter by status")
    list_parser.add_argument("--priority", choices=Ticket.VALID_PRIORITIES,
                            help="Filter by priority")
    list_parser.add_argument("--category", choices=Ticket.VALID_CATEGORIES,
                            help="Filter by category")
    
    # view
    view_parser = subparsers.add_parser("view", help="View a specific ticket")
    view_parser.add_argument("id", help="Ticket ID")
    
    # search
    search_parser = subparsers.add_parser("search", help="Search tickets")
    search_parser.add_argument("query", help="Search term")
    
    # update
    update_parser = subparsers.add_parser("update", help="Update a ticket")
    update_parser.add_argument("id", help="Ticket ID")
    update_parser.add_argument("-s", "--status", choices=Ticket.VALID_STATUSES,
                              help="New status")
    update_parser.add_argument("-p", "--priority", choices=Ticket.VALID_PRIORITIES,
                              help="New priority")
    update_parser.add_argument("-n", "--note", help="Add a note to the ticket")
    
    # delete
    delete_parser = subparsers.add_parser("delete", help="Delete a ticket")
    delete_parser.add_argument("id", help="Ticket ID")
    
    # stats
    subparsers.add_parser("stats", help="Show ticket statistics")
    
    return parser


def main() -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    storage = Storage()
    system = TicketSystem(storage)
    
    commands = {
        "create": cmd_create,
        "list": cmd_list,
        "view": cmd_view,
        "search": cmd_search,
        "update": cmd_update,
        "delete": cmd_delete,
        "stats": cmd_stats,
    }
    
    handler = commands.get(args.command)
    if handler:
        try:
            handler(args, system)
        except Exception as e:
            print(f"\n💥 Unexpected error: {e}")
            return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())