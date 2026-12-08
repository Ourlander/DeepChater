# ART-003 Blender 资产流程实际验证

负责人 Codex；2026-12-06。用户批准使用外部建模工具，不包含购买、Git 提交或推送。

## 已完成

- 下载官方 MPFB v2.0.18，安装到 Blender 4.5 用户扩展目录，没有修改冻结 Godot 目录中的工具文件。
- 本地下载路径 `tools/village/local/` 已忽略；受限第三方资源只允许暂存在 `LocalAssetStaging/` 或 `Assets/ThirdPartyPrivate/`，禁止公开提交。
- 实际执行 `tools/village/build_mpfb_study.py`，生成 `tools/village/source/MPFBStudy/` 内的 blend、FBX、胸像预览、验证 JSON 和授权副本。
- 人体来源是 MPFB 连续人体拓扑，不是重新堆叠基本几何体；有面部、耳朵、手指结构。仍只是人体制作基础。
- 结果：13380 顶点、26756 三角形、64 骨骼、1 UV 层、身高 1.6853 米；无未绑定顶点。
- Blender 导出及空场景重新导入 FBX，通过网格数量、64 骨骼、UV、Armature modifier 断言。
- 已实际查看 `FarmerBust.png`，无头发、独立眼球、皮肤纹理；没有将它冒充成品。

## 来源与边界

官方仓库：`https://github.com/makehumancommunity/mpfb2/tree/v2.0.18`。
下载地址：`https://codeload.github.com/makehumancommunity/mpfb2/zip/refs/tags/v2.0.18`。
压缩包 SHA256：`ADA7C4FF11E79CF6ED9B441BCCABC52C9359F2848B988F66E89C14C30B21FED7`。

已直接读取该标签的 LICENSE.md / LICENSE.ASSETS.md / blender_manifest.toml：
插件代码为 GPL-3.0-or-later；内置资产为 CC0；官方明确区分输出与插件代码。
只使用本包基础人体和骨骼。社区下载的服装、头发不自动继承此结论，需逐件查授权。
插件及其示例代码不复制进游戏运行时代码；构建脚本仅调用外部工具 API。

## 复现

先把解压目录 `src/mpfb` 安装至 Blender 用户扩展仓库 `user_default/mpfb`。
脚本在临时会话中启用扩展，不保存或覆盖用户 Blender 偏好。

```powershell
& 'LivingVillage/tools/local/blender-4.5.3-windows-x64/blender.exe' --background --factory-startup --python-exit-code 1 --python tools/village/build_mpfb_study.py -- --mpfb-src tools/village/local/mpfb-v2.0.18/mpfb2-2.0.18/src
```

成功标记 `MPFB_STUDY_PASS`；FBX 空场景回读另测为 `MPFB_FBX_ROUNDTRIP_PASS`。
首次尝试用旧式 addon 名称启用失败，已改为真正的 `bl_ext.user_default.mpfb` 扩展名称。
首次回读测试误把 Blender 默认 Cube 计入模型数量；清空测试场景后通过，未修改模型绕过断言。

## Mixamo / Asset Store

- 本轮 Mixamo 官方 FAQ HTTP 请求连接超时，未登录、上传、下载或复核具体动画授权。
- 商店候选地址实际跳转为 Simple Town Lite 卡通资产，不符合项目方向，已排除；没有确认可推荐的商店产品、价格或 URP 兼容性。
- 不把“可用于游戏”视为“允许原始资产放进公开仓库”；每个具体资源需保存许可、来源、版本及导入记录。
- 需要账号时由用户本人在浏览器登录；不接收密码，不绕过下载控制。付费项必须再次批准具体产品及费用。
- 后续基础角色通过服装、眼球、贴图和 Unity Humanoid 验证后，再处理 Idle / Walk / Run；不以骨架名相似宣称 Mixamo 动画已兼容。

## 未完成

历史服装、鞋帽、头发、眼球、皮肤材质、动作捕捉、Unity Humanoid 配置、实际村庄替换全部未完成。
本轮未运行 Unity，未改变任何可玩角色、Prefab 或场景，未宣称 V0.2 验收完成。
未购买、提交或推送。当前无本任务启动的 Blender/Unity 进程。下一步优先完成一个穿着符合时代服装的农民，而非批量生成职业变体。
