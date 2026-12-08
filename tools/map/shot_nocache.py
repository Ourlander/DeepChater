# -*- coding: utf-8 -*-
"""带 no-cache 的本地服务 + 截图（避免 SimpleHTTPRequestHandler 返回 304 导致看不到新文件）。"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(r'F:\文艺复兴游戏开发')
OUT = Path(r'F:\dsh-acl-recovery')
URL = '/docs/大地图/审查器/codex-map3d/index.html'


class NoCache(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def send_head(self):
        # 去掉 If-Modified-Since，强制 200
        if 'If-Modified-Since' in self.headers:
            del self.headers['If-Modified-Since']
        return super().send_head()

    def log_message(self, *args):
        pass


VIEWS = [
    ('k_paris18', 2.35, 48.85, 18),
    ('k_paris35', 2.35, 48.85, 35),
    ('k_france60', 2.35, 48.85, 60),
]


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(NoCache, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            headless=True, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = b.new_page(viewport={'width': 1280, 'height': 800})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        for name, lon, lat, dist in VIEWS:
            pg.goto(f'{base}{URL}?at={lon},{lat}&dist={dist}&revealall=1',
                    wait_until='load', timeout=120000)
            pg.wait_for_function('window.mapReview && window.mapReview.state().frames>10', timeout=120000)
            pg.evaluate("()=>{const f=document.getElementById('fog');if(f&&f.checked)f.click();}")
            pg.wait_for_timeout(2000)
            pg.screenshot(path=str(OUT / f'{name}.png'))
            print('saved', name)
        print('errors', errs[:3])
        b.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
