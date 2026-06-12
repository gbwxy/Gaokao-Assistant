INSERT INTO users (wechat_openid, nickname, avatar_url, phone, membership_level, membership_cycle, quota_daily, quota_used, api_ak, api_sk_hash, api_sk_preview)
VALUES
('wx_demo_candidate', '浙江考生', 'https://example.com/avatar.png', '13800000000', 'plus', 'monthly', 200, 36, 'gk_ak_demo_candidate', crypt('gk_sk_demo_candidate', gen_salt('bf')), 'gk_sk_demo_****'),
('wx_demo_parent', '家长用户', 'https://example.com/avatar2.png', '13900000000', 'ultra', 'weekly', 1000, 182, 'gk_ak_demo_parent', crypt('gk_sk_demo_parent', gen_salt('bf')), 'gk_sk_parent_****')
ON CONFLICT (wechat_openid) DO NOTHING;

INSERT INTO student_profiles (user_id, province, exam_year, subject_combo, score, rank, batch, preferred_cities, preferred_majors, risk_preference)
SELECT id, '浙江', 2026, '物理/化学/生物', 642, 18320, '普通本科', ARRAY['杭州','上海','南京','苏州'], ARRAY['计算机','电子信息','临床医学'], 'steady'
FROM users WHERE wechat_openid = 'wx_demo_candidate'
ON CONFLICT DO NOTHING;

INSERT INTO assessments (user_id, type, result_code, scores, confidence)
SELECT id, 'mbti', 'INTJ', '{"I":72,"N":68,"T":81,"J":74}', 0.82
FROM users WHERE wechat_openid = 'wx_demo_candidate'
ON CONFLICT DO NOTHING;

INSERT INTO assessments (user_id, type, result_code, scores, confidence)
SELECT id, 'holland', 'I-C-S', '{"R":52,"I":91,"A":40,"S":63,"E":48,"C":76}', 0.86
FROM users WHERE wechat_openid = 'wx_demo_candidate'
ON CONFLICT DO NOTHING;

INSERT INTO schools (id, name, province, city, level_tags, ownership, school_type, content_hash)
VALUES
('sch_10336', '杭州电子科技大学', '浙江', '杭州', ARRAY['省重点','行业特色'], '公办', '理工类', encode(digest('sch_10336', 'sha256'), 'hex')),
('sch_10251', '华东理工大学', '上海', '上海', ARRAY['211','双一流'], '公办', '理工类', encode(digest('sch_10251', 'sha256'), 'hex')),
('sch_10287', '南京航空航天大学', '江苏', '南京', ARRAY['211','双一流'], '公办', '理工类', encode(digest('sch_10287', 'sha256'), 'hex')),
('sch_10337', '浙江工业大学', '浙江', '杭州', ARRAY['省重点'], '公办', '理工类', encode(digest('sch_10337', 'sha256'), 'hex')),
('sch_11646', '宁波大学', '浙江', '宁波', ARRAY['双一流'], '公办', '综合类', encode(digest('sch_11646', 'sha256'), 'hex')),
('sch_10338', '浙江理工大学', '浙江', '杭州', ARRAY['省重点'], '公办', '理工类', encode(digest('sch_10338', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO majors (id, code, name, category, degree, duration_years, future_directions, content_hash)
VALUES
('maj_080901', '080901', '计算机科学与技术', '工学', '工学学士', 4, ARRAY['AI 工程','云计算','工业软件','安全工程'], encode(digest('maj_080901', 'sha256'), 'hex')),
('maj_080701', '080701', '电子信息工程', '工学', '工学学士', 4, ARRAY['芯片设计','通信','智能硬件','车载电子'], encode(digest('maj_080701', 'sha256'), 'hex')),
('maj_080801', '080801', '自动化', '工学', '工学学士', 4, ARRAY['机器人','智能制造','工业控制','工业软件'], encode(digest('maj_080801', 'sha256'), 'hex')),
('maj_120102', '120102', '信息管理与信息系统', '管理学', '管理学学士', 4, ARRAY['数据分析','企业数字化','产品运营','信息系统实施'], encode(digest('maj_120102', 'sha256'), 'hex')),
('maj_100201', '100201K', '临床医学', '医学', '医学学士', 5, ARRAY['专科医生','科研型医生','医院信息化交叉'], encode(digest('maj_100201', 'sha256'), 'hex')),
('maj_101011', '101011T', '智能医学工程', '工学', '工学学士', 4, ARRAY['医学 AI','智能影像','医疗器械','医院数据平台'], encode(digest('maj_101011', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO school_majors (id, school_id, major_id, subject_requirement, tuition, campus, content_hash)
VALUES
('sm_10336_080901', 'sch_10336', 'maj_080901', '物理+化学', 6900, '下沙校区', encode(digest('sm_10336_080901', 'sha256'), 'hex')),
('sm_10251_080901', 'sch_10251', 'maj_080901', '物理+化学', 7000, '奉贤校区', encode(digest('sm_10251_080901', 'sha256'), 'hex')),
('sm_10287_080701', 'sch_10287', 'maj_080701', '物理+化学', 6380, '将军路校区', encode(digest('sm_10287_080701', 'sha256'), 'hex')),
('sm_10337_080801', 'sch_10337', 'maj_080801', '物理+化学', 6000, '朝晖校区', encode(digest('sm_10337_080801', 'sha256'), 'hex')),
('sm_11646_120102', 'sch_11646', 'maj_120102', '物理', 5300, '主校区', encode(digest('sm_11646_120102', 'sha256'), 'hex')),
('sm_10338_080701', 'sch_10338', 'maj_080701', '物理+化学', 6000, '临平校区', encode(digest('sm_10338_080701', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO enrollment_plans (id, school_id, major_id, province, year, batch, subject_combo, plan_count, content_hash)
VALUES
('plan_zj_10336_080901_2026', 'sch_10336', 'maj_080901', '浙江', 2026, '普通本科', '物理/化学/生物', 132, encode(digest('plan_zj_10336_080901_2026', 'sha256'), 'hex')),
('plan_zj_10251_080901_2026', 'sch_10251', 'maj_080901', '浙江', 2026, '普通本科', '物理/化学/生物', 12, encode(digest('plan_zj_10251_080901_2026', 'sha256'), 'hex')),
('plan_zj_10287_080701_2026', 'sch_10287', 'maj_080701', '浙江', 2026, '普通本科', '物理/化学/生物', 18, encode(digest('plan_zj_10287_080701_2026', 'sha256'), 'hex')),
('plan_zj_10337_080801_2026', 'sch_10337', 'maj_080801', '浙江', 2026, '普通本科', '物理/化学/生物', 86, encode(digest('plan_zj_10337_080801_2026', 'sha256'), 'hex')),
('plan_zj_11646_120102_2026', 'sch_11646', 'maj_120102', '浙江', 2026, '普通本科', '物理/化学/生物', 42, encode(digest('plan_zj_11646_120102_2026', 'sha256'), 'hex')),
('plan_zj_10338_080701_2026', 'sch_10338', 'maj_080701', '浙江', 2026, '普通本科', '物理/化学/生物', 64, encode(digest('plan_zj_10338_080701_2026', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO score_lines (id, school_id, major_id, province, year, min_score, min_rank, avg_score, content_hash)
VALUES
('line_zj_10336_080901_2025', 'sch_10336', 'maj_080901', '浙江', 2025, 642, 19420, 646, encode(digest('line_zj_10336_080901_2025', 'sha256'), 'hex')),
('line_zj_10251_080901_2025', 'sch_10251', 'maj_080901', '浙江', 2025, 648, 17920, 652, encode(digest('line_zj_10251_080901_2025', 'sha256'), 'hex')),
('line_zj_10287_080701_2025', 'sch_10287', 'maj_080701', '浙江', 2025, 650, 16780, 654, encode(digest('line_zj_10287_080701_2025', 'sha256'), 'hex')),
('line_zj_10337_080801_2025', 'sch_10337', 'maj_080801', '浙江', 2025, 638, 20720, 642, encode(digest('line_zj_10337_080801_2025', 'sha256'), 'hex')),
('line_zj_11646_120102_2025', 'sch_11646', 'maj_120102', '浙江', 2025, 625, 28210, 630, encode(digest('line_zj_11646_120102_2025', 'sha256'), 'hex')),
('line_zj_10338_080701_2025', 'sch_10338', 'maj_080701', '浙江', 2025, 629, 26080, 633, encode(digest('line_zj_10338_080701_2025', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO score_segments (id, province, year, score, cumulative_rank, content_hash)
VALUES
('rank_zj_2026_642', '浙江', 2026, 642, 18320, encode(digest('rank_zj_2026_642', 'sha256'), 'hex')),
('rank_zj_2026_641', '浙江', 2026, 641, 18910, encode(digest('rank_zj_2026_641', 'sha256'), 'hex')),
('rank_zj_2026_640', '浙江', 2026, 640, 19482, encode(digest('rank_zj_2026_640', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO charters (id, school_id, year, title, body, source_url, content_hash)
VALUES
('charter_10336_2026', 'sch_10336', 2026, '杭州电子科技大学 2026 招生章程', '专业录取执行分数优先原则；部分专业要求物理和化学；体检受限考生按教育部体检指导意见执行。', 'https://example.com/hdu-charter', encode(digest('charter_10336_2026', 'sha256'), 'hex')),
('charter_10251_2026', 'sch_10251', 2026, '华东理工大学 2026 招生章程', '计算机类要求物理和化学；投档后不符合体检、语种、单科要求者存在退档风险。', 'https://example.com/ecust-charter', encode(digest('charter_10251_2026', 'sha256'), 'hex')),
('charter_10287_2026', 'sch_10287', 2026, '南京航空航天大学 2026 招生章程', '电子信息类要求物理和化学；学校按专业组规则进行录取。', 'https://example.com/nuaa-charter', encode(digest('charter_10287_2026', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO policy_documents (id, province, year, title, source_url, content_hash)
VALUES
('policy_zj_2026', '浙江', 2026, '浙江省 2026 年普通高校招生工作实施意见', 'https://example.com/zj-policy-2026', encode(digest('policy_zj_2026', 'sha256'), 'hex')),
('policy_js_2026', '江苏', 2026, '江苏省 2026 年普通高校招生工作实施意见', 'https://example.com/js-policy-2026', encode(digest('policy_js_2026', 'sha256'), 'hex'))
ON CONFLICT (id) DO NOTHING;

INSERT INTO policy_clauses (id, document_id, clause_type, body, risk_level)
VALUES
('clause_zj_parallel', 'policy_zj_2026', 'parallel_volunteer', '浙江普通类实行专业平行志愿，考生须符合专业选考科目要求。', 'medium'),
('clause_zj_adjustment', 'policy_zj_2026', 'major_adjustment', '服从调剂不等同于保证录取，不符合体检、语种、单科或选科限制仍可能退档。', 'high'),
('clause_zj_medical', 'policy_zj_2026', 'medical_restriction', '医学类专业需关注体检指导意见和院校章程中的色觉、身体条件要求。', 'high'),
('clause_js_parallel', 'policy_js_2026', 'parallel_volunteer', '江苏普通本科批次实行院校专业组平行志愿。', 'medium')
ON CONFLICT (id) DO NOTHING;

INSERT INTO expert_skills (id, name, persona_type, positioning, heuristic, disclaimer)
VALUES
('zhangxuefeng', '张雪峰视角', '网红专家', '强调就业、城市、家庭资源和专业性价比', '先看就业兑现，再看城市资源，最后看学校牌子。热门专业要留安全边际。', '模拟公开方法论，不代表本人参与或背书。'),
('chenwu', '晨雾视角', '学术型专家', '强调规则、数据、批次和政策细节', '先拆规则，再看位次区间和计划变化，不用单一年份线差做结论。', '模拟公开方法论，不代表本人参与或背书。'),
('chensheng', '陈晟视角', '政策研究型专家', '强调招生政策、录取机制和章程风险', '逐条检查专业组、选科、体检、调剂、单科、语种限制。', '模拟公开方法论，不代表本人参与或背书。'),
('chuyin', '储殷视角', '科普型专家', '强调社会趋势、产业结构和长期就业', '把专业放到产业周期和社会需求中判断。', '模拟公开方法论，不代表本人参与或背书。'),
('xueyaokang', '薛耀康视角', '资深志愿规划师', '强调实操组合、梯度和兜底', '冲稳保要有比例，保底项必须留足安全边际。', '模拟公开方法论，不代表本人参与或背书。')
ON CONFLICT (id) DO NOTHING;

INSERT INTO llm_providers (name, base_url, api_key_ciphertext, models, health_status, route_tags)
VALUES
('OpenAI', 'https://api.openai.com/v1', 'kms://encrypted/openai-demo', ARRAY['gpt-4.1','gpt-4.1-mini'], 'healthy', ARRAY['expert_skill','long_report']),
('阿里云百炼', 'https://dashscope.aliyuncs.com/compatible-mode/v1', 'kms://encrypted/bailian-demo', ARRAY['qwen-plus','qwen-max'], 'healthy', ARRAY['policy_rag','summary']),
('DeepSeek', 'https://api.deepseek.com', 'kms://encrypted/deepseek-demo', ARRAY['deepseek-chat'], 'rate_limited', ARRAY['batch_extract']),
('本地模型', 'http://local-llm:8000/v1', 'local://none', ARRAY['local-demo'], 'standby', ARRAY['fallback'])
ON CONFLICT (name) DO NOTHING;

INSERT INTO api_clients (user_id, name, ak, sk_hash, qps, daily_limit, status)
SELECT id, '默认 API Client', api_ak, api_sk_hash, 5, 200, 'active'
FROM users WHERE wechat_openid = 'wx_demo_candidate'
ON CONFLICT (ak) DO NOTHING;

INSERT INTO offline_sync_jobs (id, mode, status, stage, progress_current, progress_total, command, logs, checkpoint)
VALUES
('job_20260611_001', 'incremental', 'running', 'Stage 3 · 入库与去重', 12846, 18420, 'gaokao-vault crawl --mode incremental --year 2026', ARRAY['Stage 1 completed: dimensions', 'Stage 2 completed: core entities', 'content_hash changed: admission_plans.zhejiang.2026', 'checkpoint saved: offset_12846'], 'stage3.offset_12846'),
('job_20260610_008', 'incremental', 'completed', 'Stage 3 · completed', 18420, 18420, 'gaokao-vault crawl --mode incremental --year 2026', ARRAY['HTTP session completed 92%', 'switched to stealth browser for 18 pages', 'upsert completed'], 'completed')
ON CONFLICT (id) DO NOTHING;
