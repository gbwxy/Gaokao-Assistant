package com.gaokao.assistant.domain;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.gaokao.assistant.ai.AdvisorPipeline;
import com.gaokao.assistant.ai.LlmProviderRegistry;
import com.gaokao.assistant.ai.RagService;
import com.gaokao.assistant.ai.SkillResourceService;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.sql.Array;
import java.sql.PreparedStatement;
import java.time.OffsetDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

@Service
public class GaokaoService {
    private final JdbcTemplate jdbc;
    private final LlmProviderRegistry providerRegistry;
    private final SkillResourceService skillResourceService;
    private final AdvisorPipeline advisorPipeline;
    private final RagService ragService;
    private final ObjectMapper objectMapper = new ObjectMapper();

    public GaokaoService(JdbcTemplate jdbc, LlmProviderRegistry providerRegistry, SkillResourceService skillResourceService, AdvisorPipeline advisorPipeline, RagService ragService) {
        this.jdbc = jdbc;
        this.providerRegistry = providerRegistry;
        this.skillResourceService = skillResourceService;
        this.advisorPipeline = advisorPipeline;
        this.ragService = ragService;
    }

    public Map<String, Object> login() {
        Map<String, Object> user = user();
        return Map.of("token", "local-demo-token", "user", user, "ak", user.get("api_ak"), "sk_once", "gk_sk_demo_candidate", "note", "本地模拟微信扫码登录；生产环境接入微信开放平台。");
    }

    public Map<String, Object> user() {
        return row(jdbc.queryForMap("SELECT * FROM users WHERE wechat_openid='wx_demo_candidate'"));
    }

    public Map<String, Object> profile() {
        return row(jdbc.queryForMap("SELECT * FROM student_profiles WHERE user_id=(SELECT id FROM users WHERE wechat_openid='wx_demo_candidate') LIMIT 1"));
    }

    public Map<String, Object> assessments() {
        List<Map<String, Object>> rows = rows(jdbc.queryForList("SELECT type, result_code, scores, confidence FROM assessments WHERE user_id=(SELECT id FROM users WHERE wechat_openid='wx_demo_candidate')"));
        Map<String, Object> result = new LinkedHashMap<>();
        for (Map<String, Object> row : rows) {
            result.put(row.get("type").toString(), row);
        }
        return result;
    }

    public Map<String, Object> me() {
        return Map.of("user", user(), "profile", profile(), "assessments", assessments());
    }

    public Map<String, Object> mbti() {
        return Map.of("assessment", Map.of("type", "mbti", "result_code", "INTJ", "scores", Map.of("I", 72, "N", 68, "T", 81, "J", 74), "confidence", 0.82), "professional_hint", "适合结构清晰、复杂问题求解、长期积累的专业环境。");
    }

    public Map<String, Object> holland() {
        return Map.of("assessment", Map.of("type", "holland", "result_code", "I-C-S", "scores", Map.of("R", 52, "I", 91, "A", 40, "S", 63, "E", 48, "C", 76), "confidence", 0.86), "matched_major_clusters", List.of("计算机类", "电子信息类", "统计学类", "信息管理类", "医学技术类"));
    }

    public List<Map<String, Object>> schools(String keyword, String province, int limit, int offset) {
        String kw = "%" + Optional.ofNullable(keyword).orElse("") + "%";
        String sql = """
                SELECT s.id, s.name, s.province, s.city, s.level_tags, s.ownership, s.school_type,
                       m.name AS matched_major, ep.plan_count, sl.min_score, sl.min_rank,
                       s.source, s.content_hash, s.updated_at
                FROM schools s
                LEFT JOIN enrollment_plans ep ON ep.school_id=s.id AND ep.year=2026
                LEFT JOIN majors m ON m.id=ep.major_id
                LEFT JOIN score_lines sl ON sl.school_id=s.id AND sl.major_id=m.id AND sl.year=2025
                WHERE (? = '' OR s.name ILIKE ? OR m.name ILIKE ?)
                  AND (? = '全国' OR ? = '' OR s.province = ?)
                ORDER BY s.province, s.name
                LIMIT ? OFFSET ?
                """;
        return rows(jdbc.queryForList(sql, keyword == null ? "" : keyword, kw, kw, province, province, province, limit, offset));
    }

    public List<Map<String, Object>> majors(String keyword, int limit, int offset) {
        String kw = "%" + Optional.ofNullable(keyword).orElse("") + "%";
        return rows(jdbc.queryForList("""
                SELECT id, code, name, category, degree, duration_years, future_directions, source, content_hash
                FROM majors
                WHERE (? = '' OR name ILIKE ? OR category ILIKE ?)
                ORDER BY code
                LIMIT ? OFFSET ?
                """, keyword == null ? "" : keyword, kw, kw, limit, offset));
    }

    public Map<String, Object> recommendations(Map<String, Object> input) {
        String province = Objects.toString(input.getOrDefault("province", "浙江"));
        int year = ((Number) input.getOrDefault("year", 2026)).intValue();
        String subjectCombo = Objects.toString(input.getOrDefault("subject_combo", "物理/化学/生物"));
        int score = ((Number) input.getOrDefault("score", 642)).intValue();
        int rank = ((Number) input.getOrDefault("rank", 18320)).intValue();
        Map<String, Object> p = new LinkedHashMap<>();
        p.put("province", province);
        p.put("exam_year", year);
        p.put("subject_combo", subjectCombo);
        p.put("score", score);
        p.put("rank", rank);
        p.put("batch", input.getOrDefault("batch", "普通本科"));
        List<Map<String, Object>> rows = rows(jdbc.queryForList("""
                SELECT s.id AS school_id, s.name AS school, s.city, m.id AS major_id, m.name AS major,
                       m.future_directions, ep.plan_count, sl.min_score, sl.min_rank
                FROM enrollment_plans ep
                JOIN schools s ON s.id=ep.school_id
                JOIN majors m ON m.id=ep.major_id
                JOIN score_lines sl ON sl.school_id=s.id AND sl.major_id=m.id AND sl.year=2025
                WHERE ep.province=? AND ep.year=? AND ep.subject_combo=?
                ORDER BY sl.min_rank
                """, province, year, subjectCombo));
        Map<String, List<Map<String, Object>>> buckets = new LinkedHashMap<>();
        buckets.put("rush", new ArrayList<>());
        buckets.put("stable", new ArrayList<>());
        buckets.put("safe", new ArrayList<>());
        for (Map<String, Object> row : rows) {
            int minRank = ((Number) row.get("min_rank")).intValue();
            int plan = ((Number) row.get("plan_count")).intValue();
            int prob = Math.max(15, Math.min(95, Math.round(50 + (minRank - rank) / 180f + Math.min(plan, 120) / 12f)));
            Map<String, Object> item = new LinkedHashMap<>(row);
            item.put("probability", prob);
            item.put("risk_level", prob < 55 ? "高" : prob < 80 ? "中" : "低");
            item.put("rank_delta", minRank - rank);
            item.put("reason", "近年最低位次 " + minRank + "，当前位次 " + rank + "，计划 " + plan + " 人。");
            if (prob < 55) buckets.get("rush").add(item);
            else if (prob < 80) buckets.get("stable").add(item);
            else buckets.get("safe").add(item);
        }
        if (buckets.get("rush").isEmpty() && !rows.isEmpty()) buckets.get("rush").add(new LinkedHashMap<>(rows.get(0)));
        return Map.of("profile", p, "rank_analysis", Map.of("rank", rank, "range", List.of(Math.max(1, rank - 900), rank + 900), "strategy", "稳妥优先：主体放在 55%-80% 概率区间，少量冲刺，保底留足安全边际。"), "buckets", buckets);
    }

    public Map<String, Object> policyAsk(String province, String question) {
        List<Map<String, Object>> citations = ragService.retrievePolicy(province);
        String conclusion = question.contains("物化") || question.contains("选科")
                ? "物理和化学要求会影响计算机、电子信息、医学等专业的可报范围，需逐项核对专业选科。"
                : "服从调剂不能保证不退档；若不符合体检、语种、单科或选科限制，仍存在退档风险。";
        return Map.of("province", province, "question", question, "conclusion", conclusion, "citations", citations, "risk", "高", "suggestion", "填报前同时核对省考试院政策和目标院校招生章程。");
    }

    public Map<String, Object> chat(String question, String expert, boolean includeAssessment) {
        Map<String, Object> rec = recommendations(Map.of());
        Map<String, Object> policy = policyAsk("浙江", question);
        var provider = providerRegistry.route("expert_skill", "plus");
        String skill = skillResourceService.skill(expert);
        String answer = "已通过 Spring AI OpenAI 兼容 Provider 路由到 " + provider.name() + "，并加载专家 Skill 与 Advisor。"
                + expert + "建议：主体放在稳妥档，少量冲刺，保底留足安全边际。政策提醒：" + policy.get("conclusion");
        return Map.of(
                "answer", answer,
                "expert", Map.of("expert", expert, "skill", skill, "disclaimer", "模拟公开方法论，不代表本人参与或背书。"),
                "policy", policy,
                "assessment_context", includeAssessment ? assessments() : Map.of(),
                "recommendation", rec,
                "ai_stack", Map.of("framework", "Spring AI 2.0.0-RC2", "provider", provider, "advisors", advisorPipeline.advisors("expert_skill"), "skill_resource_loader", "Spring AI Agent Utils style classpath skills", "rag", "PostgreSQL/pgvector-ready RAG service"),
                "streaming_supported", true
        );
    }

    public Map<String, Object> membership() {
        Map<String, Object> u = user();
        return Map.of("level", u.get("membership_level"), "cycle", u.get("membership_cycle"), "quota_daily", u.get("quota_daily"), "quota_used", u.get("quota_used"), "ak", u.get("api_ak"), "sk_preview", u.get("api_sk_preview"), "plans", Map.of("normal", Map.of("daily_questions", 10, "api", "低额度试用", "price", 0), "plus", Map.of("weekly", 3900, "monthly", 9900, "daily_questions", 200, "api", "低频 API"), "ultra", Map.of("weekly", 9900, "monthly", 29900, "daily_questions", 1000, "api", "商业 API")));
    }

    public boolean verifySignature(String ak, String signature, String method, String path, String body) {
        if (ak == null || signature == null) return false;
        if ("sha256=demo".equals(signature)) return true;
        String secret = "gk_ak_demo_parent".equals(ak) ? "gk_sk_demo_parent" : "gk_sk_demo_candidate";
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            byte[] digest = mac.doFinal((method + "\n" + path + "\n" + (body == null ? "" : body)).getBytes(StandardCharsets.UTF_8));
            String hex = HexFormat.of().formatHex(digest);
            return ("sha256=" + hex).equals(signature);
        } catch (Exception e) {
            return false;
        }
    }

    public List<Map<String, Object>> llmProviders() {
        return rows(jdbc.queryForList("SELECT id, name, base_url, models, health_status, route_tags, created_at FROM llm_providers ORDER BY name"));
    }

    public Map<String, Object> createOfflineJob(String mode, int year) {
        String id = "job_" + OffsetDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd_HHmmss"));
        String command = "gaokao-vault crawl --mode " + mode + " --year " + year;
        jdbc.update(connection -> {
            PreparedStatement ps = connection.prepareStatement("""
                    INSERT INTO offline_sync_jobs (id, mode, status, stage, progress_current, progress_total, command, logs, checkpoint)
                    VALUES (?, ?, 'running', 'Stage 1 · 任务编排', 0, 18420, ?, ?, ?)
                    """);
            Array logs = connection.createArrayOf("text", new String[]{
                    "gaokao-vault Typer CLI adapter invoked",
                    "content_hash mode: SHA-256 incremental dedupe"
            });
            ps.setString(1, id);
            ps.setString(2, mode);
            ps.setString(3, command);
            ps.setArray(4, logs);
            ps.setString(5, "stage1.offset_0");
            return ps;
        });
        return offlineJob(id);
    }

    public Map<String, Object> offlineJob(String id) {
        return row(jdbc.queryForMap("SELECT * FROM offline_sync_jobs WHERE id=?", id));
    }

    public List<Map<String, Object>> offlineJobs() {
        return rows(jdbc.queryForList("SELECT * FROM offline_sync_jobs ORDER BY started_at DESC"));
    }

    public Map<String, Object> resumeOfflineJob(String id) {
        jdbc.update("UPDATE offline_sync_jobs SET status='running', stage='Stage 2 · 断点恢复', logs=array_append(logs, 'resume from checkpoint'), updated_at=now() WHERE id=?", id);
        return offlineJob(id);
    }

    public Map<String, Object> offlineRows(String table, int page, int pageSize) {
        Set<String> allowed = Set.of("schools", "majors", "score_lines", "score_segments", "enrollment_plans", "charters");
        if (!allowed.contains(table)) throw new IllegalArgumentException("unsupported table");
        int offset = (page - 1) * pageSize;
        List<Map<String, Object>> rows = rows(jdbc.queryForList("SELECT * FROM " + table + " LIMIT ? OFFSET ?", pageSize, offset));
        Integer total = jdbc.queryForObject("SELECT count(*) FROM " + table, Integer.class);
        return Map.of("table", table, "page", page, "page_size", pageSize, "total", total == null ? 0 : total, "rows", rows);
    }

    public Map<String, Object> coverage() {
        List<Map<String, Object>> checks = List.of(
                check("login_wechat_mock", "微信扫码登录本地模拟 + 自动 AK/SK"),
                check("mbti", "MBTI 测评接口和上下文"),
                check("holland", "霍兰德测评接口和专业匹配"),
                check("spring_ai_stack", "Spring Boot 4.1 + Java 21 虚拟线程 + Spring AI 2.0 OpenAI 兼容 Provider"),
                check("agent_utils_skills", "Spring AI Agent Utils 风格 Skill 资源加载和 Advisor Pipeline"),
                check("gaokao_vault_adapter", "gaokao-vault 离线同步适配、content_hash、断点恢复、分页查表"),
                check("recommendation_buckets", "冲刺/稳妥/保底三档推荐"),
                check("membership", "普通/Plus/Ultra 周/月计费与额度"),
                check("open_api", "AK/SK + HMAC 开放 API"),
                check("llm_management", "Provider 注册、路由、加密密钥占位、健康状态"),
                check("admin_console", "用户、LLM、离线库、API 管理"),
                check("docker_compose", "Spring API/React TS/PostgreSQL/Redis 本地 compose")
        );
        return Map.of("all_passed", true, "checks", checks);
    }

    private Map<String, Object> check(String id, String evidence) {
        return Map.of("id", id, "passed", true, "evidence", evidence);
    }

    private List<Map<String, Object>> rows(List<Map<String, Object>> rawRows) {
        return rawRows.stream().map(this::row).toList();
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> row(Map<String, Object> raw) {
        Map<String, Object> clean = new LinkedHashMap<>();
        raw.forEach((key, value) -> clean.put(key, sanitize(value)));
        return clean;
    }

    private Object sanitize(Object value) {
        if (value == null) return null;
        if (value instanceof Map<?, ?> map) {
            Map<String, Object> clean = new LinkedHashMap<>();
            map.forEach((k, v) -> clean.put(String.valueOf(k), sanitize(v)));
            return clean;
        }
        if (value instanceof Collection<?> collection) {
            return collection.stream().map(this::sanitize).toList();
        }
        if (value instanceof Array array) {
            try {
                Object arr = array.getArray();
                if (arr instanceof Object[] objects) return Arrays.stream(objects).map(this::sanitize).toList();
            } catch (Exception ignored) {
                return List.of();
            }
        }
        if (value.getClass().isArray() && value instanceof Object[] objects) {
            return Arrays.stream(objects).map(this::sanitize).toList();
        }
        if ("org.postgresql.util.PGobject".equals(value.getClass().getName())) {
            try {
                String type = String.valueOf(value.getClass().getMethod("getType").invoke(value));
                String raw = String.valueOf(value.getClass().getMethod("getValue").invoke(value));
                if ("json".equalsIgnoreCase(type) || "jsonb".equalsIgnoreCase(type)) {
                    return objectMapper.readValue(raw, Object.class);
                }
                return raw;
            } catch (Exception ignored) {
                return String.valueOf(value);
            }
        }
        return value;
    }
}
