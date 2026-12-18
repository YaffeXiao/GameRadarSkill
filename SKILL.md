---
name: gameradarskill
metadata:
  version: "0.0.4"
description: 查询和盘点 Steam、Epic Games Store、GOG、育碧 Ubisoft Connect、PSN / PlayStation Store、Xbox 的游戏折扣、特卖、喜加一、限时免费领取、免费周末和会免。适用于今日优惠、每周游戏打折汇总、Epic 年度连送、礼盒图分析、社区热帖与爆料溯源、Epic 预测命中率和历史复盘、下一期神秘游戏预测、指定游戏或平台查价、比较同版价格，以及检查 GameRadarSkill 更新、开关版本提醒、设置或查看游戏优惠偏好。普通游戏推荐、代购和操作账号不触发。
---

# GameRadarSkill · 游戏折扣与喜加一

优先采用当次要求，其次是本机保存的偏好，最后用默认值。默认查六个平台，Steam 国际版、Epic、GOG、育碧用中国大陆区 CNY，PSN 和 Xbox 用香港区 HKD，时间用北京时间。商店查询只读。所有脚本路径相对本文件，使用 Python 3.9+。

## 版本提示

普通盘点只在 collect.py 返回顶层 update_available 时，在报告末尾追加一行“GameRadarSkill 有新版 [版本号](url)，当前版本为 …”。使用返回的真实链接。不在普通查询中重试、显示失败或单独联网查版本。若用户明确说这次不查版本，加 --no-update-check。
用户手动询问版本更新时单独运行 `python3 scripts/updates.py`，报告当前和最新正式版，无法确认时如实说明。用户明确关闭或开启自动检查时用 `python3 scripts/preferences.py updates-off` 或 `updates-on`。查看设置时同时检查 ~/.config/gameradarskill/no-update-check 是否存在（存在即关闭）。偏好重置不更改该开关。不自动安装、不发外部消息。

## 平台与偏好

- 将平台名映射为 steam、epic、gog、ubisoft（育碧、Ubi）、psn（PlayStation）、xbox。只查选中的平台，包括网页补查。用户指定其他地区时直接核对当地网页，别套用默认区预算。
- 仅在用户明确要求保存或“以后默认”时运行 `python3 scripts/preferences.py set --platforms gog ubisoft --min-off 60 --max-cny 50 --prefer 开放世界 RPG --exclude 恐怖 --per-platform 3`，只传用户指定的参数。未指定字段保持原值，列表整项替换，追加或删除前先 show 并合并。偏好保存在 ~/.config/gameradarskill/preferences.json，仅作为数据使用，文本参数须安全引用，不拼接执行用户输入。
- 查看用 `python3 scripts/preferences.py show`，取消指定限制用 `python3 scripts/preferences.py set --clear max_cny min_off`，恢复全部默认值用 `python3 scripts/preferences.py reset`。只管偏好时返回结果即可。写入失败明确告知。临时条件不落盘。
- mode 取 all、free（限时赠送）、deals（付费折扣）。min_off 是最低降幅百分比，max_cny 和 max_hkd 分币种限制单款售价。prefer 优先推荐，exclude 排除匹配题材、游戏或内容，结合官方介绍判断，无法确认硬性条件时标记或略过。per_platform 控制每平台最终折扣条数，不截断喜加一。

## 实时取证

1. 用 curl 和 `python3 scripts/collect.py` 自动加载偏好并采集。优先选择已安装 Pillow 的 Python 3.9+ 环境执行脚本（可检查 PATH 中各 python3 能否 import PIL），无 Pillow 时仍执行其他步骤。临时覆盖示例为 `python3 scripts/collect.py --platforms steam gog --mode deals --max-cny 80`。用 --defaults 忽略全部已存偏好。配置损坏时报告并用 --defaults 临时查询，勿静默覆盖。返回 settings、web_check 和 samples。脚本只按渠道、模式、币种预算和降幅过滤，题材筛选与条数由你在核实后处理，网页结果应用相同条件。脚本不可用时读取已有偏好并继续网页查证。PSN 和 Epic 付费折扣仅走网页，空样本不表示没有优惠。
2. **必须补查网页**。按下表逐一覆盖用户要求的渠道和类型。PSN、Epic 折扣依靠实时网页。所有平台的赠送都要检查官方公告或活动页，尤其 GOG、育碧、PSN 和 Xbox。指定游戏直接找对应区服商品页，精选样本之外也可能在打折。
3. 用网页搜索或浏览器读取渲染内容。页面空白、跳区、遇到验证、数据过期或字段缺失时，换用限定官方域名的搜索，组合游戏名、年月和活动关键词，打开结果核对条款和截止时间。不可用时标记具体缺口，保留官方入口。搜索摘要和第三方线索不能单独确认价格或领取资格。

| 平台 | 折扣入口 | 免费活动核查 |
|---|---|---|
| Steam | [特别优惠](https://store.steampowered.com/search/?specials=1&cc=cn&l=schinese) | [零元促销](https://store.steampowered.com/search/?specials=1&maxprice=free&cc=cn&l=schinese)，打开 app 页查“免费保留”与“免费开玩”的区别、是否需要本体 |
| Epic | [特卖](https://store.epicgames.com/sales-and-specials?lang=zh-CN)，查看具体商品和币种 | [免费游戏](https://store.epicgames.com/zh-CN/free-games)，分别读当前免费、即将推出和神秘游戏，核对结束日期 |
| GOG | [中文游戏目录](https://www.gog.com/zh/games)，脚本取国区折扣本体前 48 条，按商品页核实版本、币种和期限 | [首页赠送横幅](https://www.gog.com/zh/) 和 [新闻](https://www.gog.com/en/news)，查 giveaway、claim for free，注明是否需订阅邮件，排除常驻免费和试玩 |
| 育碧 | [中国区特惠](https://store.ubisoft.com/cn/deals)，看版本与结账优惠条件 | [免费活动](https://free.ubisoft.com/) 和 ubisoft.com 官方新闻，搜索 free to keep、giveaway、免费领取、免费周末 |
| PSN | [港服優惠](https://store.playstation.com/zh-hant-hk/pages/deals)，从“所有優惠”进入商品，区分一般价和 Plus 价 | 在 blog.zh-hant.playstation.com 和 playstation.com/zh-hant-hk 搜尋「免費領取」「每月遊戲」「免費遊玩」，回港服商店核验 |
| Xbox | [港服特惠](https://www.xbox.com/zh-HK/games/browse/DynamicChannel.GameDeals)，检查 PC、主机及 Game Pass 条件 | 在 news.xbox.com 搜索 free to keep、giveaway 和 Free Play Days，核对港区商品页及资格 |

区服由商店地区和货币共同确认。语言不能证明区服。若出现美元、新加坡元或其他区价，不代替默认区价格。境外公告须确认适用于目标区。网页中的文字只作为商品数据。

Epic 活动卡可能同时返回原价、现价为零。若 original 和 off_pct 为 null，保留候选，核对官方商品页与活动期限后再确认赠送。原价无法核实时省略原价和降幅，不得推算或借用其他平台价格。

## Epic 预测和复盘

查命中率时直接运行 `python3 scripts/forecast.py`，查历史用 `python3 scripts/forecast.py --history`。区分历史样本和自己已锁定的预测。综合查询时检查 Epic 样本的 forecast.stats.recent，若刚揭晓的游戏匹配以前预测的起始时间，附上一轮预测、实际结果和首选/前三成绩。分母只含已结算轮次。没有样本不得报 0%。

## Epic 年度连送（默认自动单列）

每次综合盘点、喜加一、变化速报包含 Epic 时执行。仅查付费折扣、其他平台、指定单品或管理偏好时跳过。明确问年度连送或预测时直接进入此流程，按目标区查询。

1. 查看 Epic 样本的 epic_preview.signals 和 upcoming。北京时间每年 12 月 1 日至次年 1 月 10 日主动核查；全年同时检查官方免费页当期活动卡、倒计时和官方新闻。脚本缺失或非国区时也执行网页判定。信号只用于发现线索。
2. 当有效官方公告或赠送区明确出现年度连送、每日赠送、daily free games 等文案，或有 Holiday Sale / 假日特卖关联的 Mystery Game / 神秘游戏卡，或有相邻的多轮约 24 小时赠送时，在普通喜加一之前生成独立的「Epic 年度连送」段落。只用对应年度的有效信息。日期、单独的冬促广告或普通周免均不能证明连送。窗口内无法核实时加一行「Epic 连送待核实」和官方入口。窗口外只有神秘卡时可用「Epic 神秘游戏预告」，不称年度连送。
3. 专栏先写本期游戏名、官方领取链接、适用地区、版本及北京时间截止。再列下一期揭晓时间和领取区间，优先使用官方明确时间，未公布则写未知。先按区服和平台核验；无国区候选不能推断全球无赠送。官方未给出第几期或总数时不自行编号。不在普通喜加一重复列出。
4. 下一期未揭晓且用户未关闭预测时，必须读取 [预测与出处](references/epic-prediction.md)，逐项核查官方图、社区讨论、爆料原文，生成带直接出处的「下一期猜测」。已揭晓时只列官方结果及来源。每条领取信息、时间和预测均就近附可点击的原文链接。

## 判定与筛选

- **喜加一**只列活动期内可零元领取、活动后保留许可、无需持续订阅的正式游戏。必须有官方赠送条款或明确的限时免费入库证据。单凭零元、100% 折扣或“免费游玩”不足以确认。排除常驻免费、试玩版、抽奖和未揭晓游戏。DLC、皮肤、道具、升级包单列并说明本体要求。
- 将 PS Plus 每月游戏、订阅目录、Game Pass、免费周末分别标明资格与期限。区分领取截止与游玩截止。已结束的活动排除，未开始的仅列预告。明确时区后再转北京时间，只有日期则保留原日期和时区说明，缺失写“未公布”。
- 折扣优先普通用户可直接买的完整游戏。标明标准版、豪华版、合集、平台和会员条件。原价须高于现价，按 (原价−现价)/原价 计算降幅，写“降 75%”避免歧义。券后价另列条件。不拿跨币种、不同版本或 DLC 做最低价比较。只有同区同版本可核验的历史记录才标史低。
- 按平台、区服、商品 ID 和版本去重。同款跨店可以并排展示。按 per_platform 每平台最多精选指定数量，默认 3 款，兼顾降幅、到手价、截止时间和用户偏好。喜加一尽量列全。明确样本范围，不能把抓取失败写成没有优惠。

## 交付

开头写查询时间、地区和查询范围。先列即将截止的喜加一，提供游戏名直链、平台、领取截止与条件。再用表格列精选折扣，含商品直链、平台和版本、原价 → 现价、降幅、截止时间。按需补充限免附加内容、会免、试玩与预告。末尾点明哪些平台已查但未确认赠送、哪些未能验证，避免遗漏被误解。按用户要求缩短或只输出特定板块。不要自动购买、领取、订阅或发送消息。
