"""Run a loopback-only web server: python -m dashboard."""
import argparse
import json
import logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from .service import ROOT, solve, benchmark

STATIC = Path(__file__).with_name('static')

class Handler(BaseHTTPRequestHandler):
    def _trusted(self):
        port = self.server.server_port
        hosts = {f'127.0.0.1:{port}',f'localhost:{port}'}
        return self.headers.get('Host') in hosts and self.headers.get('Origin') in ({None} | {'http://'+h for h in hosts})

    def send_bytes(self, status, data, mime):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def reply(self, status, value):
        self.send_bytes(status,json.dumps(value,allow_nan=False).encode(),'application/json; charset=utf-8')

    def do_GET(self):
        if not self._trusted():
            return self.reply(403,{'error':'Loopback host required.'})
        u = urlsplit(self.path)
        static = {'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css'),'/favicon.svg':('favicon.svg','image/svg+xml'),'/favicon.ico':('favicon.svg','image/svg+xml')}
        try:
            if u.path in static:
                filename, mime = static[u.path]
                return self.send_bytes(200,(STATIC/filename).read_bytes(),mime+'; charset=utf-8')
            if u.path == '/api/example':
                return self.reply(200,json.loads((ROOT/'examples/priority_trap.json').read_text()))
            if u.path == '/api/benchmark':
                return self.reply(200,benchmark(parse_qs(u.query).get('scope',['full'])[0]))
            self.reply(404,{'error':'Not found.'})
        except FileNotFoundError as exc:
            self.reply(404,{'error':str(exc)})
        except ValueError as exc:
            self.reply(400,{'error':str(exc)})
        except Exception:
            logging.exception('GET failed')
            self.reply(500,{'error':'Read failed. See terminal log.'})

    def do_POST(self):
        if not self._trusted():
            return self.reply(403,{'error':'Loopback host required.'})
        if self.path != '/api/solve':
            return self.reply(404,{'error':'Not found.'})
        try:
            size = int(self.headers.get('Content-Length','0'))
            if not 0 < size <= 200000 or self.headers.get_content_type() != 'application/json':
                raise ValueError('Expected JSON request of at most 200 KB.')
            raw = json.loads(self.rfile.read(size))
            if not isinstance(raw,dict) or set(raw) != {'project','solver','limit'}:
                raise ValueError('Invalid solve request.')
            self.reply(200,solve(raw['project'],raw['solver'],raw['limit']))
        except (ValueError,TypeError,KeyError) as exc:
            self.reply(400,{'error':str(exc)})
        except ModuleNotFoundError as exc:
            self.reply(503,{'error':f'Dependency missing: {exc}. No fallback executed.'})
        except Exception:
            logging.exception('Solve failed')
            self.reply(500,{'error':'Solve failed. See terminal log. No fallback executed.'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8765)
    args = parser.parse_args()
    with HTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'OptiSchedule: http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
