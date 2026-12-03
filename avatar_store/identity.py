"""Who the agent on this machine works as. A pretend user system: a closed roster of names, no password.

AVATARS_USER comes from the environment, then the repo's .env (read on every call, so switching
users needs no restart). A real product would put a per-user token in the agent's MCP config.
"""

from pydantic import TypeAdapter, ValidationError

from avatar_store.models import USERNAMES, Username
from avatar_store.settings import setting

DEFAULT_AGENT_USER = "checker"


def agent_user() -> str:
    """The configured user. Raises ValueError for a name that isn't on the roster."""
    name = setting("AVATARS_USER").strip() or DEFAULT_AGENT_USER
    try:
        return TypeAdapter(Username).validate_python(name)
    except ValidationError:
        raise ValueError(f"AVATARS_USER '{name}' is not one of the users: {', '.join(USERNAMES)}.") from None
