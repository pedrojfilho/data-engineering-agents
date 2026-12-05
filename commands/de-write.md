---
description: Turn notes, an investigation, a diff or validation results into a ticket comment, PR description, deployment notice, report, status update or reply to another team, in English, Portuguese from Portugal or Portuguese from Brazil.
argument-hint: "[ticket | pr | notice | report | status | reply] [en | pt-pt | pt-br] [notes or file]"
---

# Write technical text

Request: $ARGUMENTS (if empty, ask what needs to be written, for whom and in which language).

## Steps

1. **Identify** the type of text, the audience (engineers, managers, another team, business users), the channel (ticket, PR, email, chat) and the language. If the language is not given, use the language of the request; for Portuguese, ask whether Portugal or Brazil when it is not clear.

2. **Gather the facts** from:
   - the notes in the request and any file it mentions;
   - the investigation or validation done earlier in the conversation;
   - for a PR description: `git log` and `git diff --stat` of the branch against the main branch;
   - `DATA_PLATFORM.md`, if it exists, for team and environment names.

3. **Delegate** to the `tech-writer` agent with the facts, the type, the audience and the language.

4. **Present**:

```
<the text, ready to paste>

To fill: <placeholders left in the text, if any>

Short version for chat: <optional>
```

Never send, post or publish the text; the user does it. Do not invent dates, run ids, links or results: missing facts stay as placeholders.
