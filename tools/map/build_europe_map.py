# -*- coding: utf-8 -*-
"""
《新纪元》欧洲与地中海战略地图 —— 构建脚本

输入：tools/map/source 下的 Natural Earth 50m 地理数据（陆地、河流、湖泊）
输出：
  docs/大地图/data/map_meta.json
  docs/大地图/data/regions.json
  docs/大地图/data/polities.json
  docs/大地图/data/locations.json
  docs/大地图/data/roads.json
  docs/大地图/art/europe_1450_base.png
  docs/大地图/art/europe_1450_routes.png

设计原则：
  1. 底图（海岸线、河流、湖泊）来自真实地理数据，不是绘制的。
  2. 城市坐标是真实经纬度，不是虚构位置。
  3. 政治版图只作为数据与标注，不在图上画精确边界——1450 年的边界没有可靠的公开矢量数据，
     画出来就是编造。图上只标政治实体名与首都，边界以文字说明为准。
  4. 一切可重复执行：改数据重跑，不手改产物。

运行：python tools/map/build_europe_map.py
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'tools', 'map', 'source')
OUT = os.path.join(ROOT, 'docs', '大地图')
DATA = os.path.join(OUT, 'data')
ART = os.path.join(OUT, 'art')

FONT_ZH = r'C:\Windows\Fonts\msyh.ttc'
FONT_ZH_BOLD = r'C:\Windows\Fonts\msyhbd.ttc'

# ---------------------------------------------------------------- 地图范围与投影

BOUNDS = dict(west=-12.0, east=48.0, south=24.0, north=72.0)
LCC = dict(lat1=35.0, lat2=65.0, lat0=50.0, lon0=15.0)

WIDTH = 4096
HEIGHT = 2560
MARGIN = 40


def lcc_project(lon, lat):
    """球面 Lambert 共形圆锥投影。返回无量纲平面坐标。"""
    p1 = math.radians(LCC['lat1'])
    p2 = math.radians(LCC['lat2'])
    p0 = math.radians(LCC['lat0'])
    l0 = math.radians(LCC['lon0'])
    phi = math.radians(max(-89.0, min(89.0, lat)))
    lam = math.radians(lon)

    n = math.log(math.cos(p1) / math.cos(p2)) / math.log(
        math.tan(math.pi / 4 + p2 / 2) / math.tan(math.pi / 4 + p1 / 2))
    f = math.cos(p1) * math.tan(math.pi / 4 + p1 / 2) ** n / n
    rho = f / math.tan(math.pi / 4 + phi / 2) ** n
    rho0 = f / math.tan(math.pi / 4 + p0 / 2) ** n
    x = rho * math.sin(n * (lam - l0))
    y = rho0 - rho * math.cos(n * (lam - l0))
    return x, y


# 先算出投影后四个角的包围盒，用来把整个世界映射到画布
def _bounds_corners():
    pts = []
    for lon in (BOUNDS['west'], BOUNDS['east']):
        for lat in (BOUNDS['south'], BOUNDS['north']):
            pts.append(lcc_project(lon, lat))
    # 上下边中点也要算，圆锥投影的边界是弧
    for lon in (BOUNDS['west'], BOUNDS['east']):
        pts.append(lcc_project(lon, (BOUNDS['south'] + BOUNDS['north']) / 2))
    for lat in (BOUNDS['south'], BOUNDS['north']):
        pts.append(lcc_project((BOUNDS['west'] + BOUNDS['east']) / 2, lat))
    return pts


_pts = _bounds_corners()
XMIN = min(p[0] for p in _pts)
XMAX = max(p[0] for p in _pts)
YMIN = min(p[1] for p in _pts)
YMAX = max(p[1] for p in _pts)


class Projector:
    """把一个经纬度范围映射到指定画布。主图与放大图各用一个实例。"""

    def __init__(self, bounds, width, height, margin=40):
        self.bounds = bounds
        self.width = width
        self.height = height
        pts = []
        for lon in (bounds['west'], bounds['east']):
            for lat in (bounds['south'], bounds['north']):
                pts.append(lcc_project(lon, lat))
        for lon in (bounds['west'], bounds['east']):
            pts.append(lcc_project(lon, (bounds['south'] + bounds['north']) / 2))
        for lat in (bounds['south'], bounds['north']):
            pts.append(lcc_project((bounds['west'] + bounds['east']) / 2, lat))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.xmin, self.xmax = min(xs), max(xs)
        self.ymin, self.ymax = min(ys), max(ys)
        self.scale = min((width - 2 * margin) / (self.xmax - self.xmin),
                         (height - 2 * margin) / (self.ymax - self.ymin))
        self.offx = (width - (self.xmax - self.xmin) * self.scale) / 2
        self.offy = (height - (self.ymax - self.ymin) * self.scale) / 2

    def px(self, lon, lat):
        x, y = lcc_project(lon, lat)
        return (self.offx + (x - self.xmin) * self.scale,
                self.offy + (self.ymax - y) * self.scale)

    def norm(self, lon, lat):
        px, py = self.px(lon, lat)
        return px / self.width, py / self.height

    def inside(self, lon, lat, pad=0.0):
        b = self.bounds
        return (b['west'] - pad <= lon <= b['east'] + pad
                and b['south'] - pad <= lat <= b['north'] + pad)


MAIN = Projector(BOUNDS, WIDTH, HEIGHT)


def to_px(lon, lat):
    return MAIN.px(lon, lat)


def to_norm(lon, lat):
    """归一化到 0..1 的地图坐标，Unity 侧直接乘纹理尺寸即可。"""
    return MAIN.norm(lon, lat)


# 补连：数据检查发现这些地点原本没有任何道路（孤立点）。
# 一律追加在 LAND_CORRIDORS / SEA_ROUTES 之后生成，保证已有 road id 不变。
EXTRA_ROADS = [
    # 内陆补路
    ('loc_assisi', 'loc_perugia', 'land'),
    ('loc_trento', 'loc_verona', 'land'),
    ('loc_pavia', 'loc_milan', 'land'),
    ('loc_zurich', 'loc_milan', 'land'),
    ('loc_salzburg', 'loc_munich', 'land'),
    ('loc_nicosia', 'loc_famagusta', 'land'),
    ('loc_bakhchisaray', 'loc_kaffa', 'land'),
    ('loc_suceava', 'loc_lviv', 'land'),
    ('loc_targoviste', 'loc_buda', 'land'),
    # 岛屿与沿海
    ('loc_oslo', 'loc_bergen', 'land'),
    ('loc_bergen', 'loc_trondheim', 'sea'),
    ('loc_oslo', 'loc_copenhagen', 'sea'),
    ('loc_sassari', 'loc_cagliari', 'land'),
    ('loc_sassari', 'loc_genoa', 'sea'),
    ('loc_bastia', 'loc_ajaccio', 'land'),
    ('loc_bastia', 'loc_genoa', 'sea'),
    ('loc_malta', 'loc_palermo', 'sea'),
    ('loc_besancon', 'loc_basel', 'land'),
    ('loc_besancon', 'loc_dijon', 'land'),
    ('loc_luxembourg', 'loc_strasbourg', 'land'),
    ('loc_luxembourg', 'loc_bruges', 'land'),
]


def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ---------------------------------------------------------------- 区域

REGIONS = [
    ('reg_iberia', '伊比利亚', None),
    ('reg_france', '法兰西', None),
    ('reg_britain', '不列颠', None),
    ('reg_lowlands', '低地国家', None),
    ('reg_germany', '德意志与阿尔卑斯', None),
    ('reg_italy_n', '北意大利', None),
    ('reg_tuscany', '托斯卡纳', None),
    ('reg_italy_c', '中意大利', None),
    ('reg_italy_s', '南意大利与西西里', None),
    ('reg_balkan', '巴尔干与亚得里亚', None),
    ('reg_danube', '多瑙河中游', None),
    ('reg_baltic', '波罗的海与东欧', None),
    ('reg_russia', '罗斯', None),
    ('reg_anatolia', '安纳托利亚', None),
    ('reg_levant', '黎凡特', None),
    ('reg_egypt', '埃及', None),
    ('reg_maghreb', '马格里布', None),
    ('reg_scandinavia', '斯堪的纳维亚', None),
    ('reg_islands', '地中海岛屿', None),
]

# ---------------------------------------------------------------- 政治实体（1450）
# id, 中文名, 本地名, 首都 location id, 类型, 统治者, 可信度, 备注
POLITIES = [
    ('pol_france', '法兰西王国', 'Royaume de France', 'loc_paris', 'kingdom', '查理七世', '史料', ''),
    ('pol_burgundy', '勃艮第公国', 'Duché de Bourgogne', 'loc_dijon', 'duchy', '好人菲利普', '史料',
     '1450 年为独立强权；1477 年绝嗣后分裂给哈布斯堡与法国'),
    ('pol_england', '英格兰王国', 'Kingdom of England', 'loc_london', 'kingdom', '亨利六世', '史料',
     '1450 年仍在法国保有加来与部分领地'),
    ('pol_scotland', '苏格兰王国', 'Kingdom of Scotland', 'loc_edinburgh', 'kingdom', '詹姆斯二世', '史料', ''),
    ('pol_castile', '卡斯蒂利亚王国', 'Corona de Castilla', 'loc_toledo', 'kingdom', '胡安二世', '史料', ''),
    ('pol_aragon', '阿拉贡王冠', 'Corona d\'Aragó', 'loc_barcelona', 'crown', '阿方索五世', '史料',
     '与那不勒斯共主'),
    ('pol_naples', '那不勒斯王国', 'Regno di Napoli', 'loc_naples', 'kingdom', '阿方索五世', '史料', ''),
    ('pol_portugal', '葡萄牙王国', 'Reino de Portugal', 'loc_lisbon', 'kingdom', '阿方索五世', '史料', ''),
    ('pol_granada', '格拉纳达酋长国', 'Emirato de Granada', 'loc_granada', 'emirate', '穆罕默德九世', '待核', ''),
    ('pol_navarre', '纳瓦拉王国', 'Reino de Navarra', 'loc_pamplona', 'kingdom', '胡安二世', '待核', ''),
    ('pol_papal', '教宗国', 'Stato Pontificio', 'loc_rome', 'theocracy', '尼古拉五世', '史料', ''),
    ('pol_venice', '威尼斯共和国', 'Serenissima Repubblica', 'loc_venice', 'republic', '总督弗朗切斯科·福斯卡里', '史料',
     '海上领地包括干地亚、扎拉、拉古萨以外诸港'),
    ('pol_milan', '米兰公国', 'Ducato di Milano', 'loc_milan', 'duchy', '弗朗切斯科·斯福尔扎', '史料',
     '1450 年斯福尔扎夺取米兰'),
    ('pol_florence', '佛罗伦萨共和国', 'Repubblica Fiorentina', 'loc_florence', 'republic', '科西莫·德·美第奇主导', '史料', ''),
    ('pol_siena', '锡耶纳共和国', 'Repubblica di Siena', 'loc_siena', 'republic', '—', '史料', ''),
    ('pol_genoa', '热那亚共和国', 'Repubblica di Genova', 'loc_genoa', 'republic', '—', '待核', ''),
    ('pol_lucca', '卢卡共和国', 'Repubblica di Lucca', 'loc_lucca', 'republic', '—', '史料', ''),
    ('pol_mantua', '曼托瓦侯国', 'Marchesato di Mantova', 'loc_mantua', 'marquisate', '卢多维科三世·贡扎加', '待核', ''),
    ('pol_ferrara', '费拉拉公国', 'Ducato di Ferrara', 'loc_ferrara', 'duchy', '莱昂内洛·德斯特', '待核', ''),
    ('pol_urbino', '乌尔比诺公国', 'Ducato di Urbino', 'loc_urbino', 'duchy', '费德里科·达·蒙特费尔特罗', '待核', ''),
    ('pol_savoy', '萨伏依公国', 'Duché de Savoie', 'loc_geneva', 'duchy', '路易一世', '待核', '首都尚贝里'),
    ('pol_hre', '神圣罗马帝国', 'Heiliges Römisches Reich', 'loc_vienna', 'empire', '腓特烈三世', '史料',
     '高度碎片化，图上只标皇帝直辖与主要邦国'),
    ('pol_bohemia', '波希米亚王国', 'České království', 'loc_prague', 'kingdom', '拉迪斯劳斯五世（空位争议）', '待核', ''),
    ('pol_hungary', '匈牙利王国', 'Magyar Királyság', 'loc_buda', 'kingdom', '拉迪斯劳斯五世，匈雅提摄政', '史料', ''),
    ('pol_poland', '波兰王国', 'Królestwo Polskie', 'loc_krakow', 'kingdom', '卡齐米日四世', '史料', ''),
    ('pol_lithuania', '立陶宛大公国', 'Lietuvos Didžioji Kunigaikštystė', 'loc_vilnius', 'grand_duchy', '卡齐米日四世', '史料', ''),
    ('pol_teutonic', '条顿骑士团国', 'Ordensstaat', 'loc_gdansk', 'order', '—', '待核', '1454 年普鲁士起事'),
    ('pol_muscovy', '莫斯科大公国', 'Великое княжество Московское', 'loc_moscow', 'grand_duchy', '瓦西里二世', '史料', ''),
    ('pol_novgorod', '诺夫哥罗德共和国', 'Господин Великий Новгород', 'loc_novgorod', 'republic', '—', '史料', ''),
    ('pol_kalmar', '卡尔马联合', 'Kalmarunionen', 'loc_copenhagen', 'union', '克里斯蒂安一世', '待核', ''),
    ('pol_ottoman', '奥斯曼帝国', 'Devlet-i ʿAlīye-i ʿOsmānīye', 'loc_adrianople', 'empire', '穆拉德二世', '史料',
     '1451 年穆罕默德二世继位；1453 年攻陷君士坦丁堡'),
    ('pol_byzantium', '拜占庭帝国', 'Βασιλεία Ῥωμαίων', 'loc_constantinople', 'empire', '君士坦丁十一世', '史料',
     '1450 年尚存，1453 年灭亡'),
    ('pol_trebizond', '特拉比松帝国', 'Αυτοκρατορία της Τραπεζούντας', 'loc_trebizond', 'empire', '约翰四世', '待核', ''),
    ('pol_mamluk', '马穆鲁克苏丹国', 'سلطنة المماليك', 'loc_cairo', 'sultanate', '扎克马克', '待核', ''),
    ('pol_hafsid', '哈夫斯王朝', 'الدولة الحفصية', 'loc_tunis', 'sultanate', '—', '待核', ''),
    ('pol_marinid', '马林王朝', 'الدولة المرينية', 'loc_fez', 'sultanate', '—', '待核', ''),
    ('pol_tlemcen', '特莱姆森王国', 'Zayyanid', 'loc_tlemcen', 'kingdom', '—', '待核', ''),
    ('pol_cyprus', '塞浦路斯王国', 'Kingdom of Cyprus', 'loc_nicosia', 'kingdom', '约翰二世', '待核', ''),
    ('pol_rhodes', '罗德岛骑士团', 'Knights Hospitaller', 'loc_rhodes', 'order', '—', '待核', ''),
    ('pol_bosnia', '波斯尼亚王国', 'Bosansko Kraljevstvo', 'loc_jajce', 'kingdom', '斯捷潘·托马斯', '待核', ''),
    ('pol_serbia', '塞尔维亚专制国', 'Српска деспотовина', 'loc_smederevo', 'despotate', '久拉吉·布兰科维奇', '待核', ''),
    ('pol_albania', '阿尔巴尼亚联盟', 'Lidhja e Lezhës', 'loc_scutari', 'league', '斯坎德培', '待核', ''),
    ('pol_ragusa', '拉古萨共和国', 'Respublica Ragusina', 'loc_ragusa', 'republic', '—', '史料', ''),
    ('pol_wallachia', '瓦拉几亚', 'Țara Românească', 'loc_targoviste', 'principality', '—', '待核', ''),
    ('pol_moldavia', '摩尔达维亚', 'Moldova', 'loc_suceava', 'principality', '—', '待核', ''),
    ('pol_crimea', '克里米亚汗国', 'Qırım Hanlığı', 'loc_bakhchisaray', 'khanate', '哈吉·格来', '待核', ''),
]

# ---------------------------------------------------------------- 地点
# id, 中文, 本地名, lon, lat, 类型, 政体, 区域, 层级
# 层级：A=首版细节区，B=战略节点，C=背景节点
LOCATIONS = [
    # 伊比利亚
    ('loc_santiago', '圣地亚哥', 'Santiago de Compostela', -8.55, 42.88, 'city', 'pol_castile', 'reg_iberia', 'C'),
    ('loc_porto', '波尔图', 'Porto', -8.61, 41.15, 'city', 'pol_portugal', 'reg_iberia', 'B'),
    ('loc_lisbon', '里斯本', 'Lisboa', -9.14, 38.72, 'capital', 'pol_portugal', 'reg_iberia', 'B'),
    ('loc_evora', '埃武拉', 'Évora', -7.91, 38.57, 'town', 'pol_portugal', 'reg_iberia', 'C'),
    ('loc_seville', '塞维利亚', 'Sevilla', -5.98, 37.39, 'city', 'pol_castile', 'reg_iberia', 'B'),
    ('loc_cordoba', '科尔多瓦', 'Córdoba', -4.78, 37.88, 'city', 'pol_castile', 'reg_iberia', 'C'),
    ('loc_granada', '格拉纳达', 'Granada', -3.60, 37.18, 'capital', 'pol_granada', 'reg_iberia', 'B'),
    ('loc_malaga', '马拉加', 'Málaga', -4.42, 36.72, 'port', 'pol_granada', 'reg_iberia', 'C'),
    ('loc_valencia', '瓦伦西亚', 'València', -0.38, 39.47, 'city', 'pol_aragon', 'reg_iberia', 'B'),
    ('loc_barcelona', '巴塞罗那', 'Barcelona', 2.17, 41.39, 'capital', 'pol_aragon', 'reg_iberia', 'B'),
    ('loc_zaragoza', '萨拉戈萨', 'Zaragoza', -0.88, 41.65, 'city', 'pol_aragon', 'reg_iberia', 'C'),
    ('loc_toledo', '托莱多', 'Toledo', -4.03, 39.86, 'capital', 'pol_castile', 'reg_iberia', 'B'),
    ('loc_burgos', '布尔戈斯', 'Burgos', -3.70, 42.34, 'city', 'pol_castile', 'reg_iberia', 'C'),
    ('loc_valladolid', '巴利亚多利德', 'Valladolid', -4.72, 41.65, 'town', 'pol_castile', 'reg_iberia', 'C'),
    ('loc_pamplona', '潘普洛纳', 'Pamplona', -1.64, 42.81, 'capital', 'pol_navarre', 'reg_iberia', 'C'),
    # 法兰西
    ('loc_calais', '加来', 'Calais', 1.86, 50.95, 'port', 'pol_england', 'reg_france', 'C'),
    ('loc_rouen', '鲁昂', 'Rouen', 1.10, 49.44, 'city', 'pol_france', 'reg_france', 'B'),
    ('loc_caen', '卡昂', 'Caen', -0.37, 49.18, 'city', 'pol_france', 'reg_france', 'C'),
    ('loc_rennes', '雷恩', 'Rennes', -1.68, 48.11, 'city', 'pol_france', 'reg_france', 'C'),
    ('loc_nantes', '南特', 'Nantes', -1.55, 47.22, 'port', 'pol_france', 'reg_france', 'C'),
    ('loc_bordeaux', '波尔多', 'Bordeaux', -0.58, 44.84, 'city', 'pol_france', 'reg_france', 'B'),
    ('loc_toulouse', '图卢兹', 'Toulouse', 1.44, 43.60, 'city', 'pol_france', 'reg_france', 'B'),
    ('loc_montpellier', '蒙彼利埃', 'Montpellier', 3.88, 43.61, 'city', 'pol_france', 'reg_france', 'C'),
    ('loc_marseille', '马赛', 'Marseille', 5.37, 43.30, 'port', 'pol_france', 'reg_france', 'B'),
    ('loc_avignon', '阿维尼翁', 'Avignon', 4.81, 43.95, 'city', 'pol_papal', 'reg_france', 'C'),
    ('loc_lyon', '里昂', 'Lyon', 4.84, 45.76, 'city', 'pol_france', 'reg_france', 'B'),
    ('loc_dijon', '第戎', 'Dijon', 5.04, 47.32, 'city', 'pol_burgundy', 'reg_france', 'C'),
    ('loc_troyes', '特鲁瓦', 'Troyes', 4.07, 48.30, 'town', 'pol_france', 'reg_france', 'C'),
    ('loc_paris', '巴黎', 'Paris', 2.35, 48.86, 'capital', 'pol_france', 'reg_france', 'B'),
    ('loc_orleans', '奥尔良', 'Orléans', 1.90, 47.90, 'city', 'pol_france', 'reg_france', 'C'),
    ('loc_poitiers', '普瓦捷', 'Poitiers', 0.34, 46.58, 'town', 'pol_france', 'reg_france', 'C'),
    # 不列颠
    ('loc_london', '伦敦', 'London', -0.13, 51.51, 'capital', 'pol_england', 'reg_britain', 'B'),
    ('loc_canterbury', '坎特伯雷', 'Canterbury', 1.08, 51.28, 'city', 'pol_england', 'reg_britain', 'C'),
    ('loc_dover', '多佛', 'Dover', 1.31, 51.13, 'port', 'pol_england', 'reg_britain', 'C'),
    ('loc_southampton', '南安普顿', 'Southampton', -1.40, 50.91, 'port', 'pol_england', 'reg_britain', 'C'),
    ('loc_bristol', '布里斯托', 'Bristol', -2.59, 51.45, 'port', 'pol_england', 'reg_britain', 'B'),
    ('loc_norwich', '诺里奇', 'Norwich', 1.30, 52.63, 'city', 'pol_england', 'reg_britain', 'C'),
    ('loc_york', '约克', 'York', -1.08, 53.96, 'city', 'pol_england', 'reg_britain', 'C'),
    ('loc_edinburgh', '爱丁堡', 'Edinburgh', -3.19, 55.95, 'capital', 'pol_scotland', 'reg_britain', 'C'),
    ('loc_dublin', '都柏林', 'Dublin', -6.26, 53.35, 'city', 'pol_england', 'reg_britain', 'C'),
    # 低地
    ('loc_bruges', '布鲁日', 'Bruges', 3.22, 51.21, 'port', 'pol_burgundy', 'reg_lowlands', 'B'),
    ('loc_ghent', '根特', 'Gent', 3.72, 51.05, 'city', 'pol_burgundy', 'reg_lowlands', 'C'),
    ('loc_antwerp', '安特卫普', 'Antwerpen', 4.40, 51.22, 'port', 'pol_burgundy', 'reg_lowlands', 'C'),
    ('loc_besancon', '贝桑松', 'Besançon', 6.02, 47.24, 'city', 'pol_burgundy', 'reg_france', 'C'),
    ('loc_luxembourg', '卢森堡', 'Luxembourg', 6.13, 49.61, 'town', 'pol_burgundy', 'reg_lowlands', 'D'),
    ('loc_cologne', '科隆', 'Köln', 6.96, 50.94, 'city', 'pol_hre', 'reg_lowlands', 'B'),
    # 德意志与阿尔卑斯
    ('loc_mainz', '美因茨', 'Mainz', 8.27, 50.00, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_frankfurt', '法兰克福', 'Frankfurt', 8.68, 50.11, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_nuremberg', '纽伦堡', 'Nürnberg', 11.08, 49.45, 'city', 'pol_hre', 'reg_germany', 'B'),
    ('loc_augsburg', '奥格斯堡', 'Augsburg', 10.90, 48.37, 'city', 'pol_hre', 'reg_germany', 'B'),
    ('loc_munich', '慕尼黑', 'München', 11.58, 48.14, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_vienna', '维也纳', 'Wien', 16.37, 48.21, 'capital', 'pol_hre', 'reg_germany', 'B'),
    ('loc_salzburg', '萨尔茨堡', 'Salzburg', 13.05, 47.81, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_innsbruck', '因斯布鲁克', 'Innsbruck', 11.40, 47.27, 'town', 'pol_hre', 'reg_germany', 'C'),
    ('loc_zurich', '苏黎世', 'Zürich', 8.54, 47.37, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_basel', '巴塞尔', 'Basel', 7.59, 47.56, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_geneva', '日内瓦', 'Genève', 6.14, 46.20, 'city', 'pol_savoy', 'reg_germany', 'C'),
    ('loc_strasbourg', '斯特拉斯堡', 'Strasbourg', 7.75, 48.58, 'city', 'pol_hre', 'reg_germany', 'C'),
    ('loc_hamburg', '汉堡', 'Hamburg', 9.99, 53.55, 'port', 'pol_hre', 'reg_germany', 'C'),
    ('loc_bremen', '不来梅', 'Bremen', 8.80, 53.08, 'port', 'pol_hre', 'reg_germany', 'C'),
    # 北意大利
    ('loc_turin', '都灵', 'Torino', 7.69, 45.07, 'city', 'pol_savoy', 'reg_italy_n', 'C'),
    ('loc_milan', '米兰', 'Milano', 9.19, 45.46, 'capital', 'pol_milan', 'reg_italy_n', 'B'),
    ('loc_pavia', '帕维亚', 'Pavia', 9.16, 45.18, 'town', 'pol_milan', 'reg_italy_n', 'C'),
    ('loc_genoa', '热那亚', 'Genova', 8.93, 44.41, 'port', 'pol_genoa', 'reg_italy_n', 'B'),
    ('loc_nice', '尼斯', 'Nizza', 7.27, 43.70, 'port', 'pol_savoy', 'reg_italy_n', 'C'),
    ('loc_parma', '帕尔马', 'Parma', 10.33, 44.80, 'city', 'pol_milan', 'reg_italy_n', 'C'),
    ('loc_modena', '摩德纳', 'Modena', 10.93, 44.65, 'town', 'pol_ferrara', 'reg_italy_n', 'C'),
    ('loc_bologna', '博洛尼亚', 'Bologna', 11.34, 44.49, 'city', 'pol_papal', 'reg_italy_n', 'B'),
    ('loc_ferrara', '费拉拉', 'Ferrara', 11.62, 44.84, 'capital', 'pol_ferrara', 'reg_italy_n', 'C'),
    ('loc_mantua', '曼托瓦', 'Mantova', 10.79, 45.16, 'capital', 'pol_mantua', 'reg_italy_n', 'C'),
    ('loc_verona', '维罗纳', 'Verona', 10.99, 45.44, 'city', 'pol_venice', 'reg_italy_n', 'C'),
    ('loc_padua', '帕多瓦', 'Padova', 11.88, 45.41, 'city', 'pol_venice', 'reg_italy_n', 'C'),
    ('loc_venice', '威尼斯', 'Venezia', 12.33, 45.44, 'capital', 'pol_venice', 'reg_italy_n', 'B'),
    ('loc_udine', '乌迪内', 'Udine', 13.23, 46.07, 'town', 'pol_venice', 'reg_italy_n', 'C'),
    ('loc_trento', '特伦托', 'Trento', 11.12, 46.07, 'town', 'pol_hre', 'reg_italy_n', 'C'),
    ('loc_brescia', '布雷西亚', 'Brescia', 10.22, 45.54, 'city', 'pol_venice', 'reg_italy_n', 'C'),
    ('loc_piacenza', '皮亚琴察', 'Piacenza', 9.69, 45.05, 'town', 'pol_milan', 'reg_italy_n', 'C'),
    ('loc_rimini', '里米尼', 'Rimini', 12.57, 44.06, 'port', 'pol_papal', 'reg_italy_n', 'C'),
    # 托斯卡纳（首版细节区）
    ('loc_florence', '佛罗伦萨', 'Firenze', 11.26, 43.77, 'capital', 'pol_florence', 'reg_tuscany', 'A'),
    ('loc_pisa', '比萨', 'Pisa', 10.40, 43.72, 'city', 'pol_florence', 'reg_tuscany', 'A'),
    ('loc_lucca', '卢卡', 'Lucca', 10.50, 43.84, 'capital', 'pol_lucca', 'reg_tuscany', 'A'),
    ('loc_siena', '锡耶纳', 'Siena', 11.33, 43.32, 'capital', 'pol_siena', 'reg_tuscany', 'A'),
    ('loc_arezzo', '阿雷佐', 'Arezzo', 11.88, 43.46, 'town', 'pol_florence', 'reg_tuscany', 'A'),
    ('loc_sangimignano', '圣吉米尼亚诺', 'San Gimignano', 11.04, 43.47, 'town', 'pol_florence', 'reg_tuscany', 'A'),
    ('loc_poggibonsi', '波吉邦西', 'Poggibonsi', 11.15, 43.47, 'town', 'pol_florence', 'reg_tuscany', 'A'),
    # 中意大利
    ('loc_perugia', '佩鲁贾', 'Perugia', 12.39, 43.11, 'city', 'pol_papal', 'reg_italy_c', 'B'),
    ('loc_assisi', '阿西西', 'Assisi', 12.62, 43.07, 'town', 'pol_papal', 'reg_italy_c', 'C'),
    ('loc_urbino', '乌尔比诺', 'Urbino', 12.64, 43.73, 'capital', 'pol_urbino', 'reg_italy_c', 'C'),
    ('loc_ancona', '安科纳', 'Ancona', 13.52, 43.62, 'port', 'pol_papal', 'reg_italy_c', 'C'),
    ('loc_rome', '罗马', 'Roma', 12.50, 41.90, 'capital', 'pol_papal', 'reg_italy_c', 'B'),
    ('loc_viterbo', '维泰博', 'Viterbo', 12.10, 42.42, 'town', 'pol_papal', 'reg_italy_c', 'C'),
    # 南意大利与西西里
    ('loc_naples', '那不勒斯', 'Napoli', 14.27, 40.85, 'capital', 'pol_naples', 'reg_italy_s', 'B'),
    ('loc_capua', '卡普阿', 'Capua', 14.21, 41.08, 'town', 'pol_naples', 'reg_italy_s', 'C'),
    ('loc_bari', '巴里', 'Bari', 16.87, 41.12, 'port', 'pol_naples', 'reg_italy_s', 'C'),
    ('loc_taranto', '塔兰托', 'Taranto', 17.23, 40.47, 'port', 'pol_naples', 'reg_italy_s', 'C'),
    ('loc_brindisi', '布林迪西', 'Brindisi', 17.94, 40.63, 'port', 'pol_naples', 'reg_italy_s', 'C'),
    ('loc_palermo', '巴勒莫', 'Palermo', 13.36, 38.12, 'city', 'pol_aragon', 'reg_italy_s', 'B'),
    ('loc_messina', '墨西拿', 'Messina', 15.55, 38.19, 'port', 'pol_aragon', 'reg_italy_s', 'B'),
    ('loc_syracuse', '锡拉库萨', 'Siracusa', 15.29, 37.07, 'port', 'pol_aragon', 'reg_italy_s', 'C'),
    # 岛屿
    ('loc_cagliari', '卡利亚里', 'Cagliari', 9.12, 39.22, 'port', 'pol_aragon', 'reg_islands', 'C'),
    ('loc_sassari', '萨萨里', 'Sassari', 8.56, 40.73, 'town', 'pol_aragon', 'reg_islands', 'C'),
    ('loc_bastia', '巴斯蒂亚', 'Bastia', 9.45, 42.70, 'port', 'pol_genoa', 'reg_islands', 'C'),
    ('loc_ajaccio', '阿雅克修', 'Ajaccio', 8.74, 41.92, 'town', 'pol_genoa', 'reg_islands', 'C'),
    ('loc_malta', '马耳他', 'Malta', 14.51, 35.90, 'port', 'pol_aragon', 'reg_islands', 'C'),
    ('loc_candia', '干地亚', 'Candia', 25.13, 35.34, 'port', 'pol_venice', 'reg_islands', 'B'),
    ('loc_rhodes', '罗德岛', 'Rhodes', 28.22, 36.44, 'port', 'pol_rhodes', 'reg_islands', 'C'),
    ('loc_nicosia', '尼科西亚', 'Nicosia', 33.36, 35.17, 'capital', 'pol_cyprus', 'reg_islands', 'C'),
    ('loc_famagusta', '法马古斯塔', 'Famagusta', 33.94, 35.12, 'port', 'pol_cyprus', 'reg_islands', 'B'),
    # 巴尔干
    ('loc_ragusa', '拉古萨', 'Ragusa', 18.09, 42.65, 'port', 'pol_ragusa', 'reg_balkan', 'B'),
    ('loc_spalato', '斯帕拉托', 'Spalato', 16.44, 43.51, 'port', 'pol_venice', 'reg_balkan', 'C'),
    ('loc_zara', '扎拉', 'Zara', 15.23, 44.12, 'port', 'pol_venice', 'reg_balkan', 'C'),
    ('loc_zagreb', '萨格勒布', 'Zagreb', 15.98, 45.81, 'town', 'pol_hungary', 'reg_balkan', 'C'),
    ('loc_jajce', '亚伊采', 'Jajce', 17.27, 44.34, 'capital', 'pol_bosnia', 'reg_balkan', 'C'),
    ('loc_sarajevo', '萨拉热窝', 'Sarajevo', 18.41, 43.86, 'town', 'pol_bosnia', 'reg_balkan', 'C'),
    ('loc_scutari', '斯库台', 'Shkodra', 19.51, 42.07, 'town', 'pol_albania', 'reg_balkan', 'C'),
    ('loc_durazzo', '都拉斯', 'Durrës', 19.45, 41.32, 'port', 'pol_albania', 'reg_balkan', 'C'),
    # 多瑙河中游
    ('loc_buda', '布达', 'Buda', 19.04, 47.50, 'capital', 'pol_hungary', 'reg_danube', 'B'),
    ('loc_pressburg', '普雷斯堡', 'Pressburg', 17.11, 48.15, 'town', 'pol_hungary', 'reg_danube', 'C'),
    ('loc_belgrade', '贝尔格莱德', 'Beograd', 20.46, 44.82, 'town', 'pol_hungary', 'reg_danube', 'C'),
    ('loc_smederevo', '斯梅代雷沃', 'Smederevo', 20.93, 44.66, 'capital', 'pol_serbia', 'reg_danube', 'C'),
    ('loc_targoviste', '特尔戈维什泰', 'Târgoviște', 25.46, 44.93, 'capital', 'pol_wallachia', 'reg_danube', 'C'),
    ('loc_suceava', '苏恰瓦', 'Suceava', 26.26, 47.65, 'capital', 'pol_moldavia', 'reg_danube', 'C'),
    # 中欧与波罗的海
    ('loc_prague', '布拉格', 'Praha', 14.42, 50.08, 'capital', 'pol_bohemia', 'reg_baltic', 'B'),
    ('loc_brno', '布尔诺', 'Brno', 16.61, 49.20, 'city', 'pol_bohemia', 'reg_baltic', 'C'),
    ('loc_krakow', '克拉科夫', 'Kraków', 19.94, 50.06, 'capital', 'pol_poland', 'reg_baltic', 'B'),
    ('loc_wroclaw', '弗罗茨瓦夫', 'Wrocław', 17.03, 51.11, 'city', 'pol_bohemia', 'reg_baltic', 'C'),
    ('loc_gdansk', '格但斯克', 'Gdańsk', 18.65, 54.35, 'port', 'pol_teutonic', 'reg_baltic', 'B'),
    ('loc_torun', '托伦', 'Toruń', 18.60, 53.01, 'city', 'pol_poland', 'reg_baltic', 'C'),
    ('loc_warsaw', '华沙', 'Warszawa', 21.01, 52.23, 'town', 'pol_poland', 'reg_baltic', 'C'),
    ('loc_vilnius', '维尔纽斯', 'Vilnius', 25.28, 54.69, 'capital', 'pol_lithuania', 'reg_baltic', 'C'),
    ('loc_riga', '里加', 'Rīga', 24.11, 56.95, 'port', 'pol_lithuania', 'reg_baltic', 'B'),
    ('loc_tallinn', '列瓦尔', 'Reval', 24.75, 59.44, 'port', 'pol_lithuania', 'reg_baltic', 'C'),
    # 罗斯
    ('loc_novgorod', '诺夫哥罗德', 'Novgorod', 31.27, 58.52, 'capital', 'pol_novgorod', 'reg_russia', 'C'),
    ('loc_pskov', '普斯科夫', 'Pskov', 28.33, 57.82, 'city', 'pol_novgorod', 'reg_russia', 'C'),
    ('loc_moscow', '莫斯科', 'Moskva', 37.62, 55.75, 'capital', 'pol_muscovy', 'reg_russia', 'B'),
    ('loc_kiev', '基辅', 'Kiev', 30.52, 50.45, 'city', 'pol_lithuania', 'reg_russia', 'C'),
    ('loc_lviv', '利沃夫', 'Lwów', 24.03, 49.84, 'city', 'pol_poland', 'reg_russia', 'C'),
    ('loc_kaffa', '卡法', 'Caffa', 35.38, 45.03, 'port', 'pol_genoa', 'reg_russia', 'C'),
    ('loc_bakhchisaray', '巴赫奇萨赖', 'Bahçesaray', 34.00, 44.75, 'capital', 'pol_crimea', 'reg_russia', 'C'),
    # 斯堪的纳维亚
    ('loc_copenhagen', '哥本哈根', 'København', 12.57, 55.68, 'capital', 'pol_kalmar', 'reg_scandinavia', 'C'),
    ('loc_stockholm', '斯德哥尔摩', 'Stockholm', 18.07, 59.33, 'port', 'pol_kalmar', 'reg_scandinavia', 'C'),
    ('loc_bergen', '卑尔根', 'Bergen', 5.32, 60.39, 'port', 'pol_kalmar', 'reg_scandinavia', 'C'),
    ('loc_oslo', '奥斯陆', 'Oslo', 10.75, 59.91, 'town', 'pol_kalmar', 'reg_scandinavia', 'C'),
    ('loc_trondheim', '特隆赫姆', 'Trondheim', 10.40, 63.43, 'town', 'pol_kalmar', 'reg_scandinavia', 'C'),
    # 安纳托利亚
    ('loc_constantinople', '君士坦丁堡', 'Constantinople', 28.98, 41.01, 'capital', 'pol_byzantium', 'reg_anatolia', 'B'),
    ('loc_adrianople', '亚德里安堡', 'Adrianople', 26.56, 41.68, 'capital', 'pol_ottoman', 'reg_anatolia', 'B'),
    ('loc_gallipoli', '加里波利', 'Gallipoli', 26.67, 40.41, 'port', 'pol_ottoman', 'reg_anatolia', 'C'),
    ('loc_bursa', '布尔萨', 'Bursa', 29.06, 40.19, 'city', 'pol_ottoman', 'reg_anatolia', 'B'),
    ('loc_izmit', '伊兹米特', 'İzmit', 29.92, 40.77, 'town', 'pol_ottoman', 'reg_anatolia', 'C'),
    ('loc_ankara', '安卡拉', 'Ankara', 32.86, 39.93, 'town', 'pol_ottoman', 'reg_anatolia', 'C'),
    ('loc_konya', '科尼亚', 'Konya', 32.49, 37.87, 'city', 'pol_ottoman', 'reg_anatolia', 'C'),
    ('loc_sivas', '锡瓦斯', 'Sivas', 37.02, 39.75, 'town', 'pol_ottoman', 'reg_anatolia', 'C'),
    ('loc_trebizond', '特拉比松', 'Trabzon', 39.72, 41.00, 'capital', 'pol_trebizond', 'reg_anatolia', 'C'),
    ('loc_sinope', '锡诺普', 'Sinop', 35.15, 42.03, 'port', 'pol_trebizond', 'reg_anatolia', 'C'),
    ('loc_smyrna', '士麦那', 'İzmir', 27.14, 38.42, 'port', 'pol_ottoman', 'reg_anatolia', 'C'),
    # 黎凡特
    ('loc_aleppo', '阿勒颇', 'Halab', 37.16, 36.20, 'city', 'pol_mamluk', 'reg_levant', 'C'),
    ('loc_damascus', '大马士革', 'Dimashq', 36.29, 33.51, 'city', 'pol_mamluk', 'reg_levant', 'B'),
    ('loc_jerusalem', '耶路撒冷', 'al-Quds', 35.21, 31.77, 'city', 'pol_mamluk', 'reg_levant', 'C'),
    ('loc_acre', '阿卡', 'Akka', 35.07, 32.93, 'port', 'pol_mamluk', 'reg_levant', 'C'),
    ('loc_beirut', '贝鲁特', 'Bayrut', 35.50, 33.89, 'port', 'pol_mamluk', 'reg_levant', 'C'),
    # 埃及
    ('loc_alexandria', '亚历山大', 'al-Iskandariyya', 29.92, 31.20, 'port', 'pol_mamluk', 'reg_egypt', 'B'),
    ('loc_cairo', '开罗', 'al-Qahira', 31.24, 30.04, 'capital', 'pol_mamluk', 'reg_egypt', 'B'),
    ('loc_damietta', '达米埃塔', 'Dimyat', 31.81, 31.42, 'port', 'pol_mamluk', 'reg_egypt', 'C'),
    # 马格里布
    ('loc_tunis', '突尼斯', 'Tunis', 10.18, 36.80, 'capital', 'pol_hafsid', 'reg_maghreb', 'B'),
    ('loc_algiers', '阿尔及尔', 'al-Jaza’ir', 3.06, 36.75, 'port', 'pol_hafsid', 'reg_maghreb', 'C'),
    ('loc_oran', '奥兰', 'Wahran', -0.64, 35.70, 'port', 'pol_tlemcen', 'reg_maghreb', 'C'),
    ('loc_tlemcen', '特莱姆森', 'Tilimsan', -1.31, 34.88, 'capital', 'pol_tlemcen', 'reg_maghreb', 'C'),
    ('loc_fez', '非斯', 'Fas', -5.00, 34.03, 'capital', 'pol_marinid', 'reg_maghreb', 'C'),
    ('loc_marrakesh', '马拉喀什', 'Marrakush', -7.99, 31.63, 'city', 'pol_marinid', 'reg_maghreb', 'C'),
    ('loc_ceuta', '休达', 'Sabta', -5.32, 35.89, 'port', 'pol_portugal', 'reg_maghreb', 'C'),
    ('loc_tangier', '丹吉尔', 'Tanja', -5.80, 35.77, 'port', 'pol_marinid', 'reg_maghreb', 'C'),
    ('loc_tripoli_libya', '的黎波里', 'Tarabulus', 13.19, 32.90, 'port', 'pol_hafsid', 'reg_maghreb', 'C'),
]

# ---------------------------------------------------------------- 路线
# 陆地走廊：相邻城市依次连接，脚本自动展开为边
LAND_CORRIDORS = [
    ['loc_santiago', 'loc_porto', 'loc_lisbon', 'loc_evora', 'loc_seville', 'loc_cordoba', 'loc_granada', 'loc_malaga'],
    ['loc_lisbon', 'loc_toledo', 'loc_burgos', 'loc_valladolid', 'loc_pamplona'],
    ['loc_seville', 'loc_cordoba', 'loc_valencia', 'loc_barcelona'],
    ['loc_barcelona', 'loc_zaragoza', 'loc_pamplona', 'loc_burgos'],
    ['loc_calais', 'loc_rouen', 'loc_paris', 'loc_troyes', 'loc_dijon', 'loc_lyon', 'loc_avignon', 'loc_marseille'],
    ['loc_caen', 'loc_rennes', 'loc_nantes', 'loc_poitiers', 'loc_orleans', 'loc_paris'],
    ['loc_poitiers', 'loc_bordeaux', 'loc_toulouse', 'loc_montpellier', 'loc_avignon'],
    ['loc_lyon', 'loc_geneva', 'loc_basel', 'loc_strasbourg', 'loc_mainz'],
    ['loc_dover', 'loc_canterbury', 'loc_london', 'loc_bristol', 'loc_york', 'loc_edinburgh'],
    ['loc_london', 'loc_norwich'],
    ['loc_southampton', 'loc_london'],
    ['loc_bristol', 'loc_southampton'],
    ['loc_dublin', 'loc_bristol'],
    ['loc_calais', 'loc_bruges', 'loc_ghent', 'loc_antwerp', 'loc_cologne'],
    ['loc_cologne', 'loc_mainz', 'loc_frankfurt', 'loc_nuremberg', 'loc_augsburg', 'loc_munich'],
    ['loc_hamburg', 'loc_bremen', 'loc_cologne'],
    ['loc_munich', 'loc_innsbruck', 'loc_verona', 'loc_mantua', 'loc_modena', 'loc_bologna'],
    ['loc_milan', 'loc_parma', 'loc_bologna', 'loc_ferrara', 'loc_padua', 'loc_venice'],
    ['loc_turin', 'loc_milan', 'loc_brescia', 'loc_verona', 'loc_venice'],
    ['loc_genoa', 'loc_milan'],
    ['loc_genoa', 'loc_piacenza', 'loc_parma'],
    ['loc_genoa', 'loc_nice', 'loc_marseille'],
    ['loc_bologna', 'loc_florence'],
    ['loc_florence', 'loc_pisa', 'loc_lucca'],
    ['loc_florence', 'loc_siena', 'loc_arezzo', 'loc_perugia'],
    ['loc_siena', 'loc_pisa'],
    ['loc_siena', 'loc_sangimignano', 'loc_poggibonsi', 'loc_florence'],
    ['loc_perugia', 'loc_rome'],
    ['loc_rome', 'loc_viterbo', 'loc_siena'],
    ['loc_rome', 'loc_capua', 'loc_naples'],
    ['loc_naples', 'loc_bari', 'loc_taranto', 'loc_brindisi'],
    ['loc_bologna', 'loc_rimini', 'loc_ancona', 'loc_perugia'],
    ['loc_ancona', 'loc_urbino', 'loc_rimini'],
    ['loc_palermo', 'loc_messina'],
    ['loc_messina', 'loc_syracuse'],
    ['loc_cagliari', 'loc_sassari'],
    ['loc_bastia', 'loc_ajaccio'],
    ['loc_venice', 'loc_udine', 'loc_zagreb', 'loc_buda'],
    ['loc_buda', 'loc_pressburg', 'loc_vienna'],
    ['loc_buda', 'loc_belgrade', 'loc_smederevo'],
    ['loc_belgrade', 'loc_sarajevo', 'loc_ragusa'],
    ['loc_sarajevo', 'loc_jajce', 'loc_zagreb'],
    ['loc_scutari', 'loc_durazzo'],
    ['loc_zara', 'loc_spalato', 'loc_ragusa'],
    ['loc_nuremberg', 'loc_prague', 'loc_brno', 'loc_vienna'],
    ['loc_prague', 'loc_wroclaw'],
    ['loc_wroclaw', 'loc_krakow', 'loc_lviv', 'loc_kiev'],
    ['loc_gdansk', 'loc_torun', 'loc_warsaw', 'loc_krakow'],
    ['loc_vilnius', 'loc_riga', 'loc_tallinn'],
    ['loc_novgorod', 'loc_pskov', 'loc_moscow'],
    ['loc_kiev', 'loc_moscow'],
    ['loc_constantinople', 'loc_adrianople', 'loc_gallipoli'],
    ['loc_adrianople', 'loc_bursa', 'loc_izmit'],
    ['loc_bursa', 'loc_ankara', 'loc_sivas'],
    ['loc_bursa', 'loc_konya', 'loc_smyrna'],
    ['loc_konya', 'loc_ankara'],
    ['loc_aleppo', 'loc_damascus', 'loc_jerusalem'],
    ['loc_damascus', 'loc_beirut', 'loc_tripoli_libya'],
    ['loc_jerusalem', 'loc_acre'],
    ['loc_cairo', 'loc_alexandria'],
    ['loc_cairo', 'loc_damietta'],
    ['loc_tunis', 'loc_algiers', 'loc_oran', 'loc_tlemcen', 'loc_fez', 'loc_marrakesh'],
    ['loc_ceuta', 'loc_tangier', 'loc_fez'],
    ['loc_tunis', 'loc_tripoli_libya'],
    ['loc_copenhagen', 'loc_stockholm'],
    ['loc_oslo', 'loc_bergen'],
    ['loc_oslo', 'loc_trondheim'],
    ['loc_copenhagen', 'loc_hamburg'],
]

SEA_ROUTES = [
    ['loc_bristol', 'loc_lisbon'],
    ['loc_london', 'loc_bruges'],
    ['loc_hamburg', 'loc_copenhagen'],
    ['loc_gdansk', 'loc_tallinn'],
    ['loc_bruges', 'loc_bordeaux'],
    ['loc_genoa', 'loc_marseille'],
    ['loc_marseille', 'loc_barcelona'],
    ['loc_barcelona', 'loc_valencia'],
    ['loc_genoa', 'loc_naples'],
    ['loc_naples', 'loc_palermo'],
    ['loc_palermo', 'loc_tunis'],
    ['loc_tunis', 'loc_marseille'],
    ['loc_venice', 'loc_zara'],
    ['loc_venice', 'loc_ragusa'],
    ['loc_ragusa', 'loc_durazzo'],
    ['loc_venice', 'loc_candia'],
    ['loc_venice', 'loc_constantinople'],
    ['loc_candia', 'loc_alexandria'],
    ['loc_alexandria', 'loc_beirut'],
    ['loc_constantinople', 'loc_trebizond'],
    ['loc_constantinople', 'loc_rhodes'],
    ['loc_rhodes', 'loc_famagusta'],
    ['loc_famagusta', 'loc_beirut'],
    ['loc_constantinople', 'loc_kaffa'],
    ['loc_kaffa', 'loc_sinope'],
    ['loc_lisbon', 'loc_ceuta'],
]

# 海路航点：只给「直线会穿过陆地」的航段补点。
# 键是无序的地点对；值是 (lon, lat) 序列，按从 A 到 B 或从 B 到 A 都可以，
# 生成时会按实际朝向自动取正序或反序。空表示不需要。
# 坐标是战略示意，不追求真实航线；补点后用 tools/map/check_sea_clipping.py 验证不再穿陆。
SEA_WAYPOINTS = {
    # 汉堡在易北河内，哥本哈根要绕过日德兰半岛（走外海，避开北弗里西亚海岸）
    ('loc_copenhagen', 'loc_hamburg'): [
        (8.60, 53.90), (8.20, 54.60), (8.20, 55.40), (9.80, 56.30), (11.60, 56.00),
    ],
    # 巴勒莫到突尼斯湾
    ('loc_palermo', 'loc_tunis'): [
        (12.40, 38.30), (11.50, 37.90), (10.80, 37.50), (10.45, 37.10), (10.35, 36.95),
    ],
    # 伦敦在泰晤士河内，先出河口再横渡（河道段由检测脚本按内河港豁免）
    ('loc_bruges', 'loc_london'): [
        (3.05, 51.35), (2.60, 51.45), (1.80, 51.40), (1.20, 51.45),
    ],
    # 罗德岛到法马古斯塔，从塞浦路斯南侧绕行
    ('loc_famagusta', 'loc_rhodes'): [
        (33.60, 34.30), (32.20, 34.40), (30.60, 35.20), (29.60, 36.10),
    ],
    # 威尼斯到拉古萨，沿亚得里亚海东岸南下（绕开斯普利特与赫瓦尔一带）
    ('loc_ragusa', 'loc_venice'): [
        (13.40, 45.00), (14.80, 44.20), (15.60, 43.30), (16.80, 42.75),
    ],
    # 干地亚到亚历山大：从克里特岛东端绕出，再南下
    ('loc_alexandria', 'loc_candia'): [
        (29.85, 31.70), (29.60, 32.10), (29.00, 32.40), (27.80, 33.20),
        (26.80, 34.00), (26.50, 35.40), (25.80, 35.65),
    ],
    # 布里斯托出布里斯托湾后南下
    ('loc_bristol', 'loc_lisbon'): [
        (-3.90, 51.30), (-4.90, 51.10), (-6.20, 50.30), (-7.80, 48.20),
        (-9.00, 45.50), (-9.30, 42.00), (-9.30, 39.60),
    ],
    # 威尼斯到君士坦丁堡，走爱奥尼亚海—爱琴海（避开扎达尔与埃维亚一带）
    ('loc_constantinople', 'loc_venice'): [
        (13.30, 44.80), (14.40, 44.20), (15.60, 43.20), (17.50, 42.30),
        (18.50, 40.50), (19.30, 39.10), (20.80, 37.40), (23.20, 36.80),
        (25.20, 38.10), (26.30, 39.90), (27.70, 40.50),
    ],
    # 威尼斯到干地亚
    ('loc_candia', 'loc_venice'): [
        (24.30, 35.90), (22.80, 36.60), (20.80, 37.40), (19.30, 39.10),
        (17.50, 41.00), (15.00, 43.20), (13.20, 44.70),
    ],
    # 法马古斯塔到贝鲁特，沿黎凡特海岸
    ('loc_beirut', 'loc_famagusta'): [
        (35.35, 34.10), (35.20, 34.50), (34.60, 34.95),
    ],
    # 马耳他到巴勒莫：绕到西西里北侧再东行
    ('loc_malta', 'loc_palermo'): [
        (13.50, 36.50), (12.60, 37.20), (11.90, 38.30),
    ],
    # 萨萨里到热那亚：先到托雷斯港外海，再沿科西嘉东侧北上
    ('loc_genoa', 'loc_sassari'): [
        (9.00, 40.95), (9.60, 41.30), (9.85, 42.10), (9.60, 43.10),
    ],
    # 奥斯陆到哥本哈根：走厄勒海峡外侧
    ('loc_copenhagen', 'loc_oslo'): [
        (12.70, 56.40), (12.00, 57.40),
    ],
}

# 地形系数与每日行程（公里）。数值是玩法参数，不是史料数据。
TERRAIN = {
    'plains': dict(km_per_day=32, danger=1),
    'hills': dict(km_per_day=26, danger=2),
    'forest': dict(km_per_day=24, danger=2),
    'mountains': dict(km_per_day=18, danger=3),
    'coast': dict(km_per_day=28, danger=2),
    'sea': dict(km_per_day=130, danger=2),
}

# 简化：按纬度与经度粗判地形，只用于给道路赋一个合理的地形标签
def guess_terrain(lon1, lat1, lon2, lat2, mode):
    if mode == 'sea':
        return 'sea'
    latm = (lat1 + lat2) / 2
    lonm = (lon1 + lon2) / 2
    # 阿尔卑斯、亚平宁、比利牛斯、巴尔干山地
    if 6 < lonm < 16 and 45 < latm < 47.5:
        return 'mountains'
    if 6 < lonm < 18 and 42 < latm < 45:
        return 'hills'
    if -2 < lonm < 3 and 42 < latm < 44:
        return 'mountains'
    if 14 < lonm < 23 and 40 < latm < 45:
        return 'mountains'
    if 24 < lonm < 40 and 36 < latm < 42:
        return 'mountains'
    if latm > 55:
        return 'forest'
    if latm < 38 and 0 < lonm < 20:
        return 'coast'
    return 'plains'


# ---------------------------------------------------------------- 生成数据

# 分层显示阈值：与托斯卡纳图同一套语义（当前缩放 ≥ 该值则可见）
LOD_MIN_ZOOM = {'A': 0.0, 'B': 1.0, 'C': 1.5, 'D': 2.0}


def build():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(ART, exist_ok=True)

    loc_by_id = {}
    for rec in LOCATIONS:
        (lid, zh, local, lon, lat, typ, polity, region, tier) = rec
        nx, ny = to_norm(lon, lat)
        loc_by_id[lid] = dict(
            id=lid, name_zh=zh, name_local=local, lon=lon, lat=lat,
            type=typ, polity_id=polity, region_id=region, tier=tier,
            map_norm=dict(x=round(nx, 6), y=round(ny, 6)),
            confidence='史料',
            lod_min_zoom=LOD_MIN_ZOOM.get(tier, 2.0),
        )

    # 道路：展开走廊并去重
    seen = set()
    roads = []
    idx = 0

    def add_edge(a, b, mode):
        nonlocal idx
        if a not in loc_by_id or b not in loc_by_id:
            return
        key = tuple(sorted((a, b))) + (mode,)
        if key in seen:
            return
        seen.add(key)
        A, B = loc_by_id[a], loc_by_id[b]

        points = [(A['lon'], A['lat']), (B['lon'], B['lat'])]
        waypoints = []
        if mode == 'sea':
            extra = SEA_WAYPOINTS.get(tuple(sorted((a, b))), [])
            if extra:
                # 航点按 A→B 的朝向排：先比较到 A 的距离，近者在前
                ordered = list(extra)
                if haversine_km(ordered[0][0], ordered[0][1], B['lon'], B['lat']) < \
                        haversine_km(ordered[0][0], ordered[0][1], A['lon'], A['lat']):
                    ordered.reverse()
                waypoints = [list(p) for p in ordered]
                points = [(A['lon'], A['lat'])] + ordered + [(B['lon'], B['lat'])]

        km = 0.0
        for i in range(len(points) - 1):
            km += haversine_km(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1])

        terrain = guess_terrain(A['lon'], A['lat'], B['lon'], B['lat'], mode)
        prof = TERRAIN[terrain]
        days = max(1, int(round(km / prof['km_per_day'])))
        idx += 1
        roads.append(dict(
            id='road_%04d' % idx,
            from_id=a, to_id=b, mode=mode,
            km=round(km, 1),
            days=days,
            terrain=terrain,
            danger=prof['danger'],
            seasonal=False,
            waypoints=waypoints,
            lod_min_zoom=0.0,
        ))

    for corridor in LAND_CORRIDORS:
        for i in range(len(corridor) - 1):
            add_edge(corridor[i], corridor[i + 1], 'land')
    for corridor in SEA_ROUTES:
        for i in range(len(corridor) - 1):
            add_edge(corridor[i], corridor[i + 1], 'sea')
    # 补连孤立地点。必须放在最后：road id 按生成顺序递增，
    # 已有 id 若前移会破坏存档里的 roadIds。
    for a, b, mode in EXTRA_ROADS:
        add_edge(a, b, mode)

    polities = []
    for (pid, zh, local, cap, typ, ruler, conf, note) in POLITIES:
        polities.append(dict(
            id=pid, name_zh=zh, name_local=local, capital_id=cap,
            type=typ, ruler=ruler, confidence=conf, notes=note,
        ))

    regions = [dict(id=r[0], name_zh=r[1], parent_id=r[2]) for r in REGIONS]

    meta = dict(
        schema_version=1,
        title='新纪元 · 欧洲与地中海战略地图',
        era=dict(start_year=1450, label='文艺复兴前期'),
        source=dict(
            base='Natural Earth 1:50m（公有领域）',
            base_layers=['ne_50m_land', 'ne_50m_rivers_lake_centerlines', 'ne_50m_lakes'],
        ),
        crs=dict(source='EPSG:4326', projection='lambert_conformal_conic', params=LCC),
        bounds=BOUNDS,
        texture=dict(width=WIDTH, height=HEIGHT),
        units=dict(distance='km', time='day'),
        node_count=len(loc_by_id),
        road_count=len(roads),
        polity_count=len(polities),
        caveats=[
            '政治边界没有可靠公开矢量数据，图上只标实体名与首都，不画精确边界。',
            '道路为战略抽象走廊，不是史实道路的精确走向。',
            'km/天数/危险度为玩法参数，不是史料数据。',
            '城市坐标取现代同名城市位置，用作近似。',
        ],
    )

    for name, payload in [
        ('map_meta.json', meta),
        ('regions.json', regions),
        ('polities.json', polities),
        ('locations.json', list(loc_by_id.values())),
        ('roads.json', roads),
    ]:
        with open(os.path.join(DATA, name), 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    print('数据导出完成：%d 地点 / %d 道路 / %d 政体' % (len(loc_by_id), len(roads), len(polities)))
    return loc_by_id, roads, polities


# ---------------------------------------------------------------- 渲染

PALETTE = dict(
    sea=(219, 229, 236),
    land=(234, 229, 211),
    coast=(126, 122, 106),
    river=(150, 180, 202),
    lake=(196, 216, 228),
    ink=(44, 41, 35),
    route=(152, 100, 68),
    sea_route=(64, 104, 158),
    capital=(140, 40, 40),
    city=(58, 58, 58),
    polity=(150, 78, 38),
)

LOCS = {}
ROADS = []
POLS = []

MAJOR_POLITY_TYPES = {'kingdom', 'empire', 'sultanate', 'crown', 'union', 'theocracy'}


def load_geojson(name):
    path = os.path.join(SRC, name)
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def iter_lines(geom):
    t = geom.get('type')
    c = geom.get('coordinates')
    if t == 'LineString':
        yield c
    elif t == 'MultiLineString':
        for line in c:
            yield line


def iter_polys(geom):
    t = geom.get('type')
    c = geom.get('coordinates')
    if t == 'Polygon':
        yield c
    elif t == 'MultiPolygon':
        for poly in c:
            yield poly


def _unwrap(lon, center):
    """把经度解绕到离视图中心最近的一圈，避免跨越 180 度时出现接缝。"""
    return lon + 360.0 * round((center - lon) / 360.0)


def art(name):
    return os.path.join(ART, name)


def _dashed(dr, p1, p2, color, width, on=14, off=10):
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length < 1:
        return
    ux, uy = dx / length, dy / length
    t = 0.0
    while t < length:
        e = min(t + on, length)
        dr.line([(p1[0] + ux * t, p1[1] + uy * t),
                 (p1[0] + ux * e, p1[1] + uy * e)], fill=color, width=width)
        t = e + off


def render_view(proj, width, height, path, *, routes=False,
                label_tiers=('A', 'B'), label_all_in_view=False,
                polity_labels=True, title='', subtitle='',
                scale_bar_km=200, font_scale=1.0):
    c = PALETTE
    lw = max(1, int(round(width / 4096.0 * 2)))
    land = load_geojson('ne_50m_land.geojson')
    rivers = load_geojson('ne_50m_rivers_lake_centerlines.geojson')
    lakes = load_geojson('ne_50m_lakes.geojson')

    img = Image.new('RGB', (width, height), c['sea'])
    dr = ImageDraw.Draw(img)

    # 经纬网（先画在海面上，陆地覆盖后只在水域露出，避免压住地名）
    step = 5 if (proj.bounds['east'] - proj.bounds['west']) < 8 else 10
    for lon in range(-180, 181, step):
        if not (proj.bounds['west'] <= lon <= proj.bounds['east']):
            continue
        pts = [proj.px(lon, lat) for lat in range(int(proj.bounds['south']),
                                                  int(proj.bounds['north']) + 1, 2)]
        if len(pts) > 1:
            dr.line(pts, fill=(200, 208, 212), width=1)
    for lat in range(-80, 81, step):
        if not (proj.bounds['south'] <= lat <= proj.bounds['north']):
            continue
        pts = [proj.px(lon, lat) for lon in range(int(proj.bounds['west']),
                                                  int(proj.bounds['east']) + 1, 2)]
        if len(pts) > 1:
            dr.line(pts, fill=(200, 208, 212), width=1)

    # 陆地
    for feat in land['features']:
        for poly in iter_polys(feat['geometry']):
            if not poly or not poly[0]:
                continue
            ring = poly[0]
            ctr = (proj.bounds['west'] + proj.bounds['east']) / 2
            pts = [proj.px(_unwrap(p[0], ctr), p[1]) for p in ring]
            if max(p[0] for p in pts) < -50 or min(p[0] for p in pts) > width + 50:
                continue
            if max(p[1] for p in pts) < -50 or min(p[1] for p in pts) > height + 50:
                continue
            dr.polygon(pts, fill=c['land'], outline=c['coast'])

    # 内陆湖
    for feat in lakes['features']:
        for poly in iter_polys(feat['geometry']):
            if not poly or not poly[0]:
                continue
            ring = poly[0]
            ctr = (proj.bounds['west'] + proj.bounds['east']) / 2
            dr.polygon([proj.px(_unwrap(p[0], ctr), p[1]) for p in ring], fill=c['lake'])

    # 河流
    for feat in rivers['features']:
        for line in iter_lines(feat['geometry']):
            ctr = (proj.bounds['west'] + proj.bounds['east']) / 2
            pts = [proj.px(_unwrap(p[0], ctr), p[1]) for p in line]
            if len(pts) > 1:
                dr.line(pts, fill=c['river'], width=max(1, lw))

    # 道路
    if routes:
        for r in ROADS:
            A = LOCS[r['from_id']]
            B = LOCS[r['to_id']]
            if not (proj.inside(A['lon'], A['lat'], 3) or proj.inside(B['lon'], B['lat'], 3)):
                continue
            p1 = proj.px(A['lon'], A['lat'])
            p2 = proj.px(B['lon'], B['lat'])
            if r['mode'] == 'sea':
                pts = [p1]
                for wp in r.get('waypoints', []):
                    pts.append(proj.px(wp[0], wp[1]))
                pts.append(p2)
                for i in range(len(pts) - 1):
                    _dashed(dr, pts[i], pts[i + 1], c['sea_route'], max(2, lw + 1))
            else:
                dr.line([p1, p2], fill=c['route'], width=max(2, lw))

    # 字体
    fs = font_scale
    f_town = ImageFont.truetype(FONT_ZH, int(19 * fs))
    f_city = ImageFont.truetype(FONT_ZH, int(23 * fs))
    f_cap = ImageFont.truetype(FONT_ZH_BOLD, int(28 * fs))
    f_pol = ImageFont.truetype(FONT_ZH_BOLD, int(30 * fs))
    f_title = ImageFont.truetype(FONT_ZH_BOLD, int(48 * fs))
    f_sub = ImageFont.truetype(FONT_ZH, int(26 * fs))
    f_legend = ImageFont.truetype(FONT_ZH, int(22 * fs))

    placed = []

    def fits(box):
        for b in placed:
            if not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]):
                return False
        return True

    def put(text, font, xy, fill, anchor_center_x=False, pad=3):
        tw = dr.textlength(text, font=font)
        th = font.size + 4
        x, y = xy
        if anchor_center_x:
            x -= tw / 2
        box = (x - pad, y - pad, x + tw + pad, y + th + pad)
        if not fits(box):
            return False
        placed.append(box)
        dr.text((x, y), text, font=font, fill=fill,
                stroke_width=3, stroke_fill=c['land'])
        return True

    order = {'capital': 0, 'city': 1, 'port': 2, 'town': 3}
    nodes = [l for l in LOCS.values() if proj.inside(l['lon'], l['lat'])]
    nodes.sort(key=lambda x: (order.get(x['type'], 9), x['tier']))

    for loc in nodes:
        px, py = proj.px(loc['lon'], loc['lat'])
        big = loc['type'] == 'capital'
        r = (7 if loc['tier'] == 'A' else 5) * fs
        dr.ellipse([px - r, py - r, px + r, py + r],
                   fill=c['capital'] if big else c['city'], outline=(255, 255, 255))
        if not (label_all_in_view or loc['tier'] in label_tiers):
            continue
        font = f_cap if big else (f_city if loc['tier'] in ('A', 'B') else f_town)
        put(loc['name_zh'], font, (px + 9 * fs, py - font.size * 0.62), c['ink'])

    # 主要政体名，标在首都上方
    if polity_labels:
        for pol in POLS:
            if pol['type'] not in MAJOR_POLITY_TYPES:
                continue
            cap = LOCS.get(pol['capital_id'])
            if not cap or not proj.inside(cap['lon'], cap['lat']):
                continue
            px, py = proj.px(cap['lon'], cap['lat'])
            put(pol['name_zh'], f_pol, (px, py - 52 * fs), c['polity'], anchor_center_x=True)

    # 标题
    if title:
        dr.rectangle([30 * fs, 26 * fs, 30 * fs + (len(title) * 54 + 60) * fs, 150 * fs],
                     fill=(250, 248, 242))
        dr.text((52 * fs, 38 * fs), title, font=f_title, fill=c['ink'])
        if subtitle:
            dr.text((54 * fs, 104 * fs), subtitle, font=f_sub, fill=(110, 106, 96))

    # 比例尺
    p_a = proj.px(15.0, 45.0)
    p_b = proj.px(16.0, 45.0)
    px_per_km = abs(p_b[0] - p_a[0]) / 78.7
    bar_px = scale_bar_km * px_per_km
    bx = width - bar_px - 60 * fs
    by = height - 62 * fs
    dr.rectangle([bx - 8 * fs, by - 26 * fs, bx + bar_px + 8 * fs, by + 36 * fs], fill=(250, 248, 242))
    dr.line([(bx, by), (bx + bar_px, by)], fill=c['ink'], width=max(3, int(3 * fs)))
    for i in range(3):
        x = bx + bar_px * i / 2
        dr.line([(x, by - 6 * fs), (x, by + 6 * fs)], fill=c['ink'], width=max(2, int(2 * fs)))
    dr.text((bx, by - 24 * fs), '%d km' % scale_bar_km, font=f_legend, fill=c['ink'])

    # 图例
    lx = 44 * fs
    ly = height - 150 * fs
    dr.rectangle([lx - 14 * fs, ly - 14 * fs, lx + 430 * fs, ly + 128 * fs], fill=(250, 248, 242))
    dr.ellipse([lx, ly + 2 * fs, lx + 14 * fs, ly + 16 * fs], fill=c['capital'])
    dr.text((lx + 22 * fs, ly - 2 * fs), '首都', font=f_legend, fill=c['ink'])
    dr.ellipse([lx + 90 * fs, ly + 4 * fs, lx + 102 * fs, ly + 16 * fs], fill=c['city'])
    dr.text((lx + 112 * fs, ly - 2 * fs), '城镇港口', font=f_legend, fill=c['ink'])
    dr.line([(lx, ly + 44 * fs), (lx + 60 * fs, ly + 44 * fs)], fill=c['route'], width=max(2, int(2 * fs)))
    dr.text((lx + 70 * fs, ly + 34 * fs), '陆路', font=f_legend, fill=c['ink'])
    _dashed(dr, (lx, ly + 74 * fs), (lx + 60 * fs, ly + 74 * fs), c['sea_route'], max(2, int(2 * fs)))
    dr.text((lx + 70 * fs, ly + 64 * fs), '海路', font=f_legend, fill=c['ink'])
    dr.text((lx, ly + 98 * fs), '边界未绘制：1450 年没有可靠公开矢量数据', font=f_legend, fill=(120, 110, 96))

    img.save(path)
    print('已输出', os.path.basename(path))


def render_all(loc_by_id, roads, polities):
    global LOCS, ROADS, POLS
    LOCS, ROADS, POLS = loc_by_id, roads, polities
    render_view(MAIN, WIDTH, HEIGHT, art('europe_1450_base.png'),
                routes=False, title='欧洲与地中海',
                subtitle='新纪元 · 公元 1450 年 · 底图海岸与河流来自 Natural Earth',
                scale_bar_km=200)

    render_view(MAIN, WIDTH, HEIGHT, art('europe_1450_routes.png'),
                routes=True, title='欧洲与地中海 · 战略路线',
                subtitle='实线为陆路走廊，虚线为海路；城市坐标为真实位置',
                scale_bar_km=200)

    tuscany = Projector(dict(west=9.6, east=12.9, south=42.4, north=44.5), 2400, 1800)
    render_view(tuscany, 2400, 1800, art('tuscany_detail.png'),
                routes=True, label_all_in_view=True, polity_labels=False,
                title='托斯卡纳 · 首版细节区', subtitle='A 级节点：村庄、城镇与道路',
                scale_bar_km=50, font_scale=1.15)

    Image.open(art('europe_1450_routes.png')).resize((1920, 1200), Image.LANCZOS).save(
        art('europe_1450_preview.png'))
    print('预览图已更新')


if __name__ == '__main__':
    locs, roads, pols = build()
    render_all(locs, roads, pols)
