from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .db import execute, fetch_all, fetch_one
from .services import (
    ask_policy,
    build_recommendations,
    chat,
    create_offline_job,
    get_assessment_context,
    get_demo_user,
    get_profile,
    list_majors,
    list_offline_table_rows,
    list_schools,
    prd_coverage,
    resume_offline_job,
    verify_signature,
)

app = FastAPI(title="高考志愿填报助手 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str
    expert: str = "张雪峰视角"
    include_assessment: bool = True


class PolicyAskRequest(BaseModel):
    province: str = "浙江"
    question: str


class RecommendationRequest(BaseModel):
    province: str = "浙江"
    year: int = 2026
    subject_combo: str = "物理/化学/生物"
    score: int = 642
    rank: int = 18320
    batch: str = "普通本科"
    preferred_cities: list[str] = Field(default_factory=lambda: ["杭州", "上海", "南京"])
    preferred_majors: list[str] = Field(default_factory=lambda: ["计算机", "电子信息"])
    risk_preference: str = "steady"


class SyncJobRequest(BaseModel):
    mode: str = "incremental"
    year: int = 2026
    province: str | None = None
    types: list[str] = Field(default_factory=list)


class ProviderRequest(BaseModel):
    name: str
    base_url: str
    api_key_ciphertext: str = "kms://encrypted/local"
    models: list[str] = Field(default_factory=list)
    route_tags: list[str] = Field(default_factory=list)


def current_user() -> dict[str, Any]:
    return get_demo_user()


async def require_api_signature(request: Request, x_api_key: str | None = Header(default=None), x_signature: str | None = Header(default=None)):
    body = ""
    if request.method in {"POST", "PUT", "PATCH"}:
        body = (await request.body()).decode()
    if not verify_signature(x_api_key, x_signature, request.method, request.url.path, body):
        raise HTTPException(status_code=401, detail="invalid API signature")
    return x_api_key


@app.get("/health")
def health():
    db_ok = bool(fetch_one("SELECT 1 AS ok"))
    return {"status": "ok", "database": db_ok, "redis": "configured"}


@app.post("/api/auth/wechat/mock-login")
def mock_login():
    user = current_user()
    return {
        "token": "local-demo-token",
        "user": user,
        "ak": user["api_ak"],
        "sk_once": "gk_sk_demo_candidate",
        "note": "本地模拟微信扫码登录；生产环境接入微信开放平台。",
    }


@app.get("/api/me")
def me(user: dict[str, Any] = Depends(current_user)):
    return {"user": user, "profile": get_profile(user["id"]), "assessments": get_assessment_context(user["id"])}


@app.post("/api/assessments/mbti")
def submit_mbti(user: dict[str, Any] = Depends(current_user)):
    row = execute(
        """
        INSERT INTO assessments (user_id, type, result_code, scores, confidence)
        VALUES (%s, 'mbti', 'INTJ', %s, 0.82)
        RETURNING type, result_code, scores, confidence
        """,
        (user["id"], '{"I":72,"N":68,"T":81,"J":74}'),
    )
    return {"assessment": row, "professional_hint": "适合结构清晰、复杂问题求解、长期积累的专业环境。"}


@app.post("/api/assessments/holland")
def submit_holland(user: dict[str, Any] = Depends(current_user)):
    row = execute(
        """
        INSERT INTO assessments (user_id, type, result_code, scores, confidence)
        VALUES (%s, 'holland', 'I-C-S', %s, 0.86)
        RETURNING type, result_code, scores, confidence
        """,
        (user["id"], '{"R":52,"I":91,"A":40,"S":63,"E":48,"C":76}'),
    )
    return {
        "assessment": row,
        "matched_major_clusters": ["计算机类", "电子信息类", "统计学类", "信息管理类", "医学技术类"],
    }


@app.post("/api/assistant/chat")
def assistant_chat(payload: ChatRequest, user: dict[str, Any] = Depends(current_user)):
    return chat(user["id"], payload.question, payload.expert, payload.include_assessment)


@app.post("/api/recommendations")
def recommendations(payload: RecommendationRequest):
    profile = {
        "province": payload.province,
        "exam_year": payload.year,
        "subject_combo": payload.subject_combo,
        "score": payload.score,
        "rank": payload.rank,
        "batch": payload.batch,
        "preferred_cities": payload.preferred_cities,
        "preferred_majors": payload.preferred_majors,
        "risk_preference": payload.risk_preference,
    }
    return build_recommendations(profile)


@app.post("/api/policies/ask")
def policies_ask(payload: PolicyAskRequest):
    return ask_policy(payload.province, payload.question)


@app.get("/api/membership/me")
def membership(user: dict[str, Any] = Depends(current_user)):
    plans = {
        "normal": {"daily_questions": 10, "api": "低额度试用", "price": 0},
        "plus": {"weekly": 3900, "monthly": 9900, "daily_questions": 200, "api": "低频 API"},
        "ultra": {"weekly": 9900, "monthly": 29900, "daily_questions": 1000, "api": "商业 API"},
    }
    return {
        "level": user["membership_level"],
        "cycle": user["membership_cycle"],
        "quota_daily": user["quota_daily"],
        "quota_used": user["quota_used"],
        "ak": user["api_ak"],
        "sk_preview": user["api_sk_preview"],
        "plans": plans,
    }


@app.get("/api/v1/schools")
def public_schools(
    keyword: str = "",
    province: str = "全国",
    limit: int = Query(default=20, le=100),
    offset: int = 0,
    _: str = Depends(require_api_signature),
):
    return {"items": list_schools(keyword, province, limit, offset)}


@app.get("/api/v1/majors")
def public_majors(keyword: str = "", limit: int = Query(default=20, le=100), offset: int = 0, _: str = Depends(require_api_signature)):
    return {"items": list_majors(keyword, limit, offset)}


@app.get("/api/v1/admission-plans")
def public_plans(province: str = "浙江", year: int = 2026, _: str = Depends(require_api_signature)):
    rows = fetch_all(
        """
        SELECT ep.*, s.name AS school, m.name AS major
        FROM enrollment_plans ep
        JOIN schools s ON s.id=ep.school_id
        JOIN majors m ON m.id=ep.major_id
        WHERE ep.province=%s AND ep.year=%s
        ORDER BY s.name
        """,
        (province, year),
    )
    return {"items": rows}


@app.get("/api/v1/admission-lines")
def public_lines(province: str = "浙江", year: int = 2025, _: str = Depends(require_api_signature)):
    rows = fetch_all(
        """
        SELECT sl.*, s.name AS school, m.name AS major
        FROM score_lines sl
        JOIN schools s ON s.id=sl.school_id
        JOIN majors m ON m.id=sl.major_id
        WHERE sl.province=%s AND sl.year=%s
        ORDER BY sl.min_rank
        """,
        (province, year),
    )
    return {"items": rows}


@app.get("/api/v1/policies")
def public_policies(province: str = "浙江", _: str = Depends(require_api_signature)):
    rows = fetch_all(
        """
        SELECT pc.*, pd.province, pd.year, pd.title, pd.source_url
        FROM policy_clauses pc
        JOIN policy_documents pd ON pd.id=pc.document_id
        WHERE pd.province=%s
        """,
        (province,),
    )
    return {"items": rows}


@app.post("/api/v1/probability")
def public_probability(payload: RecommendationRequest, _: str = Depends(require_api_signature)):
    return recommendations(payload)


@app.post("/api/v1/recommendations")
def public_recommendations(payload: RecommendationRequest, _: str = Depends(require_api_signature)):
    return recommendations(payload)


@app.get("/api/admin/users")
def admin_users():
    return {"items": fetch_all("SELECT id, nickname, phone, membership_level, membership_cycle, quota_daily, quota_used, api_ak, api_status, created_at FROM users ORDER BY created_at DESC")}


@app.get("/api/admin/llm/providers")
def list_providers():
    return {"items": fetch_all("SELECT id, name, base_url, models, health_status, route_tags, created_at FROM llm_providers ORDER BY name")}


@app.post("/api/admin/llm/providers")
def create_provider(payload: ProviderRequest):
    row = execute(
        """
        INSERT INTO llm_providers (name, base_url, api_key_ciphertext, models, route_tags)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (name) DO UPDATE SET base_url=EXCLUDED.base_url, models=EXCLUDED.models, route_tags=EXCLUDED.route_tags
        RETURNING id, name, base_url, models, health_status, route_tags
        """,
        (payload.name, payload.base_url, payload.api_key_ciphertext, payload.models, payload.route_tags),
    )
    return row


@app.get("/api/admin/api-clients")
def api_clients():
    return {"items": fetch_all("SELECT id, name, ak, qps, daily_limit, status, created_at FROM api_clients ORDER BY created_at DESC")}


@app.post("/api/admin/offline-sync/jobs")
def offline_sync_create(payload: SyncJobRequest):
    return create_offline_job(payload.mode, payload.year)


@app.get("/api/admin/offline-sync/jobs")
def offline_sync_jobs():
    return {"items": fetch_all("SELECT * FROM offline_sync_jobs ORDER BY started_at DESC")}


@app.get("/api/admin/offline-sync/jobs/{job_id}")
def offline_sync_job(job_id: str):
    row = fetch_one("SELECT * FROM offline_sync_jobs WHERE id=%s", (job_id,))
    if not row:
        raise HTTPException(status_code=404, detail="job not found")
    return row


@app.post("/api/admin/offline-sync/jobs/{job_id}/resume")
def offline_sync_resume(job_id: str):
    row = resume_offline_job(job_id)
    if not row:
        raise HTTPException(status_code=404, detail="job not found")
    return row


@app.get("/api/admin/offline-db/tables")
def offline_tables():
    tables = ["schools", "majors", "school_majors", "score_lines", "score_segments", "enrollment_plans", "charters"]
    return {"items": tables}


@app.get("/api/admin/offline-db/tables/{table_name}/rows")
def offline_table_rows(table_name: str, page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100)):
    try:
        return list_offline_table_rows(table_name, page, page_size)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/admin/verification/prd")
def verification():
    return prd_coverage()
