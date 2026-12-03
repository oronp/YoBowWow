"""Read one setting: the environment first, then the repo's .env file, read fresh on every call.

Unlike python-dotenv's load_dotenv, this never copies .env into os.environ, so a long-running
process (the MCP server) sees an edit to .env on its next call, with no restart.
"""

import os

from dotenv import dotenv_values

from avatar_store.db import REPO_ROOT


def setting(name: str, default: str = "") -> str:
    if name in os.environ:
        return os.environ[name]
    value = dotenv_values(REPO_ROOT / ".env").get(name)
    return default if value is None else value
