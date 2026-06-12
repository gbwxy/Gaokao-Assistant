package com.gaokao.assistant.ai;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.sql.Array;
import java.util.Arrays;
import java.util.List;

@Component
public class LlmProviderRegistry {
    private final JdbcTemplate jdbcTemplate;

    public LlmProviderRegistry(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public List<LlmProvider> list() {
        return jdbcTemplate.query(
                "SELECT name, base_url, models, health_status, route_tags FROM llm_providers ORDER BY name",
                (rs, rowNum) -> new LlmProvider(
                        rs.getString("name"),
                        rs.getString("base_url"),
                        arrayToList(rs.getArray("models")),
                        rs.getString("health_status"),
                        arrayToList(rs.getArray("route_tags"))
                )
        );
    }

    public LlmProvider route(String taskType, String memberLevel) {
        return list().stream()
                .filter(provider -> provider.routeTags().contains(taskType))
                .findFirst()
                .orElseGet(() -> list().stream().findFirst().orElse(new LlmProvider("local-demo", "local://deterministic", List.of("local"), "healthy", List.of("fallback"))));
    }

    private static List<String> arrayToList(Array array) {
        try {
            if (array == null) {
                return List.of();
            }
            return Arrays.asList((String[]) array.getArray());
        } catch (Exception e) {
            return List.of();
        }
    }
}
