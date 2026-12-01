---
name: elicit
description: Turn a real engineering decision into a short picker with a recommendation.
disable-model-invocation: true
---

# Elicit a decision

Use the decision in `$ARGUMENTS`, or the unresolved decision in the current conversation if no argument was supplied.

1. Check whether the project rules or an earlier decision already settle it. If they do, say what applies and continue within the existing scope.
2. If the choice is real, give 2 to 4 viable options. Put the recommended option first and say why. For each option, explain what changes and one tradeoff that matters. Skip cosmetic variants.
3. Use Claude Code’s native question tool if it is available and allowed. Otherwise, present the same options as a short A/B/C list. Batch independent questions rather than asking them one by one.
4. Keep working on anything that does not depend on the answer. Do not guess the answer or proceed with the dependent step if the picker is unanswered. On timeout, show the same choices once in text.
5. After the answer, state the selected option and the next step. A preference does not grant new permissions or replace required approval.

This skill only shapes decisions. It requires no MCP server, token, hook, or network access.
