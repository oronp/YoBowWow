# agent-ac3e50658062cd3bb

- First event: 2026-12-03T14:19:08.469Z
- Last event: 2026-12-03T14:33:51.916Z
- User messages: 2

---

## 🧑 User — 2026-12-03T14:19:08.469Z

For Claude Code hooks, event UserPromptSubmit, answer precisely from the official docs (code.claude.com hooks reference):
1. The exact JSON fields on stdin (e.g. session_id, transcript_path, cwd, prompt, hook_event_name, ...).
2. The transcript file format at transcript_path (JSONL? what a user entry and an assistant entry look like: type/message/content fields), and whether the current prompt is already in the transcript when the hook runs.
3. How the hook adds context: plain stdout vs JSON hookSpecificOutput.additionalContext; any size limit on added context.
4. Default/max hook timeout.
Be concise; quote field names exactly; say clearly where the docs don't say.

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","prompt":"Extract exactly: (1) the UserPromptSubmit section: the stdin JSON fields (exact names), the input/output JSON schema, how to add context (plain stdout vs hookSpecificOutput.additionalContext), any size limit on added context; (2) whether transcript_path format or whether the current prompt is in the transcript is described; (3) the default timeout and any max timeout for hooks, and the timeout field name in settings; (4) the common input fields (session_id, transcript_path, cwd, permission_mode, hook_event_name). Quote field names exactly and say explicitly what the page does not document."}
```

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/claude_code_docs_map.md","prompt":"List every URL related to hooks, transcripts, session storage, or the Agent SDK session/message format (JSONL transcript). Return the URLs only."}
```

<details><summary>tool result</summary>

```
**Hooks**
- https://code.claude.com/docs/en/hooks-guide.md
- https://code.claude.com/docs/en/best-practices.md
- https://code.claude.com/docs/en/agent-teams.md
- https://code.claude.com/docs/en/sub-agents.md
- https://code.claude.com/docs/en/debug-your-config.md

**Sessions and transcripts**
- https://code.claude.com/docs/en/sessions.md
- https://code.claude.com/docs/en/share-sessions.md
- https://code.claude.com/docs/en/agent-view.md
- https://code.claude.com/docs/en/context-window.md
- https://code.claude.com/docs/en/claude-directory.md
- https://code.claude.com/docs/en/cross-session-messaging.md
- https://code.claude.com/docs/en/errors.md

**Headless and streaming output (SDK message format)**
- https://code.claude.com/docs/en/headless.md

**Agent SDK**
- None visible in the portion of the map provided. The content is truncated, so Agent SDK pages may appear in the missing section.

[WebFetch note: this page's text is 221406 characters long and the answer above covers only characters 0 to 100000; the final 121406 were not read — to read on, call WebFetch again with the same url and offset: 100000.]
```
</details>

<details><summary>tool result</summary>

```
**Note:** The page content is truncated before the UserPromptSubmit section, so I can't quote its stdin schema, its output schema, or its size-limit text. The points below come from the rest of the page.

## (1) UserPromptSubmit

**Stdin JSON fields:** The page does not list UserPromptSubmit-specific fields. It says each event's section documents "event-specific fields," but that section is cut off. Only the common fields (section 4) are confirmed.

**Input/output schema:** Not available in the visible content. The general decision pattern for this event is:

> UserPromptSubmit, UserPromptExpansion, PostToolUse, ... | Top-level `decision` | `decision: "block"`, `reason`

**Blocking:** The page states that exit code 2 "blocks the prompt," and that for `UserPromptSubmit` "Blocks the prompt." It also says the `reason` on a blocking decision comes from the hook's stderr, or from the JSON `reason` if the hook prints one.

**Adding context:**
- **Plain stdout:** "On these events, your plain-text stdout reaches Claude... `UserPromptSubmit`, `UserPromptExpansion`, `SessionStart`, and `PostModelSwitch`: Claude Code adds plain-text stdout as context that Claude can see and act on." Plain text is only treated this way on exit 0 and only if it isn't parsed as JSON.
- **`hookSpecificOutput.additionalContext`:** The page documents the field generally. It must sit inside `hookSpecificOutput` alongside `hookEventName`. For UserPromptSubmit, the reminder appears "alongside the submitted promp
… [3741 more chars truncated]
```
</details>

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","offset":100000,"prompt":"Find the UserPromptSubmit section. Quote exactly: the stdin JSON fields specific to UserPromptSubmit (e.g. prompt), the example input JSON, the output JSON schema (hookSpecificOutput, additionalContext), exit code behavior, and the statement about additionalContext size limit (10,000 characters) and what happens when exceeded. Say explicitly if any item is not in this part of the page."}
```

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","offset":200000,"prompt":"Find the UserPromptSubmit section and any text about the transcript_path file format (JSONL, entry types, message/content fields), and the statement about the 10,000 character limit on added context. Quote exact field names. Say explicitly if not present."}
```

<details><summary>tool result</summary>

```
<persisted-output>
Output too large (97.4KB). Full output saved to: /Users/oronpariente/.claude/projects/-Users-oronpariente--paradev-worktrees-YoBowWow-flash-ant-60a68aab/6f9c0e1c-324c-4b27-81e6-e9c000260528/tool-results/toolu_01265u9dqKmbBtCi9DJ8BYZk.txt

Preview (first 2KB):
aude.com/docs/en/errors.md#auto-mode-cannot-determine-the-safety-of-an-action): its response didn't parse, or a safety check separate from auto mode refused the classifier's own request. For those denials, Claude Code already tells the model in the rejection message whether to retry later or move on.

### Notification

Runs when Claude Code sends notifications. Matches on notification type. Omit the matcher to run hooks for all notification types.

You receive these hook events even with desktop notifications turned off: the `preferredNotifChannel` setting, including `notifications_disabled`, changes only how you're alerted, not whether your hook runs.

| Matcher | When it fires |
| :- | :- |
| `permission_prompt` | Claude needs you to approve a tool use or a sandboxed command's [network request](https://code.claude.com/docs/en/sandboxing.md#network-isolation), and the prompt has waited about six seconds |
| `idle_prompt` | Claude finished responding about 60 seconds ago and you haven't typed since |
| `auth_success` | Authentication completes |
| `auth_storage_failure` | Your sign-in completes, but Claude Code can't save the new credentials to its [credential storage](https://code.claude.com/docs/en/a
… [527 more chars truncated]
```
</details>

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/sessions.md","prompt":"Does this page describe the on-disk format of session transcript files (JSONL, entry types such as user/assistant, message/content fields, location under ~/.claude/projects)? Quote exact field names and an example entry if present. Say explicitly if it does not."}
```

<details><summary>tool result</summary>

```
> ## Documentation Index
> Fetch the complete documentation index at: https://code.claude.com/docs/llms.txt
> Use this file to discover all available pages before exploring further.

# Manage sessions

> Name, resume, branch, and switch between Claude Code conversations. Covers `--continue`, `--resume`, `--from-pr`, the `/resume` picker, session naming, exporting transcripts, and where transcripts are stored.

A [session](https://code.claude.com/docs/en/glossary.md#session) is a saved conversation tied to a project directory. Claude Code stores it locally as you work, so you can resume where you left off, branch to try a different approach, or switch between tasks.

The [desktop app](https://code.claude.com/docs/en/desktop.md#work-in-parallel-with-sessions), [claude.ai/code](https://code.claude.com/docs/en/claude-code-on-the-web.md), and the [VS Code extension](https://code.claude.com/docs/en/vs-code.md#resume-past-conversations) each keep their own session list, and the desktop app can also [resume a CLI session](https://code.claude.com/docs/en/desktop.md#coming-from-the-cli). This page covers the CLI.

## Resume a session

Sessions are saved continuously to [local transcript files](#export-and-locate-session-data) as you work, so you can return to one after exiting or running `/clear`. Use these entry points:

| Command | What it does |
| :- | :- |
| `claude --continue` | Reopens the most recent session in the current directory |
| `claude --resume` | Opens the [session pic
… [31901 more chars truncated]
```
</details>

<details><summary>tool result</summary>

```
The UserPromptSubmit section in this part of the page covers most of what you asked about. The 10,000-character `additionalContext` limit is **not in this part**.

**Stdin input fields**

Beyond the common input fields, the section says UserPromptSubmit hooks "receive the `prompt` field containing the submitted text." It also says they "receive `session_title` when the session has a custom title." Pasted content arrives expanded, and "that expanded content sits between a `<pasted_content id="…">` line and a `</pasted_content id="…">` line."

**Example input JSON**

'''json
{
  "session_id": "abc123",
  "transcript_path": "/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl",
  "cwd": "/Users/...",
  "permission_mode": "default",
  "hook_event_name": "UserPromptSubmit",
  "prompt": "Write a function to calculate the factorial of a number"
}
'''

**Output JSON schema**

The section gives this example:

'''json
{
  "decision": "block",
  "reason": "Explanation for decision",
  "hookSpecificOutput": {
    "hookEventName": "UserPromptSubmit",
    "additionalContext": "My additional context here",
    "sessionTitle": "My session title",
    "suppressOriginalPrompt": true
  }
}
'''

The fields are:
- `decision`: `"block"` rejects the prompt. Omit it to allow the prompt.
- `reason`: shown to the user when blocked. Not added to context, except when blocking Code Mode output before v2.1.328.
- `additionalContext`: "String added to Claude's context alongside the s
… [1166 more chars truncated]
```
</details>

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","prompt":"Find the section titled 'Add context for Claude' (or any text about injected context size limits) and the 'Timeout' / default timeout text. Quote exactly: any character limit on added context (e.g. 10,000 characters), what happens when it is exceeded, and the default timeout for UserPromptSubmit. Say explicitly if the text is absent from this part."}
```

<details><summary>tool result</summary>

```
**Character limit (10,000) and overflow behavior:** The 10,000-character limit is not in the "Add context for Claude" section itself. It appears in the "JSON output" section, which says:

> A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters:
>
> * **Scope**: Claude Code measures each string on its own, even when several hooks run for the same event. For JSON output, each field is measured separately; plain stdout is measured whole.
> * **Over the limit**: except for [PreCompact stdout](#precompact-output), Claude Code saves the output to a file in the session directory. It replaces the output with the file path and a preview of up to the first 2,000 characters. The 10,000-character cap has no setting or environment variable to raise it.
> * **Reading the file**: Claude Code doesn't ask Claude to read the file, so keep anything Claude must always see within the cap.

The "Add context for Claude" section repeats the overflow rule for `additionalContext` specifically:

> If a value exceeds 10,000 characters, Claude Code writes the text to a file in the session directory and passes Claude the file path with a preview of up to the first 2,000 characters instead. Claude can read the file, but Claude Code doesn't ask it to.

**Default timeout for UserPromptSubmit:** The "Common fields" table gives the timeout defaults:

> Defaults: 600 for `command`, `http`, and `mcp_tool`; 30 for `prompt`; 60 for `a
… [606 more chars truncated]
```
</details>

## 🤖 Claude — 2026-12-03T14:19:50.521Z

## UserPromptSubmit hook: official docs

**1. stdin JSON fields**

Common fields, sent to every hook: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`. The page also lists `prompt_id`, `scratchpad_dir`, and `effort`, which I saw in only one of my fetches, so verify them before relying on them.

UserPromptSubmit adds:
- `prompt`: "the submitted text"
- `session_title`: present only when the session has a custom title
- Pasted content arrives expanded, between `<pasted_content id="…">` and `</pasted_content id="…">` lines.

Example:
```json
{
  "session_id": "abc123",
  "transcript_path": "/Users/.../.claude/projects/.../00893aaf-19fa-41d2-8238-13269b9b3ca0.jsonl",
  "cwd": "/Users/...",
  "permission_mode": "default",
  "hook_event_name": "UserPromptSubmit",
  "prompt": "Write a function to calculate the factorial of a number"
}
```

**2. Transcript file and the current prompt**

- Location: `~/.claude/projects/<project>/<session-id>.jsonl`, where `<project>` is the working directory path with non-alphanumeric characters replaced by `-`.
- Format: JSONL. Each line is a JSON object representing a message, a tool use or result, a record of a request sent to the model, or a metadata entry.
- The docs say the entry format is internal and can change between versions. They do not document `type`, `message`, or `content` fields, so do not build on them. Use the hook's `prompt` field for the current prompt.
- Whether the current prompt is already in the file: the docs say the file "is written asynchronously and may lag the in-memory conversation, so it may not yet include the current turn's most recent messages." They do not say explicitly whether the current user prompt is present. Treat it as not guaranteed.

**3. Adding context and output**

Output fields documented for UserPromptSubmit:
- `decision`: `"block"` rejects the prompt. Omit it to allow.
- `reason`: shown to the user when blocked.
- `hookSpecificOutput.hookEventName`: `"UserPromptSubmit"`
- `hookSpecificOutput.additionalContext`: "String added to Claude's context alongside the submitted prompt."
- `hookSpecificOutput.sessionTitle`: sets the session title.
- `hookSpecificOutput.suppressOriginalPrompt`: when blocking, leaves the prompt text out of the block message.

Two ways to add context on exit 0:
- Plain-text stdout, which is treated as context if it is not parsed as JSON.
- JSON with `hookSpecificOutput.additionalContext`.

Both are injected as a system reminder and produce no visible transcript entry. Exit 2 blocks the prompt, and its stderr is used as the `reason`.

Size limit: `additionalContext`, `systemMessage`, `initialUserMessage`, and plain stdout are each capped at 10,000 characters, measured separately per field. Over the limit, Claude Code saves the text to a file in the session directory and gives Claude the file path plus a preview of the first 2,000 characters. Claude Code does not ask Claude to read the file, and the docs say there is no setting or environment variable to raise the cap.

**4. Timeout**

- Field name: `timeout`, in seconds, set on each hook handler.
- Default for UserPromptSubmit: 30 seconds. The general default is 600 for `command`, `http`, and `mcp_tool`. Claude Code lowers it to 30 for UserPromptSubmit, PreModelSwitch, and PostModelSwitch.
- Maximum: the docs give no general maximum. The only cap mentioned is for SessionEnd hooks, which can be raised up to 60 seconds.
- On timeout, the hook is cancelled and its output discarded.

Example:
```json
{ "type": "command", "command": "/path/to/script.sh", "timeout": 30 }
```

**Not documented:** the transcript entry schema, whether the current prompt is in the transcript at hook time, and a maximum `timeout` value for general hooks.

Sources:
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/sessions

## 🧑 User — 2026-12-03T14:33:21.777Z

The coordinator sent a message while you were working:
Follow-up, from the official hooks docs: for a UserPromptSubmit command hook, (1) what exactly happens with exit code 1 (not 0, not 2): is stderr shown to the user in the normal UI, or only in verbose/transcript mode (ctrl+o)? Does the prompt still go through? (2) Is the JSON output field "systemMessage" (shown to the user) supported for UserPromptSubmit with exit 0, together with hookSpecificOutput.additionalContext? Quote the docs' wording.

Address this before completing your current task.

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","prompt":"Quote exactly the docs' wording on: (1) the exit code table or section describing exit code 1 (non-blocking error) for hooks in general and for UserPromptSubmit: whether stderr is shown to the user in normal UI or only in verbose mode (ctrl+o / transcript), and whether the prompt still proceeds. (2) The 'systemMessage' JSON output field: what it does, whether it is shown to the user, and whether the docs say it works together with hookSpecificOutput.additionalContext on UserPromptSubmit with exit 0. Give the exact sentences and say explicitly if the docs don't address a point."}
```

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","offset":100000,"prompt":"Find the exit code table/section (exit 0, exit 2, other non-zero exit codes, 'non-blocking error') and any mention of 'systemMessage' and 'ctrl+o' or 'verbose' mode. Quote exact sentences. Say explicitly if absent."}
```

<details><summary>tool result</summary>

```
This excerpt does not contain the exit code section itself. The section that defines exit 0, exit 2, other non-zero codes, and "non-blocking error" falls outside this portion, and the text only links to it (`#exit-code-0`). The excerpt does include scattered references to exit codes, and it does not contain "non-blocking error" or "ctrl+o."

**Exit code references in this excerpt:**

- **Exit 0:** "To allow the action to proceed, omit `decision` from your JSON, or exit 0 without any JSON at all"
- **Exit 0, plain text:** "A hook that only adds context can print it without building JSON, because Claude Code adds a SessionStart hook's [plain-text stdout](#exit-code-0) to Claude's context."
- **Exit 2 (blocking):** "If your hook blocks by exiting 2, its stderr text is treated the same way as `reason`."
- **Exit 2 (PreToolUse):** "A hook that blocks by exiting 2 routes the same way as `"deny"`: Claude sees the stderr message as the denial reason."
- **Exit 2 (PermissionRequest):** "Claude Code doesn't read exit code 2 as a decision on this event. To grant or deny the request, return the `decision` object."
- **Other non-zero exits:** "Any non-zero exit code makes the removal fail if the directory still exists afterward" (WorktreeRemove). "A `command`, `http`, or `mcp_tool` hook fails, for example by exiting 1 with no JSON output, or times out" (PreSkillShellCommand). The PreSkillShellCommand table says the command runs unless the hook is one whose failure blocks the action.
- **S
… [1195 more chars truncated]
```
</details>

<details><summary>tool result</summary>

```
**Caveat:** The page content is truncated before the per-event sections for `UserPromptSubmit` and `Notification`, so I can't quote those directly.

## (1) Exit code 1 / non-blocking errors

**General definition** (Exit code output section):

> "**Non-blocking error**: your hook exits with any other code, or fails in some other way, such as failing to start or printing invalid JSON. The action proceeds unless the hook is one [whose failure blocks the action](#block-the-action-when-a-hook-fails), such as a hook with its `onFailure` field set to `"block"`. When a `PreToolUse` hook fails and the call proceeds, look for a `<hook name> hook failed` notice in the terminal transcript."

**Warning on exit 1:**

> "Exit code 1 without valid JSON output is a non-blocking error unless the hook is one [whose failure blocks the action](#block-the-action-when-a-hook-fails). To enforce a policy, use `exit 2`."

**Stderr visibility:** The docs say the following, but only for specific cases:

> "If you see a `PreToolUse:<tool> hook failed` notice with your hook's stderr under it, your hook didn't stop the call."

> "Claude never sees stderr from a hook that exits 0. To read it yourself on events such as `PreToolUse`, enable [debug logging](#debug-hooks)."

The per-event table also has entries such as "Shows stderr to user only" (for `SessionStart`, `SessionEnd`, `CwdChanged`, and others). I could not find any sentence about "normal UI" versus "verbose mode (ctrl+o / transcript)" in the visibl
… [2015 more chars truncated]
```
</details>

**Tool call: `WebFetch`**

```
{"url":"https://code.claude.com/docs/en/hooks","offset":100000,"prompt":"In the UserPromptSubmit section, quote exactly every sentence about: exit code 0, exit code 1 or 'non-blocking error', stderr visibility ('shows stderr to user' / 'verbose' / 'transcript'), 'systemMessage', and whether the prompt proceeds on a non-blocking failure. Also quote the per-event table row for UserPromptSubmit under stderr/exit behavior if present. Say explicitly if absent."}
```

<details><summary>tool result</summary>

```
The provided excerpt covers the UserPromptSubmit section, but it doesn't contain the requested exit code 1 and stderr-visibility statements, any `systemMessage` mention, or the UserPromptSubmit row of the per-event table. Those may be in the truncated portion or in the general hook-behavior section, which isn't included here.

**Exit code 0**

> "There are two ways to add context to the conversation on exit code 0:"

> "**Plain text stdout**: Claude Code adds stdout it [treats as plain text](#exit-code-0) to Claude's context"

> "Neither channel produces a visible transcript entry. Plain stdout and the `additionalContext` value are each injected as a system reminder that starts with the hook's name; Claude reads both. To confirm delivery, check the [debug log](#debug-hooks)."

**Exit code 1 / non-blocking error:** Not addressed in this section.

**Exit code 2 / stderr:**

> "If your hook blocks by exiting 2, its stderr text is treated the same way as `reason`."

The section doesn't say whether stderr is shown to the user, in verbose mode, or in the transcript for non-blocking outcomes.

**`systemMessage`:** Not mentioned in this section.

**Whether the prompt proceeds on a non-blocking failure:** This section covers timeouts rather than exit 1. It says:

> "Apart from a command hook you run with [`async: true`](#run-hooks-in-the-background), a `UserPromptSubmit` command, HTTP, or MCP tool hook that reaches its timeout is canceled and its output, including any `additionalConte
… [996 more chars truncated]
```
</details>

## 🤖 Claude — 2026-12-03T14:33:51.916Z

## Exit code 1 for a UserPromptSubmit command hook

The docs do not say whether stderr from a UserPromptSubmit exit-1 hook appears in normal UI or only in verbose/transcript mode. I could not find "ctrl+o" or a verbose-mode toggle in any part of the page I read.

What the docs do say:

- General definition: "**Non-blocking error**: your hook exits with any other code, or fails in some other way, such as failing to start or printing invalid JSON. The action proceeds unless the hook is one [whose failure blocks the action](#block-the-action-when-a-hook-fails), such as a hook with its `onFailure` field set to `"block"`."
- Exit 1 specifically: "Exit code 1 without valid JSON output is a non-blocking error unless the hook is one [whose failure blocks the action](#block-the-action-when-a-hook-fails). To enforce a policy, use `exit 2`."
- Prompt outcome: the prompt goes through. The UserPromptSubmit section says a timed-out hook is "canceled and its output, including any `additionalContext`, is discarded. The prompt still reaches Claude without that context." Exit 1 is a non-blocking error, so the same applies unless `onFailure: "block"` is set. The docs do not state this for exit 1 in the UserPromptSubmit section specifically.
- Stderr display: the docs say "Claude never sees stderr from a hook that exits 0." The per-event table has "Shows stderr to user only" entries for some events, but I could not confirm the UserPromptSubmit row, because that part of the table was not in the text I could read.

## `systemMessage` with `hookSpecificOutput.additionalContext`

Not confirmed for UserPromptSubmit.

- Definition, from the JSON output table: "`systemMessage` | none | Warning message shown to the user. In [Agent SDK](...) and [`--output-format stream-json`](...) output, it can arrive as an [`SDKInformationalMessage`](...)"
- General rule: "To surface a message to the user on any platform, return [`systemMessage`](#json-output) in JSON output. Some events discard it or deliver it elsewhere, and each [event's section](#hook-events) says so."
- The UserPromptSubmit section does not mention `systemMessage`. Other events' sections say it is discarded: InstructionsLoaded and MessageDisplay discard it, and Setup discards it on every exit code. I could not find a statement for UserPromptSubmit.
- Combining the two fields: the docs do not address whether `systemMessage` and `hookSpecificOutput.additionalContext` can be returned together on UserPromptSubmit with exit 0. The JSON format description says `hookSpecificOutput` is "a nested object for events that need richer control," but it does not say whether `systemMessage` is accepted alongside it for this event.

To check both points, test a small hook and look at the output in your build, or ask in `/feedback`.

Sources:
- https://code.claude.com/docs/en/hooks
