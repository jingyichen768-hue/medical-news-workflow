# 医疗行业每日资讯早报工作流

每天自动收集医疗行业资讯，生成早报并推送到飞书群。

## 功能特点

- ✅ 自动搜索22个医疗行业公众号和媒体
- ✅ AI智能分析筛选（相关性、去重、评分、分类）
- ✅ 生成格式化早报（今日概览 + 5大分类 + 重点关注）
- ✅ 飞书群推送（支持折叠显示，手机阅读友好）
- ✅ 定时执行（每天北京时间9:00）

## 快速开始

### 1. 配置飞书 Webhook

在 GitHub 仓库的 **Settings → Secrets and variables → Actions** 中添加：

- **Name**: `FEISHU_WEBHOOK_URL`
- **Secret**: 你的飞书 Webhook 地址（例如：`https://open.feishu.cn/open-apis/bot/v2/hook/xxx`）

### 2. 手动测试

在 GitHub 仓库的 **Actions** 页面：
1. 点击左侧的「医疗早报定时任务」
2. 点击「Run workflow」按钮
3. 选择分支（main）
4. 点击「Run workflow」

等待1-2分钟，检查飞书群是否收到早报。

### 3. 查看执行结果

- **成功**：飞书群收到早报消息
- **失败**：在 Actions 页面查看日志，或下载日志文件

## 定时任务配置

定时任务已配置为**每天北京时间 9:00** 自动执行。

如需修改时间，编辑 `.github/workflows/daily_news.yml`：

```yaml
on:
  schedule:
    - cron: '0 1 * * *'  # UTC 1:00 = 北京时间 9:00
```

Cron 表达式说明：
- `0 1 * * *` = 每天 UTC 1:00（北京时间 9:00）
- `0 0 * * *` = 每天 UTC 0:00（北京时间 8:00）
- `0 2 * * *` = 每天 UTC 2:00（北京时间 10:00）

## 自定义配置

### 修改公众号列表

编辑 `src/graphs/nodes/search_news_node.py`，修改以下变量：

```python
wechat_group_1 = '"上海联影" OR "联影医疗" OR ...'
wechat_group_2 = '"动脉网" OR "健康界" OR ...'
# ... 更多组
```

### 修改推送时间

编辑 `.github/workflows/daily_news.yml`，修改 cron 表达式。

### 修改飞书 Webhook

在 GitHub Secrets 中更新 `FEISHU_WEBHOOK_URL`。

## 技术架构

```
定时触发 (GitHub Actions Cron)
    ↓
运行工作流 (scripts/run_workflow.py)
    ↓
资讯搜索收集 (search_news_node)
    ↓
AI分析筛选 (analyze_news_node)
    ↓
早报内容生成 (generate_report_node)
    ↓
飞书群推送 (send_feishu_node)
    ↓
飞书群收到早报
```

## 故障排查

### 飞书没收到消息

1. 检查 GitHub Actions 执行日志
2. 确认 `FEISHU_WEBHOOK_URL` 配置正确
3. 确认飞书机器人未被删除

### 工作流执行失败

1. 查看 Actions 页面的错误日志
2. 下载日志文件分析详细错误
3. 检查依赖是否安装成功

### 资讯数量太少

1. 检查公众号列表是否完整
2. 检查搜索关键词是否合适
3. 查看分析节点的过滤规则

## 许可证

MIT License
