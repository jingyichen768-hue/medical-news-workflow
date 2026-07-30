"""医疗行业每日资讯早报 - 主图编排"""

from langgraph.graph import StateGraph, END

from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
)
from graphs.nodes.search_news_node import search_news_node
from graphs.nodes.analyze_news_node import analyze_news_node
from graphs.nodes.generate_report_node import generate_report_node
from graphs.nodes.send_feishu_node import send_feishu_node

# 创建状态图，指定全局状态、输入和输出结构
builder = StateGraph(GlobalState, input_schema=GraphInput, output_schema=GraphOutput)

# 添加节点
builder.add_node("search_news", search_news_node)
builder.add_node("analyze_news", analyze_news_node, metadata={
    "type": "agent",
    "llm_cfg": "config/analyze_news_llm_cfg.json"
})
builder.add_node("generate_report", generate_report_node, metadata={
    "type": "agent",
    "llm_cfg": "config/generate_report_llm_cfg.json"
})
builder.add_node("send_feishu", send_feishu_node)

# 设置入口点
builder.set_entry_point("search_news")

# 添加边：线性流程
builder.add_edge("search_news", "analyze_news")
builder.add_edge("analyze_news", "generate_report")
builder.add_edge("generate_report", "send_feishu")
builder.add_edge("send_feishu", END)

# 编译图
main_graph = builder.compile()
