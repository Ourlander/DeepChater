// 一级地图矢量渲染：放大时用真实边界替代位图放大
// 依赖 vector_l1.js 提供的 window.VECTOR_L1
(function () {
  const D = window.VECTOR_L1;
  if (!D) { console.warn('缺少 vector_l1.js'); return; }

  const A = 6378137, E = Math.sqrt(1 - Math.pow(6356752.314245 / A, 2));
  const rad = Math.PI / 180;
  const l1 = D.lcc.lat1 * rad, l2 = D.lcc.lat2 * rad, l0 = D.lcc.lat0 * rad, lon0 = D.lcc.lon0 * rad;
  const m = p => Math.cos(p) / Math.sqrt(1 - E * E * Math.sin(p) ** 2);
  const t = p => Math.tan(Math.PI / 4 - p / 2) /
    Math.pow((1 - E * Math.sin(p)) / (1 + E * Math.sin(p)), E / 2);
  const n = (Math.log(m(l1)) - Math.log(m(l2))) / (Math.log(t(l1)) - Math.log(t(l2)));
  const F = m(l1) / Math.pow(t(l1), n);
  const rho0 = A * F * Math.pow(t(l0), n);

  function proj(lon, lat) {
    const phi = lat * rad, lam = lon * rad;
    const rho = A * F * Math.pow(t(phi), n);
    const th = n * (lam - lon0);
    return [rho * Math.sin(th), rho0 - rho * Math.cos(th)];
  }

  const B = D.bounds;
  const cs = [proj(B.west, B.south), proj(B.east, B.north),
              proj(B.west, B.north), proj(B.east, B.south)];
  const X0 = Math.min(...cs.map(c => c[0])), X1 = Math.max(...cs.map(c => c[0]));
  const Y0 = Math.min(...cs.map(c => c[1])), Y1 = Math.max(...cs.map(c => c[1]));

  let cache = { W: 0, H: 0, S: 1, OX: 0, OY: 0 };
  function fit(W, H) {
    if (cache.W === W && cache.H === H) return cache;
    const S = Math.min(W / (X1 - X0), H / (Y1 - Y0));
    cache = { W, H, S, OX: (W - (X1 - X0) * S) / 2, OY: (H - (Y1 - Y0) * S) / 2 };
    return cache;
  }

  // 经纬度 -> 底图像素坐标（与 Python 端同一套 LCC，保证和位图对齐）
  function imageXY(lon, lat, W, H) {
    const c = fit(W, H);
    const p = proj(lon, lat);
    return [(p[0] - X0) * c.S + c.OX, H - ((p[1] - Y0) * c.S + c.OY)];
  }

  window.VEC = { imageXY, proj, data: D };

  // 通用 LCC：给二级/三级的经纬度叠加用（传自己的 bounds）
  const fitCache = new Map();
  window.LCC = {
    imageXY(lon, lat, W, H, bounds) {
      const p = proj(lon, lat);
      const cs = [proj(bounds[0], bounds[1]), proj(bounds[2], bounds[3]),
                  proj(bounds[0], bounds[3]), proj(bounds[2], bounds[1])];
      const x0 = Math.min(...cs.map(c => c[0])), x1 = Math.max(...cs.map(c => c[0]));
      const y0 = Math.min(...cs.map(c => c[1])), y1 = Math.max(...cs.map(c => c[1]));
      const key = bounds.join(',') + '|' + W + 'x' + H;
      let c = fitCache.get(key);
      if (!c) {
        const S = Math.min(W / (x1 - x0), H / (y1 - y0));
        c = { S, OX: (W - (x1 - x0) * S) / 2, OY: (H - (y1 - y0) * S) / 2, x0, y0 };
        fitCache.set(key, c);
      }
      return [(p[0] - c.x0) * c.S + c.OX, H - ((p[1] - c.y0) * c.S + c.OY)];
    }
  };
})();
