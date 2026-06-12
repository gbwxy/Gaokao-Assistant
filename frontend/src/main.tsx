import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { motion } from 'framer-motion';
import {
  Bot,
  Cpu,
  Database,
  KeyRound,
  MessageSquare,
  Play,
  Search,
  Send,
  ShieldCheck,
  Star,
  Users,
} from 'lucide-react';
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { Virtuoso } from 'react-virtuoso';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import './styles.css';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const apiHeaders = { 'X-API-Key': 'gk_ak_demo_candidate', 'X-Signature': 'sha256=demo' };

type AnyMap = Record<string, any>;
type Message = { role: 'user'; text: string } | { role: 'ai'; data: AnyMap };

async function api<T = AnyMap>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

function Badge({ children, tone = 'gray' }: { children: React.ReactNode; tone?: 'gray' | 'green' | 'blue' }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

function Button({ children, className = '', ...props }: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className={`btn ${className}`} {...props}>{children}</button>;
}

const productNav = [
  ['assistant', '志愿助手', MessageSquare],
  ['schools', '院校查询', Database],
  ['assessment', '测评中心', Star],
  ['membership', '会员中心', KeyRound],
] as const;

const adminNav = [
  ['overview', '总览', ShieldCheck],
  ['users', '用户管理', Users],
  ['llm', 'LLM 管理', Cpu],
  ['database', '院校数据库', Database],
  ['api', 'API 管理', KeyRound],
] as const;

function Shell({ mode, children }: { mode: 'product' | 'admin'; children: React.ReactNode }) {
  const nav = mode === 'admin' ? adminNav : productNav;
  const location = useLocation();
  const base = mode === 'admin' ? '/admin' : '/app';
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brandMark">{mode === 'admin' ? '管' : '志'}</div>
          <div>
            <strong>{mode === 'admin' ? '后台管理控制台' : '高考志愿填报助手'}</strong>
            <span>{mode === 'admin' ? 'Admin Console' : 'AI Console'}</span>
          </div>
        </div>
        {mode === 'product' && <Link className="btn wide primary" to="/app/assistant">新建志愿对话</Link>}
        <div className="navTitle">功能</div>
        <nav className="nav">
          {nav.map(([id, label, Icon]) => {
            const to = `${base}/${id}`;
            const active = location.pathname === to;
            return (
              <Link key={id} className={active ? 'active' : ''} to={to}>
                <Icon size={18} /> {label}
              </Link>
            );
          })}
        </nav>
        <div className="sideFooter">
          <Link className="btn wide" to={mode === 'admin' ? '/app/assistant' : '/admin/overview'}>
            {mode === 'admin' ? '返回产品页面' : '进入后台管理'}
          </Link>
          <div className="keybox">
            <span>本地 API</span>
            <strong>{API}</strong>
          </div>
        </div>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}

function ProductPage({ section }: { section: string }) {
  const [me, setMe] = useState<AnyMap | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState('浙江 642 分，位次 18320，物化生，想读计算机，怎么填？');
  const [expert, setExpert] = useState('张雪峰视角');
  const [schools, setSchools] = useState<AnyMap[]>([]);
  const [membership, setMembership] = useState<AnyMap | null>(null);

  useEffect(() => {
    api('/api/me').then(setMe);
    api('/api/membership/me').then(setMembership);
    api('/api/assistant/chat', { method: 'POST', body: JSON.stringify({ question, expert, include_assessment: true }) }).then((data) => {
      setMessages([{ role: 'user', text: question }, { role: 'ai', data }]);
    });
  }, []);

  async function send() {
    if (!question.trim()) return;
    const asked = question;
    setQuestion('');
    setMessages((prev) => [...prev, { role: 'user', text: asked }]);
    const data = await api('/api/assistant/chat', { method: 'POST', body: JSON.stringify({ question: asked, expert, include_assessment: true }) });
    setMessages((prev) => [...prev, { role: 'ai', data }]);
  }

  async function loadSchools() {
    const data = await api<{ items: AnyMap[] }>('/api/v1/schools?keyword=计算机&province=全国', { headers: apiHeaders });
    setSchools(data.items);
  }

  const chart = [
    { name: '冲刺', value: 52 },
    { name: '稳妥', value: 71 },
    { name: '保底', value: 89 },
  ];

  return (
    <Shell mode="product">
      <Top title={{ assistant: '志愿助手', schools: '院校查询', assessment: '测评中心', membership: '会员中心' }[section] || '志愿助手'} subtitle="基于离线院校库、政策 RAG、测评结果和专家 Skill" />
      <div className="content">
        {section === 'assistant' && (
          <div className="chatLayout">
            <section className="chatMain">
              <motion.div className="hero" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
                <h1>问我任何志愿填报问题</h1>
                <p>AI 会结合 gaokao-vault 离线数据、政策解读、测评结果和专家视角，给出冲稳保建议。</p>
              </motion.div>
              <div className="messages">
                <Virtuoso
                  style={{ height: '100%' }}
                  data={messages}
                  itemContent={(idx, m) => (m.role === 'user'
                    ? <div className="msg user" key={idx}>{m.text}</div>
                    : <div className="msg ai" key={idx}><strong>{m.data.expert.expert}</strong><p>{m.data.answer}</p><RecommendationBuckets data={m.data.recommendation} /></div>)}
                />
              </div>
              <div className="composer">
                <textarea value={question} onChange={(e) => setQuestion(e.target.value)} />
                <div className="composerRow">
                  <select value={expert} onChange={(e) => setExpert(e.target.value)}>
                    {['张雪峰视角', '晨雾视角', '陈晟视角', '储殷视角', '薛耀康视角'].map((x) => <option key={x}>{x}</option>)}
                  </select>
                  <Button className="blue" onClick={send}><Send size={16} /> 发送</Button>
                </div>
              </div>
            </section>
            <aside className="context">
              <Panel title="考生上下文"><KV rows={[
                ['省份/年份', `${me?.profile?.province || '浙江'} · ${me?.profile?.exam_year || 2026}`],
                ['分数/位次', `${me?.profile?.score || 642} / ${me?.profile?.rank || 18320}`],
                ['MBTI', me?.assessments?.mbti?.result_code || 'INTJ'],
                ['霍兰德', me?.assessments?.holland?.result_code || 'I-C-S'],
              ]} /></Panel>
              <Panel title="录取概率">
                <div className="miniChart">
                  <ResponsiveContainer width="100%" height={180}>
                    <BarChart data={chart}>
                      <CartesianGrid vertical={false} stroke="#eeeeea" />
                      <XAxis dataKey="name" />
                      <YAxis hide domain={[0, 100]} />
                      <Tooltip />
                      <Bar dataKey="value" fill="#111827" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
              <Panel title="政策引用"><p>浙江专业平行志愿；服从调剂不等于保证录取；体检、语种、单科和选科限制仍需核对。</p></Panel>
            </aside>
          </div>
        )}
        {section === 'schools' && (
          <Panel title="院校数据查询" action={<Button onClick={loadSchools}><Search size={16} /> 查询</Button>}>
            <Table headers={['院校', '省市', '专业', '计划', '最低位次', '来源']} rows={schools.map((s) => [s.name, `${s.province} · ${s.city}`, s.matched_major, s.plan_count, s.min_rank, s.source])} />
          </Panel>
        )}
        {section === 'assessment' && (
          <div className="grid2">
            <Panel title="MBTI"><KV rows={[['结果', 'INTJ'], ['置信度', '82%'], ['建议', '适合复杂问题求解和长期积累']]}/></Panel>
            <Panel title="霍兰德"><KV rows={[['结果', 'I-C-S'], ['高分维度', '研究型/常规型/社会型'], ['匹配专业', '计算机、电子信息、统计、信管']]}/></Panel>
          </div>
        )}
        {section === 'membership' && (
          <Panel title="会员中心">
            <KV rows={[
              ['当前等级', `${membership?.level || 'plus'} · ${membership?.cycle || 'monthly'}`],
              ['AK', membership?.ak || 'gk_ak_demo_candidate'],
              ['SK', membership?.sk_preview || 'gk_sk_demo_****'],
              ['Plus', '¥39/周 · ¥99/月'],
              ['Ultra', '¥99/周 · ¥299/月'],
            ]} />
          </Panel>
        )}
      </div>
    </Shell>
  );
}

function AdminPage({ section }: { section: string }) {
  const [users, setUsers] = useState<AnyMap[]>([]);
  const [providers, setProviders] = useState<AnyMap[]>([]);
  const [jobs, setJobs] = useState<AnyMap[]>([]);
  const [table, setTable] = useState('schools');
  const [rows, setRows] = useState<AnyMap[]>([]);
  const [page, setPage] = useState(1);
  const [clients, setClients] = useState<AnyMap[]>([]);

  async function refreshAdmin() {
    setUsers((await api<{ items: AnyMap[] }>('/api/admin/users')).items);
    setProviders((await api<{ items: AnyMap[] }>('/api/admin/llm/providers')).items);
    setJobs((await api<{ items: AnyMap[] }>('/api/admin/offline-sync/jobs')).items);
    setClients((await api<{ items: AnyMap[] }>('/api/admin/api-clients')).items);
  }

  async function loadRows(nextPage = page, nextTable = table) {
    const data = await api<{ rows: AnyMap[] }>(`/api/admin/offline-db/tables/${nextTable}/rows?page=${nextPage}&page_size=20`);
    setRows(data.rows);
    setPage(nextPage);
  }

  useEffect(() => {
    refreshAdmin();
    loadRows(1, table);
  }, []);

  async function syncOffline() {
    await api('/api/admin/offline-sync/jobs', { method: 'POST', body: JSON.stringify({ mode: 'incremental', year: 2026 }) });
    await refreshAdmin();
  }

  const metricData = useMemo(() => [
    { label: '注册用户', value: users.length || 2 },
    { label: 'LLM Provider', value: providers.length || 4 },
    { label: '同步任务', value: jobs.length },
    { label: '数据源覆盖', value: '13 类' },
  ], [users.length, providers.length, jobs.length]);

  return (
    <Shell mode="admin">
      <Top title={{ overview: '总览', users: '用户管理', llm: 'LLM 管理', database: '离线院校数据库', api: 'API 管理' }[section] || '总览'} subtitle="管理员控制台" />
      <div className="content">
        {section === 'overview' && <div className="metrics">{metricData.map((m) => <Metric key={m.label} label={m.label} value={m.value} />)}</div>}
        {section === 'users' && <Panel title="用户管理"><Table headers={['昵称', '会员', '周期', '额度', 'AK']} rows={users.map((u) => [u.nickname, u.membership_level, u.membership_cycle, `${u.quota_used}/${u.quota_daily}`, u.api_ak])} /></Panel>}
        {section === 'llm' && <Panel title="LLM Provider 管理"><Table headers={['名称', 'Base URL', '模型', '健康状态', '路由标签']} rows={providers.map((p) => [p.name, p.base_url, p.models?.join(', '), p.health_status, p.route_tags?.join(', ')])} /></Panel>}
        {section === 'database' && (
          <div className="stack">
            <Panel title="gaokao-vault 离线同步" action={<Button className="primary" onClick={syncOffline}><Play size={16} /> 同步离线数据</Button>}>
              <div className="chips"><Badge>13 类数据源</Badge><Badge>content_hash SHA-256</Badge><Badge>双 Session 反爬</Badge><Badge>三层代理池</Badge><Badge>断点续爬</Badge><Badge>Typer CLI</Badge></div>
              <Table headers={['任务', '模式', '状态', '阶段', '进度', '命令']} rows={jobs.map((j) => [j.id, j.mode, j.status, j.stage, `${j.progress_current}/${j.progress_total}`, j.command])} />
            </Panel>
            <Panel title="离线数据库分页查询">
              <div className="toolbar">
                <select value={table} onChange={(e) => { setTable(e.target.value); loadRows(1, e.target.value); }}>
                  {['schools', 'majors', 'score_lines', 'score_segments', 'enrollment_plans', 'charters'].map((x) => <option key={x}>{x}</option>)}
                </select>
                <Button onClick={() => loadRows(page + 1)}>下一页</Button>
              </div>
              <Table headers={['主键', '核心字段', '详情', 'content_hash', '来源']} rows={rows.map((r) => [r.id, r.name || r.title || r.province, r.category || r.city || r.stage || r.body, r.content_hash?.slice(0, 12), r.source || 'gaokao-vault'])} />
            </Panel>
          </div>
        )}
        {section === 'api' && <Panel title="API 管理"><Table headers={['客户端', 'AK', 'QPS', '日额度', '状态']} rows={clients.map((c) => [c.name, c.ak, c.qps, c.daily_limit, c.status])} /></Panel>}
      </div>
    </Shell>
  );
}

function Top({ title, subtitle }: { title: string; subtitle: string }) {
  return <header className="topbar"><div><h2>{title}</h2><p>{subtitle}</p></div><Badge tone="green">Docker Compose Local</Badge></header>;
}

function Panel({ title, children, action }: { title: string; children: React.ReactNode; action?: React.ReactNode }) {
  return <section className="panel"><div className="panelHead"><h3>{title}</h3>{action}</div><div className="panelBody">{children}</div></section>;
}

function KV({ rows }: { rows: Array<[string, React.ReactNode]> }) {
  return <div className="kv">{rows.map(([k, v]) => <div key={k}><span>{k}</span><strong>{v}</strong></div>)}</div>;
}

function Table({ headers, rows }: { headers: string[]; rows: React.ReactNode[][] }) {
  return <div className="tableWrap"><table><thead><tr>{headers.map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{rows.length ? rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c ?? '-'}</td>)}</tr>) : <tr><td colSpan={headers.length}>暂无数据，点击查询或等待服务加载。</td></tr>}</tbody></table></div>;
}

function Metric({ label, value }: { label: string; value: React.ReactNode }) {
  return <div className="metric"><span>{label}</span><strong>{value}</strong></div>;
}

function RecommendationBuckets({ data }: { data?: AnyMap }) {
  if (!data?.buckets) return null;
  return <div className="bucketGrid">{Object.entries(data.buckets).map(([key, items]) => {
    const first = Array.isArray(items) ? items[0] : null;
    return <div className="bucket" key={key}><strong>{key}</strong><span>{first?.school} · {first?.major}</span></div>;
  })}</div>;
}

function RoutedProduct() {
  const section = useLocation().pathname.split('/').pop() || 'assistant';
  return <ProductPage section={section} />;
}

function RoutedAdmin() {
  const section = useLocation().pathname.split('/').pop() || 'overview';
  return <AdminPage section={section} />;
}

function Root() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/app/assistant" replace />} />
        <Route path="/app" element={<Navigate to="/app/assistant" replace />} />
        <Route path="/app/:section" element={<RoutedProduct />} />
        <Route path="/admin" element={<Navigate to="/admin/overview" replace />} />
        <Route path="/admin/:section" element={<RoutedAdmin />} />
      </Routes>
    </BrowserRouter>
  );
}

createRoot(document.getElementById('root')!).render(<Root />);
