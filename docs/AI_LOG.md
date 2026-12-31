# AI usage log

The course asks us to state where we used AI. We add an entry for every step.
"Checked by us" is filled in by a team member, only after actually reading the result.

## 1 · 31 December 2026 · SRS

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a short SRS based on our requirements: R1–R10, edge cases and what is out of scope.
- **The AI did:** read our requirements and the Ex1 code and SRS, then wrote the first draft of `docs/SRS.md` and this log. No code was written.
- **Decisions suggested by the AI, for us to approve:** the details of the "Expected behaviour" column in section 5. Mainly: no silent switch to another engine when CUDA is missing, the server refuses to start on a bad file, and the page tries to reconnect by itself.
- **Checked by us:** Sarah approved the commit, with the change below. Nerya: not yet
- **Changed after our review:** the AI's draft stretched the scan into a 500×500×500 cube, which would change the shape of the head. Sarah rejected this, and it was removed from the SRS.
