# When one AI agent deletes a decision, what should the other agent see?

December 24, 2026 · MMW engineering note · [Русский](memory-freshness.ru.md)

A developer raised a useful question in [a Codex discussion](https://github.com/openai/codex/discussions/70339#discussioncomment-20698649): one assistant reads a memory record, a second assistant deletes it, and the first stays in the same conversation. What happens when it needs that record again?

There are two separate things to measure. A fresh query to the memory service should not return the deleted record. But the model may still have the original text in its conversation. A server cannot remove that already-delivered text from the client.

## A reproducible check

Use an isolated test project with invented data and two authorized MCP clients. Do not use customer records or secrets for this exercise.

1. In client A, save a new test note with a unique marker, a fictional decision, its reason and a source identifier. Record the ID returned by the tool.
2. In client B, look up only the marker. Verify the record ID and source against A's response, not just the wording of the answer.
3. In A, remove **only that test record** by its ID. Leave B's conversation open.
4. Ask B to perform a new memory search for the marker. Inspect the new tool response rather than asking whether it remembers the note.
5. The expected storage result is that the deleted record is not returned. If B repeats the old text from its conversation, record that as a separate client-behavior failure. In a separate run, update a fictional decision and check which revision a fresh search returns.

Use the [forget reference](https://docs.mmwhub.tech/reference/forget/) and [source and freshness guide](https://docs.mmwhub.tech/memory/source-and-freshness/). If the client exposes an exact record read, include it in the check. Source and revision information helps distinguish records; it does not prove that the content is true.

## What we verified

On December 24 we ran the deletion and re-query sequence with two authenticated MCP SDK sessions kept open against an isolated copy of the running MMW server. B's fresh search and exact read no longer returned the deleted record; the revision check returned the newest revision on a fresh search.

After an additional readback consistency fix, all 37 transport assertions passed. The production release passed health checks and an authenticated read-only check after deployment. These are server and transport results, not a demonstration of how a language model behaves in the same chat.

We have not yet demonstrated that real Codex or Claude Code will independently re-query before answering in that same conversation. A meaningful client-level test must inspect whether the model actually calls the memory tool again, and what it does with a missing or changed record.

## Try the same setup

- [Codex: carry a decision into another coding session](https://github.com/msingatullin/mmw-mcp/blob/main/examples/codex-memory.en.md)
- [Claude Code: hand off a decision without copying the conversation](https://github.com/msingatullin/mmw-mcp/blob/main/examples/claude-code-memory.en.md)
- [MMW Quickstart](https://docs.mmwhub.tech/start/quickstart/)

This note was prepared with AI assistance, checked against the public product documentation and recorded test results. It describes a specific test and its limits, not a benchmark or a guarantee of model behavior.
