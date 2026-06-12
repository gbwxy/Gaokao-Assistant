#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import time
from urllib.parse import urlencode
import urllib.error
import urllib.request

API = "http://localhost:8000"
WEB = "http://localhost:5173"


def request(method: str, url: str, body=None, headers=None, timeout=10):
    data = None
    all_headers = {"Content-Type": "application/json"}
    if headers:
        all_headers.update(headers)
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(url, data=data, headers=all_headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        text = raw.decode()
        if resp.headers.get("content-type", "").startswith("application/json"):
            return json.loads(text)
        return text


def wait_for(url: str, name: str):
    for _ in range(60):
        try:
            return request("GET", url, timeout=3)
        except Exception:
            time.sleep(2)
    raise RuntimeError(f"{name} not ready: {url}")


def check(name: str, fn):
    try:
        result = fn()
        print(f"PASS {name}")
        return result
    except Exception as exc:
        print(f"FAIL {name}: {exc}")
        raise


def main():
    wait_for(f"{API}/health", "api")
    wait_for(WEB, "web")

    login = check("微信模拟登录 + AK/SK", lambda: request("POST", f"{API}/api/auth/wechat/mock-login"))
    assert login["ak"] == "gk_ak_demo_candidate"
    assert login["sk_once"].startswith("gk_sk_")

    me = check("用户档案和测评上下文", lambda: request("GET", f"{API}/api/me"))
    assert me["profile"]["province"] == "浙江"
    assert me["assessments"]["mbti"]["result_code"] == "INTJ"

    mbti = check("MBTI 测评", lambda: request("POST", f"{API}/api/assessments/mbti"))
    assert mbti["assessment"]["result_code"] == "INTJ"

    holland = check("霍兰德测评", lambda: request("POST", f"{API}/api/assessments/holland"))
    assert "计算机类" in holland["matched_major_clusters"]

    chat = check(
        "AI 志愿助手 + 专家视角 + 政策上下文",
        lambda: request("POST", f"{API}/api/assistant/chat", {"question": "浙江 642 分怎么填？", "expert": "张雪峰视角", "include_assessment": True}),
    )
    assert chat["expert"]["expert"] == "张雪峰视角"
    assert chat["policy"]["citations"]
    assert chat["assessment_context"]["mbti"]["result_code"] == "INTJ"

    rec = check("概率计算和冲稳保推荐", lambda: request("POST", f"{API}/api/recommendations", {}))
    assert {"rush", "stable", "safe"} <= set(rec["buckets"].keys())
    assert rec["rank_analysis"]["rank"] == 18320

    policy = check("政策解读与引用", lambda: request("POST", f"{API}/api/policies/ask", {"province": "浙江", "question": "服从调剂一定不会退档吗？"}))
    assert policy["citations"]
    assert "退档" in policy["conclusion"]

    headers = {"X-API-Key": "gk_ak_demo_candidate", "X-Signature": "sha256=demo"}
    schools_qs = urlencode({"keyword": "计算机", "province": "全国"})
    schools = check("开放 API 院校查询 + AK/SK 签名", lambda: request("GET", f"{API}/api/v1/schools?{schools_qs}", headers=headers))
    assert schools["items"]
    majors_qs = urlencode({"keyword": "计算机"})
    majors = check("开放 API 专业查询", lambda: request("GET", f"{API}/api/v1/majors?{majors_qs}", headers=headers))
    assert majors["items"]
    plans_qs = urlencode({"province": "浙江", "year": 2026})
    plans = check("开放 API 招生计划", lambda: request("GET", f"{API}/api/v1/admission-plans?{plans_qs}", headers=headers))
    assert plans["items"]
    probability = check("开放 API 概率服务", lambda: request("POST", f"{API}/api/v1/probability", {}, headers=headers))
    assert probability["buckets"]

    membership = check("会员体系和周/月计费", lambda: request("GET", f"{API}/api/membership/me"))
    assert membership["plans"]["plus"]["weekly"] == 3900
    assert membership["plans"]["ultra"]["monthly"] == 29900

    providers = check("LLM Provider 管理", lambda: request("GET", f"{API}/api/admin/llm/providers"))
    assert len(providers["items"]) >= 4

    job = check("gaokao-vault 增量同步任务创建", lambda: request("POST", f"{API}/api/admin/offline-sync/jobs", {"mode": "incremental", "year": 2026}))
    assert "gaokao-vault crawl --mode incremental" in job["command"]
    jobs = check("同步任务执行情况", lambda: request("GET", f"{API}/api/admin/offline-sync/jobs"))
    assert jobs["items"]
    table_rows = check("离线数据库分页查询", lambda: request("GET", f"{API}/api/admin/offline-db/tables/schools/rows?page=1&page_size=2"))
    assert table_rows["rows"] and table_rows["page"] == 1

    users = check("后台用户管理", lambda: request("GET", f"{API}/api/admin/users"))
    assert users["items"]
    clients = check("后台 API 管理", lambda: request("GET", f"{API}/api/admin/api-clients"))
    assert clients["items"]

    coverage = check("PRD 覆盖验证", lambda: request("GET", f"{API}/api/admin/verification/prd"))
    assert coverage["all_passed"] is True
    assert len(coverage["checks"]) >= 12

    product_html = check("产品页面可访问", lambda: request("GET", WEB))
    assert "高考志愿填报助手" in product_html
    admin_html = check("后台页面可访问", lambda: request("GET", f"{WEB}/admin"))
    assert "高考志愿填报助手" in admin_html

    print("\nALL PRD CHECKS PASSED")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(1)
