"""医疗行业每日资讯早报 - 状态定义"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field


class GlobalState(BaseModel):
    """全局状态定义"""
    raw_articles: List[Dict] = Field(default=[], description="原始搜索结果列表")
    analyzed_articles: List[Dict] = Field(default=[], description="分析后的资讯列表（含评分、分类、摘要）")
    report_text: str = Field(default="", description="格式化后的早报文本")
    article_count: int = Field(default=0, description="入选资讯数量")
    send_status: str = Field(default="", description="飞书推送状态：success/failed/pending")
    send_time: str = Field(default="", description="飞书推送时间")
    error_message: str = Field(default="", description="错误信息")
    report_date: str = Field(default="", description="报告日期（YYYY-MM-DD）")


class GraphInput(BaseModel):
    """工作流输入"""
    report_date: Optional[str] = Field(default="", description="报告日期，格式YYYY-MM-DD，默认为昨天")
    feishu_webhook_url: str = Field(..., description="飞书群机器人Webhook地址")


class GraphOutput(BaseModel):
    """工作流输出"""
    report_text: str = Field(..., description="早报内容文本")
    send_status: str = Field(..., description="推送状态")
    article_count: int = Field(..., description="资讯数量")
    report_date: str = Field(..., description="报告日期")
    error_message: str = Field(default="", description="错误信息")


# ========== 资讯搜索节点 ==========

class SearchNewsInput(BaseModel):
    """资讯搜索节点输入"""
    report_date: str = Field(default="", description="报告日期，格式YYYY-MM-DD")


class SearchNewsOutput(BaseModel):
    """资讯搜索节点输出"""
    raw_articles: List[Dict] = Field(..., description="原始搜索结果列表")
    report_date: str = Field(..., description="报告日期")


# ========== 资讯分析节点 ==========

class AnalyzeNewsInput(BaseModel):
    """资讯分析节点输入"""
    raw_articles: List[Dict] = Field(..., description="原始搜索结果列表")
    report_date: str = Field(..., description="报告日期")


class AnalyzeNewsOutput(BaseModel):
    """资讯分析节点输出"""
    analyzed_articles: List[Dict] = Field(..., description="分析后的资讯列表，含分类、评分、摘要")


# ========== 早报生成节点 ==========

class GenerateReportInput(BaseModel):
    """早报生成节点输入"""
    analyzed_articles: List[Dict] = Field(..., description="分析后的资讯列表")
    report_date: str = Field(..., description="报告日期")


class GenerateReportOutput(BaseModel):
    """早报生成节点输出"""
    report_text: str = Field(..., description="格式化后的早报文本")
    article_count: int = Field(..., description="资讯数量")


# ========== 飞书推送节点 ==========

class SendFeishuInput(BaseModel):
    """飞书推送节点输入"""
    report_text: str = Field(..., description="早报文本内容")
    feishu_webhook_url: str = Field(..., description="飞书Webhook地址")
    report_date: str = Field(..., description="报告日期")


class SendFeishuOutput(BaseModel):
    """飞书推送节点输出"""
    send_status: str = Field(..., description="推送状态：success/failed")
    send_time: str = Field(..., description="推送时间")
    error_message: str = Field(default="", description="错误信息")
