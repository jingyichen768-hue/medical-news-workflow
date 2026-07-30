"""资讯搜索收集节点 - 通过搜索引擎收集医疗行业资讯"""

import os
import json
import logging
from typing import List, Dict, Any

from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import SearchClient

from graphs.state import SearchNewsInput, SearchNewsOutput

logger = logging.getLogger(__name__)


def search_news_node(state: SearchNewsInput, config: RunnableConfig, runtime: Runtime[Context]) -> SearchNewsOutput:
    """
    title: 资讯搜索收集
    desc: 通过搜索引擎多维度收集医疗行业资讯，覆盖联影动态、政策监管、技术进展、竞争对手及指定公众号文章
    integrations: web-search
    """
    ctx = runtime.context

    # 确定报告日期
    report_date: str = state.report_date
    if not report_date:
        from datetime import datetime, timedelta
        yesterday = datetime.now() - timedelta(days=1)
        report_date = yesterday.strftime("%Y-%m-%d")

    # 定义搜索查询策略
    search_queries: List[Dict[str, Any]] = [
        {"query": "联影医疗 OR 上海联影", "count": 15, "desc": "联影相关新闻"},
        {"query": "医疗器械 政策 OR 监管 OR 招采 OR 集采", "count": 15, "desc": "政策监管信息"},
        {"query": "医学影像 OR 放射治疗 OR 生命科学仪器 OR 医疗设备", "count": 15, "desc": "影像/放疗/生命科学"},
        {"query": "医疗AI OR 医疗大模型 OR 智慧医疗", "count": 15, "desc": "医疗AI/智慧医疗"},
        {"query": "西门子医疗 OR GE医疗 OR 飞利浦医疗 OR 迈瑞医疗", "count": 15, "desc": "竞争对手动态"},
        {"query": "医疗器械 新品发布 OR 融资 OR 合作 OR 战略", "count": 15, "desc": "市场动态"},
    ]

    # 指定公众号搜索（按相关性分组，避免单次查询过长）
    wechat_groups: List[str] = [
        # 组1：联影系 + 监管机构 + 行业媒体
        '"上海联影" OR "联影医疗" OR "联影智融" OR "联影智能" OR "联心共振" OR "国家药品监督管理局"',
        # 组2：行业协会 + 专业媒体
        '"中国医疗器械行业协会" OR "医疗器械创新网" OR "器械之家" OR "赛柏蓝器械" OR "众成医械" OR "思宇MedTech"',
        # 组3：行业媒体（续）
        '"动脉网" OR "健康界" OR "医谷" OR "医疗器械经销商联盟" OR "CHC医疗传媒" OR "动脉生物制造"',
        # 组4：国际企业 + 医械媒体
        '"西门子医疗" OR "GE医疗" OR "GE healthcare" OR "飞利浦医疗科技" OR "MedTrend医趋势" OR "MedWorld器械世界"',
        # 组5：商业/科技媒体（覆盖医疗报道）
        '"36氪" OR "第一财经YiMagazine" OR "东软集团" OR "医疗器械商业评论" OR "医工研习社" OR "Meta MI"',
        # 组6：综合媒体（偶尔覆盖医疗话题）
        '"品牌星球Brandstar" OR "人物" OR "极昼工作室" OR "三联生活周刊" OR "HERMES" OR "GIADA"',
        # 组7：其他
        '"百达翡丽Patek Philippe" OR "Apple"',
    ]
    for i, group in enumerate(wechat_groups):
        search_queries.append({"query": f"{group} 医疗", "count": 15, "desc": f"指定公众号文章(组{i+1})"})

    # 执行搜索
    client = SearchClient(ctx=ctx)
    all_articles: List[Dict] = []
    seen_urls: set = set()

    for sq in search_queries:
        try:
            response = client.search(
                query=sq["query"],
                search_type="web",
                count=sq.get("count", 10),
                time_range="1d",
                need_summary=True,
                need_url=True
            )

            if response.web_items:
                for item in response.web_items:
                    url: str = item.url or ""
                    if url and url not in seen_urls:
                        seen_urls.add(url)
                        article: Dict[str, str] = {
                            "title": item.title or "",
                            "url": url,
                            "snippet": item.snippet or "",
                            "summary": item.summary or "",
                            "site_name": item.site_name or "",
                            "publish_time": item.publish_time or "",
                            "search_desc": sq["desc"]
                        }
                        all_articles.append(article)
        except Exception as e:
            logger.warning(f"搜索查询失败 [{sq['desc']}]: {e}")
            continue

    logger.info(f"共收集到 {len(all_articles)} 条不重复资讯")

    return SearchNewsOutput(
        raw_articles=all_articles,
        report_date=report_date
    )
