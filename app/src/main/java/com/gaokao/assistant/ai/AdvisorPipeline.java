package com.gaokao.assistant.ai;

import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

@Component
public class AdvisorPipeline {
    public List<String> advisors(String taskType) {
        List<String> advisors = new ArrayList<>();
        advisors.add("PromptSanitizerAdvisor");
        advisors.add("PolicyCitationAdvisor");
        advisors.add("AssessmentContextAdvisor");
        if ("expert_skill".equals(taskType)) {
            advisors.add("SkillResourceAdvisor");
        }
        advisors.add("SimpleLoggerAdvisor");
        return advisors;
    }
}
