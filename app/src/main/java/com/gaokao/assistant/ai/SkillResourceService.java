package com.gaokao.assistant.ai;

import org.springframework.core.io.Resource;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

@Service
public class SkillResourceService {
    private final Map<String, String> skills = new LinkedHashMap<>();

    public SkillResourceService() {
        loadSkills();
    }

    public Map<String, String> skills() {
        return skills;
    }

    public String skill(String expert) {
        return skills.getOrDefault(expert, skills.getOrDefault("张雪峰视角", ""));
    }

    private void loadSkills() {
        Map<String, String> aliases = Map.of(
                "zhangxuefeng", "张雪峰视角",
                "chenwu", "晨雾视角",
                "chensheng", "陈晟视角",
                "chuyin", "储殷视角",
                "xueyaokang", "薛耀康视角"
        );
        try {
            Resource[] resources = new PathMatchingResourcePatternResolver().getResources("classpath*:skills/*/SKILL.md");
            for (Resource resource : resources) {
                String path = resource.getURL().toString();
                String key = aliases.entrySet().stream()
                        .filter(entry -> path.contains("/" + entry.getKey() + "/"))
                        .map(Map.Entry::getValue)
                        .findFirst()
                        .orElse(resource.getFilename());
                skills.put(key, resource.getContentAsString(StandardCharsets.UTF_8));
            }
        } catch (Exception e) {
            skills.put("张雪峰视角", "本地默认 skill：就业、城市、专业性价比。");
        }
    }
}
