"""Avatar store: the single source of truth shared by the API, the MCP server and the hooks."""

from avatar_store import repo
from avatar_store.models import Avatar, AvatarCreate, AvatarUpdate, Memory, User
from avatar_store.repo import (
    AvatarExistsError,
    MemoryFullError,
    NotArchivedError,
    SharedAvatarError,
    create_avatar,
    delete_avatar,
    ensure_user,
    get_avatar,
    list_avatars,
    list_users,
    set_archived,
    update_avatar,
)

__all__ = [
    "Avatar",
    "AvatarCreate",
    "AvatarUpdate",
    "AvatarExistsError",
    "Memory",
    "MemoryFullError",
    "NotArchivedError",
    "SharedAvatarError",
    "User",
    "repo",
    "create_avatar",
    "delete_avatar",
    "ensure_user",
    "get_avatar",
    "list_avatars",
    "list_users",
    "set_archived",
    "update_avatar",
]
