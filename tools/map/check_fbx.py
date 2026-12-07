# -*- coding: utf-8 -*-
"""校验导出的 FBX 结构（不依赖 Unity）。

二进制 FBX 里节点名是明文，可以做结构性检查：
  - 文件头是否为 Kaydara FBX Binary
  - 是否含 Geometry（网格）、Model（对象）、Material（材质）
  - 是否含 LayerElementUV（UV，贴图必需）

用法：python tools/map/check_fbx.py
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAMP = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'campaign')

MAGIC = b'Kaydara FBX Binary'


def count_token(blob, token):
    return blob.count(token.encode('ascii'))


def main():
    if not os.path.isdir(CAMP):
        print('没有 campaign 目录')
        return 1
    files = sorted(f for f in os.listdir(CAMP) if f.lower().endswith('.fbx'))
    if not files:
        print('没有 FBX 文件')
        return 1

    errors = []
    print('%-28s %8s %4s %4s %4s %4s' % ('文件', '大小', '网格', '对象', '材质', 'UV'))
    for name in files:
        path = os.path.join(CAMP, name)
        with open(path, 'rb') as f:
            blob = f.read()
        if not blob.startswith(MAGIC):
            errors.append('%s 不是二进制 FBX' % name)
            continue
        geo = count_token(blob, 'Geometry')
        model = count_token(blob, 'Model')
        mat = count_token(blob, 'Material')
        uv = count_token(blob, 'LayerElementUV')
        print('%-28s %7.1fK %4d %4d %4d %4d'
              % (name, len(blob) / 1024, geo, model, mat, uv))

        if geo < 1:
            errors.append('%s 没有网格数据' % name)
        if name.startswith('terrain'):
            if uv < 1:
                errors.append('%s 缺少 UV，贴图会错' % name)
        if name.startswith('settle_'):
            if mat < 2:
                errors.append('%s 材质少于 2 种（应有石/瓦/木/窗）' % name)
            if uv < 1:
                errors.append('%s 缺少 UV' % name)

    print()
    if errors:
        print('错误 %d 条：' % len(errors))
        for e in errors:
            print('  ✗', e)
        return 1
    print('错误 0 条')
    return 0


if __name__ == '__main__':
    sys.exit(main())
