"""早报内容生成节点 - 根据分析结果生成格式化的每日早报"""

import os
import json
import logging
from typing import List, Dict

from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from langchain_core.messages import SystemMessage, HumanMessage

from graphs.state import GenerateReportInput, GenerateReportOutput

logger = logging.getLogger(__name__)


def generate_report_node(state: GenerateReportInput, config: RunnableConfig, runtime: Runtime[Context]) -> GenerateReportOutput:
    """
    title: 早报内容生成
    desc: 根据分析后的资讯生成格式化的每日早报，包含今日概览、分类资讯和重点关注
    integrations: 大语言模型
    """
    ctx = runtime.context

    analyzed_articles: List[Dict] = state.analyzed_articles
    report_date: str = state.report_date

    if not analyzed_articles:
        empty_report: str = f"医疗行业每日资讯早报｜{report_date}\n\n今日暂无值得重点关注的行业资讯。"
        return GenerateReportOutput(report_text=empty_report, article_count=0)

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
        articles=analyzed_articles,
        article_count=len(analyzed_articles)
    )

    # 调用LLM
    client = LLMClient(ctx=ctx)
    messages = [
        SystemMessage(content=sp),
        HumanMessage(content=user_prompt)
    ]

    response = client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
        temperature=llm_config.get("temperature", 0.3),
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

    report_text: str = content.strip()

    logger.info(f"早报生成完成，共 {len(analyzed_articles)} 条资讯")

    return GenerateReportOutput(
        report_text=report_text,
        article_count=len(analyzed_articles)
    )
