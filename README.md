# 银河奶牛放置 · 维护交接包

给任意 AI agent 用的完整交接包。**按顺序做，不用摸索。**

## 给 agent 的提示词

把 `PROMPT.md` 的全文发给它，并告诉它本包解压后的目录路径。它读过 `README.md`、`SKILL.md`、`references/game-guide.md` 就能开工。

## 环境与启动（只需一次）

1. 需要 Python 3.9+（本包自带 `deps/websocket-client`，**不需要 pip install**）和 Google Chrome。Chrome 不在默认路径时设置环境变量 `MWI_CHROME` 指向 chrome 可执行文件。端口 9222、9223 需空闲。
2. 在解压目录运行：`python start_browsers.py`。它会启动两个互相独立的 Chrome 实例（9222 = A 号，9223 = B 号），profile 放在本包的 `profiles/`。
3. **在两个窗口里人工登录游戏**（验证码本人点）。登录状态保存在各自 profile，以后不用重复登录。本包不含任何账号、密码、cookie。
4. 浏览器扩展（可选但强烈建议）：把 `extensions/tampermonkey` 作为「加载已解压的扩展程序」装入 Chrome；把 `extensions/scripts/MWITools.user.js` 拖进油猴仪表盘安装。游戏里会出现物价/掉落等增强面板，脚本的运行结果也更完整。另一个「食用工具」（Greasy Fork ID 499963）可自行安装，不装只是少一些离线统计。

## 包里有什么

| 文件 | 用途 |
|---|---|
| `PROMPT.md` | 给另一个 agent 的提示词，直接复制 |
| `SKILL.md` | 完整操作手册：账号档案、五类任务流程、所有踩过的坑、决策规则 |
| `references/game-guide.md` | 游戏知识：消耗品、市场、茶与配方、出警读法、组队机制 |
| `*.py` | 约 35 个脚本，所有路径相对本包，无 C 盘/E 盘硬编码 |
| `cdp.py` / `envkit.py` | 通用 CDP 封装与共享路径（其他脚本依赖，别删） |
| `deps/` | 自带的 websocket-client |
| `extensions/` | 油猴扩展与 MWITools 用户脚本 |
| `start_browsers.py` | 一键启动两个带调试端口的 Chrome |

## 常用命令（在解压目录执行）

```bash
python start_browsers.py                      # 起两个浏览器（每天一次）
python refresh_offline.py --port 9222 --names gsgsyr,wstn,hstn,ystn
python refresh_offline.py --port 9223 --names 93mk
python read_consumables_all.py                # 五号战斗栏吃喝
python check_all.py                           # 当前动作/队列/库存状态（两号）
python current_action.py <characterId>        # 铁牛当前动作与队列
python ironbull_teas.py <characterId>         # 铁牛茶库存
python ironbull_alert.py <characterId>        # 出警面板截图（读剩余天数）
python ironbull_read.py <cid> --recipes '冲泡:茶:效率茶'
python queue_prod.py --port 9222 --skill 冲泡 --subtab 茶 --action 效率茶 --count 150
python ironbull_restock.py peek|flee|clear|ready <characterId>
python claim_task.py --port 9222
python task_reset.py --port 9222
python sell_list.py --port 9223 "物品1,物品2"
```

角色 ID：gsgsyr `195061`、wstn `204048`、hstn `220326`、ystn `281016`、93mk `450326`。

## 红线（agent 必须遵守）

- 保证战斗有吃喝是第一目标；AI 自己判断并补，不必逐次请示。
- 排产前必须有提效茶；没有先补茶再排产，补茶不用多（每种约 12 杯/小时）。
- 铁牛补货走自制流程，不能市场交易；市场买卖只在用户明确指令下做，只挂市场、不卖商人。
- 不卖食物/咖啡/装备，不领「小紫牛的礼物」，不碰密码/token/cookie。
- 铁牛三号组队，一个停战另两个也停；补货要给另外两号也排产，队尾放「队伍准备就绪」。
- 任务重置：免费 → 1 万 → 2 万，绝不进 4 万档。

## 已知限制

- 游戏改版后选择器可能失效，先看 `SKILL.md` 的「坑」章节；修不了就如实报告，不要乱试。
- 「剩余时间」是出警面板的画布叠加层，DOM 读不到，只能截图看图。
- 本包是文件交接，不是安装程序； agent 需要有读写文件和执行 Python 的权限。
