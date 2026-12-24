# Codex memory: carry a project decision from ChatGPT into a new coding session

**A practical MCP tutorial.** You can write a good plan in ChatGPT and then spend the first half of a Codex session explaining the same project again. The problem is not the plan itself. It is that the reason for a decision is often missing from the new session.

For a decision that belongs in the repository, keep an ADR (architecture decision record) or a short note in Git. For selected decisions you want to retrieve from different AI clients, you can also use a shared memory service. This guide uses MMW (Managed Memory Workspace) to save one fictional decision and retrieve it in a fresh Codex CLI session.

You will verify the actual stored record, not take the assistant's claim that it remembers something at face value.

## What you need

- A working Codex CLI and access to a ChatGPT account that supports the MMW app or a custom remote MCP connection.
- An [MMW account](https://app.mmwhub.tech/signup) with a test project. The current [Quickstart](https://docs.mmwhub.tech/start/quickstart/) describes the initial three-day trial without a payment card. Check the current limits in your account.
- An ordinary terminal running Bash for the commands below. For PowerShell, use the protected-input example in the [Codex connection guide](https://docs.mmwhub.tech/clients/codex/).

Use a test project and fictional text. Do not copy production logs, API keys or customer records into a demo.

## 1. Connect ChatGPT to the test project

Follow [the MMW ChatGPT connection guide](https://docs.mmwhub.tech/clients/chatgpt/). If the directory app is available on your account, select Connect and approve the intended project on MMW's authorization page. If it is unavailable but your account allows custom MCP connections, the guide also explains the OAuth route. You do not need a local agent for either method.

For a CLI-only workflow, the [Claude Code guide](https://docs.mmwhub.tech/clients/claude-code/) gives another way to connect a second client. Whichever client you choose, authorize the same MMW account and project.

## 2. Configure Codex without putting the secret in a file

In the MMW account, create a key for the same project. Close any running Codex session before adding a new server. If you already have MMW configured for that project, reuse it rather than creating duplicate server entries. Otherwise the Codex CLI accepts a remote MCP endpoint:

```bash
codex mcp add mmw_demo --url https://mcp.mmwhub.tech/mcp \
  --bearer-token-env-var MMW_API_KEY

read -rsp 'MMW API key: ' MMW_API_KEY
printf '\n'
export MMW_API_KEY

codex mcp list
codex
```

The configuration should reference the environment variable, not its value. This terminal session is temporary. For a permanent connection, use your client's supported protected credential mechanism. Never paste the value into a chat, a Git commit or a debugging message. The Codex process must inherit the environment variable.

Inside Codex, run `/mcp` to inspect the available tools. Look for an authorized MMW connection with `search` and `remember`. If authentication or the tool list fails, stop and resolve that before running the example. See the [official Codex MCP reference](https://learn.chatgpt.com/docs/extend/mcp).

## 3. Record one decision in ChatGPT

Suppose you agreed to keep the delimiter in a CSV import at a semicolon because a fictional accounting importer expects that format. Replace the sample marker below with a new one of your choice for each run. Include the same marker in all subsequent steps.

In the first client, with MMW enabled, send:

```text
Use the MMW remember tool to save only this fictional test record.
Marker: MMWCODEX7Q41.
Decision: the demo accounting CSV uses a semicolon delimiter.
Reason: the sample importer expects semicolon-separated fields.
workspace: default
source_id: tutorial:codex:MMWCODEX7Q41
fact_key: tutorial-csv-MMWCODEX7Q41
Return the stored record ID, source_id and status.
Do not change any files.
```

The marker is deliberately in the content. The server's search is word-based, so a long paraphrase of the decision need not rank the same record first. Save the returned ID. Do not invent it yourself. A newly stored record normally has the status `unverified`, because storage does not prove that the information is true.

## 4. Retrieve the decision in a fresh Codex session

In a new Codex session, with MMW connected, ask only:

```text
Use MMW search in workspace default for MMWCODEX7Q41.
Return the original text, record ID, source_id and status.
If there is no exact marker match, report that rather than guessing.
Do not edit files or save a new record.
```

Do not include the delimiter or reason in this second prompt. Otherwise the assistant could repeat the answer without accessing memory.

For anyone implementing the same check in an MCP client, these are the tool arguments for the search, not a standalone HTTP request:

```json
{
  "query": "MMWCODEX7Q41",
  "workspace": "default",
  "limit": 5
}
```

The check passes only if the retrieved text contains your decision and reason, and the returned ID and source label correspond to the saved test record. Inspect the tool call/result if your client makes it visible. A convincing reply from the model with no matching tool result is not sufficient.

| Observation | Interpretation |
|---|---|
| Matching record and IDs | Both authorized clients accessed the same stored record. |
| No matching record | Check region, account, project, workspace and permission. |
| Same wording but another ID | You may have matched a different note or saved a duplicate. |
| Conflict or stale status | Review the source and other versions before using the information. |

These are expected outcomes of the check, not a transcript of an execution of this tutorial. MMW's existing [shared-memory guide](https://docs.mmwhub.tech/guide/shared-memory/) describes the supported workflow. Matching IDs do not show that two models will make identical decisions or always consult memory without prompting.

## 5. Use it for your own projects

Start with a few decisions that you repeatedly have to explain: supported runtime, an API contract, why a migration was deferred, or where a handoff document lives. Keep each note focused. Save the source identifier or revision if you have one. A source label alone is not proof of the truth or freshness of a record.

For a solo workflow, use your personal test project and keep different projects separate. For team work, first configure an MMW organization with the relevant active membership and project visibility. Each person uses an individual credential, not a shared team key. The `scope` field labels a record for filtering; it is not an authorization rule. See [Workspaces and projects](https://docs.mmwhub.tech/memory/workspaces-and-projects/) and [Record visibility](https://docs.mmwhub.tech/organizations/visibility/). Organization features require separate setup; an initial personal trial does not automatically create an organization.

MMW only retrieves records the connection may access. It does not import your ChatGPT history automatically. Supported local Claude Code/Codex history upload is a separate, optional consent flow. Read [Security and data processing](https://docs.mmwhub.tech/account/security/) before putting real project material in memory: eligible new records may involve external model processing, and the connected assistant processes authorized results under its own terms.

When you finish, delete only the fictional note by its returned ID in the account. If using the `forget` tool, pass `memory_id` and the workspace; do not pass `source_id`, because that can delete every record associated with a source. Revoke the demo key if it is no longer needed. After exiting Codex, run `unset MMW_API_KEY` in the terminal.

[Try the MMW Quickstart](https://docs.mmwhub.tech/start/quickstart/) · [Public client kit](https://github.com/msingatullin/mmw-mcp) · [Full search contract](https://docs.mmwhub.tech/reference/search/)

*This MMW tutorial was drafted with AI using the public product and client references. The example uses fictional data and gives expected observations, not a benchmark.*
