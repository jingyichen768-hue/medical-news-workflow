#!/usr/bin/env python3
"""
医疗行业每日资讯早报 - 定时任务调用脚本
每天自动调用工作流 API，触发早报生成和飞书推送
"""

import requests
import json
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/tmp/medical_news_scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============ 配置区域 ============
# 工作流 API 地址（需要替换成你的实际地址）
WORKFLOW_API_URL = "https://f3qsr3kkys.coze.site/api/run"

# 飞书 Webhook 地址
FEISHU_WEBHOOK_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/e3b32c6a-7517-421d-aeef-1966931d6a70"

# API 认证信息（如果需要）
API_KEY = ""  # 如果 API 需要认证，填写 API Key
# ==================================


def trigger_workflow():
    """
    调用工作流 API，触发早报生成
    """
    logger.info("=" * 60)
    logger.info("开始触发医疗早报工作流")
    logger.info(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 请求参数
    payload = {
        "report_date": "",  # 留空，自动取昨天
        "feishu_webhook_url": FEISHU_WEBHOOK_URL
    }
    
    # 请求头
    headers = {
        "Content-Type": "application/json"
    }
    
    # 如果有 API Key，添加到请求头
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    
    try:
        # 发送 POST 请求
        logger.info(f"调用 API: {WORKFLOW_API_URL}")
        logger.info(f"请求参数: {json.dumps(payload, ensure_ascii=False)}")
        
        response = requests.post(
            WORKFLOW_API_URL,
            json=payload,
            headers=headers,
            timeout=300  # 5分钟超时（工作流可能需要较长时间）
        )
        
        # 检查响应状态
        if response.status_code == 200:
            result = response.json()
            logger.info(f"API 调用成功！")
            logger.info(f"响应结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
            
            # 检查业务状态
            if result.get("send_status") == "success":
                logger.info("✅ 早报推送成功！")
                return True
            else:
                error_msg = result.get("error_message", "未知错误")
                logger.warning(f"⚠️ 工作流执行完成，但推送状态：{result.get('send_status')}")
                logger.warning(f"错误信息：{error_msg}")
                return False
        else:
            logger.error(f"❌ API 调用失败！HTTP 状态码：{response.status_code}")
            logger.error(f"响应内容：{response.text}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error(" API 调用超时（超过5分钟）")
        return False
    except requests.exceptions.ConnectionError as e:
        logger.error(f"❌ 网络连接失败：{e}")
        return False
    except Exception as e:
        logger.error(f"❌ 未知错误：{e}")
        return False


def main():
    """
    主函数
    """
    logger.info("医疗早报定时任务启动")
    
    # 触发工作流
    success = trigger_workflow()
    
    if success:
        logger.info("✅ 定时任务执行成功")
    else:
        logger.error(" 定时任务执行失败")
    
    logger.info("=" * 60)
    
    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
