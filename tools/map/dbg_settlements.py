# -*- coding: utf-8 -*-
"""极简:本地服务(只加 no-store) + 一张截图 + 打印聚落状态。"""
import sys
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(r'F:\文艺复兴游戏开发')
OUT = Path(r'F:\dsh-acl-recovery')


class NC(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass


def main():
    srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(NC, directory=str(ROOT)))
    Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{srv.server_port}'
    stamp = int(time.time())
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            headless=True, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = b.new_page(viewport={'width': 1280, 'height': 800})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        url = (f'{base}/docs/大地图/审查器/codex-map3d/index.html'
               f'?at=2.35,48.85&dist=18&revealall=1&t={stamp}')
        pg.goto(url, wait_until='load', timeout=120000)
        pg.wait_for_function('window.mapReview && window.mapReview.state().frames>10', timeout=120000)
        pg.evaluate("()=>{const f=document.getElementById('fog');if(f&&f.checked)f.click();}")
        pg.wait_for_timeout(1500)
        print('revealAll =', pg.evaluate('window.__revealAll'))
        print('stl =', pg.evaluate('window.__stl ? window.__stl.state() : null'))
        print('errs', errs[:3])
        pg.screenshot(path=str(OUT / 'dbg_paris18.png'))
        b.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
