#!/usr/bin/env python3
"""Opens the page on this computer:   python3 app/start.py      (stop with Ctrl+C)"""
import functools, http.server, os, webbrowser
S = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.dirname(os.path.abspath(__file__))))
print('Troter is at http://127.0.0.1:8765'); webbrowser.open('http://127.0.0.1:8765')
try: S.serve_forever()
except KeyboardInterrupt: pass
