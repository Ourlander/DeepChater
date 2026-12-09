# MAP-023 RC1 性能验收记录
状态：**未验收**。本环境使用 Chromium，分别尝试默认路径和 ANGLE SwiftShader 软件路径，WebGL2 canvas 上下文创建均失败。真实记录在 `visual_review/report.json` 与 `visual_review/software_probe.json`。没有产生真实浏览器地图截图、GPU shader 编译结果、帧率、显存、GPU耗时或加载时间。不能据此断定代码在目标设备一定失败，也不能宣称通过。

| 项目 | 当前状态 |
|---|---|
| 实际着色器编译 | 未执行（WebGL2不可用） |
| 欧洲与11个固定镜头真实截图 | 未生成 |
| GPU/CPU实际帧率 | 未测 |
| 真实显存字节数 | 未测；浏览器没有准确通用 API |
| 绘制调用/纹理资源数 | 未测；工具可在真实运行环境记录 |
| 加载稳定时间 | 未测 |
| Unity | 未运行；此工程是 WebGL2 浏览器审查器 |

目标设备：安装 Python playwright (`pip install playwright pillow`)，准备系统 Chromium/Chrome 或 `playwright install chromium`。先解压 MAP-022，再执行：

```bash
python tools/capture_art.py --out visual_review_actual --baseline /path/to/MAP022 --chromium /path/to/chromium
```

可加 `--headful` 使用可见浏览器，`--only europe tuscany florence` 快速审查，`--software` 仅供软件渲染诊断（不作为GPU性能验收）。默认运行11个镜头。捕获脚本会记录设备 renderer/vendor、绘制调用、三角形、纹理与几何资源数量、程序数量、失败资源、加载稳定时间、静态镜头连续重绘 RAF FPS/p95 间隔；这不是移动模拟或最终游戏帧率。驱动/Unity profiler 另记录显存。需人工核对输出截图，任何硬件/软件实际截图不得与CPU离线图混用。现有预算未提高：地形65万、聚落14万、森林42万三角形（不同子系统预算，不代表GPU实际绘制总量）。
