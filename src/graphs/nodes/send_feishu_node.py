"""飞书群推送节点 - 通过Webhook将早报推送到飞书员工群"""

import json
import logging
from datetime import datetime
from typing import List, Dict

import httpx
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import SendFeishuInput, SendFeishuOutput

logger = logging.getLogger(__name__)


def send_feishu_node(state: SendFeishuInput, config: RunnableConfig, runtime: Runtime[Context]) -> SendFeishuOutput:
    """
    title: 飞书群推送
    desc: 将生成的早报通过飞书自定义机器人Webhook推送到指定员工群，使用卡片消息格式适配手机阅读
    """
    ctx = runtime.context

    report_text: str = state.report_text
    webhook_url: str = state.feishu_webhook_url
    report_date: str = state.report_date
    send_time: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 校验输入
    if not webhook_url:
        logger.error("飞书Webhook地址为空")
        return SendFeishuOutput(
            send_status="failed",
            send_time=send_time,
            error_message="飞书Webhook地址为空"
        )

    if not report_text:
        logger.error("早报内容为空")
        return SendFeishuOutput(
            send_status="failed",
            send_time=send_time,
            error_message="早报内容为空"
        )

    # 构建飞书卡片消息
    card_message: Dict = _build_card_message(report_text, report_date)

    try:
        with httpx.Client(timeout=30.0) as http_client:
            resp = http_client.post(
                webhook_url,
                json=card_message,
                headers={"Content-Type": "application/json"}
            )

            if resp.status_code == 200:
                resp_data: Dict = resp.json()
                # 飞书Webhook成功响应：code=0 或 StatusCode=0
                code_val = resp_data.get("code", resp_data.get("StatusCode", -1))
                if isinstance(code_val, int) and code_val == 0:
                    logger.info(f"飞书推送成功，时间: {send_time}")
                    return SendFeishuOutput(
                        send_status="success",
                        send_time=send_time,
                        error_message=""
                    )
                else:
                    error_msg: str = resp_data.get("msg", "") or resp_data.get("StatusMessage", "未知错误")
                    logger.error(f"飞书API返回错误: {error_msg}")
                    return SendFeishuOutput(
                        send_status="failed",
                        send_time=send_time,
                        error_message=f"飞书API返回错误: {error_msg}"
                    )
            else:
                logger.error(f"飞书推送HTTP错误: {resp.status_code}, body: {resp.text[:200]}")
                return SendFeishuOutput(
                    send_status="failed",
                    send_time=send_time,
                    error_message=f"HTTP状态码: {resp.status_code}"
                )
    except httpx.TimeoutException:
        logger.error("飞书推送超时")
        return SendFeishuOutput(
            send_status="failed",
            send_time=send_time,
            error_message="推送超时，请检查网络连接"
        )
    except Exception as e:
        logger.error(f"飞书推送异常: {e}")
        return SendFeishuOutput(
            send_status="failed",
            send_time=send_time,
            error_message=f"推送异常: {str(e)}"
        )


def _build_card_message(report_text: str, report_date: str) -> Dict:
    """
    将早报文本转换为飞书卡片消息格式。
    默认只显示今日概览和重点关注，详细内容折叠起来，点击展开。
    """
    # 解析早报内容，分离概览、重点关注和详细分类
    overview_text: str = ""
    focus_text: str = ""
    detail_sections: List[str] = []

    sections: List[str] = report_text.split("\n\n")
    current_section_type: str = ""

    for section in sections:
        section_stripped: str = section.strip()
        if not section_stripped:
            continue

        if "今日概览" in section_stripped:
            current_section_type = "overview"
            overview_text = section_stripped
        elif "今日重点关注" in section_stripped:
            current_section_type = "focus"
            focus_text = section_stripped
        elif section_stripped.startswith("【"):
            current_section_type = "detail"
            detail_sections.append(section_stripped)
        elif current_section_type == "detail":
            # 继续添加到上一个分类
            if detail_sections:
                detail_sections[-1] += "\n\n" + section_stripped

    # 构建飞书卡片元素
    elements: List[Dict] = []

    # 1. 今日概览（默认显示）
    if overview_text:
        elements.append({
            "tag": "markdown",
            "content": overview_text
        })

    # 2. 分隔线
    elements.append({"tag": "hr"})

    # 3. 今日重点关注（默认显示）
    if focus_text:
        elements.append({
            "tag": "markdown",
            "content": focus_text
        })

    # 4. 详细内容（折叠）
    if detail_sections:
        # 将所有分类内容合并，用分隔线隔开
        detail_content: str = "\n\n---\n\n".join(detail_sections)

        # 使用飞书折叠语法
        fold_markdown: str = f'<fold summary="👉 点击展开查看完整早报（{len(detail_sections)}个分类）">\n{detail_content}\n</fold>'

        elements.append({"tag": "hr"})
        elements.append({
            "tag": "markdown",
            "content": fold_markdown
        })

    # 兜底：如果解析为空，直接放全文
    if not elements:
        elements.append({
            "tag": "markdown",
            "content": report_text
        })

    card: Dict = {
        "msg_type": "interactive",
        "card": {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": f"📋 医疗行业每日资讯早报｜{report_date}"
                },
                "template": "blue"
            },
            "elements": elements
        }
    }

    return card
