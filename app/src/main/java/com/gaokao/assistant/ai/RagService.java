package com.gaokao.assistant.ai;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;

@Service
public class RagService {
    private final JdbcTemplate jdbcTemplate;

    public RagService(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public List<Map<String, Object>> retrievePolicy(String province) {
        return jdbcTemplate.queryForList("""
                SELECT pc.id, pc.clause_type, pc.body, pc.risk_level, pd.title, pd.source_url
                FROM policy_clauses pc
                JOIN policy_documents pd ON pd.id = pc.document_id
                WHERE pd.province = ?
                ORDER BY CASE pc.risk_level WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
                LIMIT 5
                """, province);
    }
}
