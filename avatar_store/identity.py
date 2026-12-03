"""Who the agent on this machine works as. A pretend user system: a name, no password.

AVATARS_USER comes from the environment, then the repo's .env (read on every call, so switching
users needs no restart). A real product would put a per-user token in the agent's MCP config.
"""

from pydantic import TypeAdapter, ValidationError

from avatar_store.models import Username
from avatar_store.settings import setting

DEFAULT_AGENT_USER = "demo"


def agent_user() -> str:
    """The configured user. Raises ValueError for a name that isn't a valid username."""
    name = setting("AVATARS_USER").strip() or DEFAULT_AGENT_USER
    try:
        return TypeAdapter(Username).validate_python(name)
    except ValidationError:
        raise ValueError(
            f"AVATARS_USER '{name}' is not a valid username: use lowercase letters, digits and dashes (max 30)."
        ) from None
