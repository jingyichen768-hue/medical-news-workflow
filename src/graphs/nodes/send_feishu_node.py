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
    desc: 将生成的早报通过飞书自定义机器人Webhook推送到指定员工群，分两条消息发送（精简版+完整版）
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

    # 解析早报内容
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
            if detail_sections:
                detail_sections[-1] += "\n\n" + section_stripped

    # 构建精简版卡片（今日概览 + 今日重点关注）
    simple_elements: List[Dict] = []
    if overview_text:
        simple_elements.append({"tag": "markdown", "content": overview_text})
    simple_elements.append({"tag": "hr"})
    if focus_text:
        simple_elements.append({"tag": "markdown", "content": focus_text})
    if not simple_elements:
        simple_elements.append({"tag": "markdown", "content": report_text})

    simple_card: Dict = {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"📋 医疗行业每日资讯早报｜{report_date}"},
                "template": "blue"
            },
            "elements": simple_elements
        }
    }

    # 构建完整版卡片（所有分类详情）
    detail_elements: List[Dict] = []
    if detail_sections:
        detail_content: str = "\n\n---\n\n".join(detail_sections)
        detail_elements.append({"tag": "markdown", "content": detail_content})
    else:
        detail_elements.append({"tag": "markdown", "content": "今日暂无详细资讯。"})

    detail_card: Dict = {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": f"📖 完整早报详情｜{report_date}"},
                "template": "green"
            },
            "elements": detail_elements
        }
    }

    # 先发送精简版
    try:
        with httpx.Client(timeout=30.0) as http_client:
            resp = http_client.post(
                webhook_url,
                json=simple_card,
                headers={"Content-Type": "application/json"}
            )

            if resp.status_code == 200:
                resp_data: Dict = resp.json()
                code_val = resp_data.get("code", resp_data.get("StatusCode", -1))
                if isinstance(code_val, int) and code_val == 0:
                    logger.info(f"飞书推送精简版成功")
                else:
                    error_msg: str = resp_data.get("msg", "") or resp_data.get("StatusMessage", "未知错误")
                    logger.error(f"飞书推送精简版失败：{error_msg}")
                    return SendFeishuOutput(
                        send_status="failed",
                        send_time=send_time,
                        error_message=f"飞书API返回错误：{error_msg}"
                    )
            else:
                logger.error(f"飞书推送HTTP错误：{resp.status_code}")
                return SendFeishuOutput(
                    send_status="failed",
                    send_time=send_time,
                    error_message=f"HTTP状态码：{resp.status_code}"
                )
    except httpx.TimeoutException:
        logger.error("飞书推送超时")
        return SendFeishuOutput(
            send_status="failed",
            send_time=send_time,
            error_message="推送超时，请检查网络连接"
        )
    except Exception as e:
        logger.error(f"飞书推送异常：{e}")
        return SendFeishuOutput(
            send_status="failed",
            send_time=send_time,
            error_message=f"推送异常：{str(e)}"
        )

    # 再发送完整版（如果有详细内容）
    if detail_sections:
        try:
            with httpx.Client(timeout=30.0) as http_client:
                resp = http_client.post(
                    webhook_url,
                    json=detail_card,
                    headers={"Content-Type": "application/json"}
                )

                if resp.status_code == 200:
                    resp_data: Dict = resp.json()
                    code_val = resp_data.get("code", resp_data.get("StatusCode", -1))
                    if isinstance(code_val, int) and code_val == 0:
                        logger.info(f"飞书推送完整版成功")
                    else:
                        error_msg: str = resp_data.get("msg", "") or resp_data.get("StatusMessage", "未知错误")
                        logger.warning(f"飞书推送完整版失败：{error_msg}")
                else:
                    logger.warning(f"飞书推送完整版HTTP错误：{resp.status_code}")
        except Exception as e:
            logger.warning(f"飞书推送完整版异常：{e}")

    logger.info(f"飞书推送完成，时间：{send_time}")
    return SendFeishuOutput(
        send_status="success",
        send_time=send_time,
        error_message=""
    )
