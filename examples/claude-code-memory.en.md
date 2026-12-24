# Claude Code memory across sessions: keep a handoff without copying the chat

A bug fix can leave behind more useful knowledge than code: why one approach failed, which test still needs writing, and which environment the investigation covered. A fresh coding session may know none of that.

A `CLAUDE.md` file or a repository decision log is often sufficient when everyone works in the same repository. But if you use several assistants or work across projects, a shared MCP memory store can be a useful complement. In this example we make an explicit handoff from Claude Code to a new session and optionally to Codex or a teammate using MMW.

The example is intentionally small. We will not upload history or ask the assistant to change a real project.

## 1. Create a test connection to Claude Code

You need a working `claude` CLI and an [MMW account](https://app.mmwhub.tech/signup). Verify your email, select a test project and issue a key for that project. The [Quickstart](https://docs.mmwhub.tech/start/quickstart/) explains trial access and current limits.

Use a new empty directory you control or a scratch project with no existing MCP configuration. If this is an established repository, merge the new server entry into your existing `.mcp.json` instead of overwriting it. Do not add a duplicate if an MMW connection for the intended project already exists.

Save this example as `.mcp.json` in that directory:

```json
{
  "mcpServers": {
    "mmw_demo": {
      "type": "http",
      "url": "https://mcp.mmwhub.tech/mcp",
      "headers": {
        "Authorization": "Bearer ${MMW_API_KEY}"
      }
    }
  }
}
```

The placeholder stays literal in the file. Claude Code supports environment-variable substitution in MCP configuration headers ([official documentation](https://code.claude.com/docs/en/mcp#environment-variable-expansion-in-mcp-json)). Check the endpoint before approving a project MCP server. Do not copy unrelated provider credentials into this variable.

Run from Bash in that directory:

```bash
read -rsp 'MMW API key: ' MMW_API_KEY
printf '\n'
export MMW_API_KEY

claude mcp list
claude
```

Inside Claude Code, inspect `/mcp` and look for the connected `mmw_demo` server. Approve only the intended project server when your client requests it. Confirm the MMW `remember` and `search` tools are available. This is the direct HTTP connection, so there is no Python or local-agent installation. If your version or settings do not support this configuration, follow the current [MMW Claude Code setup guide](https://docs.mmwhub.tech/clients/claude-code/) rather than disabling authorization.

## 2. Save an actual handoff-shaped note

A handoff is more useful if it says what happened and why. Here is a fictional example about a parser regression:

- Observed: the sample parser drops trailing empty CSV columns.
- Rejected approach: trimming the final delimiter loses a field in the test fixture.
- Next step: add a regression test for trailing empty columns.
- Source: a label for this invented exercise, not a real repository or commit.

Choose a new marker for every run. Ask Claude Code:

```text
Save exactly one fictional handoff note using MMW remember.
Marker: MMWHANDOFF9X26.
Observed: the sample parser drops trailing empty CSV columns.
Rejected approach: trimming the final delimiter loses a field in the sample fixture.
Next step: add a regression test for trailing empty columns.
workspace: default
source_id: tutorial:handoff:MMWHANDOFF9X26
fact_key: tutorial-parser-MMWHANDOFF9X26
Return the saved record ID and source_id. Do not edit any files or upload chat history.
```

An MCP implementation can send the equivalent `remember` arguments:

```json
{
  "content": "MMWHANDOFF9X26. Observed: the sample parser drops trailing empty CSV columns. Rejected approach: trimming the final delimiter loses a field in the sample fixture. Next step: add a regression test for trailing empty columns.",
  "workspace": "default",
  "source_id": "tutorial:handoff:MMWHANDOFF9X26",
  "fact_key": "tutorial-parser-MMWHANDOFF9X26"
}
```

These are tool arguments, not standalone HTTP requests. Check the actual response. Copy the generated ID into your own test log. New records are `unverified`; the MMW server stores what was supplied but does not check the fictional observations against code.

## 3. Retrieve it in a new session

Exit Claude Code and launch a fresh session in the same demo directory while the key is still in the terminal environment. Do not resume the old conversation. Send only:

```text
Use the MMW search tool with query MMWHANDOFF9X26 and workspace default.
Return the original record text, ID, source_id and status.
If unavailable, say so. No writes or file changes.
```

Verify that the retrieved record ID, source label and exact marker match the save. Read the actual reason in the text, not just the next step. If the result is stale, conflicting or missing, stop and review the source rather than letting the agent blindly continue the work.

Want to switch agents? Connect Codex to the same MMW project with its own local credential configuration, using [the direct MCP guide](https://docs.mmwhub.tech/clients/codex/), and repeat the retrieval prompt in a new session. The matching record proves shared storage and retrieval. It does not guarantee that Claude Code and Codex will interpret the rejected approach the same way, enforce it as a rule or invoke the tool automatically.

## 4. If the handoff belongs to a team

There is a difference between two clients belonging to one person and two people working on a project.

| Personal use | Team use |
|---|---|
| One account, separate authorized clients | An active MMW organization and project access for both members |
| Credentials configured locally for your own clients | Each member issues their own key for the organization/project |
| Project and workspace distinguish unrelated work | Organization membership and record visibility decide who receives the note |
| Delete your own fictional test note after use | Agree who owns the handoff and review access before offboarding |

For organizations, use [Invitations and member keys](https://docs.mmwhub.tech/organizations/invitations-and-keys/) and [Record visibility](https://docs.mmwhub.tech/organizations/visibility/) to set up the demo. After saving, check the note's actual visibility in the account. A record labeled `scope=shared` does not automatically become visible to everyone. Once you have confirmed appropriate project visibility, the second authorized member can run the exact marker search. If they cannot access it, verify roles/project/visibility instead of sharing the original member's secret or broadening access just to pass the test.

## 5. Keep the workflow small

The note above contains only a few facts. That is deliberate. Do not copy an entire large transcript when all the next developer needs is a failed attempt, a reason and a next step. The regular `search` tool matches terms in saved records; a small exact marker works better for a connection test than a broad paraphrase. [Source and freshness](https://docs.mmwhub.tech/memory/source-and-freshness/) describes how to track source metadata and recognize records requiring review.

Optional local history upload is a separate feature. No session-history upload is needed in this tutorial. Do not assume that history you never uploaded is searchable or that facts have automatically been extracted. For supported local clients that feature requires explicit consent; see [Session history](https://docs.mmwhub.tech/agent/session-history/). Eligible new memory records may be organized using an external model subject to service terms and privacy controls, and authorized results returned to a connected assistant are processed under that client's terms. See [Security](https://docs.mmwhub.tech/account/security/).

After testing, remove just the generated fictional record by its ID from the account. You may instead use `forget` with that exact `memory_id` and `workspace`; don't use source-wide deletion. If the demo key will not be reused, revoke it. Exit Claude Code and run `unset MMW_API_KEY`. Keep your unrelated MCP configuration intact.

[Start with MMW](https://docs.mmwhub.tech/start/quickstart/) · [Public MCP client kit](https://github.com/msingatullin/mmw-mcp) · [remember and search reference](https://docs.mmwhub.tech/reference/remember/)

*This MMW tutorial was drafted with AI against current public references. All example records are fictional. The listed checks are expected results, not claimed execution logs.*
