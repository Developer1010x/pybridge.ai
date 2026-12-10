# PyBridge: design

## Message path

```mermaid
flowchart TD
    P[phone] --> C[channel: email, Telegram, WhatsApp, iMessage]
    R[local REPL] --> G
    C --> A{sender allowed?}
    A -->|yes| G{rate limit and injection check}
    G --> D{recognised command?}
    D -->|yes| PL[plugin or shell]
    D -->|no| E[engine: fallback chain of models]
    PL --> O[reply on the same channel]
    E --> O
```

## Parts

| Path | Responsibility |
|---|---|
| `pybridge/main.py` | configuration, command router, email and Telegram loops |
| `pybridge/channels/` | WhatsApp, iMessage and REPL |
| `pybridge/whatsapp_bridge/` | Node.js bridge to WhatsApp Web, with its own sender check |
| `pybridge/engine/` | sessions, providers, retries and the Claude Agent SDK |
| `pybridge/plugins/` | the command plugins |
| `pybridge/security.py` | sender checks, rate limit and phrase filter |
| `control-panel/` | web panel, a separate process |

## Decisions and trade-offs

- The standard library for the core: little to install, more code to maintain.
- The sender allowlist is the security boundary, so `run <cmd>` is unrestricted.
- Phrase-based injection filtering is cheap and easy to get around; it is not a boundary.
- With the Claude Agent SDK, the model runs tools without asking
  (`permission_mode="bypassPermissions"`).
- Scheduled and log-watch alerts are delivered by email only.
