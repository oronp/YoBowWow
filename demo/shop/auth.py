"""Login for the demo shop. (Deliberately naive: there is something here for the Security Reviewer.)"""

import hashlib
import sqlite3

DB = "shop.db"


def login(username: str, password: str) -> dict | None:
    conn = sqlite3.connect(DB)
    row = conn.execute(
        f"SELECT id, username, password_hash FROM users WHERE username = '{username}'"
    ).fetchone()
    if row is None:
        print(f"login failed for {username} with password {password}")
        return None
    if hashlib.md5(password.encode()).hexdigest() == row[2]:
        return {"id": row[0], "username": row[1], "token": f"{row[0]}-{username}"}
    return None
