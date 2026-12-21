import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Activity, ArrowDownRight, ArrowUpRight, Check, ChevronDown, CircleHelp, Eye, Fingerprint, Gauge, GitBranch, Layers3, Menu, Network, RefreshCw, Search, ShieldAlert, ShieldCheck, Sparkles, X } from 'lucide-react';
import './style.css';
import './art-direction.css';
import './three-d-layer.css';

type Page = 'Overview' | 'Network' | 'Cases' | 'Privacy' | 'Evaluation' | 'Audit' | 'Responsible use';
type Node = { id: string; bank: string; risk: number; tier: string; cleared: boolean; candidate_patterns?: string[]; size: number; observable: boolean };
type Edge = { source: string; target: string; count: number; cross_bank?: boolean; amount_total?: number; amount_bucket_total?: number };
type Graph = { lens: string; nodes: Node[]; edges: Edge[]; simulation: boolean };
type ApiError = { detail?: string };
const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}/api${path}`, { ...init, headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) } });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try { const body = await response.json() as ApiError; if (body.detail) message = body.detail; } catch { /* retain status message */ }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}
const nav: { name: Page; icon: typeof Activity; group: string }[] = [
  { name: 'Overview', icon: Activity, group: 'WORKSPACE' },
  { name: 'Network', icon: Network, group: 'WORKSPACE' },
  { name: 'Cases', icon: Layers3, group: 'WORKSPACE' },
  { name: 'Privacy', icon: Fingerprint, group: 'GOVERNANCE' },
  { name: 'Evaluation', icon: Gauge, group: 'GOVERNANCE' },
  { name: 'Audit', icon: ShieldCheck, group: 'GOVERNANCE' },
  { name: 'Responsible use', icon: CircleHelp, group: 'GOVERNANCE' },
];
const fmt = (x: unknown) => typeof x === 'number' ? x.toLocaleString() : String(x ?? '—');
const pct = (x: unknown) => typeof x === 'number' ? `${(x * 100).toFixed(1)}%` : '—';

function App() {
  const [page, setPage] = useState<Page>('Overview');
  const [mobileMenu, setMobileMenu] = useState(false);
  const [summary, setSummary] = useState<any>(null);
  const [graph, setGraph] = useState<Graph | null>(null);
  const [evaluation, setEvaluation] = useState<any>(null);
  const [accounts, setAccounts] = useState<any[]>([]);
  const [privacy, setPrivacy] = useState<any>(null);
  const [audit, setAudit] = useState<any>(null);
  const [selected, setSelected] = useState<any>(null);
  const [lens, setLens] = useState('bank:A');
  const [threshold, setThreshold] = useState(40);
  const [minRisk, setMinRisk] = useState(0);
  const [caseMinRisk, setCaseMinRisk] = useState(40);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState<'loading' | 'ok' | 'error'>('loading');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [reviewNote, setReviewNote] = useState('');
  const [toast, setToast] = useState('');

  const loadSummary = useCallback(async () => {
    try { setStatus('loading'); const d = await api<any>('/summary'); setSummary(d); setStatus('ok'); setError(''); }
    catch (e) { setStatus('error'); setError((e as Error).message); }
  }, []);
  useEffect(() => { void loadSummary(); }, [loadSummary]);
  useEffect(() => {
    let live = true; setBusy(true);
    api<Graph>(`/graph?lens=${encodeURIComponent(lens)}&min_risk=${minRisk}`).then(d => { if (live) { setGraph(d); setError(''); } }).catch(e => { if (live) setError((e as Error).message); }).finally(() => { if (live) setBusy(false); });
    return () => { live = false; };
  }, [lens, minRisk]);
  useEffect(() => {
    let live = true;
    api<any>(`/eval?threshold=${threshold}`).then(d => { if (live) setEvaluation(d); }).catch(e => { if (live) setError((e as Error).message); });
    return () => { live = false; };
  }, [threshold]);
  useEffect(() => {
    if (page === 'Cases') api<any[]>(`/accounts?min_risk=${caseMinRisk}&limit=100`).then(setAccounts).catch(e => setError((e as Error).message));
    if (page === 'Privacy') api<any>('/privacy/compare').then(setPrivacy).catch(e => setError((e as Error).message));
    if (page === 'Audit') api<any>('/audit').then(setAudit).catch(e => setError((e as Error).message));
  }, [page, toast, caseMinRisk]);
  const filteredAccounts = useMemo(() => accounts.filter(a => `${a.id} ${a.bank} ${a.tier}`.toLowerCase().includes(query.toLowerCase())), [accounts, query]);
  const pickPage = (p: Page) => { setPage(p); setMobileMenu(false); setSelected(null); setSelectedNode(null); };
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); pickPage('Cases'); window.setTimeout(() => searchRef.current?.focus(), 0); }
      if (event.key === 'Escape') { setMobileMenu(false); setSelectedNode(null); }
    };
    window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey);
  }, []);
  async function refreshAll() {
    setBusy(true); setError('');
    try {
      const [s, g, e] = await Promise.all([api<any>('/summary'), api<Graph>(`/graph?lens=${encodeURIComponent(lens)}&min_risk=${minRisk}`), api<any>(`/eval?threshold=${threshold}`)]);
      setSummary(s); setGraph(g); setEvaluation(e); setStatus('ok');
      if (page === 'Cases') setAccounts(await api<any[]>(`/accounts?min_risk=${caseMinRisk}&limit=100`));
      if (page === 'Audit') setAudit(await api<any>('/audit'));
      if (page === 'Privacy') setPrivacy(await api<any>('/privacy/compare'));
      setToast('All visible demo data refreshed.');
    } catch (e) { setStatus('error'); setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function submitReview(decision: 'confirm' | 'false_positive') {
    if (!selected?.id || reviewNote.trim().length < 3) { setToast('Choose an account and enter a note (at least 3 characters).'); return; }
    try {
      await api('/review', { method: 'POST', body: JSON.stringify({ account_id: selected.id, decision, note: reviewNote.trim() }) });
      setToast(`Review recorded in this running demo: ${decision.replace('_', ' ')}.`); setReviewNote('');
    } catch (e) { setToast(`Could not record review: ${(e as Error).message}`); }
  }

  return <div className="app-shell">
    <aside className={`sidebar ${mobileMenu ? 'is-open' : ''}`}>
      <a className="brand" href="#overview" onClick={e => { e.preventDefault(); pickPage('Overview'); }} aria-label="MuleLens home"><span className="brand-mark"><span /></span><span>MULE<span className="brand-light">LENS</span></span></a>
      <div className="brand-caption">NETWORK INTELLIGENCE <span>LAB / 06</span></div>
      <div className="side-rule" />
      {['WORKSPACE', 'GOVERNANCE'].map(group => <div className="nav-group" key={group}><div className="nav-label">{group}</div>{nav.filter(n => n.group === group).map(({ name, icon: Icon }) => <button key={name} className={`nav-item ${page === name ? 'active' : ''}`} onClick={() => pickPage(name)}><Icon size={16} strokeWidth={1.7} /><span>{name}</span>{page === name && <span className="active-mark" />}</button>)}</div>)}
      <div className="sidebar-bottom"><div className="status-indicator"><i className={status === 'error' ? 'is-error' : ''} />{status === 'loading' ? 'CONNECTING' : status === 'error' ? 'API OFFLINE' : 'DEMO ONLINE'}</div><div className="simulation-chip"><Sparkles size={12} /> SYNTHETIC DATA ONLY</div><span className="sidebar-version">MULELENS / PROTOTYPE 0.2</span></div>
    </aside>
    {mobileMenu && <button className="scrim" aria-label="Close navigation" onClick={() => setMobileMenu(false)} />}
    <main className="main-shell">
      <header className="topbar"><button className="mobile-menu" aria-label="Open navigation" onClick={() => setMobileMenu(!mobileMenu)}>{mobileMenu ? <X /> : <Menu />}</button><div className="breadcrumb"><span>SIMULATION</span><span className="crumb-slash">/</span><b>{page.toUpperCase()}</b></div><div className="topbar-right"><span className="live-status"><i className={status === 'error' ? 'is-error' : ''} />{status === 'error' ? 'API CONNECTION ISSUE' : 'SANDBOX ACTIVE'}</span><button className="icon-button" title="Refresh live summary" aria-label="Refresh live summary" onClick={() => void refreshAll()}><RefreshCw size={15} /></button></div></header>
      <div className="prototype-banner"><ShieldAlert size={15} /><span><b>RESEARCH PROTOTYPE</b> · Fictional Bank A–F · Heuristic scores · Flags are for human review only</span><button onClick={() => pickPage('Responsible use')}>READ SCOPE <ArrowUpRight size={12} /></button></div>
      {error && <div className="global-error" role="alert"><ShieldAlert size={16} /><span><b>Could not load live API data.</b> {error}</span><button onClick={() => { setError(''); void loadSummary(); }} aria-label="Dismiss error"><X size={15} /></button></div>}
      {page === 'Overview' && <Overview summary={summary} status={status} graph={graph} onPage={pickPage} />}
      {page === 'Network' && <NetworkPage graph={graph} lens={lens} setLens={setLens} minRisk={minRisk} setMinRisk={setMinRisk} busy={busy} selectedNode={selectedNode} setSelectedNode={setSelectedNode} />}
      {page === 'Cases' && <CasesPage data={filteredAccounts} query={query} setQuery={setQuery} searchRef={searchRef} minRisk={caseMinRisk} setMinRisk={setCaseMinRisk} selected={selected} setSelected={setSelected} note={reviewNote} setNote={setReviewNote} submitReview={submitReview} />}
      {page === 'Privacy' && <PrivacyPage data={privacy} />}
      {page === 'Evaluation' && <EvaluationPage data={evaluation} threshold={threshold} setThreshold={setThreshold} />}
      {page === 'Audit' && <AuditPage data={audit} />}
      {page === 'Responsible use' && <ResponsiblePage />}
      <footer className="page-footer"><span>MULELENS <b>×</b> SYNTHETIC DEMO</span><span>NO REAL CUSTOMER DATA <i /> HUMAN REVIEW ONLY</span><a href="https://www.awwwards.com/sites/deepbook" target="_blank" rel="noreferrer">DESIGN INSPIRATION ↗</a></footer>
      {toast && <div className="toast" role="status">{toast}<button aria-label="Dismiss" onClick={() => setToast('')}><X size={14} /></button></div>}
    </main>
  </div>;
}

function PageIntro({ index, eyebrow, title, copy, action }: { index: string; eyebrow: string; title: string; copy: string; action?: React.ReactNode }) {
  return <section className="page-intro"><div><div className="eyebrow"><span>{index}</span>{eyebrow}</div><h1>{title}</h1><p>{copy}</p></div>{action}</section>;
}
function StatCard({ label, value, detail, tone = 'blue' }: { label: string; value: unknown; detail: string; tone?: string }) {
  return <article className={`stat-card ${tone}`}><div className="stat-top"><span>{label}</span><ArrowUpRight size={14} /></div><strong>{fmt(value)}</strong><small>{detail}</small><div className="stat-spark" /></article>;
}
function NetworkArt({ graph, height = 300, onSelect }: { graph: Graph | null; height?: number; onSelect?: (node: Node) => void }) {
  const nodes = (graph?.nodes || []).slice(0, 110);
  const points = useMemo(() => nodes.map((node, i) => {
    const angle = i * 2.39996; const radius = 34 + (i % 6) * 4;
    return { node, x: 50 + Math.cos(angle) * radius, y: 50 + Math.sin(angle) * radius * .65 };
  }), [graph]);
  const byId = new Map(points.map(p => [p.node.id, p]));
  const edges = (graph?.edges || []).slice(0, 260);
  return <div className="network-art" style={{ height }}>
    <svg viewBox="0 0 1000 500" role="img" aria-label="Abstract transaction network visualization">
      <defs><radialGradient id="networkGlow"><stop offset="0" stopColor="#1E6EF3" stopOpacity=".2" /><stop offset="1" stopColor="#1E6EF3" stopOpacity="0" /></radialGradient><filter id="nodeGlow"><feGaussianBlur stdDeviation="3" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter></defs>
      <ellipse cx="500" cy="250" rx="410" ry="215" fill="url(#networkGlow)" />
      {[90,150,210].map(r => <ellipse key={r} cx="500" cy="250" rx={r * 1.78} ry={r} fill="none" stroke="#dce5f2" strokeOpacity=".10" strokeDasharray="3 9" />)}
      {edges.map((edge, i) => { const a = byId.get(edge.source), b = byId.get(edge.target); if (!a || !b) return null; return <line key={`${edge.source}-${edge.target}-${i}`} x1={a.x * 10} y1={a.y * 5} x2={b.x * 10} y2={b.y * 5} stroke={edge.cross_bank ? '#1E6EF3' : '#9eabbc'} strokeOpacity={edge.cross_bank ? '.44' : '.20'} strokeWidth={edge.cross_bank ? 1.6 : 1} />; })}
      {points.map(({ node, x, y }, i) => <g key={node.id} className="graph-node" tabIndex={0} role={onSelect ? 'button' : 'img'} aria-label={`Synthetic token node ${i + 1}, risk ${node.risk}`} onClick={() => onSelect?.(node)} onKeyDown={e => e.key === 'Enter' && onSelect?.(node)}><circle cx={x * 10} cy={y * 5} r={node.tier === 'high' ? 6 : node.cleared ? 4 : 3.5} fill={node.tier === 'high' ? '#f26b59' : node.cleared ? '#48a582' : '#1E6EF3'} filter={node.tier === 'high' ? 'url(#nodeGlow)' : undefined} /><title>{node.bank} · heuristic risk {node.risk} · synthetic token</title></g>)}
    </svg>
    <div className="network-overlay-label"><span className="live-dot" /> {fmt(nodes.length)} TOKENS IN CURRENT VIEW</div>
    <div className="network-key"><span><i className="key-blue" /> LOWER SCORE</span><span><i className="key-coral" /> REVIEW PRIORITY</span><span><i className="key-green" /> HUB EXCEPTION</span></div>
  </div>;
}
function Overview({ summary, status, graph, onPage }: { summary: any; status: string; graph: Graph | null; onPage: (p: Page) => void }) {
  return <>
    <section className="hero-section"><div className="hero-copy"><div className="hero-kicker"><span>FIN06</span> / CROSS-INSTITUTION RESEARCH</div><h1>Follow the flow.<br /><em>Keep identity</em><br />out of sight.</h1><p>MuleLens is a synthetic prototype exploring how transaction-network clues might help analysts investigate funnel-like patterns across institutions.</p><div className="hero-actions"><button className="button-primary" onClick={() => onPage('Network')}>Explore the network <ArrowUpRight size={16} /></button><button className="button-quiet" onClick={() => onPage('Responsible use')}>Prototype boundaries <ArrowDownRight size={15} /></button></div><div className="hero-footnote"><i /> NO REAL DATA · NOT A FRAUD VERDICT · NO AUTOMATED ACTIONS</div></div><div className="hero-visual"><div className="visual-topline"><span>FIG. 01 — SYNTHETIC FLOW MAP</span><span>SEED 42</span></div><NetworkArt graph={graph} height={360} /><div className="visual-caption"><span>LOCAL SIGNALS</span><GitBranch size={14} /><span>TOKENIZED EDGES</span><ArrowUpRight size={14} /><span>ANALYST REVIEW</span></div><div className="hero-orbit orb-a" /><div className="hero-orbit orb-b" /></div></section>
    <div className="section-divider"><span>01 / FIXTURE SNAPSHOT</span><span>ALL COUNTS ARE SYNTHETIC</span></div>
    <section className="stats-grid"><StatCard label="Synthetic accounts" value={summary?.accounts} detail="Generated locally for this demo" tone="blue" /><StatCard label="Transfer events" value={summary?.transactions} detail="Fictional transaction records" tone="slate" /><StatCard label="Structural candidates" value={summary?.candidate_patterns} detail="Topology + timing heuristic" tone="coral" /><StatCard label="Hub exceptions" value={summary?.cleared_hubs} detail="Synthetic merchants, not ground truth" tone="green" /></section>
    <section className="overview-bottom"><article className="insight-card"><div className="card-eyebrow">THE QUESTION WE'RE EXPLORING <span>02</span></div><h2>Can we connect the dots<br />without pooling identities?</h2><p>The interface demonstrates a possible analyst workflow. Its shared-salt HMAC tokens are a prototype shortcut—not anonymization, PSI, or secure aggregation.</p><button className="inline-link" onClick={() => onPage('Privacy')}>See the privacy boundary <ArrowUpRight size={14} /></button><div className="insight-stamp"><Fingerprint size={35} strokeWidth={1} /><span>LIMITED<br />PROTOTYPE</span></div></article><article className="review-card"><div className="card-eyebrow">HUMAN-IN-THE-LOOP <span>03</span></div><div className="review-icon"><Eye size={19} /></div><h2>A score is a prompt.<br />A person decides.</h2><p>The scorer uses transparent rules, not a trained model. Every flag requires context, review, and independent verification.</p><button className="inline-link" onClick={() => onPage('Cases')}>Open review queue <ArrowUpRight size={14} /></button></article></section>
    <section className="closing-note"><span className="note-mark">!</span><div><b>Prototype, not product.</b><span>One synthetic fixture cannot establish real-world accuracy, fairness, or operational readiness.</span></div><button onClick={() => onPage('Evaluation')}>Read evaluation notes <ArrowUpRight size={14} /></button></section>
  </>;
}
function NetworkPage({ graph, lens, setLens, minRisk, setMinRisk, busy, selectedNode, setSelectedNode }: { graph: Graph | null; lens: string; setLens: (s: string) => void; minRisk: number; setMinRisk: (n: number) => void; busy: boolean; selectedNode: Node | null; setSelectedNode: (n: Node | null) => void }) {
  return <><PageIntro index="01" eyebrow="TOPOLOGY EXPLORER" title="The network, in fragments." copy="Switch between a fictional institution's local view and a tokenized aggregate view. This is an illustration—not a live federation." action={<span className="data-status"><i /> {busy ? 'UPDATING GRAPH' : 'SYNTHETIC FIXTURE'}</span>} />
    <div className="control-strip"><div className="segmented-control" aria-label="Choose synthetic view">{['bank:A','bank:B','bank:C','bank:D','bank:E','bank:F','federated'].map(x => <button key={x} className={lens === x ? `selected ${x === 'federated' ? 'is-federated' : ''}` : ''} onClick={() => setLens(x)}>{x === 'federated' ? 'Aggregate' : `Bank ${x.slice(-1)}`}</button>)}</div><label className="range-control">MINIMUM SCORE <b>{minRisk}</b><input type="range" min="0" max="100" value={minRisk} onChange={e => setMinRisk(Number(e.target.value))} aria-label="Minimum heuristic score" /></label></div>
    <div className="graph-panel"><div className="graph-panel-head"><div><span>NETWORK VIEW / {lens === 'federated' ? 'TOKENIZED AGGREGATE' : `LOCAL ${lens.replace('bank:', 'BANK ')}`}</span><small>{lens === 'federated' ? 'Tokens remain linkable in this shared-salt demo.' : 'Fictional institution-local simulation.'}</small></div><span className="graph-count">{fmt(graph?.nodes.length)} NODES <b>·</b> {fmt(graph?.edges.length)} EDGES</span></div><NetworkArt graph={graph} height={500} onSelect={setSelectedNode} />{(!graph || graph.nodes.length === 0) && <div className="empty-overlay">No nodes meet this score filter. Lower the threshold to inspect more of the synthetic graph.</div>}</div>
    {selectedNode && <section className="node-inspector"><div><span>SELECTED SYNTHETIC NODE</span><button onClick={() => setSelectedNode(null)} aria-label="Close node details"><X size={15}/></button></div><strong>{lens === 'federated' ? 'Token ' : ''}{selectedNode.id}</strong><p>{selectedNode.bank} · heuristic score {selectedNode.risk}/100 · {selectedNode.tier === 'high' ? 'priority for human review' : selectedNode.cleared ? 'hub exception' : 'review signal'}</p><small>Selection is exploratory only; it is not a finding or decision.</small></section>}
    <div className="below-graph"><div><b>Reading the visual</b><span>Color describes the current heuristic tier; it is not a probability of fraud.</span></div><div><b>Inspect a node</b><span>Node selection is visual only in this prototype. Use Cases for the reviewable synthetic records.</span></div><span className="scope-stamp">HUMAN REVIEW ONLY</span></div>
  </>;
}
function CasesPage({ data, query, setQuery, searchRef, minRisk, setMinRisk, selected, setSelected, note, setNote, submitReview }: { data: any[]; query: string; setQuery: (s: string) => void; searchRef: React.RefObject<HTMLInputElement | null>; minRisk: number; setMinRisk: (n: number) => void; selected: any; setSelected: (a: any) => void; note: string; setNote: (s: string) => void; submitReview: (d: 'confirm' | 'false_positive') => void }) {
  return <><PageIntro index="02" eyebrow="REVIEW WORKSPACE" title="Signals to investigate." copy="Synthetic heuristic flags, sorted for inspection. A listed account is not evidence of wrongdoing." action={<div className="queue-count"><b>{data.length}</b><span>DEMO RECORDS</span></div>} />
    <div className="case-toolbar"><label className="search-box"><Search size={15} /><input ref={searchRef} value={query} onChange={e => setQuery(e.target.value)} placeholder="Search synthetic account or bank" /><kbd>Ctrl K</kbd></label><label className="case-filter"><span className="live-dot" /> MIN SCORE <select aria-label="Minimum risk score for case queue" value={minRisk} onChange={e => setMinRisk(Number(e.target.value))}>{[0,20,40,60,80].map(n => <option key={n} value={n}>{n}+</option>)}</select></label><span className="case-warning">FICTIONAL DATA</span></div>
    <div className="case-layout"><div className="case-table-wrap"><table className="case-table"><thead><tr><th>SIMULATED ACCOUNT</th><th>INSTITUTION</th><th>HEURISTIC SCORE</th><th>STATE</th><th></th></tr></thead><tbody>{data.map((a, i) => <tr key={a.id} className={selected?.id === a.id ? 'row-selected' : ''} onClick={() => setSelected(a)} tabIndex={0} onKeyDown={e => e.key === 'Enter' && setSelected(a)}><td><span className="table-token"><i>{String(i + 1).padStart(2, '0')}</i>{a.id}</span></td><td>{a.bank}</td><td><span className={`score-tag ${a.tier}`}>{a.risk}<small>/100</small></span></td><td><span className="tier-label">{a.tier === 'high' ? 'PRIORITY REVIEW' : 'REVIEW'}</span></td><td><ArrowUpRight size={14} /></td></tr>)}</tbody></table>{data.length === 0 && <div className="empty-state"><Layers3 size={20} /><b>No matching demo records</b><span>Try a different synthetic token or refresh the list.</span></div>}</div>
      <aside className="case-detail"><div className="detail-label">SELECTED SIMULATION RECORD</div>{selected ? <><div className="detail-id">{selected.id}</div><div className="detail-meta"><span>{selected.bank}</span><span className={`score-tag ${selected.tier}`}>{selected.risk} / 100</span></div><div className="detail-section"><b>HEURISTIC SIGNALS</b>{(selected.reasons || []).length ? selected.reasons.map((r: any) => <div className="reason-row" key={r.code}><i /> <span><b>{r.label}</b><small>{r.evidence}</small></span></div>) : <p>No explanation signals returned for this record.</p>}</div><div className="review-form"><label htmlFor="review-note">REVIEW NOTE <span>· REQUIRED</span></label><textarea id="review-note" value={note} onChange={e => setNote(e.target.value)} placeholder="Write a short synthetic demo note…" maxLength={500} /><div className="review-actions"><button onClick={() => submitReview('false_positive')}>Mark benign</button><button className="review-confirm" onClick={() => submitReview('confirm')}>Confirm for review <ArrowUpRight size={13} /></button></div><small>Demo decision only. Audit storage is temporary and resets on restart.</small></div></> : <div className="select-prompt"><div className="select-icon"><Eye size={18} /></div><b>Choose a synthetic record</b><span>Inspect heuristic reasons and record a temporary demo review.</span></div>}</aside></div>
  </>;
}
function PrivacyPage({ data }: { data: any }) {
  return <><PageIntro index="03" eyebrow="DATA BOUNDARY" title="Tokens aren't a force field." copy="A plain-language look at what this demo shares, what it keeps local, and what a production design would still need." action={<div className="privacy-seal"><Fingerprint size={23} /><span>PROTOTYPE<br />TOKENIZATION</span></div>} />
    <div className="privacy-hero"><div className="privacy-hero-title"><span>THE CURRENT APPROACH</span><h2>Shared-salt<br /><em>HMAC tokens</em></h2><p>The demo replaces raw account identifiers with short pseudonymous tokens in the aggregate graph response, then groups repeated directed edges.</p></div><div className="token-graphic"><div className="token-card local"><span>BANK A · LOCAL ID</span><b>acct_42_0017</b></div><ArrowUpRight size={22} /><div className="token-card hashed"><span>AGGREGATE TOKEN</span><b>tok_••••••••</b></div><div className="token-grid" /></div></div>
    <div className="privacy-grid"><article className="privacy-column okay"><div className="privacy-heading"><Check size={15} /><span>WHAT THE CODE DOES</span></div><ul><li>Federated graph nodes use HMAC-derived tokens, not raw account IDs.</li><li>Federated edges are grouped and amounts are bucketed.</li><li>Candidate pattern detail returns tokenized members.</li><li>Backend returns an explicit synthetic-demo flag.</li></ul></article><article className="privacy-column caution"><div className="privacy-heading"><ShieldAlert size={15} /><span>WHAT IT DOES NOT GUARANTEE</span></div><ul><li>HMAC is not anonymization; repeated tokens remain linkable.</li><li>The shared demo salt is not PSI or secure aggregation.</li><li>Tokens do not prevent inference from rare graph structure.</li><li>No real-data security or privacy assessment has occurred.</li></ul></article></div>
    <div className="privacy-footnote"><b>For a real financial workflow:</b> threat model, legal/privacy review, data minimization, key governance, secure aggregation or PSI, access control, retention limits, monitoring, and independent security testing are required. This prototype is not suitable for customer data.</div>
    <div className="payload-mini"><div><span>LIVE EXAMPLE PAYLOAD</span><small>{data?.tokenization || 'Loading the current prototype payload…'}</small></div><code>{data?.payload_example?.slice(0, 2).map((row: any, i: number) => <React.Fragment key={i}>{JSON.stringify(row)}<br /></React.Fragment>) || 'Waiting for API…'}</code></div>
  </>;
}
function EvaluationPage({ data, threshold, setThreshold }: { data: any; threshold: number; setThreshold: (n: number) => void }) {
  const curve = data?.pr_curve || [];
  const path = curve.map((p: any, i: number) => `${i ? 'L' : 'M'} ${60 + Number(p.recall) * 420} ${250 - Number(p.precision) * 210}`).join(' ');
  return <><PageIntro index="04" eyebrow="EVALUATION / SEED 42" title="A small fixture. A large caveat." copy="One generated synthetic dataset; heuristic scoring; metrics are not real-world performance claims." action={<label className="threshold-control">THRESHOLD <b>{threshold}</b><input type="range" min="0" max="100" value={threshold} onChange={e => setThreshold(Number(e.target.value))} /></label>} />
    {!data ? <div className="loading-block">Loading evaluation from the local API…</div> : <><div className="eval-meta"><span>FIXTURE: {fmt(data.fixture?.accounts)} GENERATED ACCOUNTS</span><span>POSITIVE LABELS: {fmt(data.fixture?.positive_labels)}</span><span>ALGORITHM: HEURISTIC / NOT TRAINED ML</span></div><section className="eval-metrics"><StatCard label="Precision" value={pct(data.metrics?.precision)} detail={`${data.confusion?.tp ?? 0} true positives among predicted flags`} tone="blue" /><StatCard label="Recall" value={pct(data.metrics?.recall)} detail={`${data.confusion?.fn ?? 0} positive labels missed`} tone="slate" /><StatCard label="False-positive rate" value={pct(data.metrics?.fpr)} detail={`${data.confusion?.fp ?? 0} synthetic false positives`} tone="coral" /><StatCard label="PR-AUC · trapezoidal" value={fmt(data.metrics?.pr_auc)} detail="Empirical fixture curve; not a benchmark" tone="green" /></section><div className="eval-grid"><article className="surface-card curve-card"><div className="surface-head"><div><span>PRECISION–RECALL PROFILE</span><h2>Threshold changes the trade-off.</h2></div><span className="fixture-pill">SYNTHETIC ONLY</span></div><svg viewBox="0 0 520 300" role="img" aria-label="Synthetic precision recall curve"><line x1="60" y1="40" x2="60" y2="250" stroke="#d8e0eb" /><line x1="60" y1="250" x2="480" y2="250" stroke="#d8e0eb" />{[0,.25,.5,.75,1].map(v => <g key={v}><line x1="60" y1={250-v*210} x2="480" y2={250-v*210} stroke="#e9eef5" /><text x="27" y={254-v*210} fontSize="11" fill="#718096">{Math.round(v*100)}%</text><text x={56+v*420} y="273" fontSize="11" fill="#718096">{Math.round(v*100)}</text></g>)}{path && <path d={path} fill="none" stroke="#1E6EF3" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />}{curve.map((p: any) => <circle key={p.threshold} cx={60+Number(p.recall)*420} cy={250-Number(p.precision)*210} r="4" fill="#1E6EF3"><title>{`Threshold ${p.threshold}: precision ${p.precision}, recall ${p.recall}`}</title></circle>)}<text x="220" y="295" fontSize="11" fill="#56657b">RECALL (%)</text><text x="6" y="26" fontSize="11" fill="#56657b">PRECISION</text></svg><p>Computed from this fixture's heuristic scores and evaluation-only synthetic labels. No independent validation or uncertainty interval.</p></article><article className="surface-card baseline-card"><div className="surface-head"><div><span>COMPARISON</span><h2>Simple baseline included.</h2></div><GitBranch size={18} /></div><div className="baseline-table"><div><b>APPROACH</b><b>PRECISION</b><b>RECALL</b><b>FPR</b></div>{(data.baselines || []).map((b: any) => <div key={b.name}><span>{b.name}</span><span>{b.precision}</span><span>{b.recall}</span><span>{b.fpr}</span></div>)}</div><div className="confusion-grid">{[['TP',data.confusion?.tp],['FP',data.confusion?.fp],['FN',data.confusion?.fn],['TN',data.confusion?.tn]].map(([k,v]) => <div key={String(k)}><span>{k}</span><b>{fmt(v)}</b></div>)}</div><p className="eval-warning"><ShieldAlert size={14} /> {data.provenance?.warning || 'Synthetic-only result. Not a real-world performance estimate.'}</p></article></div></>}
  </>;
}
function AuditPage({ data }: { data: any }) {
  const rows = data?.records || [];
  return <><PageIntro index="05" eyebrow="REVIEW TRACE" title="A temporary memory." copy="Review actions are stored in process memory for this demo and disappear when the backend restarts." action={<div className="memory-indicator"><i /> EPHEMERAL STORAGE</div>} /><div className="audit-summary"><div className="audit-icon"><Activity size={21} /></div><div><b>{fmt(rows.length)} recorded review actions</b><span>Current API process only · synthetic account identifiers · no durable audit guarantee</span></div></div><div className="audit-list">{rows.map((r: any, i: number) => <div className="audit-row" key={`${r.at}-${i}`}><span className="audit-index">{String(i+1).padStart(2,'0')}</span><span className="audit-account">{r.account_id}</span><span className={`audit-decision ${r.decision}`}>{r.decision?.replace('_',' ')}</span><span className="audit-note">{r.note}</span><time>{r.at ? new Date(r.at).toLocaleString() : '—'}</time></div>)}{rows.length === 0 && <div className="empty-state"><ShieldCheck size={22} /><b>No review actions in this process</b><span>Choose a synthetic record in Cases to create a temporary demo review.</span></div>}</div><div className="audit-caution"><ShieldAlert size={16} /><span>This is not an append-only log, a compliance record, or persistent storage. Do not rely on it for operational decisions.</span></div></>;
}
function ResponsiblePage() {
  return <><PageIntro index="06" eyebrow="RESPONSIBLE USE" title="A boundary is part of the product." copy="MuleLens is an educational synthetic-network prototype. The limits below are design requirements—not fine print." /><div className="responsibility-grid"><article className="responsibility-hero"><div className="big-number">01</div><span>WHAT IT IS</span><h2>A transparent<br />heuristic demo.</h2><p>Generated accounts and transfers; fictional banks; graph-based rules; an analyst review workflow. There is no trained model.</p></article><article><span>02 / WHAT IT ISN'T</span><h3>Not a production fraud system.</h3><p>No real customer validation, no calibrated probability, no fairness or impact study, and no production security/privacy assurance.</p></article><article><span>03 / HOW TO READ FLAGS</span><h3>Ask, verify, contextualize.</h3><p>A risk score is a prioritization prompt only. It does not establish intent, guilt, a mule relationship, or a lawful basis for action.</p></article><article><span>04 / PROTOTYPE PRIVACY</span><h3>HMAC tokens are linkable.</h3><p>Shared-salt tokenization is not anonymization, PSI, or secure aggregation. Production requires a new, independently reviewed architecture.</p></article><article><span>05 / OPERATIONS</span><h3>Temporary review memory.</h3><p>The current in-memory audit disappears on restart. It is not durable, append-only, access-controlled audit infrastructure.</p></article></div><div className="scope-footer"><ShieldCheck size={18} /><span>Never use this prototype with real customer data or to trigger financial restrictions.</span></div></>;
}

createRoot(document.getElementById('root')!).render(<App />);
