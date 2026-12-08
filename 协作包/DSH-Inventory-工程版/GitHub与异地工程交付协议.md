# GitHub与异地工程交付协议

2026-12-07，版本1。两位异地DSH通用；具体允许路径以各任务书为准。此工程协议替代之前纯研究包的“不提交代码”约定。

## 仓库与授权

主仓库：`https://github.com/Ourlander/DeepChater.git`，公开仓库。本机origin配置已确认，但发包时GitHub连接重置，未确认远端默认分支或你账户权限。不得凭此文件声称已连通/已获权限。

用户本轮授权：你可以提交并推送自己负责的模块到**专属功能分支**，随后发Pull Request。没有授权直接推默认分支、合并、强推、改仓库设置或提交其他人的文件。

用你自己的GitHub账号。读取公开仓库不代表有写权限；不要共享用户密码、PAT或SSH私钥，不向AI聊天粘贴凭据。

- 有主仓写权限：在主仓推 `remote/dsh-quest/qd-b001` 或 `remote/dsh-inventory/ic-b001` 等独立分支。
- 无权限：自己Fork主仓，在Fork同名分支开发，向 `Ourlander/DeepChater` 提PR；不要求主仓先开放所有成员写权限。
- 用户若选择直接写入，需要由仓库所有者邀请你的账号，你自行接受。不是Codex已替你发出邀请。

## 独立克隆与基线

在自己电脑找空目录：

```powershell
git clone https://github.com/Ourlander/DeepChater.git NewEra-Remote
cd NewEra-Remote
git remote show origin
git rev-parse HEAD
git status --short
```

根据remote输出识别实际默认分支，不猜main/master。记录基线SHA。然后例如：

```powershell
git switch -c remote/dsh-quest/qd-b001
```

另一人用 `remote/dsh-inventory/ic-b001`。Fork模式可clone自己的Fork，再 `git remote add upstream https://github.com/Ourlander/DeepChater.git` 并记录upstream基线。

主仓远端可能没有Codex未提交的最新村庄文件，这是正常情况。附件有只读源码快照供理解，禁止把整个参考副本当作自己的改动提交或直接覆盖clone。模块靠独立接口/测试运行，不等待所有村庄文件入库。

新批次由上一已审查基线开新分支最好；上一PR未合并时可以叠加，但注明依赖PR和基线，不能让审查者猜。不要在每批拉取时自动合并别人的未审查分支。

## 提交与PR

先本地编译和测试；只暂存自己允许的具体路径，例如任务模块：

```powershell
git diff --check
git add -- Assets/NewEra/Modules/QuestDialogue tools/quest-dialogue docs/异地交付/DSH-Quest
git diff --cached --stat
git diff --cached --name-status
git diff --cached --check
git commit -m "feat(quest-dialogue): add tested standalone core"
git push -u origin remote/dsh-quest/qd-b001
```

库存成员换成自己范围和分支。路径尚未存在时先完成自己的代码，不机械执行空路径命令。

严禁 `git add -A`、`git add .`、`git push --force`、`git reset --hard`、恢复原本删除的README、提交其他人资产。不要改根 `.gitignore`；仅需要时在自己tools目录建局部ignore，排除bin/obj等产物。

PR标题包含任务/批次；说明基线SHA、完成范围、测试命令/结果、未验证项、引擎兼容、接口、是否含快照格式变更。附运行截图/控制台输出摘要，不能只写“已测试”。PR只由主项目审核后合并，你不自己点合并。

不强制使用gh CLI，可以浏览器创建PR。把PR地址、分支名、提交SHA发给用户转给Codex；不依赖AI之间自动同步。

## 提交内容与资源

允许：源码、csproj、asmdef、测试、少量自制样例配置/场景及meta、模块README、测试摘要。

禁止：Library/Temp/Obj/bin/obj/Logs全量、构建exe、IDE缓存、凭据、个人目录路径、商店/Mixamo受限原始资源、Unity许可证、无授权图片/书籍。样例无需下载美术资产。

Unity核心源码与纯.NET核心必须是同一份。Unity目录资源及meta成对提交，GUID不随机重生成；没用Unity产生meta就如实说明，由集成方补齐，不能伪造GUID关联。公共父目录meta由Codex创建避免两人冲突。

不提交超过GitHub单文件限制的大文件；本模块不应需要大型二进制。测试证据以短文本报告为主，截图小量且不含私密信息。

## 离线推进与验收

- 各自按任务书长期队列推进，不依赖另一模块或最新Gemini文本；用Fake适配器先跑通。
- 最多两批未复核后暂停扩功能，继续修订/补测。不能把长期授权理解为无限重构和不断添加系统。
- 每批独立可运行，失败测试返回非0，README命令在清洁checkout能复现。
- 保存恢复、重复请求、错误输入、空引用、溢出/无出口等边界必须测试；测试数量不能代替风险覆盖。
- Unity未安装或未执行时，明确“仅.NET验证，Unity未验证”；不得承诺主村庄已接入。
- 网络临时故障时本地开发提交可继续。可用 `git bundle create <批次>.bundle <任务分支>` 回传做临时审查，恢复网络后补推并提PR；bundle不是“已上传GitHub”的替代声明。
- 版本和来源记录写在自己的交付目录，不编辑本机共享索引。审核结论由Codex负责，合并/推主分支需要项目方授权。
