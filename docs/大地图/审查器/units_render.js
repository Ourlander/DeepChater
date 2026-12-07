// 兵人层：回放 build_units_sim.py 生成的时间轴（速度已含地形/道路/补给）
(function () {
  const SIM = window.UNITS_SIM;
  const DEMO = window.UNITS;
  if (!SIM && !DEMO) return;

  const SIDE_COLOR = {
    pol_firenze: '#c0392b', pol_siena: '#2c3e50', pol_lucca: '#b8860b',
    pol_pisa: '#27708f', default: '#7f8c8d'
  };
  const KIND_ICON = { infantry: 'inf', cavalry: 'cav', ranged: 'rng', garrison: 'gar' };

  const HOURS_PER_SEC = 10;      // 回放速度：每秒推进 10 模拟小时
  let clock = 0;

  function sampleAt(samples, t) {
    if (!samples.length) return null;
    if (t <= samples[0].t) return samples[0];
    for (let i = 1; i < samples.length; i++) {
      const a = samples[i - 1], b = samples[i];
      if (t <= b.t) {
        const k = b.t === a.t ? 0 : (t - a.t) / (b.t - a.t);
        return { lon: a.lon + (b.lon - a.lon) * k, lat: a.lat + (b.lat - a.lat) * k,
                 h: a.h, km: a.km + (b.km - a.km) * k, road: b.road, arrived: b.arrived };
      }
    }
    return samples[samples.length - 1];
  }

  window.UNITS_RENDER = {
    step(dt) { clock += dt / 1000 * HOURS_PER_SEC; },
    clockHours() { return clock; },
    draw(ctx, W, H, tx, ty, scale, baseW, baseH, bounds, on) {
      if (!on) return;
      const list = SIM ? SIM.units : DEMO.units;
      if (!list) return;

      // 先画行进路线（细虚线），便于看出是绕行而不是直线
      if (SIM) {
        ctx.save();
        ctx.setLineDash([5, 5]);
        ctx.lineWidth = 1.2;
        ctx.strokeStyle = 'rgba(240,225,180,0.45)';
        list.forEach(u => {
          if (!u.route) return;
          ctx.beginPath();
          u.route.forEach((p, i) => {
            const ip = window.LCC.imageXY(p[0], p[1], baseW, baseH, bounds);
            const x = tx + ip[0] * scale, y = ty + ip[1] * scale;
            if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
          });
          ctx.stroke();
        });
        ctx.setLineDash([]);
        ctx.restore();
      }
      list.forEach(u => {
        let pt, strength = u.strength;
        if (u.samples) {
          const maxT = u.samples[u.samples.length - 1].t;
          const t = clock % (maxT + 6);           // 到底后停 6 小时再循环
          pt = sampleAt(u.samples, Math.min(t, maxT));
          if (u.samples[u.samples.length - 1].arrived && t > maxT) pt = u.samples[u.samples.length - 1];
        } else {
          pt = { lon: u.path[0][0], lat: u.path[0][1], h: 0 };
        }
        if (!pt) return;
        const ip = window.LCC.imageXY(pt.lon, pt.lat, baseW, baseH, bounds);
        const x = tx + ip[0] * scale, y = ty + ip[1] * scale;
        if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return;

        const col = SIDE_COLOR[u.side] || SIDE_COLOR.default;
        const arrived = pt.arrived;
        const kind = u.kind || 'infantry';
        const wBox = 30, hBox = 18;
        ctx.save();
        ctx.translate(x, y);

        // 外框
        const r = 3;
        ctx.beginPath();
        ctx.moveTo(-wBox / 2 + r, -hBox / 2);
        ctx.arcTo(wBox / 2, -hBox / 2, wBox / 2, hBox / 2, r);
        ctx.arcTo(wBox / 2, hBox / 2, -wBox / 2, hBox / 2, r);
        ctx.arcTo(-wBox / 2, hBox / 2, -wBox / 2, -hBox / 2, r);
        ctx.arcTo(-wBox / 2, -hBox / 2, wBox / 2, -hBox / 2, r);
        ctx.closePath();
        ctx.fillStyle = col;
        ctx.fill();
        ctx.lineWidth = 1.6;
        ctx.strokeStyle = arrived ? 'rgba(240,220,150,0.95)' : 'rgba(8,10,14,0.95)';
        ctx.stroke();

        // 兵种符号（简化 NATO）
        ctx.beginPath();
        ctx.strokeStyle = 'rgba(250,245,230,0.95)';
        ctx.lineWidth = 1.6;
        if (kind === 'infantry') {
          ctx.moveTo(-6, -5); ctx.lineTo(6, 5);
          ctx.moveTo(-6, 5); ctx.lineTo(6, -5);
        } else if (kind === 'cavalry') {
          ctx.moveTo(7, -5); ctx.lineTo(-7, 5);
        } else if (kind === 'ranged') {
          ctx.moveTo(0, -5); ctx.lineTo(0, 5);
          ctx.moveTo(-5, -5); ctx.lineTo(5, -5);
        } else {
          ctx.moveTo(-6, 0); ctx.lineTo(6, 0);
        }
        ctx.stroke();
        ctx.restore();

        // 兵力数字
        ctx.font = '600 11px "Microsoft YaHei", sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'top';
        ctx.lineWidth = 3;
        ctx.strokeStyle = 'rgba(8,10,14,0.9)';
        ctx.strokeText(strength, x, y + 11);
        ctx.fillStyle = '#f2ede0';
        ctx.fillText(strength, x, y + 11);
        
      });

      // 左上角显示模拟时钟
      if (SIM) {
        ctx.font = '600 12px "Microsoft YaHei", sans-serif';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'top';
        ctx.fillStyle = 'rgba(242,237,224,0.92)';
        ctx.fillText('模拟推进：' + clock.toFixed(0) + ' 小时', 26, H - 54);
      }
    }
  };
})();
