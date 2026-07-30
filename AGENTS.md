## 项目概述
- **名称**: 医疗行业每日资讯早报
- **功能**: 自动收集医疗行业资讯，经AI分析筛选后生成格式化早报，推送至飞书员工群

### 节点清单
| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| search_news | `nodes/search_news_node.py` | task | 多维度搜索收集医疗行业资讯 | - | - |
| analyze_news | `nodes/analyze_news_node.py` | agent | AI分析：相关性判断、去重、评分、分类 | - | `config/analyze_news_llm_cfg.json` |
| generate_report | `nodes/generate_report_node.py` | agent | AI生成格式化早报内容 | - | `config/generate_report_llm_cfg.json` |
| send_feishu | `nodes/send_feishu_node.py` | task | 通过Webhook推送早报到飞书群 | - | - |

**类型说明**: task(task节点) / agent(大模型) / condition(条件分支) / looparray(列表循环) / loopcond(条件循环)

## 子图清单
无子图。

## 技能使用
- 节点`search_news`使用 web-search 技能（SearchClient），覆盖以下公众号搜索组：
  - 组1：上海联影、联影医疗、联影智融、联影智能、联心共振、国家药品监督管理局
  - 组2：中国医疗器械行业协会、医疗器械创新网、器械之家、赛柏蓝器械、众成医械、思宇MedTech
  - 组3：动脉网、健康界、医谷、医疗器械经销商联盟、CHC医疗传媒、动脉生物制造
  - 组4：西门子医疗、GE医疗、飞利浦医疗科技、MedTrend医趋势、MedWorld器械世界
  - 组5：36氪、第一财经YiMagazine、东软集团、医疗器械商业评论、医工研习社、Meta MI
  - 组6：品牌星球Brandstar、人物、极昼工作室、三联生活周刊、HERMES、GIADA
  - 组7：百达翡丽Patek Philippe、Apple
- 节点`analyze_news`使用 大语言模型 技能（LLMClient），模型 doubao-seed-2-0-lite-260215
- 节点`generate_report`使用 大语言模型 技能（LLMClient），模型 doubao-seed-2-0-pro-260215
- 节点`send_feishu`使用 httpx 调用飞书自定义机器人 Webhook API

## 工作流输入
- `report_date`: 报告日期（可选，默认昨天）
- `feishu_webhook_url`: 飞书群机器人Webhook地址（必填）

## 工作流输出
- `report_text`: 早报内容文本
- `send_status`: 推送状态（success/failed）
- `article_count`: 资讯数量
- `report_date`: 报告日期
- `error_message`: 错误信息（如有）
