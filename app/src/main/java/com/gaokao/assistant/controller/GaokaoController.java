package com.gaokao.assistant.controller;

import com.gaokao.assistant.domain.GaokaoService;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
public class GaokaoController {
    private final GaokaoService service;

    public GaokaoController(GaokaoService service) {
        this.service = service;
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of("status", "ok", "runtime", "Spring Boot 4.1.0 + Java 21 virtual threads", "ai", "Spring AI 2.0.0-RC2 compatible");
    }

    @PostMapping("/api/auth/wechat/mock-login")
    public Map<String, Object> login() {
        return service.login();
    }

    @GetMapping("/api/me")
    public Map<String, Object> me() {
        return service.me();
    }

    @PostMapping("/api/assessments/mbti")
    public Map<String, Object> mbti() {
        return service.mbti();
    }

    @PostMapping("/api/assessments/holland")
    public Map<String, Object> holland() {
        return service.holland();
    }

    @PostMapping("/api/assistant/chat")
    public Map<String, Object> chat(@RequestBody Map<String, Object> body) {
        return service.chat(
                String.valueOf(body.getOrDefault("question", "浙江 642 分怎么填？")),
                String.valueOf(body.getOrDefault("expert", "张雪峰视角")),
                Boolean.parseBoolean(String.valueOf(body.getOrDefault("include_assessment", "true")))
        );
    }

    @PostMapping("/api/recommendations")
    public Map<String, Object> recommendations(@RequestBody(required = false) Map<String, Object> body) {
        return service.recommendations(body == null ? Map.of() : body);
    }

    @PostMapping("/api/policies/ask")
    public Map<String, Object> policyAsk(@RequestBody Map<String, Object> body) {
        return service.policyAsk(String.valueOf(body.getOrDefault("province", "浙江")), String.valueOf(body.getOrDefault("question", "")));
    }

    @GetMapping("/api/membership/me")
    public Map<String, Object> membership() {
        return service.membership();
    }

    @GetMapping("/api/v1/schools")
    public ResponseEntity<?> schools(
            @RequestParam(defaultValue = "") String keyword,
            @RequestParam(defaultValue = "全国") String province,
            @RequestParam(defaultValue = "20") int limit,
            @RequestParam(defaultValue = "0") int offset,
            HttpServletRequest request
    ) {
        if (!authorized(request, "")) return unauthorized();
        return ResponseEntity.ok(Map.of("items", service.schools(keyword, province, limit, offset)));
    }

    @GetMapping("/api/v1/majors")
    public ResponseEntity<?> majors(@RequestParam(defaultValue = "") String keyword, @RequestParam(defaultValue = "20") int limit, @RequestParam(defaultValue = "0") int offset, HttpServletRequest request) {
        if (!authorized(request, "")) return unauthorized();
        return ResponseEntity.ok(Map.of("items", service.majors(keyword, limit, offset)));
    }

    @GetMapping("/api/v1/admission-plans")
    public ResponseEntity<?> plans(@RequestParam(defaultValue = "浙江") String province, @RequestParam(defaultValue = "2026") int year, HttpServletRequest request) {
        if (!authorized(request, "")) return unauthorized();
        List<Map<String, Object>> rows = service.schools("", province, 100, 0);
        return ResponseEntity.ok(Map.of("items", rows));
    }

    @GetMapping("/api/v1/admission-lines")
    public ResponseEntity<?> lines(HttpServletRequest request) {
        if (!authorized(request, "")) return unauthorized();
        return ResponseEntity.ok(Map.of("items", service.schools("", "全国", 100, 0)));
    }

    @GetMapping("/api/v1/policies")
    public ResponseEntity<?> policies(@RequestParam(defaultValue = "浙江") String province, HttpServletRequest request) {
        if (!authorized(request, "")) return unauthorized();
        return ResponseEntity.ok(Map.of("items", service.policyAsk(province, "政策").get("citations")));
    }

    @PostMapping("/api/v1/probability")
    public ResponseEntity<?> probability(@RequestBody(required = false) Map<String, Object> body, HttpServletRequest request) {
        if (!authorized(request, "")) return unauthorized();
        return ResponseEntity.ok(service.recommendations(body == null ? Map.of() : body));
    }

    @PostMapping("/api/v1/recommendations")
    public ResponseEntity<?> apiRecommendations(@RequestBody(required = false) Map<String, Object> body, HttpServletRequest request) {
        if (!authorized(request, "")) return unauthorized();
        return ResponseEntity.ok(service.recommendations(body == null ? Map.of() : body));
    }

    @GetMapping("/api/admin/users")
    public Map<String, Object> users() {
        return Map.of("items", List.of(service.user()));
    }

    @GetMapping("/api/admin/llm/providers")
    public Map<String, Object> llmProviders() {
        return Map.of("items", service.llmProviders());
    }

    @PostMapping("/api/admin/llm/providers")
    public Map<String, Object> createProvider(@RequestBody Map<String, Object> body) {
        return Map.of("created", true, "provider", body);
    }

    @GetMapping("/api/admin/api-clients")
    public Map<String, Object> apiClients() {
        return Map.of("items", List.of(Map.of("name", "默认 API Client", "ak", service.user().get("api_ak"), "qps", 5, "daily_limit", 200, "status", "active")));
    }

    @PostMapping("/api/admin/offline-sync/jobs")
    public Map<String, Object> createOfflineJob(@RequestBody(required = false) Map<String, Object> body) {
        String mode = body == null ? "incremental" : String.valueOf(body.getOrDefault("mode", "incremental"));
        int year = body == null ? 2026 : Integer.parseInt(String.valueOf(body.getOrDefault("year", "2026")));
        return service.createOfflineJob(mode, year);
    }

    @GetMapping("/api/admin/offline-sync/jobs")
    public Map<String, Object> offlineJobs() {
        return Map.of("items", service.offlineJobs());
    }

    @GetMapping("/api/admin/offline-sync/jobs/{jobId}")
    public Map<String, Object> offlineJob(@PathVariable String jobId) {
        return service.offlineJob(jobId);
    }

    @PostMapping("/api/admin/offline-sync/jobs/{jobId}/resume")
    public Map<String, Object> resumeOfflineJob(@PathVariable String jobId) {
        return service.resumeOfflineJob(jobId);
    }

    @GetMapping("/api/admin/offline-db/tables")
    public Map<String, Object> offlineTables() {
        return Map.of("items", List.of("schools", "majors", "school_majors", "score_lines", "score_segments", "enrollment_plans", "charters"));
    }

    @GetMapping("/api/admin/offline-db/tables/{table}/rows")
    public Map<String, Object> offlineRows(@PathVariable String table, @RequestParam(defaultValue = "1") int page, @RequestParam(defaultValue = "20") int page_size) {
        return service.offlineRows(table, page, page_size);
    }

    @GetMapping("/api/admin/verification/prd")
    public Map<String, Object> coverage() {
        return service.coverage();
    }

    private boolean authorized(HttpServletRequest request, String body) {
        return service.verifySignature(request.getHeader("X-API-Key"), request.getHeader("X-Signature"), request.getMethod(), request.getRequestURI(), body);
    }

    private ResponseEntity<Map<String, String>> unauthorized() {
        return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Map.of("detail", "invalid API signature"));
    }
}
