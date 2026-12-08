# -*- coding: utf-8 -*-
"""截取"非托斯卡纳"地区的细节图：关迷雾、放大，检查行政区划/道路/河流/森林。"""
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(r'F:\文艺复兴游戏开发')
OUT = Path(r'F:\dsh-acl-recovery')
URL = '/docs/大地图/审查器/codex-map3d/index.html'

VIEWS = [
    ('d_italy400', 11.3, 43.0, 420),
    ('d_france400', 2.4, 47.5, 420),
    ('d_germany500', 10.5, 50.0, 520),
    ('d_lombardy150', 9.8, 45.4, 160),
]


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0),
                                 partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            headless=True, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        pg = b.new_page(viewport={'width': 1280, 'height': 800})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        for name, lon, lat, dist in VIEWS:
            pg.goto(f'{base}{URL}?at={lon},{lat}&dist={dist}', wait_until='load', timeout=90000)
            pg.wait_for_function('window.mapReview && window.mapReview.state().frames>10', timeout=90000)
            # 关迷雾、读抄本（让地图可见）
            pg.evaluate("()=>{const f=document.getElementById('fog');if(f&&f.checked)f.click();}")
            pg.click('#learn-map')
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(OUT / f'{name}.png'))
            print('saved', name)
        print('pageErrors', len(errors), errors[:2])
        b.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
