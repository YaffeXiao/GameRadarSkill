# GameRadarSkill

用一句话查六家商店的游戏折扣和限时赠送。先看能永久入库的游戏，再看预算内的优惠，附上商店链接和北京时间截止时间。

**[下载 v0.0.3 安装包](https://github.com/YaffeXiao/GameRadarSkill/releases/download/v0.0.3/gameradarskill-v0.0.3.zip)** · [全部版本](https://github.com/YaffeXiao/GameRadarSkill/releases) · [反馈问题](https://github.com/YaffeXiao/GameRadarSkill/issues)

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

## 设置自己的偏好

直接告诉 Skill 哪些条件要长期使用。例如下面四条可以依次发送。

1. **保存**　以后默认只查 Steam、GOG 和育碧，单款不超过 80 元，至少降价 50%，喜欢 RPG 和策略游戏，排除恐怖游戏，每个平台最多推荐 3 款。
2. **临时覆盖**　这次只看 Xbox，预算 120 港币，其他条件不变。
3. **查看或修改**　查看我的游戏优惠偏好。把最低降幅改为 70%，取消人民币预算限制。
4. **重置**　恢复 GameRadarSkill 的全部默认偏好。

当次要求优先，未指定的条件沿用已保存设置。默认查询六个平台的限免和折扣，不限制价格或降幅。人民币和港币预算独立计算。推荐数量只限制付费折扣。

偏好单独保存在本机 `~/.config/gameradarskill/preferences.json`，升级 Skill 时保留。只想试一次时说“这次”，不会修改默认值。

## 安装与升级

1. 下载上方的 `gameradarskill-v0.0.3.zip`，解压后将整个 `gameradarskill` 文件夹放进 `~/.codex/skills/`。确认入口是 `~/.codex/skills/gameradarskill/SKILL.md`。
2. 从 v0.0.2 升级时替换同名文件夹。从 v0.0.1 升级时把旧的 `game-deals-digest` 移出技能目录，避免重复识别。
3. 新开 Codex 对话，输入 `$gameradarskill 只看 GOG 和育碧今天的优惠`。

需要联网。采集脚本使用 Python 3.9+ 和 curl，无需额外 Python 包或 API Key。PSN、Epic 付费折扣和赠送条款需要 Codex 补查网页。商店可能限制访问或跳区，结果是当次可核实的精选，不能保证覆盖全店。不会自动领取、购买或定时推送。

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

## 持续更新

GameRadarSkill 会持续更新，跟进商店页面和接口变化，改进地区价格、限免判断和个性化推荐。版本说明与安装包会发布在 [GitHub Releases](https://github.com/YaffeXiao/GameRadarSkill/releases)。欢迎通过 [Issues](https://github.com/YaffeXiao/GameRadarSkill/issues) 提交漏报、错误价格和平台建议，请附上商店区服、商品链接和查询时间。
