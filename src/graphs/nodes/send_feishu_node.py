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
    按双换行分段，每段作为一个markdown元素，主要分类间插入分隔线。
    """
    # 按双换行分割段落
    sections: List[str] = report_text.split("\n\n")
    elements: List[Dict] = []

    category_keywords = [
        "【政策与监管】", "【行业动态】", "【技术与产品】",
        "【竞争对手动态】", "【联影相关】", "今日重点关注"
    ]

    for section in sections:
        section_stripped: str = section.strip()
        if not section_stripped:
            continue

        # 在分类标题前插入分隔线
        is_category: bool = any(kw in section_stripped for kw in category_keywords)
        if is_category and elements:
            elements.append({"tag": "hr"})

        elements.append({
            "tag": "markdown",
            "content": section_stripped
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
                    "content": f"\U0001f4cb \u533b\u7597\u884c\u4e1a\u6bcf\u65e5\u8d44\u8baf\u65e9\u62a5\uff5c{report_date}"
                },
                "template": "blue"
            },
            "elements": elements
        }
    }

    return card
