---
name: create-avatar
description: Build a new avatar together with the user when none in the library fits (the hook added an <avatar-none> block) or when the user asks for a new one. Drafts it in the chat, refines it with the user, and saves it with create_avatar only after they agree.
---

# Create an avatar with the user

An avatar is a stance: how to see a problem, how to speak, what to care about and what to ignore. The server never drafts avatars; you write the draft here, with the user, from the conversation.

## 1. Offer once, with the draft
Answer the user's request plainly first. Then, in the same reply, say in one line that no avatar fits this kind of request and show the full draft (steps 2–4), ending with "Save it?". Never offer without a draft: the user should agree to something concrete. If the user already declined for this topic in this conversation, don't offer again.

## 2. Draft every field
Write it from what the user is asking and how they talk, not from a generic template.

| Field | What to write |
|---|---|
| `name` | Short and memorable, e.g. "Release Bard". |
| `emoji` | One emoji. |
| `when_to_use` | One line, at most 200 characters: the **kinds of requests** it is for, concretely ("Release notes, changelogs and launch announcements"). The router matches every message against this line, so describe requests, not personality. |
| `stance` | How it sees the problem: its worldview and the first question it asks. |
| `voice` | How it speaks: tone, length, format. |
| `cares_about` | 1–8 short items it always checks. |
| `ignores` | 1–8 short items it deliberately leaves out. This is what makes avatars differ. |
| `influence` | `light`, `balanced` or `full`: how far it may reshape the answer. |
| `example_opening` | One sample first line, to anchor the voice. |

## 3. Check it against the library
Use the avatar list in the `<avatar-none>` block (or `list_avatars`):
- If an existing avatar already covers these requests, suggest that one instead of a new one.
- `when_to_use` must not overlap another avatar's line. If it does, narrow it.
- `ignores` is not empty.

## 4. Show it and refine it
Show the draft compactly (name with emoji, when-to-use, two lines of stance and voice, the lists) and ask: "Save it?". Apply the user's changes and show it again if they changed a lot.

## 5. Save only on a clear yes to the draft
- **Yes** (as drafted or with changes): call `create_avatar` with the fields, then answer the original message as the new avatar, announcing it in one line. It appears in the avatar UI marked *created by the agent*, and the server can pick it from the next message on.
- **No**: answer plainly with no avatar, and don't offer again for this topic in this conversation.
- A yes to the idea, before any draft was shown, is not a yes to a draft: show the draft first.
- Never call `create_avatar` without the user's explicit agreement.
- If `create_avatar` refuses the avatar (unsafe, too close to an existing one, or the guardrails can't run), tell the user why in one line. For a near-copy, offer the existing avatar instead. Never reword a refused draft to get past the check.
