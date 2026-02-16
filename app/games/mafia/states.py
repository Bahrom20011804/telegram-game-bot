"""Mafia game states."""

from enum import Enum


class GameState(str, Enum):
    """Mafia game states."""
    IDLE = "idle"
    LOBBY = "lobby"
    STARTING = "starting"
    NIGHT = "night"
    DAY = "day"
    VOTING = "voting"
    RESOLVE = "resolve"
    ENDED = "ended"
