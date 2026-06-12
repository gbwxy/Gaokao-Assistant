package com.gaokao.assistant.ai;

import java.util.List;

public record LlmProvider(
        String name,
        String baseUrl,
        List<String> models,
        String healthStatus,
        List<String> routeTags
) {
}
