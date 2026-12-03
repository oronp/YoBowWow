"""Avatar store: the single source of truth shared by the API, the MCP server and the hooks."""

from avatar_store import repo
from avatar_store.models import Avatar, AvatarCreate, AvatarUpdate, User
from avatar_store.repo import (
    AvatarExistsError,
    create_avatar,
    ensure_user,
    get_avatar,
    list_avatars,
    list_users,
    update_avatar,
)

__all__ = [
    "Avatar",
    "AvatarCreate",
    "AvatarUpdate",
    "AvatarExistsError",
    "User",
    "repo",
    "create_avatar",
    "ensure_user",
    "get_avatar",
    "list_avatars",
    "list_users",
    "update_avatar",
]
