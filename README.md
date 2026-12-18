# GameRadarSkill

用一句话查六家商店的游戏折扣和限时赠送。先看能永久入库的游戏，再看预算内的优惠，附上商店链接和北京时间截止时间。

**[下载 v0.0.4 安装包](https://github.com/YaffeXiao/GameRadarSkill/releases/download/v0.0.4/gameradarskill-v0.0.4.zip)** · [全部版本](https://github.com/YaffeXiao/GameRadarSkill/releases) · [反馈问题](https://github.com/YaffeXiao/GameRadarSkill/issues)

## 怎么触发

安装后在 Codex 新对话里输入 `$gameradarskill` 加上需求，也可以直接用自然语言提问。

| 想做什么 | 可以这样说 |
| --- | --- |
| 看今日盘点 | `$gameradarskill 今天有哪些折扣和喜加一？` |
| 指定平台 | 只看 GOG 和育碧，找 50 元以内、降价至少 60% 的游戏。 |
| 只领游戏 | Steam 和 Epic 今天有什么能永久入库的游戏？不要 DLC。 |
| 查主机优惠 | PSN 和 Xbox 港服各推荐 3 款 100 港币以内的双人游戏。 |
| 按名称查价 | 比较《巫师 3》完全版在 Steam 和 GOG 国区的价格。 |
| 关注截止时间 | 今天有哪些优惠会在明早 8 点前结束？ |

## Epic 年度连送

综合日报和喜加一查询默认检查连送活动。每年 12 月 1 日至次年 1 月 10 日重点核查，其他时间也可由官方活动卡和公告触发。活动确认后单列本期领取入口、地区限制、下一轮时间和带依据的预测。线索不足会明确说明，已公布的游戏直接列出。

预测时，脚本提取官方预告图链接并标记同批次复用的素材。Codex 在可读取图片时分析图案，再查中外社区讨论、爆料原帖和历史记录。每个候选都附直接出处、推断依据和置信度。通用礼盒、愿望帖或互相转载的消息不足以判定下一款。图片无法查看或原文无法核实时会说明缺口。

可以说「今天有什么喜加一？」或「只看 Epic 连送，猜猜下一期」。只查其他平台或只查付费折扣时跳过。触发发生在运行 Skill 时，不会自动建立定时任务。

## 平台与功能

| 平台 | 默认商店 | 查询内容 |
| --- | --- | --- |
| Steam 国际版 | 国区 CNY | 精选折扣、零元促销、本体与 DLC 核验 |
| Epic Games Store | 国区 CNY | 每期限免、神秘游戏预告、网页特卖 |
| GOG | 国区 CNY | 游戏本体折扣、类型、首页赠送与官方公告 |
| 育碧 Ubisoft Connect | 国区 CNY | 特惠、标准版与合集、赠送和免费周末 |
| PlayStation Store / PSN | 港服 HKD | 商店优惠、Plus 会员价与每月游戏 |
| Xbox | 港服 HKD | 主机和 PC 优惠、Game Pass 权益与免费游玩日 |

可以临时指定其他区服。按原币种列价，区分普通售价、会员价和券后条件。只有官方信息支持领取后保留的游戏本体才列为喜加一，试玩、会免和附加内容分开列出。

### 预测如何核验

- 预告出现时，脚本读取官方图的颜色与指纹，比较同批和历史素材。Codex 看图后再判断具体图案。社区线索来自 Reddit、B站、V2EX 和 Dealabs 等公开页面，访问受限时由 Codex 检索原帖补查。未打开的帖子不能作证。
- 独立爆料、发行商提示各 3 分，独有图案 2 分，社区推理 1 分。同一消息转载去重。仅根据题材或往年规律推测的作品单列为 0 分娱乐候选。分数表示证据强度，与概率无关。
- Codex 核对证据后调用记录脚本，揭晓前每轮锁定一次。后续查询读到同一开场时间的国区 PC 正式游戏时自动结算，按英文标题忽略大小写和标点匹配。不同译名或版本名可能影响结果。错过整期查询时保留未结算状态。
- 直接问“Epic 之前猜对了几次？”或运行 `python3 scripts/forecast.py`。首选和前三命中率均包含娱乐预测，只统计已结算轮次。`python3 scripts/forecast.py --history` 另列 [PC Gamer 历史资料](https://www.pcgamer.com/epic-games-store-free-games-list/) 整理的 2023–2025 年 41 轮年末记录及本机已观测的赠送。
- 图片缓存和 SQLite 记录保存在本机 `~/.local/share/gameradarskill/`，不提交到仓库。公开来源可能不可用，脚本只收集线索，完整报告需在 Codex 中生成。

## 设置自己的偏好

直接告诉 Skill 哪些条件要长期使用。例如下面四条可以依次发送。

1. **保存**　以后默认只查 Steam、GOG 和育碧，单款不超过 80 元，至少降价 50%，喜欢 RPG 和策略游戏，排除恐怖游戏，每个平台最多推荐 3 款。
2. **临时覆盖**　这次只看 Xbox，预算 120 港币，其他条件不变。
3. **查看或修改**　查看我的游戏优惠偏好。把最低降幅改为 70%，取消人民币预算限制。
4. **重置**　恢复 GameRadarSkill 的全部默认偏好。

当次要求优先，未指定的条件沿用已保存设置。默认查询六个平台的限免和折扣，不限制价格或降幅。人民币和港币预算独立计算。推荐数量只限制付费折扣。

偏好单独保存在本机 `~/.config/gameradarskill/preferences.json`，升级 Skill 时保留。只想试一次时说“这次”，不会修改默认值。

## 安装与升级

1. 下载上方的 `gameradarskill-v0.0.4.zip`，解压后将整个 `gameradarskill` 文件夹放进 `~/.codex/skills/`。确认入口是 `~/.codex/skills/gameradarskill/SKILL.md`。
2. 从 v0.0.2、v0.0.3 或 v0.0.4-dev 升级时替换同名文件夹。从 v0.0.1 升级时把旧的 `game-deals-digest` 移出技能目录，避免重复识别。
3. 新开 Codex 对话，输入 `$gameradarskill 只看 GOG 和育碧今天的优惠`。

需要联网。采集脚本使用 Python 3.9+ 和 curl，基础查询无需 API Key。图片分析需安装 Pillow，例如在所用 Python 环境执行 `python3 -m pip install Pillow`。PSN、Epic 付费折扣和赠送条款需要 Codex 补查网页。商店可能限制访问或跳区，结果是当次可核实的精选，不能保证覆盖全店。不会自动领取、购买或定时推送。

### 可选的命令行用法

在安装目录下执行。采集命令输出 JSON 候选，题材偏好、排除项和推荐数量由 Codex 核实网页后应用。

```bash
cd ~/.codex/skills/gameradarskill
python3 scripts/preferences.py show
python3 scripts/preferences.py set --platforms steam gog ubisoft --prefer RPG 策略 --exclude 恐怖 --min-off 50 --max-cny 80 --per-platform 3
python3 scripts/collect.py --platforms xbox --max-hkd 120 --mode deals
python3 scripts/preferences.py set --clear max_cny
python3 scripts/preferences.py reset
```

平台参数可选 `steam epic gog ubisoft psn xbox`，模式可选 `all`、`free`、`deals`。单独查询 PSN 或 Epic 付费折扣时，请使用 Codex 对话完成网页查询。

## 新版本提醒

查优惠时并行读取本仓库的 [GitHub 最新正式版](https://github.com/YaffeXiao/GameRadarSkill/releases/latest)。仅发现更高版本时在日报末尾附发布链接。读取公开发布页的跳转地址，无需 GitHub 登录，不上传偏好、游戏清单或本地版本，也不会自动安装。

- 正常连接每 12 小时最多检查一次。用时达到 1 秒或请求失败时，24 小时后再试。自动请求最多等待 1.5 秒，超时静默跳过。同一版本按北京时间每天最多提醒一次，跨天后在下一次成功检查时重新判断。
- 说“检查 GameRadarSkill 更新”可手动检查，或运行 `python3 scripts/updates.py`，绕过缓存并最多等待 6 秒。
- 说“关闭版本提醒”或运行 `python3 scripts/preferences.py updates-off` 可停止自动请求。用 `updates-on` 恢复。重置游戏偏好不影响该开关。当次跳过可用 `python3 scripts/collect.py --no-update-check`。
- 检查时间与提醒记录保存在 `~/.cache/gameradarskill/releases.json`，仅在调用时运行。

## 持续更新

GameRadarSkill 会持续更新，跟进商店页面和接口变化，改进地区价格、限免判断和个性化推荐。版本说明与安装包会发布在 [GitHub Releases](https://github.com/YaffeXiao/GameRadarSkill/releases)。欢迎通过 [Issues](https://github.com/YaffeXiao/GameRadarSkill/issues) 提交漏报、错误价格和平台建议，请附上商店区服、商品链接和查询时间。
