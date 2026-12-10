#!/usr/bin/env python3
"""
Sender allowlists for the iMessage channel and the WhatsApp bridge.

An empty list must block everyone. The bridge test runs server.js with stub
Node modules, so it needs `node` but no WhatsApp, network or npm install.
"""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PYBRIDGE = Path(__file__).resolve().parent.parent / "pybridge"
sys.path.insert(0, str(PYBRIDGE))

from channels import imessage  # noqa: E402

OWNER = "15550001111"
STRANGER = "15559998888"


class IMessageAllowlistTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = Path(tmp.name) / "chat.db"
        conn = sqlite3.connect(db)
        conn.executescript(
            "CREATE TABLE handle (id TEXT);"
            "CREATE TABLE message (text TEXT, handle_id INTEGER, is_from_me INTEGER);"
        )
        for number in (OWNER, STRANGER):
            row = conn.execute("INSERT INTO handle VALUES (?)", ("+" + number,))
            conn.execute("INSERT INTO message VALUES ('run id', ?, 0)", (row.lastrowid,))
        conn.commit()
        conn.close()
        self.addCleanup(setattr, imessage, "DB_PATH", imessage.DB_PATH)
        imessage.DB_PATH = str(db)

    def handles(self, allowed):
        imessage._last_rowid = 0
        return [m["handle"] for m in imessage._get_new_messages(allowed)]

    def test_empty_list_blocks_everyone(self):
        self.assertEqual(self.handles([]), [])

    def test_only_listed_handle_passes(self):
        self.assertEqual(self.handles(["+" + OWNER]), ["+" + OWNER])


STUBS = {
    "express": """
const routes = {};
const app = { use() {}, post() {}, listen() {},
              get(path, fn) { routes[path] = fn; } };
module.exports = Object.assign(() => app, { json: () => null, routes });
""",
    "qrcode-terminal": "module.exports = {};",
    "whatsapp-web.js": """
const handlers = {};
class Client { on(e, fn) { handlers[e] = fn; } initialize() {} }
module.exports = { Client, LocalAuth: class {}, handlers };
""",
}

DRIVER = """
const web = require("whatsapp-web.js");
require("./server.js");
for (const n of process.argv.slice(2)) {
  web.handlers.message({ from: n + "@c.us", to: "me@c.us", fromMe: false, body: "run id" });
}
require("express").routes["/messages"]({}, {
  json: (queued) => console.log("RESULT " + JSON.stringify(queued.map((m) => m.from_number))),
});
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class WhatsAppBridgeAllowlistTest(unittest.TestCase):
    def accepted(self, allowed, env_number=None):
        with tempfile.TemporaryDirectory() as tmp:
            bridge = Path(tmp) / "whatsapp_bridge"
            bridge.mkdir()
            shutil.copy(PYBRIDGE / "whatsapp_bridge" / "server.js", bridge)
            (bridge / "driver.js").write_text(DRIVER)
            (Path(tmp) / "config.json").write_text(
                json.dumps({"whatsapp": {"allowed_numbers": allowed}})
            )
            for name, source in STUBS.items():
                module = bridge / "node_modules" / name
                module.mkdir(parents=True)
                (module / "index.js").write_text(source)
            env = {k: v for k, v in os.environ.items() if k != "WHATSAPP_NUMBER"}
            env["WHATSAPP_AUTH_DIR"] = str(Path(tmp) / "auth")
            if env_number:
                env["WHATSAPP_NUMBER"] = env_number
            out = subprocess.run(
                ["node", "driver.js", OWNER, STRANGER], cwd=bridge, env=env,
                capture_output=True, text=True, timeout=30, check=True,
            ).stdout
        line = next(l for l in out.splitlines() if l.startswith("RESULT "))
        return json.loads(line[len("RESULT "):])

    def test_empty_list_blocks_everyone(self):
        self.assertEqual(self.accepted([]), [])

    def test_only_listed_number_passes(self):
        self.assertEqual(self.accepted(["+1 555 000 1111"]), [OWNER])

    def test_environment_variable_sets_the_list(self):
        self.assertEqual(self.accepted([], env_number="+" + OWNER), [OWNER])


if __name__ == "__main__":
    unittest.main()
