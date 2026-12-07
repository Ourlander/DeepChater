// 兵人系统演示渲染：单位允许野外任意位置，按经纬度投影到图上
// 依赖 units.js（window.UNITS）与 vec.js（window.LCC）
(function () {
  const D = window.UNITS;
  if (!D) return;

  const SIDE_COLOR = {
    pol_firenze: '#c0392b',
    pol_siena: '#2c3e50',
    pol_lucca: '#b8860b',
    pol_pisa: '#27708f',
    default: '#7f8c8d'
  };

  // 每个单位在路径上的推进量（0–1）与方向
  const state = D.units.map(() => ({ t: Math.random() * 0.8, dir: 1 }));

  function pathPoint(u, t) {
    // t 0–1 沿整条路径
    const total = u.length || 1;
    let remain = t * total;
    const p = u.path;
    for (let i = 0; i < p.length - 1; i++) {
      const seg = u.segs[i] || 0;
      if (remain <= seg || i === p.length - 2) {
        const k = seg > 0 ? Math.min(1, remain / seg) : 0;
        const lon = p[i][0] + (p[i + 1][0] - p[i][0]) * k;
        const lat = p[i][1] + (p[i + 1][1] - p[i][1]) * k;
        const dx = p[i + 1][0] - p[i][0];
        const dy = p[i + 1][1] - p[i][1];
        const hd = Math.atan2(dx, dy) * 180 / Math.PI; // 0=北，顺时针
        return { lon, lat, heading: hd };
      }
      remain -= seg;
    }
    return { lon: p[0][0], lat: p[0][1], heading: 0 };
  }

  function step(dt, kmPerView) {
    // 视野越窄，单位移动看起来越慢——这里用固定地理速度换算
    D.units.forEach((u, i) => {
      const s = state[i];
      const tt = (u.speed || 20) * dt / 1000;      // 每毫秒推进的"度"基准
      s.t += (tt / (u.length * 111 || 60)) * s.dir;
      if (s.t > 1) { s.t = 1; s.dir = -1; }
      if (s.t < 0) { s.t = 0; s.dir = 1; }
    });
  }

  window.UNITS_RENDER = {
    step,
    draw(ctx, W, H, tx, ty, scale, baseW, baseH, bounds, on) {
      if (!on) return;
      D.units.forEach((u, i) => {
        const pt = pathPoint(u, state[i].t);
        const ip = window.LCC.imageXY(pt.lon, pt.lat, baseW, baseH, bounds);
        const x = tx + ip[0] * scale;
        const y = ty + ip[1] * scale;
        if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return;

        const col = SIDE_COLOR[u.side] || SIDE_COLOR.default;
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate((pt.heading || 0) * Math.PI / 180);
        // 箭头形（矛尖），朝向即行进方向
        ctx.beginPath();
        ctx.moveTo(0, -11);
        ctx.lineTo(7, 8);
        ctx.lineTo(0, 4);
        ctx.lineTo(-7, 8);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        ctx.lineWidth = 1.4;
        ctx.strokeStyle = 'rgba(8,10,14,0.95)';
        ctx.stroke();
        ctx.restore();

        // 兵力数字
        const fs = Math.max(10, Math.min(18, 12 * Math.min(2, Math.max(0.8, 300 / (W * 0)))));
        ctx.font = '600 11px "Microsoft YaHei", sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        ctx.lineWidth = 3;
        ctx.strokeStyle = 'rgba(8,10,14,0.9)';
        ctx.strokeText(u.strength, x, y + 9);
        ctx.fillStyle = '#f2ede0';
        ctx.fillText(u.strength, x, y + 9);
      });
    }
  };
})();
