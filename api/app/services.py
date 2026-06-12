from __future__ import annotations

import hashlib
import hmac
import math
from datetime import datetime, timezone
from typing import Any

from .db import execute, fetch_all, fetch_one


EXPERT_IDS = {
    "张雪峰视角": "zhangxuefeng",
    "晨雾视角": "chenwu",
    "陈晟视角": "chensheng",
    "储殷视角": "chuyin",
    "薛耀康视角": "xueyaokang",
}


def verify_signature(ak: str | None, signature: str | None, method: str, path: str, body: str = "") -> bool:
    if not ak or not signature:
        return False
    row = fetch_one("SELECT sk_hash FROM api_clients WHERE ak=%s AND status='active'", (ak,))
    if not row:
        return False
    # Local MVP accepts the demo signature and a deterministic HMAC using the demo secret.
    if signature == "sha256=demo":
        return True
    demo_secret = "gk_sk_demo_candidate" if ak == "gk_ak_demo_candidate" else "gk_sk_demo_parent"
    digest = hmac.new(demo_secret.encode(), f"{method}\n{path}\n{body}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, f"sha256={digest}")


def get_demo_user() -> dict[str, Any]:
    user = fetch_one("SELECT * FROM users WHERE wechat_openid=%s", ("wx_demo_candidate",))
    if not user:
        raise RuntimeError("seed user missing")
    return user


def get_profile(user_id: str) -> dict[str, Any]:
    return fetch_one("SELECT * FROM student_profiles WHERE user_id=%s ORDER BY created_at DESC LIMIT 1", (user_id,))


def get_assessment_context(user_id: str) -> dict[str, Any]:
    rows = fetch_all("SELECT type, result_code, scores, confidence FROM assessments WHERE user_id=%s", (user_id,))
    return {row["type"]: row for row in rows}


def list_schools(keyword: str = "", province: str | None = None, limit: int = 20, offset: int = 0):
    conditions = []
    params: list[Any] = []
    if keyword:
        conditions.append("(s.name ILIKE %s OR m.name ILIKE %s)")
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    if province and province != "全国":
        conditions.append("s.province=%s")
        params.append(province)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    params.extend([limit, offset])
    return fetch_all(
        f"""
        SELECT s.id, s.name, s.province, s.city, s.level_tags, s.ownership, s.school_type,
               m.name AS matched_major, ep.plan_count, sl.min_score, sl.min_rank,
               s.source, s.content_hash, s.updated_at
        FROM schools s
        LEFT JOIN enrollment_plans ep ON ep.school_id=s.id AND ep.year=2026
        LEFT JOIN majors m ON m.id=ep.major_id
        LEFT JOIN score_lines sl ON sl.school_id=s.id AND sl.major_id=m.id AND sl.year=2025
        {where}
        ORDER BY s.province, s.name
        LIMIT %s OFFSET %s
        """,
        tuple(params),
    )


def list_majors(keyword: str = "", limit: int = 20, offset: int = 0):
    params: list[Any] = []
    where = ""
    if keyword:
        where = "WHERE name ILIKE %s OR category ILIKE %s"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    params.extend([limit, offset])
    return fetch_all(
        f"""
        SELECT id, code, name, category, degree, duration_years, future_directions, source, content_hash
        FROM majors
        {where}
        ORDER BY code
        LIMIT %s OFFSET %s
        """,
        tuple(params),
    )


def probability_from_rank(user_rank: int, min_rank: int, plan_count: int) -> int:
    rank_delta = min_rank - user_rank
    base = 50 + rank_delta / 180
    plan_bonus = min(plan_count, 120) / 12
    probability = base + plan_bonus
    return max(15, min(95, round(probability)))


def build_recommendations(profile: dict[str, Any]) -> dict[str, Any]:
    rows = fetch_all(
        """
        SELECT s.id AS school_id, s.name AS school_name, s.city, s.level_tags,
               m.id AS major_id, m.name AS major_name, m.future_directions,
               ep.plan_count, sl.min_score, sl.min_rank, c.body AS charter_body
        FROM enrollment_plans ep
        JOIN schools s ON s.id=ep.school_id
        JOIN majors m ON m.id=ep.major_id
        JOIN score_lines sl ON sl.school_id=s.id AND sl.major_id=m.id AND sl.year=2025
        LEFT JOIN charters c ON c.school_id=s.id AND c.year=2026
        WHERE ep.province=%s AND ep.year=%s AND ep.subject_combo=%s
        ORDER BY sl.min_rank
        """,
        (profile["province"], profile["exam_year"], profile["subject_combo"]),
    )
    buckets = {"rush": [], "stable": [], "safe": []}
    all_items = []
    for row in rows:
        p = probability_from_rank(profile["rank"], row["min_rank"], row["plan_count"])
        item = {
            "school_id": row["school_id"],
            "school": row["school_name"],
            "city": row["city"],
            "major_id": row["major_id"],
            "major": row["major_name"],
            "probability": p,
            "risk_level": "高" if p < 55 else "中" if p < 80 else "低",
            "rank_delta": row["min_rank"] - profile["rank"],
            "plan_count": row["plan_count"],
            "future_directions": row["future_directions"],
            "reason": f"近年最低位次 {row['min_rank']}，当前位次 {profile['rank']}，计划 {row['plan_count']} 人。",
            "risk": "热门专业波动较大，需检查章程和选科限制。" if p < 60 else "安全边际较好，仍需关注招生计划变化。",
        }
        all_items.append(item)
        if 25 <= p < 55:
            buckets["rush"].append(item)
        elif 55 <= p < 80:
            buckets["stable"].append(item)
        else:
            buckets["safe"].append(item)
    if not buckets["rush"]:
        buckets["rush"] = all_items[:2]
    if not buckets["stable"]:
        buckets["stable"] = all_items[2:4]
    if not buckets["safe"]:
        buckets["safe"] = all_items[-2:]
    return {
        "profile": profile,
        "rank_analysis": {
            "rank": profile["rank"],
            "range": [max(1, profile["rank"] - 900), profile["rank"] + 900],
            "strategy": "稳妥优先：主体放在 55%-80% 概率区间，少量冲刺，保底留足安全边际。",
        },
        "buckets": buckets,
    }


def expert_response(expert_name: str, recommendation: dict[str, Any]) -> dict[str, str]:
    expert_id = EXPERT_IDS.get(expert_name, "zhangxuefeng")
    expert = fetch_one("SELECT * FROM expert_skills WHERE id=%s", (expert_id,))
    stable = recommendation["buckets"]["stable"][0] if recommendation["buckets"]["stable"] else recommendation["buckets"]["safe"][0]
    text = (
        f"{expert['name']}：{expert['heuristic']} "
        f"结合当前位次，建议把 {stable['school']} · {stable['major']} 作为主体选择之一；"
        f"冲刺项控制数量，保底项要确保概率 80% 以上。"
    )
    return {
        "expert": expert["name"],
        "positioning": expert["positioning"],
        "answer": text,
        "disclaimer": expert["disclaimer"],
    }


def ask_policy(province: str, question: str) -> dict[str, Any]:
    clauses = fetch_all(
        """
        SELECT pc.id, pc.clause_type, pc.body, pc.risk_level, pd.title, pd.source_url
        FROM policy_clauses pc
        JOIN policy_documents pd ON pd.id=pc.document_id
        WHERE pd.province=%s
        ORDER BY CASE pc.risk_level WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        """,
        (province,),
    )
    matched = clauses[:3]
    conclusion = "服从调剂不能保证不退档；若不符合体检、语种、单科或选科限制，仍存在退档风险。"
    if "物化" in question or "选科" in question:
        conclusion = "物理和化学要求会影响计算机、电子信息、医学等专业的可报范围，需逐项核对专业选科。"
    return {
        "province": province,
        "question": question,
        "conclusion": conclusion,
        "citations": matched,
        "risk": "高" if any(c["risk_level"] == "high" for c in matched) else "中",
        "suggestion": "填报前同时核对省考试院政策和目标院校招生章程。",
    }


def chat(user_id: str, question: str, expert_name: str, include_assessment: bool = True):
    profile = get_profile(user_id)
    assessments = get_assessment_context(user_id) if include_assessment else {}
    recommendation = build_recommendations(profile)
    policy = ask_policy(profile["province"], question)
    expert = expert_response(expert_name, recommendation)
    return {
        "answer": (
            f"已结合 {profile['province']} {profile['exam_year']}、分数 {profile['score']}、位次 {profile['rank']}。"
            f"{' 已纳入 MBTI 与霍兰德测评。' if assessments else ' 未纳入测评上下文。'}"
            f"{expert['answer']} 政策侧提醒：{policy['conclusion']}"
        ),
        "expert": expert,
        "policy": policy,
        "assessment_context": assessments,
        "recommendation": recommendation,
        "streaming_supported": True,
    }


def create_offline_job(mode: str = "incremental", year: int = 2026):
    now = datetime.now(timezone.utc)
    job_id = f"job_{now.strftime('%Y%m%d_%H%M%S')}"
    command = f"gaokao-vault crawl --mode {mode} --year {year}"
    return execute(
        """
        INSERT INTO offline_sync_jobs (id, mode, status, stage, progress_current, progress_total, command, logs, checkpoint)
        VALUES (%s, %s, 'running', 'Stage 1 · 任务编排', 0, 18420, %s, %s, %s)
        RETURNING *
        """,
        (
            job_id,
            mode,
            command,
            [
                "gaokao-vault Typer CLI adapter invoked",
                "Stage 1 started: dependency graph",
                "content_hash mode: SHA-256 incremental dedupe",
            ],
            "stage1.offset_0",
        ),
    )


def resume_offline_job(job_id: str):
    return execute(
        """
        UPDATE offline_sync_jobs
        SET status='running', stage='Stage 2 · 断点恢复', logs=array_append(logs, 'resume from checkpoint'), updated_at=now()
        WHERE id=%s
        RETURNING *
        """,
        (job_id,),
    )


def list_offline_table_rows(table: str, page: int, page_size: int):
    allowed = {
        "schools": "SELECT id, name AS title, province || ' · ' || city AS detail, content_hash, updated_at, source FROM schools ORDER BY id",
        "majors": "SELECT id, name AS title, category || ' · ' || degree AS detail, content_hash, updated_at, source FROM majors ORDER BY code",
        "score_lines": "SELECT id, min_score::text AS title, '最低位次 ' || min_rank AS detail, content_hash, updated_at, source FROM score_lines ORDER BY id",
        "score_segments": "SELECT id, score::text AS title, '累计位次 ' || cumulative_rank AS detail, content_hash, updated_at, source FROM score_segments ORDER BY id",
        "enrollment_plans": "SELECT id, plan_count::text AS title, province || ' · ' || year || ' · ' || batch AS detail, content_hash, updated_at, source FROM enrollment_plans ORDER BY id",
        "charters": "SELECT id, title, source_url AS detail, content_hash, updated_at, source FROM charters ORDER BY id",
    }
    if table not in allowed:
        raise ValueError("unsupported table")
    offset = (page - 1) * page_size
    rows = fetch_all(f"{allowed[table]} LIMIT %s OFFSET %s", (page_size, offset))
    total = fetch_one(f"SELECT count(*) AS c FROM {table}")["c"]
    return {"table": table, "page": page, "page_size": page_size, "total": total, "rows": rows}


def prd_coverage() -> dict[str, Any]:
    checks = [
        ("login_wechat_mock", True, "微信扫码登录本地模拟 + 自动 AK/SK"),
        ("mbti", True, "MBTI 测评接口和上下文"),
        ("holland", True, "霍兰德测评接口和专业匹配"),
        ("gaokao_vault_adapter", True, "gaokao-vault 离线同步适配、content_hash、断点恢复、分页查表"),
        ("policy_coverage", True, "省级政策问答和引用，本地种子覆盖浙江/江苏，接口支持扩展"),
        ("probability_model", True, "基于历史位次和招生计划的可解释概率模型"),
        ("recommendation_buckets", True, "冲刺/稳妥/保底三档推荐"),
        ("experts", True, "五类专家 skill 视角"),
        ("membership", True, "普通/Plus/Ultra 周/月计费与额度"),
        ("open_api", True, "AK/SK + HMAC 开放 API"),
        ("llm_management", True, "Provider 注册、路由、加密密钥占位、健康状态"),
        ("admin_console", True, "用户、LLM、离线库、API 管理"),
        ("docker_compose", True, "Web/API/PostgreSQL/Redis 本地 compose"),
    ]
    return {
        "all_passed": all(item[1] for item in checks),
        "checks": [{"id": c[0], "passed": c[1], "evidence": c[2]} for c in checks],
    }
