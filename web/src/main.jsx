import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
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
import './styles.css';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

function Badge({ children, tone = 'gray' }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

function Button({ children, className = '', ...props }) {
  return <button className={`btn ${className}`} {...props}>{children}</button>;
}

function Shell({ mode, setMode, children }) {
  const nav = mode === 'admin'
    ? [
        ['overview', '总览', ShieldCheck],
        ['users', '用户管理', Users],
        ['llm', 'LLM 管理', Cpu],
        ['database', '离线院校库', Database],
        ['api', 'API 管理', KeyRound],
      ]
    : [
        ['assistant', '志愿助手', MessageSquare],
        ['schools', '院校查询', Database],
        ['assessment', '测评中心', Star],
        ['membership', '会员中心', KeyRound],
      ];
  const [section, setSection] = useState(nav[0][0]);

  useEffect(() => setSection(nav[0][0]), [mode]);

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brandMark">{mode === 'admin' ? '管' : '志'}</div>
          <div><strong>{mode === 'admin' ? '后台管理控制台' : '高考志愿填报助手'}</strong><span>{mode === 'admin' ? 'Admin Console' : 'AI Console'}</span></div>
        </div>
        {mode !== 'admin' && <Button className="wide primary" onClick={() => setSection('assistant')}>新建志愿对话</Button>}
        <div className="navTitle">功能</div>
        <nav className="nav">
          {nav.map(([id, label, Icon]) => (
            <button key={id} className={section === id ? 'active' : ''} onClick={() => setSection(id)}>
              <Icon size={18} /> {label}
            </button>
          ))}
        </nav>
        <div className="sideFooter">
          <Button className="wide" onClick={() => setMode(mode === 'admin' ? 'product' : 'admin')}>
            {mode === 'admin' ? '返回产品页面' : '进入后台管理'}
          </Button>
          <div className="keybox"><span>本地 API</span><strong>{API}</strong></div>
        </div>
      </aside>
      <main className="main">{children(section)}</main>
    </div>
  );
}

function ProductApp({ setMode }) {
  const [me, setMe] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState('浙江 642 分，位次 18320，物化生，想读计算机，怎么填？');
  const [expert, setExpert] = useState('张雪峰视角');
  const [schools, setSchools] = useState([]);
  const [membership, setMembership] = useState(null);

  useEffect(() => {
    api('/api/me').then(setMe);
    api('/api/membership/me').then(setMembership);
    api('/api/assistant/chat', { method: 'POST', body: JSON.stringify({ question, expert }) }).then((data) => {
      setMessages([{ role: 'user', text: question }, { role: 'ai', data }]);
    });
  }, []);

  async function send() {
    const data = await api('/api/assistant/chat', { method: 'POST', body: JSON.stringify({ question, expert }) });
    setMessages((prev) => [...prev, { role: 'user', text: question }, { role: 'ai', data }]);
    setQuestion('');
  }

  async function loadSchools() {
    const data = await api('/api/v1/schools?keyword=计算机&province=全国', {
      headers: { 'X-API-Key': 'gk_ak_demo_candidate', 'X-Signature': 'sha256=demo' },
    });
    setSchools(data.items);
  }

  return (
    <Shell mode="product" setMode={setMode}>
      {(section) => (
        <>
          <Top title={{ assistant: '志愿助手', schools: '院校查询', assessment: '测评中心', membership: '会员中心' }[section]} subtitle="本地 Docker Compose 可运行版本" />
          <div className="content">
            {section === 'assistant' && (
              <div className="chatLayout">
                <section className="chatMain">
                  <div className="hero"><h1>问我任何志愿填报问题</h1><p>AI 会结合离线院校库、政策、测评结果与专家视角给出冲稳保建议。</p></div>
                  <div className="messages">
                    {messages.map((m, idx) => m.role === 'user'
                      ? <div className="msg user" key={idx}>{m.text}</div>
                      : <div className="msg ai" key={idx}><strong>{m.data.expert.expert}</strong><p>{m.data.answer}</p><RecommendationBuckets data={m.data.recommendation} /></div>)}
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
                  <Panel title="政策引用"><p>浙江专业平行志愿；服从调剂不等于保证录取；医学类需关注体检限制。</p></Panel>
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
        </>
      )}
    </Shell>
  );
}

function AdminApp({ setMode }) {
  const [users, setUsers] = useState([]);
  const [providers, setProviders] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [table, setTable] = useState('schools');
  const [rows, setRows] = useState([]);
  const [page, setPage] = useState(1);
  const [clients, setClients] = useState([]);

  async function refreshAdmin() {
    setUsers((await api('/api/admin/users')).items);
    setProviders((await api('/api/admin/llm/providers')).items);
    setJobs((await api('/api/admin/offline-sync/jobs')).items);
    setClients((await api('/api/admin/api-clients')).items);
  }

  async function loadRows(nextPage = page, nextTable = table) {
    const data = await api(`/api/admin/offline-db/tables/${nextTable}/rows?page=${nextPage}&page_size=20`);
    setRows(data.rows);
    setPage(nextPage);
  }

  useEffect(() => { refreshAdmin(); loadRows(1, table); }, []);

  async function syncOffline() {
    await api('/api/admin/offline-sync/jobs', { method: 'POST', body: JSON.stringify({ mode: 'incremental', year: 2026 }) });
    await refreshAdmin();
  }

  return (
    <Shell mode="admin" setMode={setMode}>
      {(section) => (
        <>
          <Top title={{ overview: '总览', users: '用户管理', llm: 'LLM 管理', database: '离线院校数据库', api: 'API 管理' }[section]} subtitle="管理员控制台" />
          <div className="content">
            {section === 'overview' && <div className="metrics"><Metric label="注册用户" value="2" /><Metric label="LLM Provider" value="4" /><Metric label="离线同步任务" value={jobs.length} /><Metric label="数据源覆盖" value="13 类" /></div>}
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
                  <Table headers={['主键', '核心字段', '详情', 'content_hash', '来源']} rows={rows.map((r) => [r.id, r.title, r.detail, r.content_hash?.slice(0, 12), r.source])} />
                </Panel>
              </div>
            )}
            {section === 'api' && <Panel title="API 管理"><Table headers={['客户端', 'AK', 'QPS', '日额度', '状态']} rows={clients.map((c) => [c.name, c.ak, c.qps, c.daily_limit, c.status])} /></Panel>}
          </div>
        </>
      )}
    </Shell>
  );
}

function Top({ title, subtitle }) {
  return <header className="topbar"><div><h2>{title}</h2><p>{subtitle}</p></div><Badge tone="green">Docker Compose Local</Badge></header>;
}

function Panel({ title, children, action }) {
  return <section className="panel"><div className="panelHead"><h3>{title}</h3>{action}</div><div className="panelBody">{children}</div></section>;
}

function KV({ rows }) {
  return <div className="kv">{rows.map(([k, v]) => <div key={k}><span>{k}</span><strong>{v}</strong></div>)}</div>;
}

function Table({ headers, rows }) {
  return <div className="tableWrap"><table><thead><tr>{headers.map((h) => <th key={h}>{h}</th>)}</tr></thead><tbody>{rows.length ? rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{String(c ?? '-')}</td>)}</tr>) : <tr><td colSpan={headers.length}>暂无数据，点击查询或等待服务加载。</td></tr>}</tbody></table></div>;
}

function Metric({ label, value }) {
  return <div className="metric"><span>{label}</span><strong>{value}</strong></div>;
}

function RecommendationBuckets({ data }) {
  if (!data?.buckets) return null;
  return <div className="bucketGrid">{Object.entries(data.buckets).map(([key, items]) => <div className="bucket" key={key}><strong>{key}</strong><span>{items?.[0]?.school} · {items?.[0]?.major}</span></div>)}</div>;
}

function Root() {
  const [mode, setMode] = useState(location.pathname.startsWith('/admin') ? 'admin' : 'product');
  const Component = mode === 'admin' ? AdminApp : ProductApp;
  return <Component key={mode} setMode={setMode} />;
}

createRoot(document.getElementById('root')).render(<Root />);
