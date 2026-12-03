"""In-process cache of the avatar lists repo.list_avatars returns, so a message doesn't read the DB.

Cached: for each user, the list of avatars they see (their own plus the shared starters). Kept honest by:
- every write through repo.py empties the cache at once, in the process that wrote;
- a write by another process (the MCP server saving an avatar, a hand-edited DB) is noticed through the
  token in the DB's avatars_version table, which every insert, update and delete changes. The token is read
  at most once per ttl seconds for the whole process, however many users there are, and costs one row.
So a list is at most ttl seconds behind another process's write. With ttl 0 the token is read on every call.

The lists hold at most max_users users (least recently used goes first). The cached Avatar objects are shared
between callers: treat them as read-only.
"""

import threading
import time
from collections import OrderedDict
from typing import Callable, NamedTuple

from avatar_store.models import Avatar

MAX_USERS = 1000
DEFAULT_TTL = 2.0

Avatars = tuple[Avatar, ...]
Token = tuple[str, int]  # (epoch, version) of avatars_version


class Lookup(NamedTuple):
    avatars: Avatars | None  # what is cached for this user
    fresh: bool  # the token was read less than ttl seconds ago: use it without asking the DB
    generation: int  # pass it back to put(): a write since then voids the DB read it belongs to


class _Db:
    def __init__(self) -> None:
        self.token: Token | None = None
        self.checked_at = float("-inf")
        self.ttl = DEFAULT_TTL
        self.generation = 0
        self.users: OrderedDict[str | None, Avatars] = OrderedDict()


class AvatarCache:
    def __init__(self, max_users: int = MAX_USERS, clock: Callable[[], float] = time.monotonic):
        self._max_users = max_users
        self._clock = clock
        self._lock = threading.Lock()
        self._dbs: dict[str, _Db] = {}  # by DB path: tests and AVATARS_DB switch files in one process

    def _db(self, path: str) -> _Db:
        return self._dbs.setdefault(path, _Db())

    def get(self, path: str, user: str | None) -> Lookup:
        with self._lock:
            db = self._db(path)
            avatars = db.users.get(user)
            if avatars is not None:
                db.users.move_to_end(user)
            fresh = avatars is not None and self._clock() - db.checked_at < db.ttl
            return Lookup(avatars, fresh, db.generation)

    def revalidate(self, path: str, user: str | None, token: Token, ttl: float) -> Avatars | None:
        """The DB's token is in hand: the user's cached list if it is still current (and trusted for ttl more)."""
        with self._lock:
            db = self._db(path)
            if db.token != token:
                return None
            db.checked_at, db.ttl = self._clock(), ttl
            return db.users.get(user)

    def put(self, path: str, user: str | None, avatars: Avatars, token: Token, generation: int, ttl: float) -> None:
        with self._lock:
            db = self._db(path)
            if db.generation != generation:
                return  # a write landed while we read: what we read may be older than it
            if db.token != token:  # somebody else wrote, or the file was replaced: every list is out of date
                db.users.clear()
                db.token = token
            db.users[user] = avatars
            db.users.move_to_end(user)
            while len(db.users) > self._max_users:
                db.users.popitem(last=False)
            db.checked_at, db.ttl = self._clock(), ttl

    def invalidate(self, path: str) -> None:
        """This process wrote avatars: forget everything about this DB, the next read goes to it."""
        with self._lock:
            db = self._db(path)
            db.generation += 1
            db.users.clear()

    def clear(self) -> None:
        with self._lock:
            self._dbs.clear()
