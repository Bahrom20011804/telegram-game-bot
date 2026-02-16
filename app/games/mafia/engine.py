"""Mafia game engine - State machine and game logic."""

import random
from typing import Dict, List, Optional, Any
from app.games.mafia.states import GameState
from app.games.mafia.roles import RoleType, distribute_roles
import logging

logger = logging.getLogger(__name__)


class MafiaEngine:
    """Mafia game engine managing game state and logic."""
    
    MIN_PLAYERS = 4
    MAX_PLAYERS = 20
    LOBBY_TIMEOUT = 300  # 5 minutes
    NIGHT_DURATION = 60  # 60 seconds
    DAY_DURATION = 90  # 90 seconds
    VOTING_DURATION = 60  # 60 seconds
    LAST_WORDS_DURATION = 15  # 15 seconds
    
    def __init__(self, session_id: str, chat_id: int):
        """Initialize game engine."""
        self.session_id = session_id
        self.chat_id = chat_id
        self.state = GameState.LOBBY
        
        # Players: user_id -> player data
        self.players: Dict[int, Dict[str, Any]] = {}
        
        # Game state
        self.current_round = 0
        self.night_actions: Dict[str, Any] = {}
        self.votes: Dict[int, int] = {}  # voter_id -> target_id
        
    def add_player(self, user_id: int, username: str, first_name: str) -> bool:
        """Add player to lobby."""
        if self.state != GameState.LOBBY:
            return False
        
        if len(self.players) >= self.MAX_PLAYERS:
            return False
        
        if user_id in self.players:
            return False
        
        self.players[user_id] = {
            "user_id": user_id,
            "username": username,
            "first_name": first_name,
            "role": None,
            "alive": True,
            "seat": len(self.players)
        }
        
        return True
    
    def remove_player(self, user_id: int) -> bool:
        """Remove player from lobby."""
        if self.state != GameState.LOBBY:
            return False
        
        if user_id in self.players:
            del self.players[user_id]
            # Re-seat players
            for i, uid in enumerate(self.players.keys()):
                self.players[uid]["seat"] = i
            return True
        
        return False
    
    def can_start(self) -> bool:
        """Check if game can start."""
        return len(self.players) >= self.MIN_PLAYERS
    
    def start_game(self, has_vip: bool = False):
        """Start the game - assign roles."""
        if not self.can_start():
            return False
        
        self.state = GameState.STARTING
        
        # Distribute roles
        player_ids = list(self.players.keys())
        roles = distribute_roles(len(player_ids), has_vip)
        
        # Shuffle and assign
        random.shuffle(roles)
        for user_id, role in zip(player_ids, roles):
            self.players[user_id]["role"] = role
        
        logger.info(f"Game {self.session_id} started with {len(self.players)} players")
        return True
    
    def get_alive_players(self) -> List[int]:
        """Get list of alive player IDs."""
        return [uid for uid, p in self.players.items() if p["alive"]]
    
    def get_mafia_team(self) -> List[int]:
        """Get mafia team member IDs."""
        return [
            uid for uid, p in self.players.items()
            if p["role"] in [RoleType.MAFIA, RoleType.DON] and p["alive"]
        ]
    
    def start_night(self):
        """Start night phase."""
        self.state = GameState.NIGHT
        self.current_round += 1
        self.night_actions = {
            "mafia_target": None,
            "doctor_target": None,
            "sheriff_target": None,
            "maniac_target": None,
            "mafia_votes": {}
        }
    
    def record_night_action(self, role: RoleType, actor_id: int, target_id: Optional[int]):
        """Record a night action."""
        if role == RoleType.MAFIA or role == RoleType.DON:
            # Mafia team votes
            self.night_actions["mafia_votes"][actor_id] = target_id
            # If all mafia voted, determine target
            mafia_team = self.get_mafia_team()
            if len(self.night_actions["mafia_votes"]) == len(mafia_team):
                # Count votes
                vote_counts = {}
                for target in self.night_actions["mafia_votes"].values():
                    if target:
                        vote_counts[target] = vote_counts.get(target, 0) + 1
                # Get most voted
                if vote_counts:
                    self.night_actions["mafia_target"] = max(vote_counts, key=vote_counts.get)
        elif role == RoleType.DOCTOR:
            self.night_actions["doctor_target"] = target_id
        elif role == RoleType.SHERIFF:
            self.night_actions["sheriff_target"] = target_id
        elif role == RoleType.MANIAC:
            self.night_actions["maniac_target"] = target_id
    
    def resolve_night(self) -> Dict[str, Any]:
        """Resolve night actions."""
        results = {
            "killed": [],
            "saved": False,
            "sheriff_result": None
        }
        
        mafia_target = self.night_actions.get("mafia_target")
        doctor_target = self.night_actions.get("doctor_target")
        maniac_target = self.night_actions.get("maniac_target")
        
        # Mafia kill
        if mafia_target and mafia_target != doctor_target:
            self.players[mafia_target]["alive"] = False
            results["killed"].append({
                "user_id": mafia_target,
                "role": self.players[mafia_target]["role"]
            })
        elif mafia_target == doctor_target:
            results["saved"] = True
        
        # Maniac kill (independent)
        if maniac_target and maniac_target != mafia_target and maniac_target != doctor_target:
            self.players[maniac_target]["alive"] = False
            results["killed"].append({
                "user_id": maniac_target,
                "role": self.players[maniac_target]["role"]
            })
        
        # Sheriff check
        sheriff_target = self.night_actions.get("sheriff_target")
        if sheriff_target:
            target_role = self.players[sheriff_target]["role"]
            results["sheriff_result"] = {
                "target_id": sheriff_target,
                "is_mafia": target_role in [RoleType.MAFIA, RoleType.DON]
            }
        
        return results
    
    def start_day(self):
        """Start day phase."""
        self.state = GameState.DAY
    
    def start_voting(self):
        """Start voting phase."""
        self.state = GameState.VOTING
        self.votes = {}
    
    def record_vote(self, voter_id: int, target_id: int) -> bool:
        """Record a vote."""
        if not self.players[voter_id]["alive"]:
            return False
        
        if voter_id in self.votes:
            return False
        
        self.votes[voter_id] = target_id
        return True
    
    def resolve_voting(self) -> Optional[int]:
        """
        Resolve voting phase.
        
        Returns:
            Eliminated player ID or None if tie/no votes
        """
        if not self.votes:
            return None
        
        # Count votes
        vote_counts = {}
        for target_id in self.votes.values():
            vote_counts[target_id] = vote_counts.get(target_id, 0) + 1
        
        # Find max votes
        max_votes = max(vote_counts.values())
        candidates = [uid for uid, count in vote_counts.items() if count == max_votes]
        
        # If tie, no elimination
        if len(candidates) > 1:
            return None
        
        eliminated_id = candidates[0]
        self.players[eliminated_id]["alive"] = False
        
        return eliminated_id
    
    def check_win_condition(self) -> Optional[str]:
        """
        Check win condition.
        
        Returns:
            "mafia" if mafia wins, "citizens" if citizens win, None if ongoing
        """
        alive_players = self.get_alive_players()
        mafia_alive = len([
            uid for uid in alive_players
            if self.players[uid]["role"] in [RoleType.MAFIA, RoleType.DON]
        ])
        citizens_alive = len([
            uid for uid in alive_players
            if self.players[uid]["role"] not in [RoleType.MAFIA, RoleType.DON, RoleType.MANIAC]
        ])
        
        # Mafia wins if they equal or outnumber citizens
        if mafia_alive >= citizens_alive:
            return "mafia"
        
        # Citizens win if all mafia are dead
        if mafia_alive == 0:
            return "citizens"
        
        return None
    
    def end_game(self):
        """End the game."""
        self.state = GameState.ENDED
    
    def get_state_dict(self) -> Dict[str, Any]:
        """Get game state as dict for serialization."""
        return {
            "session_id": self.session_id,
            "chat_id": self.chat_id,
            "state": self.state.value,
            "players": self.players,
            "current_round": self.current_round,
            "night_actions": self.night_actions,
            "votes": self.votes
        }
    
    @classmethod
    def from_state_dict(cls, state: Dict[str, Any]) -> "MafiaEngine":
        """Restore engine from state dict."""
        engine = cls(state["session_id"], state["chat_id"])
        engine.state = GameState(state["state"])
        engine.players = state["players"]
        engine.current_round = state["current_round"]
        engine.night_actions = state.get("night_actions", {})
        engine.votes = state.get("votes", {})
        
        # Convert string role values back to RoleType enums
        for player in engine.players.values():
            if player["role"] and isinstance(player["role"], str):
                player["role"] = RoleType(player["role"])
        
        return engine
