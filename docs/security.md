# Security and permissions

## Lethal trifecta audit

An agent is exposed when it has all three at once: private data, untrusted
content, and a way to send data out (Simon Willison's "lethal trifecta").

| Leg | Tender Scout today | Decision |
|---|---|---|
| Private data | The company profile: strengths, gaps, missing certifications, price range. A competitor would like to see it. | Present |
| Untrusted content | Tender notices are written by thousands of buyers and could contain text aimed at the model. | Present |
| A way to send data out | None. All MCP tools are read-only searches of TED. No email, webhook, file upload or free-form URL fetch. | **Removed by design** |

Because the outbound leg is missing, a prompt injection hidden in a notice
can at worst skew one bid/no-bid verdict, which a person reviews anyway. It
cannot leak the profile.

Rule for the roadmap: any feature that adds an outbound channel (emailing
briefs to the bid team, posting to Slack, fetching URLs found in notices)
must first remove another leg, for example by running that step in a
separate agent that never sees the profile, or by sending only fixed
templates filled from validated fields.

## Permissions model

| Capability | Who can use it | Enforced by |
|---|---|---|
| Search and read TED notices | Any agent with the MCP server | Read-only tools, input validation in code |
| Read the company profile | The qualifier step only | Passed as a file to that step, never exposed as a tool |
| Change the profile | A person on the bid team | Not an agent capability at all |
| Decide to bid | A person | The agent outputs a recommendation, never a submission |

## Guardrails live in code, not in the prompt

- Tool inputs are validated against strict patterns before they reach TED,
  so the model cannot inject query syntax (`tests/test_ted.py`).
- Tool output is bounded (50 notices, 1,500-character descriptions).
- The skill tells the model that notice text is data, but that instruction is
  a second line of defence. The first line is that no tool can do harm.
