# -*- coding: utf-8 -*-
"""托斯卡纳战略沙盘生成器（1450）。

产出：
  docs/大地图/toscana/data/{meta,polities,provinces,locations,roads}.json
  docs/大地图/toscana/art/toscana_1450.png
  docs/大地图/toscana/art/toscana_1450_provinces.png

字段与根目录 docs/大地图/data 保持兼容（locations/roads/polities 同名字段），
额外字段：province_id、map_norm 按托斯卡纳图幅计算。

坐标来自公开地名的近似经纬度，误差约 ±0.05°，不是测绘成果。
"""
import json
import io
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', '大地图', 'toscana')
DATA = os.path.join(OUT, 'data')
ART = os.path.join(OUT, 'art')

# 托斯卡纳图幅：覆盖马萨/卡拉拉到阿米亚塔山与皮翁比诺
BOUNDS = dict(west=9.55, east=12.60, south=42.20, north=44.60)
LCC = dict(lat1=35.0, lat2=65.0, lat0=50.0, lon0=15.0)
WIDTH, HEIGHT = 2400, 1600

# ---------------------------------------------------------------- 投影


def _lcc_constants():
    a = 6378137.0
    e = math.sqrt(1 - (6356752.314245 / a) ** 2)
    lat1, lat2, lat0, lon0 = (math.radians(LCC[k]) for k in ('lat1', 'lat2', 'lat0', 'lon0'))

    def m(phi):
        return math.cos(phi) / math.sqrt(1 - e * e * math.sin(phi) ** 2)

    def t(phi):
        return math.tan(math.pi / 4 - phi / 2) / ((1 - e * math.sin(phi)) / (1 + e * math.sin(phi))) ** (e / 2)

    n = (math.log(m(lat1)) - math.log(m(lat2))) / (math.log(t(lat1)) - math.log(t(lat2)))
    F = m(lat1) / (n * t(lat1) ** n)
    rho0 = a * F * t(lat0) ** n
    return dict(a=a, e=e, n=n, F=F, rho0=rho0, lon0=lon0)


_C = _lcc_constants()


def project(lon, lat):
    phi, lam = math.radians(lat), math.radians(lon)
    t = math.tan(math.pi / 4 - phi / 2) / ((1 - _C['e'] * math.sin(phi)) / (1 + _C['e'] * math.sin(phi))) ** (_C['e'] / 2)
    rho = _C['a'] * _C['F'] * t ** _C['n']
    theta = _C['n'] * (lam - _C['lon0'])
    return rho * math.sin(theta), _C['rho0'] - rho * math.cos(theta)


def _corners():
    pts = [project(BOUNDS['west'], BOUNDS['south']), project(BOUNDS['east'], BOUNDS['north']),
           project(BOUNDS['west'], BOUNDS['north']), project(BOUNDS['east'], BOUNDS['south'])]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


CX0, CY0, CX1, CY1 = _corners()
SCALE = min(WIDTH / (CX1 - CX0), HEIGHT / (CY1 - CY0))
OFFX = (WIDTH - (CX1 - CX0) * SCALE) / 2
OFFY = (HEIGHT - (CY1 - CY0) * SCALE) / 2


def to_px(lon, lat):
    x, y = project(lon, lat)
    return ((x - CX0) * SCALE + OFFX, HEIGHT - ((y - CY0) * SCALE + OFFY))


def to_norm(lon, lat):
    px, py = to_px(lon, lat)
    return [round(px / WIDTH, 5), round(py / HEIGHT, 5)]


# ---------------------------------------------------------------- 数据

POLITIES = [
    ('pol_firenze', '佛罗伦萨共和国', 'Repubblica di Firenze', 'republic'),
    ('pol_siena', '锡耶纳共和国', 'Repubblica di Siena', 'republic'),
    ('pol_lucca', '卢卡共和国', 'Repubblica di Lucca', 'republic'),
    ('pol_piombino', '皮翁比奥领主国', 'Signoria di Piombino', 'signoria'),
    ('pol_malaspina', '马拉斯皮纳领地', 'Marchesato Malaspina', 'feudal'),
]

PROVINCES = [
    ('prov_firenze', '佛罗伦萨城郊', 'pol_firenze'),
    ('prov_mugello', '穆杰罗', 'pol_firenze'),
    ('prov_valdarno', '瓦尔达尔诺上游', 'pol_firenze'),
    ('prov_chianti', '基安蒂', 'pol_firenze'),
    ('prov_valdelsa', '埃尔萨谷', 'pol_firenze'),
    ('prov_pisa', '比萨平原', 'pol_firenze'),
    ('prov_arezzo', '阿雷佐', 'pol_firenze'),
    ('prov_valdichiana', '瓦尔迪基亚纳', 'pol_firenze'),
    ('prov_pistoia', '皮斯托亚山地', 'pol_firenze'),
    ('prov_volterra', '沃尔泰拉', 'pol_firenze'),
    ('prov_siena', '锡耶纳城郊', 'pol_siena'),
    ('prov_crete', '克里特荒原', 'pol_siena'),
    ('prov_valdorcia', '奥尔恰谷', 'pol_siena'),
    ('prov_maremma', '马雷马', 'pol_siena'),
    ('prov_lucca', '卢卡平原', 'pol_lucca'),
    ('prov_garfagnana', '加尔法尼亚纳', 'pol_lucca'),
    ('prov_piombino', '皮翁比奥沿海', 'pol_piombino'),
    ('prov_malaspina', '马萨-卡拉拉', 'pol_malaspina'),
]

# 与欧洲图的衔接：欧洲图节点 id -> 本图节点 id。
# 欧洲图里属于 reg_tuscany 的 7 个节点，各自对应本图的一个地点。
LINKS = [
    ('loc_florence', 'loc_fi_florence'),
    ('loc_pisa', 'loc_pi_pisa'),
    ('loc_siena', 'loc_si_siena'),
    ('loc_lucca', 'loc_lu_lucca'),
    ('loc_arezzo', 'loc_ar_arezzo'),
    ('loc_sangimignano', 'loc_el_sangimignano'),
    ('loc_poggibonsi', 'loc_el_poggibonsi'),
]

# (id, 中文, 当地名, lon, lat, 类型, 等级, 政体, 行省, 地形)
NODES = [
    # 佛罗伦萨与城郊
    ('loc_fi_florence', '佛罗伦萨', 'Firenze', 11.2558, 43.7696, 'capital', 'A', 'pol_firenze', 'prov_firenze', 'plain'),
    ('loc_fi_fiesole', '菲耶索莱', 'Fiesole', 11.2940, 43.8070, 'town', 'C', 'pol_firenze', 'prov_firenze', 'hill'),
    ('loc_fi_sesto', '塞斯托', 'Sesto Fiorentino', 11.2000, 43.8300, 'village', 'D', 'pol_firenze', 'prov_firenze', 'plain'),
    ('loc_fi_calenzano', '卡伦扎诺', 'Calenzano', 11.1600, 43.8700, 'village', 'D', 'pol_firenze', 'prov_firenze', 'hill'),
    ('loc_fi_impruneta', '因普鲁内塔', 'Impruneta', 11.2500, 43.6800, 'village', 'D', 'pol_firenze', 'prov_firenze', 'hill'),
    ('loc_fi_pontassieve', '蓬塔谢韦', 'Pontassieve', 11.4400, 43.7700, 'town', 'C', 'pol_firenze', 'prov_firenze', 'hill'),
    ('loc_fi_incisa', '因奇萨', 'Incisa', 11.4500, 43.6600, 'village', 'D', 'pol_firenze', 'prov_valdarno', 'hill'),
    # 穆杰罗
    ('loc_mu_borgo', '博尔戈圣洛伦佐', 'Borgo San Lorenzo', 11.3900, 43.9600, 'town', 'C', 'pol_firenze', 'prov_mugello', 'hill'),
    ('loc_mu_scarperia', '斯卡尔佩里亚', 'Scarperia', 11.3500, 44.0000, 'town', 'C', 'pol_firenze', 'prov_mugello', 'hill'),
    ('loc_mu_firenzuola', '菲伦佐拉', 'Firenzuola', 11.3800, 44.1200, 'castle', 'C', 'pol_firenze', 'prov_mugello', 'mountain'),
    ('loc_mu_barberino', '巴尔贝里诺', 'Barberino di Mugello', 11.2400, 44.0000, 'village', 'D', 'pol_firenze', 'prov_mugello', 'hill'),
    ('loc_mu_marradi', '马拉迪', 'Marradi', 11.6100, 44.0800, 'village', 'D', 'pol_firenze', 'prov_mugello', 'mountain'),
    # 瓦尔达尔诺
    ('loc_va_figline', '菲利内', 'Figline Valdarno', 11.4700, 43.6200, 'town', 'C', 'pol_firenze', 'prov_valdarno', 'plain'),
    ('loc_va_sangiovanni', '圣乔瓦尼', 'San Giovanni Valdarno', 11.5300, 43.5700, 'town', 'C', 'pol_firenze', 'prov_valdarno', 'plain'),
    ('loc_va_montevarchi', '蒙特瓦尔基', 'Montevarchi', 11.5700, 43.5300, 'town', 'C', 'pol_firenze', 'prov_valdarno', 'plain'),
    ('loc_va_laterina', '拉泰里纳', 'Laterina', 11.7200, 43.5100, 'castle', 'C', 'pol_firenze', 'prov_valdarno', 'hill'),
    # 基安蒂与埃尔萨谷
    ('loc_ch_greve', '格雷韦', 'Greve in Chianti', 11.3100, 43.5800, 'village', 'D', 'pol_firenze', 'prov_chianti', 'hill'),
    ('loc_ch_panzano', '潘扎诺', 'Panzano', 11.3200, 43.5400, 'village', 'D', 'pol_firenze', 'prov_chianti', 'hill'),
    ('loc_ch_castellina', '卡斯泰利纳', 'Castellina in Chianti', 11.2900, 43.4700, 'castle', 'C', 'pol_firenze', 'prov_chianti', 'hill'),
    ('loc_ch_rada', '拉达', 'Radda in Chianti', 11.3500, 43.4900, 'village', 'D', 'pol_firenze', 'prov_chianti', 'hill'),
    ('loc_el_certaldo', '切尔塔尔', 'Certaldo', 11.0400, 43.5500, 'town', 'C', 'pol_firenze', 'prov_valdelsa', 'hill'),
    ('loc_el_castelfiorentino', '蒙特卢波', 'Castelfiorentino', 10.9700, 43.6100, 'town', 'C', 'pol_firenze', 'prov_valdelsa', 'hill'),
    ('loc_el_sangimignano', '圣吉米尼亚诺', 'San Gimignano', 11.0430, 43.4680, 'town', 'B', 'pol_firenze', 'prov_valdelsa', 'hill'),
    ('loc_el_poggibonsi', '波吉邦西', 'Poggibonsi', 11.1500, 43.4700, 'town', 'C', 'pol_firenze', 'prov_valdelsa', 'plain'),
    ('loc_el_colle', '科莱', 'Colle di Val d Elsa', 11.1300, 43.3700, 'town', 'C', 'pol_firenze', 'prov_valdelsa', 'hill'),
    ('loc_el_monteriggioni', '蒙特里焦尼', 'Monteriggioni', 11.2200, 43.3900, 'castle', 'B', 'pol_firenze', 'prov_valdelsa', 'hill'),
    # 比萨平原
    ('loc_pi_pisa', '比萨', 'Pisa', 10.4000, 43.7200, 'city', 'A', 'pol_firenze', 'prov_pisa', 'plain'),
    ('loc_pi_livorno', '里窝那', 'Livorno', 10.3100, 43.5500, 'port', 'C', 'pol_firenze', 'prov_pisa', 'coast'),
    ('loc_pi_pontedera', '蓬泰代拉', 'Pontedera', 10.6300, 43.6600, 'town', 'C', 'pol_firenze', 'prov_pisa', 'plain'),
    ('loc_pi_cascina', '卡希纳', 'Cascina', 10.5000, 43.6800, 'town', 'C', 'pol_firenze', 'prov_pisa', 'plain'),
    ('loc_pi_vicopisano', '维科皮萨诺', 'Vicopisano', 10.5800, 43.7000, 'village', 'D', 'pol_firenze', 'prov_pisa', 'hill'),
    ('loc_pi_sanminiat', '圣米尼亚托', 'San Miniato', 10.8500, 43.6800, 'town', 'C', 'pol_firenze', 'prov_pisa', 'hill'),
    ('loc_pi_fucecchio', '富切基奥', 'Fucecchio', 10.8000, 43.7300, 'town', 'C', 'pol_firenze', 'prov_pisa', 'plain'),
    ('loc_pi_empoli', '恩波利', 'Empoli', 10.9500, 43.7200, 'town', 'B', 'pol_firenze', 'prov_pisa', 'plain'),
    ('loc_pi_vinci', '芬奇', 'Vinci', 10.9600, 43.7800, 'village', 'D', 'pol_firenze', 'prov_pisa', 'hill'),
    # 皮斯托亚山地
    ('loc_pt_pistoia', '皮斯托亚', 'Pistoia', 10.9170, 43.9330, 'city', 'B', 'pol_firenze', 'prov_pistoia', 'plain'),
    ('loc_pt_prato', '普拉托', 'Prato', 11.0960, 43.8800, 'city', 'B', 'pol_firenze', 'prov_pistoia', 'plain'),
    ('loc_pt_sanmarcello', '圣马尔切洛', 'San Marcello', 10.7900, 44.0500, 'village', 'D', 'pol_firenze', 'prov_pistoia', 'mountain'),
    ('loc_pt_cutigliano', '库蒂利亚诺', 'Cutigliano', 10.7500, 44.1000, 'village', 'D', 'pol_firenze', 'prov_pistoia', 'mountain'),
    # 阿雷佐与瓦尔迪基亚纳
    ('loc_ar_arezzo', '阿雷佐', 'Arezzo', 11.8800, 43.4600, 'city', 'A', 'pol_firenze', 'prov_arezzo', 'hill'),
    ('loc_ar_castiglion', '卡斯蒂利翁', 'Castiglion Fiorentino', 11.9200, 43.3400, 'town', 'C', 'pol_firenze', 'prov_arezzo', 'hill'),
    ('loc_ar_cortona', '科尔托纳', 'Cortona', 11.9900, 43.2800, 'town', 'B', 'pol_firenze', 'prov_arezzo', 'hill'),
    ('loc_ar_lucignano', '卢奇尼亚诺', 'Lucignano', 11.7500, 43.2700, 'village', 'D', 'pol_firenze', 'prov_valdichiana', 'hill'),
    ('loc_ar_foiano', '福亚诺', 'Foiano della Chiana', 11.8200, 43.2600, 'village', 'D', 'pol_firenze', 'prov_valdichiana', 'plain'),
    ('loc_ar_montepulciano', '蒙特普尔恰诺', 'Montepulciano', 11.7900, 43.1000, 'town', 'B', 'pol_firenze', 'prov_valdichiana', 'hill'),
    ('loc_ar_chiusi', '基乌西', 'Chiusi', 11.9500, 43.0200, 'town', 'C', 'pol_firenze', 'prov_valdichiana', 'hill'),
    ('loc_ar_chianciano', '基安恰诺', 'Chianciano', 11.8300, 43.0600, 'village', 'D', 'pol_firenze', 'prov_valdichiana', 'hill'),
    ('loc_ar_sinalunga', '锡纳伦加', 'Sinalunga', 11.7500, 43.2100, 'village', 'D', 'pol_firenze', 'prov_valdichiana', 'hill'),
    # 沃尔泰拉
    ('loc_vo_volterra', '沃尔泰拉', 'Volterra', 10.8600, 43.4000, 'city', 'B', 'pol_firenze', 'prov_volterra', 'hill'),
    ('loc_vo_pomarance', '波马兰切', 'Pomarance', 10.8700, 43.3000, 'village', 'D', 'pol_firenze', 'prov_volterra', 'hill'),
    ('loc_vo_montecatini', '蒙特卡蒂尼', 'Montecatini Val di Cecina', 10.7500, 43.3900, 'village', 'D', 'pol_firenze', 'prov_volterra', 'hill'),
    ('loc_vo_lari', '拉里', 'Lari', 10.7000, 43.5700, 'castle', 'C', 'pol_firenze', 'prov_pisa', 'hill'),
    ('loc_vo_peccioli', '佩乔利', 'Peccioli', 10.7200, 43.5500, 'village', 'D', 'pol_firenze', 'prov_pisa', 'hill'),
    # 锡耶纳
    ('loc_si_siena', '锡耶纳', 'Siena', 11.3300, 43.3200, 'capital', 'A', 'pol_siena', 'prov_siena', 'hill'),
    ('loc_si_sovicille', '索维奇莱', 'Sovicille', 11.2300, 43.2800, 'village', 'D', 'pol_siena', 'prov_siena', 'hill'),
    ('loc_si_monteroni', '蒙特罗尼', 'Monteroni d Arbia', 11.4200, 43.2300, 'village', 'D', 'pol_siena', 'prov_crete', 'plain'),
    ('loc_si_asciano', '阿夏诺', 'Asciano', 11.5700, 43.2300, 'town', 'C', 'pol_siena', 'prov_crete', 'hill'),
    ('loc_si_buonconvento', '博恩孔文托', 'Buonconvento', 11.4800, 43.1300, 'village', 'D', 'pol_siena', 'prov_crete', 'plain'),
    ('loc_si_montalcino', '蒙塔尔奇诺', 'Montalcino', 11.4900, 43.0600, 'town', 'B', 'pol_siena', 'prov_valdorcia', 'hill'),
    ('loc_si_sanquirico', '圣奎里科', 'San Quirico', 11.6100, 43.0600, 'village', 'D', 'pol_siena', 'prov_valdorcia', 'hill'),
    ('loc_si_pienza', '皮恩扎', 'Pienza', 11.6800, 43.0800, 'village', 'D', 'pol_siena', 'prov_valdorcia', 'hill'),
    ('loc_si_radicofani', '拉迪科法尼', 'Radicofani', 11.7700, 42.9000, 'castle', 'C', 'pol_siena', 'prov_valdorcia', 'mountain'),
    ('loc_si_sancasciano', '圣卡夏诺', 'San Casciano dei Bagni', 11.8700, 42.8700, 'village', 'D', 'pol_siena', 'prov_valdorcia', 'hill'),
    ('loc_si_massamarittima', '马萨马里蒂马', 'Massa Marittima', 10.8900, 43.0500, 'town', 'B', 'pol_siena', 'prov_maremma', 'hill'),
    ('loc_si_grosseto', '格罗塞托', 'Grosseto', 11.1100, 42.7600, 'town', 'B', 'pol_siena', 'prov_maremma', 'plain'),
    ('loc_si_roccastrada', '罗卡斯特拉达', 'Roccastrada', 11.1700, 43.0300, 'village', 'D', 'pol_siena', 'prov_maremma', 'hill'),
    ('loc_si_castiglione', '卡斯蒂利奥内', 'Castiglione della Pescaia', 10.8800, 42.7600, 'port', 'C', 'pol_siena', 'prov_maremma', 'coast'),
    ('loc_si_montieri', '蒙蒂耶里', 'Montieri', 11.0200, 43.1300, 'village', 'D', 'pol_siena', 'prov_maremma', 'hill'),
    ('loc_si_chiusdino', '基乌斯迪诺', 'Chiusdino', 11.0900, 43.1600, 'village', 'D', 'pol_siena', 'prov_maremma', 'hill'),
    # 卢卡与加尔法尼亚纳
    ('loc_lu_lucca', '卢卡', 'Lucca', 10.5000, 43.8430, 'capital', 'A', 'pol_lucca', 'prov_lucca', 'plain'),
    ('loc_lu_bagnidilucca', '卢卡温泉', 'Bagni di Lucca', 10.6000, 44.0100, 'village', 'D', 'pol_lucca', 'prov_garfagnana', 'mountain'),
    ('loc_lu_barga', '巴尔加', 'Barga', 10.4800, 44.0700, 'town', 'C', 'pol_lucca', 'prov_garfagnana', 'mountain'),
    ('loc_lu_castelnuovo', '卡斯泰尔诺沃', 'Castelnuovo di Garfagnana', 10.4100, 44.1100, 'town', 'C', 'pol_lucca', 'prov_garfagnana', 'mountain'),
    ('loc_lu_piazza', '皮亚扎', 'Piazza al Serchio', 10.2900, 44.1800, 'village', 'D', 'pol_lucca', 'prov_garfagnana', 'mountain'),
    ('loc_lu_viareggio', '维亚雷焦', 'Viareggio', 10.2500, 43.8700, 'port', 'C', 'pol_lucca', 'prov_lucca', 'coast'),
    ('loc_lu_pietrasanta', '彼得拉桑塔', 'Pietrasanta', 10.2300, 43.9500, 'town', 'C', 'pol_lucca', 'prov_lucca', 'plain'),
    ('loc_lu_camaiore', '卡迈奥雷', 'Camaiore', 10.3000, 43.9400, 'village', 'D', 'pol_lucca', 'prov_lucca', 'hill'),
    # 马萨-卡拉拉
    ('loc_ma_massa', '马萨', 'Massa', 10.1400, 44.0300, 'town', 'B', 'pol_malaspina', 'prov_malaspina', 'coast'),
    ('loc_ma_carrara', '卡拉拉', 'Carrara', 10.0600, 44.0800, 'town', 'C', 'pol_malaspina', 'prov_malaspina', 'mountain'),
    ('loc_ma_fivizzano', '菲维扎诺', 'Fivizzano', 10.1300, 44.2400, 'castle', 'C', 'pol_malaspina', 'prov_malaspina', 'mountain'),
    ('loc_ma_pontremoli', '蓬特雷莫利', 'Pontremoli', 9.8800, 44.3700, 'town', 'C', 'pol_malaspina', 'prov_malaspina', 'mountain'),
    ('loc_ma_aulla', '奥拉', 'Aulla', 9.9700, 44.2100, 'village', 'D', 'pol_malaspina', 'prov_malaspina', 'hill'),
    ('loc_ma_sarzana', '萨尔扎纳', 'Sarzana', 9.9600, 44.1100, 'town', 'C', 'pol_malaspina', 'prov_malaspina', 'plain'),
    # 皮翁比奥沿海
    ('loc_pb_piombino', '皮翁比奥', 'Piombino', 10.5200, 42.9300, 'port', 'B', 'pol_piombino', 'prov_piombino', 'coast'),
    ('loc_pb_suvereto', '苏韦雷托', 'Suvereto', 10.6800, 43.0800, 'village', 'D', 'pol_piombino', 'prov_piombino', 'hill'),
    ('loc_pb_campiglia', '坎皮利亚', 'Campiglia Marittima', 10.6200, 43.0300, 'village', 'D', 'pol_piombino', 'prov_piombino', 'hill'),
    ('loc_pb_follonica', '福洛尼卡', 'Follonica', 10.7600, 42.9200, 'village', 'D', 'pol_piombino', 'prov_piombino', 'coast'),
]

# 道路走廊（陆路）
LAND = [
    ['loc_ma_sarzana', 'loc_ma_aulla', 'loc_ma_pontremoli'],
    ['loc_ma_aulla', 'loc_ma_fivizzano'],
    ['loc_ma_sarzana', 'loc_ma_carrara', 'loc_ma_massa'],
    ['loc_ma_carrara', 'loc_lu_pietrasanta'],
    ['loc_lu_pietrasanta', 'loc_lu_camaiore', 'loc_lu_lucca'],
    ['loc_lu_viareggio', 'loc_lu_lucca'],
    ['loc_lu_lucca', 'loc_lu_bagnidilucca', 'loc_lu_barga', 'loc_lu_castelnuovo', 'loc_lu_piazza'],
    ['loc_lu_lucca', 'loc_pt_pistoia'],
    ['loc_lu_lucca', 'loc_pi_pisa'],
    ['loc_lu_lucca', 'loc_pi_empoli'],
    ['loc_pi_pisa', 'loc_pi_livorno'],
    ['loc_pi_pisa', 'loc_pi_pontedera', 'loc_pi_empoli'],
    ['loc_pi_pontedera', 'loc_pi_vicopisano', 'loc_pi_cascina', 'loc_pi_sanminiat'],
    ['loc_pi_cascina', 'loc_vo_lari'],
    ['loc_pi_sanminiat', 'loc_pi_fucecchio', 'loc_pi_empoli'],
    ['loc_pi_empoli', 'loc_pi_vinci'],
    ['loc_pi_empoli', 'loc_el_castelfiorentino', 'loc_el_certaldo', 'loc_el_poggibonsi'],
    ['loc_el_poggibonsi', 'loc_el_sangimignano'],
    ['loc_el_poggibonsi', 'loc_el_colle', 'loc_el_monteriggioni', 'loc_si_siena'],
    ['loc_si_siena', 'loc_si_sovicille', 'loc_si_montieri'],
    ['loc_si_siena', 'loc_si_monteroni', 'loc_si_asciano'],
    ['loc_si_asciano', 'loc_si_buonconvento', 'loc_si_montalcino'],
    ['loc_si_buonconvento', 'loc_si_sanquirico', 'loc_si_pienza'],
    ['loc_si_sanquirico', 'loc_si_radicofani', 'loc_si_sancasciano'],
    ['loc_si_montalcino', 'loc_si_grosseto'],
    ['loc_si_montieri', 'loc_si_massamarittima'],
    ['loc_si_massamarittima', 'loc_si_grosseto'],
    ['loc_si_grosseto', 'loc_si_castiglione'],
    ['loc_si_grosseto', 'loc_pb_follonica', 'loc_pb_piombino'],
    ['loc_fi_florence', 'loc_fi_fiesole'],
    ['loc_fi_florence', 'loc_fi_sesto', 'loc_pt_prato', 'loc_pt_pistoia'],
    ['loc_fi_florence', 'loc_fi_calenzano', 'loc_mu_barberino', 'loc_mu_borgo'],
    ['loc_mu_borgo', 'loc_mu_scarperia', 'loc_mu_firenzuola'],
    ['loc_mu_scarperia', 'loc_mu_marradi'],
    ['loc_fi_florence', 'loc_fi_impruneta', 'loc_ch_greve'],
    ['loc_ch_greve', 'loc_ch_panzano', 'loc_ch_rada', 'loc_ch_castellina', 'loc_el_poggibonsi'],
    ['loc_fi_florence', 'loc_fi_pontassieve', 'loc_va_figline', 'loc_va_sangiovanni', 'loc_va_montevarchi', 'loc_va_laterina', 'loc_ar_arezzo'],
    ['loc_ar_arezzo', 'loc_ar_castiglion', 'loc_ar_cortona'],
    ['loc_ar_arezzo', 'loc_ar_foiano', 'loc_ar_lucignano'],
    ['loc_ar_foiano', 'loc_ar_montepulciano', 'loc_ar_chianciano', 'loc_ar_chiusi'],
    ['loc_ar_lucignano', 'loc_ar_sinalunga'],
    ['loc_ar_montepulciano', 'loc_si_pienza'],
    ['loc_pt_pistoia', 'loc_pt_sanmarcello', 'loc_pt_cutigliano'],
    ['loc_vo_volterra', 'loc_el_colle'],
    ['loc_vo_volterra', 'loc_vo_pomarance', 'loc_vo_montecatini'],
    ['loc_vo_volterra', 'loc_pi_pontedera'],
    ['loc_vo_lari', 'loc_vo_peccioli', 'loc_vo_volterra'],
    ['loc_si_chiusdino', 'loc_si_montieri'],
    ['loc_si_roccastrada', 'loc_si_massamarittima'],
    ['loc_pb_suvereto', 'loc_pb_campiglia', 'loc_pb_follonica'],
    ['loc_fi_incisa', 'loc_va_figline'],
]

# 海路
SEA = [
    ['loc_pi_livorno', 'loc_pb_piombino'],
    ['loc_pb_piombino', 'loc_si_castiglione'],
    ['loc_lu_viareggio', 'loc_pi_livorno'],
    ['loc_ma_massa', 'loc_lu_viareggio'],
]

TERRAIN_KM_PER_DAY = {
    'plain': 32, 'hill': 26, 'coast': 28, 'mountain': 18, 'marsh': 14, 'sea': 85,
}
MAIN_ROAD_BONUS = 1.08   # 主干道按 1.08 倍速度折算
DANGER = {'plain': 1, 'hill': 2, 'coast': 2, 'mountain': 3, 'marsh': 2, 'sea': 2}

# 主干道：这些走廊上的边标记为 class=main，渲染时更粗更深
MAIN_CORRIDORS = [
    ['loc_pi_pisa', 'loc_pi_empoli', 'loc_el_poggibonsi', 'loc_el_monteriggioni', 'loc_si_siena'],
    ['loc_fi_florence', 'loc_fi_sesto', 'loc_pt_prato', 'loc_pt_pistoia', 'loc_lu_lucca'],
    ['loc_fi_florence', 'loc_fi_pontassieve', 'loc_va_figline', 'loc_va_montevarchi', 'loc_ar_arezzo'],
    ['loc_si_siena', 'loc_si_buonconvento', 'loc_si_sanquirico', 'loc_si_radicofani'],
    ['loc_lu_lucca', 'loc_pi_pisa'],
    ['loc_pi_pisa', 'loc_pi_livorno'],
]
MAIN_PAIRS = set()
for _c in MAIN_CORRIDORS:
    for _i in range(len(_c) - 1):
        MAIN_PAIRS.add(tuple(sorted((_c[_i], _c[_i + 1]))))

# 地点提供的服务，按类型给默认集合；这是**玩法设定**，不是史料记载
SERVICES_BY_TYPE = {
    'capital': ['market', 'tavern', 'smith', 'church', 'bank', 'garrison', 'court'],
    'city': ['market', 'tavern', 'smith', 'church', 'bank', 'garrison'],
    'town': ['market', 'tavern', 'smith', 'church'],
    'castle': ['garrison', 'smith', 'church'],
    'village': ['church', 'well'],
    'port': ['market', 'tavern', 'smith', 'church', 'harbor', 'warehouse'],
}

# 人口是量级估算，不是精确统计；A 级按城市给不同数
POPULATION = {'A': 20000, 'B': 5000, 'C': 1200, 'D': 250}
POP_OVERRIDES = {
    'loc_fi_florence': 40000,
    'loc_si_siena': 15000,
    'loc_pi_pisa': 10000,
    'loc_lu_lucca': 10000,
    'loc_ar_arezzo': 7000,
}
GARRISON = {'A': 400, 'B': 150, 'C': 40, 'D': 0}

# 按地形推断的主要出产（玩法用，非史料）
PRODUCES = {
    'plain': ['grain', 'wine'],
    'hill': ['wine', 'olive'],
    'mountain': ['timber', 'chestnut', 'wool'],
    'coast': ['fish', 'salt'],
    'marsh': ['fowl', 'reed'],
}
MARKET_PERIOD_DAYS = 7

# 分层显示：每个等级在什么缩放下开始出现
# 0 = 全欧洲视图，1 = 区域视图（托斯卡纳全境），2 = 局部视图（村镇级）
LOD_MIN_ZOOM = {'A': 0.0, 'B': 1.0, 'C': 1.5, 'D': 2.0}
LOD_ROAD_ZOOM = {'main': 0.0, 'secondary': 1.5}
RIVERS = [
    ('阿尔诺河', [(11.88, 43.46), (11.62, 43.60), (11.42, 43.71), (11.26, 43.77),
                (11.05, 43.76), (10.95, 43.72), (10.75, 43.72), (10.55, 43.70),
                (10.40, 43.72), (10.27, 43.67)]),
    ('翁布罗内河', [(11.56, 43.21), (11.45, 43.14), (11.30, 43.03), (11.16, 42.89),
                 (11.11, 42.76), (11.02, 42.67)]),
    ('塞尔基奥河', [(10.42, 44.18), (10.45, 44.05), (10.48, 43.94), (10.50, 43.84),
                 (10.42, 43.78), (10.33, 43.73)]),
    ('切奇纳河', [(10.92, 43.32), (10.78, 43.31), (10.62, 43.30), (10.50, 43.30)]),
]


def _stagger(base, key, spread=0.24):
    """给 lod_min_zoom 加确定性抖动。

    同一等级如果阈值完全相同，缩放时会让几十个对象在同一帧一起出现，
    观感上就是"啪一下全冒出来"。按 id 做稳定哈希错开 ±0.12。
    """
    h = 0
    for ch in str(key):
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    offset = ((h % 25) / 24.0 - 0.5) * spread
    return round(min(3.0, max(0.0, base + offset)), 2)


def haversine_km(lon1, lat1, lon2, lat2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def build():
    by_id = {}
    locations = []
    for (nid, name_zh, name_local, lon, lat, typ, tier, polity, province, terrain) in NODES:
        by_id[nid] = dict(lon=lon, lat=lat, terrain=terrain)
        services = list(SERVICES_BY_TYPE.get(typ, SERVICES_BY_TYPE['village']))
        locations.append(dict(
            id=nid, name_zh=name_zh, name_local=name_local, lon=lon, lat=lat,
            type=typ, tier=tier, polity_id=polity, province_id=province,
            region_id='reg_tuscany', terrain=terrain,
            map_norm=to_norm(lon, lat), confidence='B',
            services=services,
            market_period_days=MARKET_PERIOD_DAYS if 'market' in services else 0,
            population_estimate=POP_OVERRIDES.get(nid, POPULATION.get(tier, 250)),
            garrison_estimate=GARRISON.get(tier, 0),
            produces=PRODUCES.get(terrain, ['grain']),
            lod_min_zoom=_stagger(LOD_MIN_ZOOM.get(tier, 2.0), nid),
        ))

    roads = []
    seen = set()
    idx = 0
    for corridor, mode in [(c, 'land') for c in LAND] + [(c, 'sea') for c in SEA]:
        for i in range(len(corridor) - 1):
            a, b = corridor[i], corridor[i + 1]
            if a not in by_id or b not in by_id:
                continue
            key = tuple(sorted((a, b))) + (mode,)
            if key in seen:
                continue
            seen.add(key)
            A, B = by_id[a], by_id[b]
            km = haversine_km(A['lon'], A['lat'], B['lon'], B['lat'])
            terrain = 'sea' if mode == 'sea' else A['terrain']
            is_main = tuple(sorted((a, b))) in MAIN_PAIRS
            speed = TERRAIN_KM_PER_DAY.get(terrain, 28)
            if is_main and mode == 'land':
                speed *= MAIN_ROAD_BONUS
            # 用小数天：短途不该被"最少 1 天"反复向上取整，否则总时长会翻几倍
            days = max(0.2, round(km / speed, 2))
            idx += 1
            roads.append(dict(
                id='t_road_%04d' % idx, from_id=a, to_id=b, mode=mode,
                km=round(km, 1), days=days, terrain=terrain,
                danger=DANGER.get(terrain, 2), seasonal=False, waypoints=[],
                **{'class': 'main' if is_main else 'secondary'},
                lod_min_zoom=_stagger(LOD_ROAD_ZOOM.get('main' if is_main else 'secondary', 1.5), a + b, 0.6),
            ))

    meta = dict(
        schema_version='toscana-1',
        title='新纪元 · 托斯卡纳沙盘 1450',
        era=1450,
        source='公开地名的近似经纬度，非测绘成果',
        crs=dict(source='EPSG:4326', projection='lambert_conformal_conic', params=LCC),
        bounds=BOUNDS,
        texture=dict(width=WIDTH, height=HEIGHT, file='art/toscana_1450.png'),
        units=dict(distance='km', time='day'),
        counts=dict(locations=len(locations), roads=len(roads),
                    polities=len(POLITIES), provinces=len(PROVINCES)),
    )
    polities = [dict(id=i, name_zh=z, name_local=l, type=t, capital_id=None)
                for (i, z, l, t) in POLITIES]
    capitals = {p['polity_id']: p['id'] for p in locations if p['tier'] == 'A'}
    for p in polities:
        p['capital_id'] = capitals.get(p['id'])
    provinces = [dict(id=i, name_zh=z, polity_id=pol, region_id='reg_tuscany')
                 for (i, z, pol) in PROVINCES]
    return meta, polities, provinces, locations, roads


def write_json():
    os.makedirs(DATA, exist_ok=True)
    meta, polities, provinces, locations, roads = build()
    link = dict(
        schema_version='link-1',
        europe_region_id='reg_tuscany',
        europe_data='docs/大地图/data',
        toscana_data='docs/大地图/toscana/data',
        default_entry='loc_fi_florence',
        default_exit='loc_florence',
        entries=[dict(europe_location_id=e, toscana_location_id=t) for (e, t) in LINKS],
        rules=dict(
            enter='在欧洲图选中 reg_tuscany 的地点后，按地点 id 查 entries；命中则切到本图对应节点。',
            exit='在本图到达某个有欧洲对应节点的地点时，可退出到欧洲图；无对应则回 default_exit。',
            unknown='查不到对应时应停留在原图并提示，不得静默传送到 default。',
        ),
    )
    for name, obj in (('meta', meta), ('polities', polities), ('provinces', provinces),
                      ('locations', locations), ('roads', roads), ('link', link)):
        with io.open(os.path.join(DATA, name + '.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
    print('地点 %d / 道路 %d / 政体 %d / 行省 %d / 衔接 %d' %
          (len(locations), len(roads), len(polities), len(provinces), len(LINKS)))
    return meta, polities, provinces, locations, roads


SEA_TOP = (140, 172, 188)
SEA_BOTTOM = (92, 124, 146)
SEA_COLOR = (116, 150, 168)
COAST_STROKE = (78, 104, 122)
# 生物群系配色：让平原/丘陵/山地/海岸/沼泽在图上分得开
BIOME = {
    'plain': (188, 196, 136),
    'coast': (212, 198, 154),
    'hill': (158, 156, 102),
    'mountain': (138, 120, 98),
    'marsh': (126, 144, 102),
}
RIVER_COLOR = (120, 150, 170)
ROAD_COLOR = (139, 94, 60)
ROAD_MAIN = (108, 68, 42)
SEA_ROUTE_COLOR = (70, 105, 135)
INK = (60, 50, 40)

POLITY_COLOR = {
    'pol_firenze': (178, 58, 72),
    'pol_siena': (47, 93, 138),
    'pol_lucca': (123, 106, 58),
    'pol_piombino': (76, 122, 90),
    'pol_malaspina': (107, 91, 123),
}
TIER_R = {'A': 9, 'B': 7, 'C': 5.5, 'D': 4}


def _load(name):
    with io.open(os.path.join(ROOT, 'tools', 'map', 'source', name), encoding='utf-8') as f:
        return json.load(f)


def _rings(geom):
    if geom['type'] == 'Polygon':
        for ring in geom['coordinates']:
            yield ring
    elif geom['type'] == 'MultiPolygon':
        for poly in geom['coordinates']:
            for ring in poly:
                yield ring


def _lines(geom):
    if geom['type'] == 'LineString':
        yield geom['coordinates']
    elif geom['type'] == 'MultiLineString':
        for line in geom['coordinates']:
            yield line


def _in_bounds(ring):
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    return not (max(lons) < BOUNDS['west'] - 1 or min(lons) > BOUNDS['east'] + 1 or
                max(lats) < BOUNDS['south'] - 1 or min(lats) > BOUNDS['north'] + 1)


def _font(size):
    for path in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try:
            from PIL import ImageFont
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    from PIL import ImageFont
    return ImageFont.load_default()


def _terrain_layer(locations):
    """按节点地形做高斯核加权，得到生物群系色层 + 山体阴影 + 细微噪声。

    这不是高程或植被数据，是由 87 个地点的地形分类外推的示意。
    """
    import numpy as np
    from PIL import Image

    step = 8
    gw, gh = WIDTH // step, HEIGHT // step
    score_of = {'plain': 1.0, 'coast': 1.0, 'marsh': 1.1, 'hill': 2.0, 'mountain': 3.0}

    pts = []
    for l in locations:
        x, y = to_px(l['lon'], l['lat'])
        pts.append((x, y, np.array(BIOME.get(l['terrain'], BIOME['plain']), dtype=np.float64),
                    score_of.get(l['terrain'], 1.0)))

    xs = (np.arange(gw) * step + step / 2)[None, :, None]
    ys = (np.arange(gh) * step + step / 2)[:, None, None]
    px = np.array([[p[0], p[1]] for p in pts])[None, None, :, :]
    d2 = (xs - px[..., 0]) ** 2 + (ys - px[..., 1]) ** 2
    w = np.exp(-d2 / (2.0 * 95.0 ** 2)) + 0.15 / (d2 + 2500.0)
    wsum = w.sum(axis=2, keepdims=True)

    colors = np.array([p[2] for p in pts]).reshape(1, 1, len(pts), 3)
    rgb = (w[..., None] * colors).sum(axis=2) / wsum

    scores = np.array([p[3] for p in pts]).reshape(1, 1, len(pts))
    score = (w * scores).sum(axis=2) / wsum.squeeze(-1)
    s = 1.0 + (score - 1.0) * 1.7

    # 细微噪声，避免大片死平
    rng = np.random.default_rng(1450)
    noise = rng.normal(0.0, 1.0, (gh, gw))
    for _ in range(2):
        noise = (noise + np.roll(noise, 1, 0) + np.roll(noise, 1, 1) +
                 np.roll(noise, -1, 0) + np.roll(noise, -1, 1)) / 5.0
    rgb = rgb * (1.0 + 0.022 * noise[..., None])

    # 伪森林：在丘陵/山地上按另一层噪声生成深绿斑块（示意，不是植被数据）
    rng2 = np.random.default_rng(88)
    fn = rng2.normal(0.0, 1.0, (gh, gw))
    for _ in range(3):
        fn = (fn + np.roll(fn, 1, 0) + np.roll(fn, 1, 1) +
              np.roll(fn, -1, 0) + np.roll(fn, -1, 1)) / 5.0
    fn = (fn - fn.min()) / (fn.max() - fn.min() + 1e-9)
    hills = np.clip((score - 1.45) / 0.6, 0.0, 1.0)
    forest_alpha = np.clip((fn - 0.52) * 3.2, 0.0, 1.0) * hills * 0.45
    forest_rgb = np.array((82, 102, 66), dtype=np.float64)
    rgb = rgb * (1 - forest_alpha[..., None]) + forest_rgb * forest_alpha[..., None]

    # 山体阴影：光源在西北，坡面朝光则亮、背光则暗
    gy_grad, gx_grad = np.gradient(s)
    relief = -(gx_grad * 0.75 + gy_grad * 0.75)
    scale = np.percentile(np.abs(relief), 98) or 1.0
    relief = np.clip(relief / scale, -1.0, 1.0)
    rgb = rgb * (1.0 + 0.26 * relief)[..., None]

    small = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    return small.resize((WIDTH, HEIGHT), Image.BILINEAR)


# 政体色系：同一政体的行省用同一色相，靠明度区分（十字军之王的做法）
POLITY_HUE = {
    'pol_firenze': (186, 74, 84),
    'pol_siena': (62, 104, 152),
    'pol_lucca': (156, 132, 72),
    'pol_piombino': (84, 132, 100),
    'pol_malaspina': (120, 100, 140),
}


def _province_colors(provinces):
    """给每个行省一个颜色：同政体同色相，按该政体内序号调明度。"""
    counters = {}
    colors = []
    for p in provinces:
        pol = p.get('polity_id')
        base = POLITY_HUE.get(pol, (150, 145, 135))
        k = counters.get(pol, 0)
        counters[pol] = k + 1
        # 在 0.78–1.18 之间循环调明度
        f = 0.78 + (k % 4) * 0.13
        colors.append(tuple(int(min(255, c * f)) for c in base))
    return colors


def _province_layers(locations, provinces, prov_colors, group_of=None):
    """按最近地点把陆地划成行省色块，并生成省界遮罩。

    如果 build_province_terrain.py 已生成地形加权的划分（province_lcc.npz），优先用它，
    边界会沿山脊与河谷，而不是两点连线。
    """
    import numpy as np
    from PIL import Image

    step = 2
    gw, gh = WIDTH // step, HEIGHT // step
    pid = {p['id']: i for i, p in enumerate(provinces)}
    pts = []
    for l in locations:
        x, y = to_px(l['lon'], l['lat'])
        pts.append((x, y, pid.get(l['province_id'], 0)))
    xy = np.array([[p[0], p[1]] for p in pts], dtype=np.float64)
    pidx = np.array([p[2] for p in pts], dtype=np.int16)

    xs = (np.arange(gw) * step + step / 2)[None, :]
    ys = (np.arange(gh) * step + step / 2)[:, None]
    grid = None
    lcc_path = os.path.join(OUT, 'terrain', 'province_lcc.npz')
    if os.path.exists(lcc_path):
        arr = np.load(lcc_path)['labels']
        if arr.shape == (gh, gw):
            grid = arr.astype(np.int16)
        elif gh % arr.shape[0] == 0 and gw % arr.shape[1] == 0:
            # 地形加权的划分分辨率更低，按整数倍放大保留它沿山脊的走向
            ry, rx = gh // arr.shape[0], gw // arr.shape[1]
            grid = np.repeat(np.repeat(arr, ry, axis=0), rx, axis=1).astype(np.int16)
            if grid.shape != (gh, gw):
                grid = None
    if grid is None:
        # 分块算最近地点，避免一次开出几百 MB 的距离矩阵
        grid = np.zeros((gh, gw), dtype=np.int16)
        for y0 in range(0, gh, 50):
            y1 = min(gh, y0 + 50)
            dy = (ys[y0:y1] - xy[None, :, 1]) ** 2
            dx = (xs - xy[None, :, 0]) ** 2
            d = dy[:, :, None] + dx[None, :, :]
            grid[y0:y1] = pidx[np.argmin(d, axis=2)]

    cols = np.array(prov_colors, dtype=np.uint8)
    fill = Image.fromarray(cols[grid], 'RGB').resize((WIDTH, HEIGHT), Image.NEAREST)

    b = np.zeros_like(grid, dtype=bool)
    # 低缩放时按政体分组算边界，政体内部的行省界线不画
    if group_of is not None:
        gmap = np.array([group_of.get(p['id'], p['id']) for p in provinces], dtype=object)
        gid = gmap[grid]
    else:
        gid = grid
    b[:-1, :] |= gid[:-1, :] != gid[1:, :]
    b[:, :-1] |= gid[:, :-1] != gid[:, 1:]
    border = Image.fromarray((b * 255).astype(np.uint8), 'L').resize((WIDTH, HEIGHT), Image.NEAREST)
    return fill, border


def render(meta, polities, provinces, locations, roads, out_path, mode='polity', title=None,
           terrain_only=False, lod=3, show_labels=True, chrome=True, fill_only=False,
           fill_strength=0.22):
    """lod: 0=全欧洲（只显示首府）、1=区域（+城市）、2=局部（+城镇）、3=全部（+村庄）"""
    from PIL import Image, ImageDraw

    # 1. 陆地遮罩
    mask = Image.new('L', (WIDTH, HEIGHT), 0)
    mdr = ImageDraw.Draw(mask)
    land = _load('ne_50m_land.geojson')
    for feat in land['features']:
        for ring in _rings(feat['geometry']):
            if not _in_bounds(ring):
                continue
            pts = [to_px(p[0], p[1]) for p in ring]
            if len(pts) > 2:
                mdr.polygon(pts, fill=255)

    # 2. 地形层压到陆地上（海面用上下渐变的底色）
    import numpy as np
    grad = np.linspace(0.0, 1.0, HEIGHT)[:, None, None]
    sea = (np.array(SEA_TOP, dtype=np.float64) * (1 - grad) +
           np.array(SEA_BOTTOM, dtype=np.float64) * grad) * np.ones((1, WIDTH, 1))
    img = Image.fromarray(np.clip(sea, 0, 255).astype(np.uint8), 'RGB')
    # 地形底图：优先用由 DEM 派生的 splat + hillshade 合成（2D 与 3D 同一套地表）
    tl_path = os.path.join(OUT, 'terrain', 'terrain_lcc.png')
    if os.path.exists(tl_path):
        tl = Image.open(tl_path).convert('RGB').resize((WIDTH, HEIGHT), Image.LANCZOS)
        img.paste(tl, (0, 0), mask)
    else:
        img.paste(_terrain_layer(locations), (0, 0), mask)

    # 2a. 用真实 DEM 的山体阴影压出起伏（只在陆地上），替代原来纯插值的平地形
    hs_path = os.path.join(OUT, 'terrain', 'hillshade_lcc.png')
    if os.path.exists(hs_path):
        hs = Image.open(hs_path).convert('L').resize((WIDTH, HEIGHT), Image.BILINEAR)
        hsa = np.asarray(hs, dtype=np.float32) / 255.0
        fac = 0.58 + 0.62 * hsa
        base_arr = np.asarray(img, dtype=np.float32)
        land_arr = np.asarray(mask, dtype=np.float32) / 255.0
        shaded = base_arr * fac[..., None]
        img = Image.fromarray(np.clip(base_arr * (1 - land_arr[..., None]) +
                                      shaded * land_arr[..., None], 0, 255).astype(np.uint8), 'RGB')

    # 2b. 行省图层：色块 + 省界（只压在陆地上）
    prov_colors = _province_colors(provinces)
    if mode == 'province' and lod <= 0:
        # 全欧洲视图只表现政体：同一政体的行省用同一色，边界只画在政体之间
        prov_colors = [POLITY_HUE.get(p.get('polity_id'), (150, 145, 135)) for p in provinces]
        group_of = {p['id']: p.get('polity_id') for p in provinces}
    else:
        group_of = None
    if mode == 'province':
        fill, border = _province_layers(locations, provinces, prov_colors, group_of)
        img = Image.composite(Image.blend(img, fill, fill_strength), img, mask)
        # 省界只在陆地上画。边界来自低分辨率网格，放大后会变成 8 像素宽的带子，
        # 先用腐蚀收细，再做斜向断点虚线，避免看起来像一堵墙。
        if not fill_only:
            border = Image.composite(border, Image.new('L', (WIDTH, HEIGHT), 0), mask)
            # 1/2 分辨率下边界只有 2px，再做腐蚀会整条消失；直接保留并靠虚线减淡
            # 2px 宽的边框经不起任何腐蚀，直接保留原始边界
            arr = np.array(border)
            yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
            dash = ((xx + yy) // 10) % 2 == 0
            arr = np.where(dash, arr, 0).astype(np.uint8)
            border = Image.fromarray(arr, 'L')
            border_layer = Image.new('RGB', (WIDTH, HEIGHT), (62, 54, 44))
            img = Image.composite(border_layer, img, border)

    dr = ImageDraw.Draw(img)

    if fill_only:
        img.save(out_path)
        print('已输出', out_path)
        return

    # 2c. 海岸线描边
    for feat in land['features']:
        for ring in _rings(feat['geometry']):
            if not _in_bounds(ring):
                continue
            pts = [to_px(p[0], p[1]) for p in ring]
            if len(pts) > 2:
                dr.line(pts + [pts[0]], fill=COAST_STROKE, width=2)

    # 3. 水体
    lakes = _load('ne_50m_lakes.geojson')
    for feat in lakes['features']:
        for ring in _rings(feat['geometry']):
            if not _in_bounds(ring):
                continue
            pts = [to_px(p[0], p[1]) for p in ring]
            if len(pts) > 2:
                dr.polygon(pts, fill=(168, 188, 198))

    rivers = _load('ne_50m_rivers_lake_centerlines.geojson')
    for feat in rivers['features']:
        for line in _lines(feat['geometry']):
            if not _in_bounds(line):
                continue
            pts = [to_px(p[0], p[1]) for p in line]
            if len(pts) > 1:
                dr.line(pts, fill=RIVER_COLOR, width=2)

    # 主要河流（手工勾勒）
    for name, raw in RIVERS:
        pts = [to_px(lon, lat) for (lon, lat) in raw]
        dr.line(pts, fill=(96, 132, 158), width=5)
        if not terrain_only:
            mid = pts[len(pts) // 2]
            dr.text((mid[0] + 6, mid[1] + 3), name, fill=(64, 96, 122), font=_font(15))

    # 4. 经纬网（仅成品图）
    grid_font = _font(14)
    if not terrain_only:
        lon = math.ceil(BOUNDS['west'] * 2) / 2
        while lon < BOUNDS['east']:
            x = to_px(lon, BOUNDS['south'])[0]
            dr.line([(x, 74), (x, HEIGHT - 40)], fill=(190, 186, 172), width=1)
            dr.text((x + 3, 78), '%.1fE' % lon, fill=(150, 145, 132), font=grid_font)
            lon += 0.5
        lat = math.ceil(BOUNDS['south'] * 2) / 2
        while lat < BOUNDS['north']:
            y = to_px(BOUNDS['west'], lat)[1]
            dr.line([(0, y), (WIDTH, y)], fill=(190, 186, 172), width=1)
            dr.text((4, y + 2), '%.1fN' % lat, fill=(150, 145, 132), font=grid_font)
            lat += 0.5

    # 5. 道路
    by_id = {l['id']: l for l in locations}
    for r in roads:
        if r.get('lod_min_zoom', 0.0) > lod:
            continue
        a, b = by_id.get(r['from_id']), by_id.get(r['to_id'])
        if not a or not b:
            continue
        p1 = to_px(a['lon'], a['lat'])
        p2 = to_px(b['lon'], b['lat'])
        if r['mode'] == 'sea':
            total = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            if total <= 1:
                continue
            steps = max(1, int(total / 16))
            for i in range(0, steps, 2):
                t0, t1 = i / steps, min(1.0, (i + 1) / steps)
                dr.line([(p1[0] + (p2[0] - p1[0]) * t0, p1[1] + (p2[1] - p1[1]) * t0),
                         (p1[0] + (p2[0] - p1[0]) * t1, p1[1] + (p2[1] - p1[1]) * t1)],
                        fill=SEA_ROUTE_COLOR, width=3)
        else:
            is_main = r.get('class') == 'main'
            dr.line([p1, p2], fill=ROAD_MAIN if is_main else ROAD_COLOR,
                    width=4 if is_main else 2)

    # 6. 节点
    palette = [(200, 170, 140), (170, 190, 160), (180, 170, 200), (210, 180, 160),
               (160, 185, 200), (195, 190, 150), (185, 165, 185), (170, 200, 185)]
    prov_color = {p['id']: prov_colors[i] for i, p in enumerate(provinces)}

    # 按类型画分级图标：首府/城市=带环圆点，城镇=小圆，城堡=菱形，港口=三角，村庄=小点
    def _marker(dr, x, y, r, typ, color, ink=(40, 34, 28)):
        if typ == 'castle':
            dr.polygon([(x, y - r * 1.25), (x + r * 1.25, y), (x, y + r * 1.25), (x - r * 1.25, y)],
                       fill=color, outline=ink)
        elif typ == 'port':
            dr.polygon([(x, y - r * 1.2), (x + r * 1.25, y + r), (x - r * 1.25, y + r)],
                       fill=color, outline=ink)
        elif typ == 'capital':
            dr.ellipse([x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35], fill=(250, 246, 234))
            dr.ellipse([x - r * 1.05, y - r * 1.05, x + r * 1.05, y + r * 1.05], fill=color, outline=ink)
            dr.ellipse([x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42], fill=ink)
        elif typ == 'city':
            dr.ellipse([x - r * 1.2, y - r * 1.2, x + r * 1.2, y + r * 1.2], fill=(250, 246, 234))
            dr.ellipse([x - r * 0.95, y - r * 0.95, x + r * 0.95, y + r * 0.95], fill=color, outline=ink)
        elif typ == 'town':
            dr.ellipse([x - r * 1.05, y - r * 1.05, x + r * 1.05, y + r * 1.05], fill=(250, 246, 234))
            dr.ellipse([x - r * 0.78, y - r * 0.78, x + r * 0.78, y + r * 0.78], fill=color, outline=ink)
        else:
            dr.ellipse([x - r * 0.7, y - r * 0.7, x + r * 0.7, y + r * 0.7], fill=color, outline=ink)

    labels = []
    placed_ab = []
    for l in sorted(locations, key=lambda x: 'ABCD'.index(x['tier'])):
        max_zoom = l.get('lod_min_zoom', 0.0)
        # lod 0/1/2/3 对应可见的 lod_min_zoom 上限
        if max_zoom > lod:
            continue
        x, y = to_px(l['lon'], l['lat'])
        r = TIER_R.get(l['tier'], 4) * (1.35 if lod <= 0 else (1.15 if lod == 1 else 1.0))
        color = prov_color.get(l['province_id'], (150, 150, 150)) if mode == 'province' \
            else POLITY_COLOR.get(l['polity_id'], (120, 120, 120))
        if not terrain_only:
            _marker(dr, x, y, r, l['type'], color)

        if terrain_only or l['tier'] not in ('A', 'B', 'C'):
            continue
        # C 级村庄如果紧贴重要城镇，就不标，避免糊成一团
        if l['tier'] == 'C' and any(math.hypot(x - px, y - py) < 30 for (px, py) in placed_ab):
            continue
        fs = 22 if l['tier'] == 'A' else (17 if l['tier'] == 'B' else 15)
        if lod <= 0:
            fs = int(fs * 1.25)
        elif lod == 1:
            fs = int(fs * 1.1)
        text = l['name_zh']
        tw = len(text) * fs * 0.98
        th = fs + 4
        # 依次尝试右、左、上、下、右上、左上，取第一个不压别人的位置
        cands = [
            (x + r + 4, y - th / 2),
            (x - r - 4 - tw, y - th / 2),
            (x - tw / 2, y - r - th - 2),
            (x - tw / 2, y + r + 4),
            (x + r + 4, y - r - th - 2),
            (x - r - 4 - tw, y - r - th - 2),
        ]
        placed = None
        for (bx, by) in cands:
            box = (bx, by, bx + tw, by + th)
            if box[0] < 4 or box[2] > WIDTH - 4 or box[1] < 78 or box[3] > HEIGHT - 42:
                continue
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in labels):
                continue
            placed = box
            break
        if not placed:
            continue
        labels.append(placed)
        # 先画深色描边再画文字，浅色地形上也读得清
        if show_labels:
            dr.text((placed[0] + 1, placed[1] + 1), text, fill=(250, 246, 234), font=_font(fs))
            dr.text((placed[0], placed[1]), text, fill=INK, font=_font(fs))
        if l['tier'] in ('A', 'B'):
            placed_ab.append((x, y))
        # 引线：位置明显偏离默认右侧时，画一条细线指回节点
        if abs(placed[1] - (y - th / 2)) > 3 or abs(placed[0] - (x + r + 4)) > 3:
            lx = placed[0] if placed[0] > x else placed[2]
            ly = (placed[1] + placed[3]) / 2
            dr.line([(x + r * 0.9, y), (lx, ly)], fill=(125, 115, 100), width=1)

    # 7. 政体图例（行省模式）
    if mode == 'province' and not terrain_only:
        lh = 26
        box_h = lh * len(polities) + 22
        lx, ly = 26, HEIGHT - 50 - box_h
        dr.rectangle([lx, ly, lx + 230, ly + box_h], fill=(250, 246, 234), outline=(120, 110, 95))
        for i, p in enumerate(polities):
            yy = ly + 12 + i * lh
            dr.rectangle([lx + 12, yy, lx + 30, yy + 16],
                         fill=POLITY_HUE.get(p['id'], (150, 150, 150)), outline=(60, 50, 40))
            dr.text((lx + 40, yy - 2), p['name_zh'], fill=INK, font=_font(16))

    # 8. 比例尺与标题（纯地形贴图模式不画这些）
    if not terrain_only:
        km_per_px = haversine_km(10.0, 43.4, 10.0 + 0.1, 43.4) / max(
            1e-6, abs(to_px(10.1, 43.4)[0] - to_px(10.0, 43.4)[0]))
        bar_km = 20
        bar_px = bar_km / km_per_px
        bx, by = WIDTH - 40 - bar_px, HEIGHT - 46
        dr.line([(bx, by), (bx + bar_px, by)], fill=INK, width=4)
        dr.line([(bx, by - 6), (bx, by + 6)], fill=INK, width=4)
        dr.line([(bx + bar_px, by - 6), (bx + bar_px, by + 6)], fill=INK, width=4)
        dr.text((bx, by - 26), '%d km' % bar_km, fill=INK, font=_font(16))

        if chrome:
            dr.rectangle([0, 0, WIDTH, 74], fill=(28, 32, 38))
            dr.text((28, 18), title or '新纪元 · 托斯卡纳沙盘 1450', fill=(240, 232, 214), font=_font(34))
            dr.text((WIDTH - 430, 26), '按 E 进入地点 · 旅行消耗时间', fill=(180, 180, 170), font=_font(18))
        if chrome:
            dr.rectangle([0, HEIGHT - 38, WIDTH, HEIGHT], fill=(28, 32, 38))
            dr.text((28, HEIGHT - 30),
                '资料：公开地名近似坐标，非测绘；地形为 Terrarium DEM；道路为战略示意；省界为地形加权近似。',
                fill=(225, 220, 205), font=_font(15))

    img.save(out_path)
    print('已输出', out_path)


def write_manifest():
    """生成导入清单：文件大小与 sha256，便于 Codex 确认拷进 Unity 的是同一批。"""
    import hashlib
    items = []
    for name in ('meta', 'polities', 'provinces', 'locations', 'roads', 'link', 'encounters'):
        p = os.path.join(DATA, name + '.json')
        if not os.path.exists(p):
            continue
        blob = open(p, 'rb').read()
        items.append(dict(file='data/%s.json' % name, bytes=len(blob),
                          sha256=hashlib.sha256(blob).hexdigest()))
    for name in ('toscana_1450.png', 'toscana_1450_provinces.png', 'toscana_1450_terrain.png',
                 'lod_0_europe.png', 'lod_1_region.png', 'lod_2_local.png'):
        p = os.path.join(ART, name)
        if os.path.exists(p):
            blob = open(p, 'rb').read()
            items.append(dict(file='art/' + name, bytes=len(blob),
                              sha256=hashlib.sha256(blob).hexdigest()))
    manifest = dict(schema_version='manifest-1',
                    generated_by='tools/map/build_toscana_map.py',
                    files=items)
    with io.open(os.path.join(DATA, 'manifest.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print('已输出 manifest.json（%d 个文件）' % len(items))


if __name__ == '__main__':
    os.makedirs(ART, exist_ok=True)
    data = write_json()
    render(*data, os.path.join(ART, 'toscana_1450.png'), mode='polity')
    render(*data, os.path.join(ART, 'toscana_1450_provinces.png'), mode='province',
           title='新纪元 · 托斯卡纳行省 1450')
    # 纯地形贴图：给 3D 地形当材质，不含标题栏、标签、网格
    render(*data, os.path.join(ART, 'toscana_1450_terrain.png'), mode='polity',
           terrain_only=True)
    # 三档分层显示示意
    render(*data, os.path.join(ART, 'lod_0_europe.png'), mode='province',
           title='分层 0 · 全欧洲视图（只显示政体首府）', lod=0)
    render(*data, os.path.join(ART, 'lod_1_region.png'), mode='province',
           title='分层 1 · 区域视图（+ 城市与省界）', lod=1)
    render(*data, os.path.join(ART, 'lod_2_local.png'), mode='polity',
           title='分层 2 · 局部视图（+ 城镇、城堡、村庄）', lod=3)
    # 审查器专用：只含地形与政体填色的淡色层（供矢量叠加当底色）
    render(*data, os.path.join(ART, 'toscana_1450_fill.png'), mode='province',
           title=None, fill_only=True, fill_strength=0.45)
    # 审查器专用：不带文字标签的底图（标签由网页矢量叠加）
    render(*data, os.path.join(ART, 'toscana_1450_clean.png'), mode='province',
           title=None, show_labels=False, chrome=False)
    write_manifest()


