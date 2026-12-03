// Pretend users: the signed-in name lives in localStorage and goes to the API in a header.
// It identifies the user; it doesn't authenticate anyone.

const KEY = 'avatars.user'

export const USERNAME_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

export function currentUser(): string | null {
  return localStorage.getItem(KEY)
}

export function rememberUser(username: string | null) {
  if (username) localStorage.setItem(KEY, username)
  else localStorage.removeItem(KEY)
}
