# -*- coding: utf-8 -*-
"""生成托斯卡纳道路遭遇表（1450）。

产出 docs/大地图/toscana/data/encounters.json。
设计取向对标骑马与砍杀：按地形与危险度抽事件，事件带可选处理方式。
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', '大地图', 'toscana', 'data')

TERRAINS = ('plain', 'hill', 'mountain', 'coast', 'marsh', 'sea')
DANGERS = (1, 2, 3)

# 每行进一天的遭遇概率基准
CHANCE_PER_DAY = {
    'plain': 0.10, 'hill': 0.16, 'mountain': 0.24,
    'coast': 0.12, 'marsh': 0.18, 'sea': 0.14,
}

# kind: neutral / trade / clergy / authority / hostile / beast / scene
# options: talk 交谈 / help 帮忙 / trade 交易 / pay 付钱 / fight 战斗 / flee 逃跑
ENCOUNTERS = [
    dict(id='peasant_cart', name_zh='农夫的牛车', kind='neutral', weight=30, party=(1, 2),
         terrains=('plain', 'hill'), danger_min=1, danger_max=3,
         options=('talk', 'help'), note='可打听路况与集市消息，也可能搭一段车'),
    dict(id='shepherd', name_zh='牧羊人', kind='neutral', weight=20, party=(1, 1),
         terrains=('hill', 'mountain'), danger_min=1, danger_max=3,
         options=('talk', 'help'), note='知道山路与水源，愿意换点盐或面包'),
    dict(id='pig_driver', name_zh='赶猪人', kind='neutral', weight=12, party=(1, 2),
         terrains=('plain', 'hill'), danger_min=1, danger_max=3,
         options=('talk', 'trade'), note='秋天赶猪去城里，身上有腌肉'),
    dict(id='merchant_caravan', name_zh='商队', kind='trade', weight=15, party=(3, 8),
         terrains=('plain', 'hill', 'coast'), danger_min=1, danger_max=3,
         options=('trade', 'talk'), note='有布匹、盐、铁器；会雇护卫'),
    dict(id='pilgrims', name_zh='朝圣者', kind='neutral', weight=12, party=(2, 6),
         terrains=('plain', 'hill', 'coast'), danger_min=1, danger_max=2,
         options=('talk', 'help'), note='往罗马去，身无长物，但愿意祈祷与讲见闻'),
    dict(id='mendicant_friar', name_zh='托钵修士', kind='clergy', weight=10, party=(1, 1),
         terrains=('plain', 'hill', 'mountain', 'coast', 'marsh'), danger_min=1, danger_max=3,
         options=('talk', 'help'), note='化缘、听告解；对玩家名声有影响'),
    dict(id='tax_collector', name_zh='税吏', kind='authority', weight=8, party=(2, 4),
         terrains=('plain', 'hill'), danger_min=1, danger_max=2,
         options=('talk', 'pay'), note='查货、收过路钱；付钱可免麻烦'),
    dict(id='town_militia', name_zh='城镇民兵', kind='authority', weight=8, party=(3, 6),
         terrains=('plain', 'hill'), danger_min=1, danger_max=2,
         options=('talk', 'flee'), note='盘问身份；带着赃物或通缉令会有麻烦'),
    dict(id='courier', name_zh='信使', kind='authority', weight=6, party=(1, 1),
         terrains=('plain', 'hill', 'mountain', 'coast'), danger_min=1, danger_max=3,
         options=('talk',), note='骑快马，不愿多停；可能带来远处的消息'),
    dict(id='hunter', name_zh='猎人', kind='neutral', weight=10, party=(1, 2),
         terrains=('hill', 'mountain'), danger_min=1, danger_max=3,
         options=('talk', 'trade'), note='卖野味与皮子；熟悉林子'),
    dict(id='miller', name_zh='磨坊主', kind='neutral', weight=6, party=(1, 1),
         terrains=('plain',), danger_min=1, danger_max=2,
         options=('talk', 'trade'), note='知道谁家有余粮，也放贷'),
    dict(id='ferryman', name_zh='摆渡人', kind='neutral', weight=5, party=(1, 1),
         terrains=('coast', 'marsh'), danger_min=1, danger_max=3,
         options=('talk', 'pay'), note='渡河要钱；水大时会停摆'),
    dict(id='fishermen', name_zh='渔夫', kind='neutral', weight=10, party=(2, 4),
         terrains=('coast',), danger_min=1, danger_max=3,
         options=('talk', 'trade'), note='卖鲜鱼与盐；清晨最可能遇到'),
    dict(id='broken_cart', name_zh='翻倒的货车', kind='scene', weight=4, party=(0, 0),
         terrains=('plain', 'hill'), danger_min=1, danger_max=3,
         options=('help', 'flee'), note='可能有人受伤，也可能是诱饵'),
    dict(id='bandits', name_zh='劫匪', kind='hostile', weight=12, party=(2, 6),
         terrains=('hill', 'mountain'), danger_min=2, danger_max=3,
         options=('fight', 'pay', 'flee'), note='要买路钱；人少时会退'),
    dict(id='deserters', name_zh='逃兵', kind='hostile', weight=8, party=(2, 5),
         terrains=('plain', 'hill', 'mountain'), danger_min=2, danger_max=3,
         options=('fight', 'flee', 'talk'), note='打过仗、饿着肚子；可能只是讨吃的'),
    dict(id='mercenaries', name_zh='雇佣兵', kind='hostile', weight=6, party=(4, 10),
         terrains=('plain', 'hill'), danger_min=2, danger_max=3,
         options=('pay', 'flee', 'talk'), note='成群结队，收钱放行；打不过'),
    dict(id='wolves', name_zh='野狗与狼', kind='beast', weight=6, party=(1, 3),
         terrains=('mountain',), danger_min=2, danger_max=3,
         options=('fight', 'flee'), note='夜里更可能出现；伤羊也伤人'),
    dict(id='sea_patrol', name_zh='沿海巡逻船', kind='authority', weight=8, party=(1, 1),
         terrains=('sea',), danger_min=1, danger_max=3,
         options=('talk', 'pay', 'flee'), note='查船与货；也可当护航'),
    dict(id='pirates', name_zh='海盗', kind='hostile', weight=6, party=(1, 1),
         terrains=('sea',), danger_min=2, danger_max=3,
         options=('fight', 'flee', 'pay'), note='地中海的日常风险'),
]


def build():
    tables = []
    for terrain in TERRAINS:
        for danger in DANGERS:
            entries = []
            for e in ENCOUNTERS:
                if terrain not in e['terrains']:
                    continue
                if not (e['danger_min'] <= danger <= e['danger_max']):
                    continue
                entries.append(dict(
                    id=e['id'], name_zh=e['name_zh'], kind=e['kind'],
                    weight=e['weight'],
                    party_min=e['party'][0], party_max=e['party'][1],
                    options=list(e['options']), note=e['note'],
                ))
            tables.append(dict(
                id='enc_%s_%d' % (terrain, danger),
                terrain=terrain, danger=danger,
                chance_per_day=round(CHANCE_PER_DAY[terrain] * (0.6 + 0.2 * danger), 3),
                entries=entries,
            ))
    doc = dict(
        schema_version='encounter-1',
        scope='tosca_1450',
        note='遭遇是玩法设定，不是史料；权重只表示相对频率。',
        total_weight_note='同一表内按 weight 归一化抽取。',
        tables=tables,
    )
    os.makedirs(OUT, exist_ok=True)
    with io.open(os.path.join(OUT, 'encounters.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print('遭遇表 %d 张，事件类型 %d 种' % (len(tables), len(ENCOUNTERS)))


if __name__ == '__main__':
    build()
