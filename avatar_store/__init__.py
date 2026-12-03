"""Avatar store: the single source of truth shared by the API, the MCP server and the hooks."""

from avatar_store import repo
from avatar_store.models import Avatar, AvatarCreate, AvatarUpdate
from avatar_store.repo import (
    AvatarExistsError,
    create_avatar,
    get_avatar,
    list_avatars,
    update_avatar,
)

__all__ = [
    "Avatar",
    "AvatarCreate",
    "AvatarUpdate",
    "AvatarExistsError",
    "repo",
    "create_avatar",
    "get_avatar",
    "list_avatars",
    "update_avatar",
]
