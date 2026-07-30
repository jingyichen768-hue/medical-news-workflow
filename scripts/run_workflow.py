#!/usr/bin/env python3
"""
医疗早报工作流运行脚本
用于 GitHub Actions 定时任务调用
"""

import os
import sys
import json
import logging
import httpx
from datetime import datetime, timedelta

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'/tmp/medical_news_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def run_workflow():
    """运行早报工作流"""
    
    # 获取飞书 Webhook 地址（从环境变量）
    feishu_webhook_url = os.getenv('FEISHU_WEBHOOK_URL')
    if not feishu_webhook_url:
        logger.error("未配置 FEISHU_WEBHOOK_URL 环境变量")
        sys.exit(1)
    
    # 计算昨天的日期
    yesterday = datetime.now() - timedelta(days=1)
    report_date = yesterday.strftime("%Y-%m-%d")
    
    logger.info(f"开始运行医疗早报工作流，日期：{report_date}")
    
    # 调用工作流 API
    # 注意：这里需要根据实际的工作流部署方式调整
    # 如果是 Coze Coding 平台，需要替换为实际的 API 地址
    # 如果是本地运行，需要导入并调用工作流
    
    try:
        # 方案1：如果工作流已经部署为 API 服务
        # workflow_api_url = os.getenv('WORKFLOW_API_URL')
        # if workflow_api_url:
        #     response = httpx.post(
        #         workflow_api_url,
        #         json={
        #             "report_date": report_date,
        #             "feishu_webhook_url": feishu_webhook_url
        #         },
        #         timeout=300.0  # 5分钟超时
        #     )
        #     response.raise_for_status()
        #     logger.info(f"工作流调用成功：{response.json()}")
        
        # 方案2：如果工作流在本地运行（需要导入工作流代码）
        # 这里需要根据实际的工作流代码结构调整
        from src.graphs.graph import main_graph
        
        result = main_graph.invoke({
            "report_date": report_date,
            "feishu_webhook_url": feishu_webhook_url
        })
        
        logger.info(f"工作流执行完成")
        logger.info(f"推送状态：{result.get('send_status', 'unknown')}")
        logger.info(f"资讯数量：{result.get('article_count', 0)}")
        
        if result.get('send_status') != 'success':
            logger.error(f"推送失败：{result.get('error_message', '')}")
            sys.exit(1)
        
    except Exception as e:
        logger.error(f"工作流执行失败：{e}")
        sys.exit(1)
    
    logger.info("医疗早报工作流运行完成")


if __name__ == "__main__":
    run_workflow()
