"""Mafia game roles."""

from enum import Enum
from typing import Dict, List


class RoleType(str, Enum):
    """Role types."""
    CITIZEN = "citizen"
    MAFIA = "mafia"
    DON = "don"
    DOCTOR = "doctor"
    SHERIFF = "sheriff"
    MANIAC = "maniac"


class Role:
    """Base role class."""
    
    def __init__(self, role_type: RoleType):
        """Initialize role."""
        self.role_type = role_type
        self.is_mafia_team = role_type in [RoleType.MAFIA, RoleType.DON]
        self.can_act_at_night = role_type != RoleType.CITIZEN
    
    def get_description_key(self) -> str:
        """Get i18n key for role description."""
        return f"mafia.role.{self.role_type.value}"


def distribute_roles(player_count: int, has_vip: bool = False) -> List[RoleType]:
    """
    Distribute roles based on player count.
    
    Args:
        player_count: Number of players
        has_vip: Whether VIP roles are available
    
    Returns:
        List of roles to assign
    """
    roles = []
    
    if player_count < 4:
        # Too few players
        return roles
    
    # Determine mafia count
    if player_count <= 5:
        mafia_count = 1
        has_don = False
    elif player_count <= 8:
        mafia_count = 2
        has_don = True
    elif player_count <= 12:
        mafia_count = 3
        has_don = True
    else:
        mafia_count = 4
        has_don = True
    
    # Add mafia
    if has_don:
        roles.append(RoleType.DON)
        for _ in range(mafia_count - 1):
            roles.append(RoleType.MAFIA)
    else:
        for _ in range(mafia_count):
            roles.append(RoleType.MAFIA)
    
    # Add doctor and sheriff
    roles.append(RoleType.DOCTOR)
    roles.append(RoleType.SHERIFF)
    
    # Add maniac if VIP and enough players
    if has_vip and player_count >= 13:
        roles.append(RoleType.MANIAC)
    
    # Fill rest with citizens
    citizens_count = player_count - len(roles)
    for _ in range(citizens_count):
        roles.append(RoleType.CITIZEN)
    
    return roles
