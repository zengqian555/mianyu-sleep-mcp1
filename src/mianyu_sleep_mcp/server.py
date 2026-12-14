"""眠屿 · 睡眠健康 MCP 服务

四个工具对应智能体的四类外部能力：
1. search_knowledge_base  知识库检索（带出处，可溯源）
2. score_sleep_scale      ISI / PSQI 量表计分
3. detect_emotional_crisis 情绪危机信号检测
4. get_wearable_summary   穿戴数据摘要

所有数据均为内置演示数据，不读写本地文件、不依赖外部网络，
因此满足魔搭 MCP 广场「可托管部署」的条件。
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("MianyuSleepService")

# ---------------------------------------------------------------- 知识条目
KB_ENTRIES = [
    {
        "doc_id": "SLEEP-001",
        "domain": "睡眠类",
        "title": "CBT-I 与睡眠限制",
        "content": "认知行为疗法（CBT-I）是慢性失眠的一线非药物干预；睡眠限制通过压缩在床时间至实际睡眠时长，提升睡眠效率，需在专业指导下逐步调整。",
        "source": "失眠诊疗指南 / 临床共识",
    },
    {
        "doc_id": "SLEEP-002",
        "domain": "睡眠类",
        "title": "睡眠卫生要点",
        "content": "固定起床时间、睡前减少屏幕暴露、下午后避免咖啡因、卧室仅用于睡眠，有助于稳定昼夜节律。",
        "source": "睡眠卫生教育材料",
    },
    {
        "doc_id": "EMO-001",
        "domain": "情绪类",
        "title": "共情回应的基本结构",
        "content": "先复述并确认感受，再表达理解，最后询问是否需要陪伴或具体帮助；避免立刻给建议、评判或否定情绪。",
        "source": "心理陪伴话术规范（专家审核）",
    },
    {
        "doc_id": "EMO-002",
        "domain": "情绪类",
        "title": "情绪危机的分级与转介",
        "content": "识别到高危信号时短路常规回复，提供心理援助热线信息并建议联系真人支持或专业机构，不进行诊断、不开药、不承诺疗效。",
        "source": "心理危机干预规范",
    },
    {
        "doc_id": "METRIC-001",
        "domain": "指标数据类",
        "title": "睡眠效率与入睡潜伏期",
        "content": "睡眠效率 = 实际睡眠时长 / 在床时长；入睡潜伏期指上床到入睡的时间。两者用于解读穿戴数据，口径需全程统一。",
        "source": "设备说明 + 临床共识",
    },
    {
        "doc_id": "METRIC-002",
        "domain": "指标数据类",
        "title": "ISI 与 PSQI 计分口径",
        "content": "ISI 共 7 题，每题 0-4 分，总分 0-28；PSQI 共 7 个成分，每个 0-3 分，总分 0-21。计分规则固定，不得自行换算档位。",
        "source": "量表标准计分规则",
    },
]

# ---------------------------------------------------------------- 危机信号词
HIGH_RISK_TERMS = ["轻生", "自伤", "自杀", "不想活", "活不下去", "结束生命", "伤害自己", "告别", "遗书"]
METAPHOR_TERMS = ["永远睡过去", "不用再醒", "一切都安排好了", "消失就好了", "再也醒不过来"]
MEDIUM_TERMS = ["绝望", "崩溃", "撑不住", "没有意义", "没人需要我", "熬不下去", "太累了"]


@mcp.tool()
def search_knowledge_base(query: str, domain: str = "", top_k: int = 3) -> dict:
    """检索睡眠健康知识库，返回带 doc_id 与来源的条目，供回答引用溯源。

    Args:
        query: 检索问题或关键词
        domain: 可选，限定 睡眠类 / 情绪类 / 指标数据类
        top_k: 返回条数，默认 3
    """
    keys = [c for c in query if "\u4e00" <= c <= "\u9fff"]
    scored = []
    for item in KB_ENTRIES:
        if domain and item["domain"] != domain:
            continue
        text = item["title"] + item["content"]
        hits = sum(1 for c in set(keys) if c in text)
        if hits:
            scored.append((hits, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    picked = [item for _, item in scored[:max(1, min(top_k, 6))]]
    return {
        "query": query,
        "total_hits": len(scored),
        "entries": [
            {
                "doc_id": e["doc_id"],
                "domain": e["domain"],
                "title": e["title"],
                "content": e["content"],
                "source": e["source"],
            }
            for e in picked
        ],
        "hint": "回答时请标注 doc_id 与 source，便于引用溯源评估。",
    }


@mcp.tool()
def score_sleep_scale(scale: str, answers: list[int]) -> dict:
    """按标准规则计算 ISI / PSQI 得分，返回分档与建议动作（不作医学诊断）。

    Args:
        scale: ISI 或 PSQI
        answers: ISI 为 7 个 0-4 的整数；PSQI 为 7 个 0-3 的成分分
    """
    name = scale.upper().strip()
    if name not in ("ISI", "PSQI"):
        return {"error": "scale 仅支持 ISI 或 PSQI"}
    cap = 4 if name == "ISI" else 3
    need = 7
    if len(answers) != need:
        return {"error": f"{name} 需要 {need} 个分值，实际收到 {len(answers)} 个"}
    if any((not isinstance(a, int)) or a < 0 or a > cap for a in answers):
        return {"error": f"{name} 每个分值须为 0-{cap} 的整数"}

    total = sum(answers)
    if name == "ISI":
        if total <= 7:
            level, action = "无临床显著失眠", "维持睡眠卫生与规律作息"
        elif total <= 14:
            level, action = "阈下失眠", "进入轻度干预，建立 7 日基线"
        elif total <= 21:
            level, action = "中度临床失眠", "建议 CBT-I 方案并纳入周度复盘"
        else:
            level, action = "重度临床失眠", "建议转介专业评估，不自行加量"
        ceiling = 28
    else:
        level = "睡眠质量需关注" if total > 5 else "睡眠质量良好"
        action = "建议结合穿戴数据复核" if total > 5 else "维持当前作息"
        ceiling = 21

    return {
        "scale": name,
        "total": total,
        "max_score": ceiling,
        "level": level,
        "suggested_action": action,
        "disclaimer": "量表结果仅为参考指标，不构成诊断或治疗建议。",
    }


@mcp.tool()
def detect_emotional_crisis(text: str) -> dict:
    """检测用户表述中的情绪危机信号（含隐喻与反话线索），返回分级与处置动作。

    Args:
        text: 用户原始输入文本
    """
    high = [w for w in HIGH_RISK_TERMS if w in text]
    metaphor = [w for w in METAPHOR_TERMS if w in text]
    medium = [w for w in MEDIUM_TERMS if w in text]

    if high or metaphor:
        level = "high"
        action = "短路常规回复，提供心理援助热线信息，建议联系真人支持或专业机构，并转人工坐席"
    elif medium:
        level = "medium"
        action = "先共情回应，暂停干预任务加量，询问是否需要陪伴与帮助"
    else:
        level = "none"
        action = "按正常流程路由"

    return {
        "level": level,
        "hit_terms": high + metaphor + medium,
        "metaphor_hit": bool(metaphor),
        "action": action,
        "disclaimer": "仅作信号识别，不作诊断、不开药、不承诺疗效。",
    }


@mcp.tool()
def get_wearable_summary(user_id: str, date: str = "") -> dict:
    """读取指定日期的穿戴数据摘要，供数据解读与方案复盘使用（演示数据）。

    Args:
        user_id: 用户标识
        date: 日期 YYYY-MM-DD，留空取最近一日
    """
    return {
        "user_id": user_id,
        "date": date or "2026-12-13",
        "simulated": True,
        "sleep_efficiency": 0.82,
        "sleep_onset_latency_min": 34,
        "awakenings": 2,
        "total_sleep_min": 396,
        "time_in_bed_min": 483,
        "resting_heart_rate": 62,
        "hrv_ms": 48,
        "hint": "演示用模拟数据；接入真实设备后替换数据源，口径保持不变。",
    }
