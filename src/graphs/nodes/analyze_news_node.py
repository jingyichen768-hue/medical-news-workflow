"""资讯分析筛选节点 - 使用AI进行相关性判断、去重、评分和分类"""

import os
import re
import json
import logging
from typing import List, Dict

from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from langchain_core.messages import SystemMessage, HumanMessage

from graphs.state import AnalyzeNewsInput, AnalyzeNewsOutput

logger = logging.getLogger(__name__)


def analyze_news_node(state: AnalyzeNewsInput, config: RunnableConfig, runtime: Runtime[Context]) -> AnalyzeNewsOutput:
    """
    title: 资讯分析筛选
    desc: 使用AI对搜索到的资讯进行相关性判断、去重、重要性评分和分类，筛选出5-10条最有价值的信息
    integrations: 大语言模型
    """
    ctx = runtime.context

    raw_articles: List[Dict] = state.raw_articles
    report_date: str = state.report_date

    if not raw_articles:
        logger.info("无原始资讯，跳过分析")
        return AnalyzeNewsOutput(analyzed_articles=[])

    # 代码层面过滤：只保留专业医疗媒体来源
    blocked_sources = [
        "新浪", "sina", "finance.sina", "新浪看点", "新浪财经",
        "同花顺", "10jqka",
        "抖音", "baike",
        "今日头条", "toutiao",
        "搜狐", "sohu", "m.sohu",
        "中华网", "china.com",
        "凤凰网", "ifeng",
        "东方财富", "eastmoney", "caifuhao",
        "中证网", "cs.com.cn",
        "网易", "163.com", "m.163.com",
        "腾讯", "qq.com",
        "百度", "baidu",
        "企查查", "qcc.com",
    ]
    
    filtered_articles: List[Dict] = []
    for article in raw_articles:
        source = article.get("site_name", "").lower()
        url = article.get("url", "").lower()
        # 检查来源和URL是否包含被屏蔽的关键词
        is_blocked = any(keyword in source or keyword in url for keyword in blocked_sources)
        if not is_blocked:
            filtered_articles.append(article)
    
    logger.info(f"代码过滤：{len(raw_articles)} -> {len(filtered_articles)} 条（过滤掉非专业媒体）")
    
    if not filtered_articles:
        logger.info("过滤后无有效资讯")
        return AnalyzeNewsOutput(analyzed_articles=[])

    # 读取LLM配置
    cfg_file: str = os.path.join(os.getenv("COZE_WORKSPACE_PATH", ""), config["metadata"]["llm_cfg"])
    with open(cfg_file, "r", encoding="utf-8") as f:
        llm_cfg: Dict = json.load(f)

    llm_config: Dict = llm_cfg.get("config", {})
    sp: str = llm_cfg.get("sp", "")
    up_template: str = llm_cfg.get("up", "")

    # 渲染用户提示词
    up_tpl = Template(up_template)
    user_prompt: str = up_tpl.render(
        report_date=report_date,
        articles=filtered_articles,
        article_count=len(filtered_articles)
    )

    # 调用LLM
    client = LLMClient(ctx=ctx)
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt)
    ]

    response = client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.1),
        top_p=llm_config.get("top_p", 0.7),
        max_completion_tokens=llm_config.get("max_completion_tokens", 8192)
    )

    # 安全提取文本内容
    content: str = ""
    raw_content = response.content
    if isinstance(raw_content, str):
        content = raw_content
    elif isinstance(raw_content, list):
        if raw_content and isinstance(raw_content[0], str):
            content = " ".join(raw_content)
        else:
            text_parts: List[str] = [
                item.get("text", "")
                for item in raw_content
                if isinstance(item, dict) and item.get("type") == "text"
            ]
            content = " ".join(text_parts)
    else:
        content = str(raw_content)

    # 解析JSON响应
    analyzed_articles: List[Dict] = []
    try:
        content_stripped: str = content.strip()
        # 移除markdown代码块
        if content_stripped.startswith("```"):
            lines: List[str] = content_stripped.split("\n")
            json_lines: List[str] = []
            in_block: bool = False
            for line in lines:
                if line.strip().startswith("```"):
                    in_block = not in_block
                    continue
                if in_block:
                    json_lines.append(line)
            content_stripped = "\n".join(json_lines)

        parsed = json.loads(content_stripped)
        if isinstance(parsed, list):
            analyzed_articles = parsed
        elif isinstance(parsed, dict):
            articles_val = parsed.get("articles", [])
            if isinstance(articles_val, list):
                analyzed_articles = articles_val
    except json.JSONDecodeError:
        # 尝试从文本中提取JSON数组
        json_match = re.search(r'\[[\s\S]*\]', content)
        if json_match:
            try:
                analyzed_articles = json.loads(json_match.group())
            except json.JSONDecodeError:
                logger.error("无法从响应中提取有效JSON")

    # 验证每条资讯的必要字段
    valid_articles: List[Dict] = []
    for article in analyzed_articles:
        if isinstance(article, dict) and article.get("title") and article.get("url"):
            valid_articles.append(article)

    logger.info(f"分析完成，筛选出 {len(valid_articles)} 条有效资讯")

    return AnalyzeNewsOutput(analyzed_articles=valid_articles)
