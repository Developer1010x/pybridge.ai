# PyBridge: requirements

This document describes what the code does, including where it falls short.

## Purpose

To control your own computer from your phone by sending messages: run commands, take
screenshots and ask a language model.

## Users

The owner of the machine. Anyone the daemon accepts messages from has the owner's powers.

## Functional requirements

| ID | The program must | Where (under `pybridge/`) |
|---|---|---|
| F1 | receive messages by email, Telegram, WhatsApp, iMessage or a local prompt | `main.py`, `channels/` |
| F2 | route recognised commands to plugins and send other text to a model | `main.py`, `plugins/` |
| F3 | try the models in the fallback chain in turn | `engine/` |
| F4 | check senders against an allowlist | `security.py`, `whatsapp_bridge/server.js`, `channels/imessage.py` |
| F5 | limit the message rate and block listed injection phrases | `security.py` |
| F6 | offer a token-protected web panel for settings and contacts | `../control-panel/server.py` |
| F7 | run scheduled commands and watch log files | `plugins/scheduler.py`, `plugins/log_watcher.py` |

## Non-functional requirements

| ID | Requirement | State |
|---|---|---|
| N1 | Only allowed contacts can issue commands | Met for email and Telegram. **Not met** for WhatsApp or iMessage when the list is empty |
| N2 | The panel is reachable only from this machine by default | Met |
| N3 | The core needs only the standard library | Met; channels and some plugins have extras |
| N4 | Unit tests need no network | `tests/` |

## Environment

Python 3. WhatsApp also needs Node.js 18 or later; iMessage needs macOS.

## Out of scope

- Use by more than one person.
- Proving that an email really came from its `From` address.
