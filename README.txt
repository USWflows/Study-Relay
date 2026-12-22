Study Relay 2.0 — new standalone implementation. Python 3.9+; modern Chrome. No dependencies.
Linux: sh start.sh
Windows: py server.py
Open http://127.0.0.1:8765/ in Chrome. For extension, chrome://extensions > Developer mode > Load unpacked > extension folder.
Import JSON arrays such as [{"question":"2+2?","choices":["3","4"],"answer":1}]. Answer indexes start at zero. Statistics persist in practice.sqlite3. This is a local practice tool, not a live Blooket integration. Server binds only to loopback. Chrome is the client, not a separate hosted server.
