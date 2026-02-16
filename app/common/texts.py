"""Text formatting helpers."""

from typing import Dict, List, Any


def format_player_list(players: List[Dict[str, Any]]) -> str:
    """Format player list for display."""
    lines = []
    for i, player in enumerate(players, 1):
        name = player.get("first_name", "Unknown")
        status = "✅" if player.get("alive", True) else "💀"
        lines.append(f"{i}. {status} {name}")
    return "\n".join(lines)


def format_voting_results(votes: Dict[int, int], players: Dict[int, Dict]) -> str:
    """Format voting results."""
    # Count votes per target
    vote_counts = {}
    for target_id in votes.values():
        vote_counts[target_id] = vote_counts.get(target_id, 0) + 1
    
    # Format
    lines = []
    for target_id, count in sorted(vote_counts.items(), key=lambda x: x[1], reverse=True):
        name = players[target_id].get("first_name", "Unknown")
        lines.append(f"• {name}: {count} votes")
    
    return "\n".join(lines) if lines else "No votes"


def format_role_reveal(players: Dict[int, Dict]) -> str:
    """Format role reveal at game end."""
    lines = []
    for player in players.values():
        name = player.get("first_name", "Unknown")
        role = player.get("role", "unknown")
        lines.append(f"• {name} - {role}")
    return "\n".join(lines)


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to max length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."
