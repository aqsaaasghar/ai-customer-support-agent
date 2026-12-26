import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity, ArrowDownRight, ArrowUpRight, Bot, Check, CheckCheck, ChevronDown,
  ChevronLeft, ChevronRight, CircleAlert, Clock3, Command, FileText, Filter,
  Headphones, Inbox, LayoutDashboard, LifeBuoy, LoaderCircle, LogOut, Menu,
  MessageSquareText, MoreHorizontal, Plus, RefreshCw, Search, Send, Settings,
  ShieldCheck, Sparkles, Ticket, Users, X, Zap
} from 'lucide-react';
import Login from './components/Login.jsx';

// Frontend-only demo data. Replace this mock layer with API calls when the backend owner is ready.
const STORAGE_KEY = 'resolveai-demo-tickets-v1';
const seedTickets = [
  { id: 1048, content: 'I need a copy of the invoice for my latest order.', category: 'billing', confidence: 0.96, status: 'resolved', reply: 'You can find your invoice in the Orders section of your account. Open the relevant order and select the invoice option.', reason: null, handled_by: 'ai', created_at: '2026-10-23T08:20:00Z' },
  { id: 1047, content: 'Someone accessed my account and I see an unauthorized payment.', category: 'billing', confidence: 0.88, status: 'escalated', reply: null, reason: 'Sensitive account-security and payment issue; human review required.', handled_by: null, created_at: '2026-10-23T07:55:00Z' },
  { id: 1046, content: 'The website keeps showing an error when I try to reset my password.', category: 'technical', confidence: 0.91, status: 'pending', reply: null, reason: null, handled_by: null, created_at: '2026-10-22T16:40:00Z' },
  { id: 1045, content: 'Can you explain your refund policy?', category: 'refund', confidence: 0.93, status: 'resolved', reply: 'Please review the refund policy for eligibility and time limits. If you share more details about your order, our support team can guide you further.', reason: null, handled_by: 'ai', created_at: '2026-10-22T14:15:00Z' },
  { id: 1044, content: 'I am very disappointed with the service and nobody has helped me.', category: 'complaint', confidence: 0.89, status: 'escalated', reply: null, reason: 'Complaint requires a human support agent.', handled_by: null, created_at: '2026-10-22T11:05:00Z' },
  { id: 1043, content: 'How long does standard delivery usually take?', category: 'general', confidence: 0.87, status: 'resolved', reply: 'Delivery times can vary by location and shipping option. Check the delivery details shown during checkout for the estimate available for your order.', reason: null, handled_by: 'ai', created_at: '2026-10-21T09:30:00Z' },
  { id: 1042, content: 'I forgot my password. How can I recover my account?', category: 'technical', confidence: 0.95, status: 'resolved', reply: 'Select “Forgot password” on the sign-in page and follow the instructions sent to your registered email address.', reason: null, handled_by: 'ai', created_at: '2026-10-20T12:10:00Z' },
  { id: 1041, content: 'I want to cancel my order and ask about a refund.', category: 'refund', confidence: 0.78, status: 'pending', reply: null, reason: null, handled_by: null, created_at: '2026-10-20T10:00:00Z' }
];
function readDemoTickets() {
  try { const saved = localStorage.getItem(STORAGE_KEY); if (saved) return JSON.parse(saved); } catch {}
  return seedTickets;
}
let demoTickets = readDemoTickets();
function saveDemoTickets() { try { localStorage.setItem(STORAGE_KEY, JSON.stringify(demoTickets)); } catch {} }
function demoStats() {
  const by_category = {}; const by_status = { pending: 0, resolved: 0, escalated: 0 }; let ai_resolved = 0; let human_resolved = 0; const confs = [];
  for (const t of demoTickets) { by_category[t.category || 'unknown'] = (by_category[t.category || 'unknown'] || 0) + 1; by_status[t.status] = (by_status[t.status] || 0) + 1; if (t.status === 'resolved' && t.handled_by === 'ai') ai_resolved++; if (t.status === 'resolved' && t.handled_by === 'human') human_resolved++; if (t.confidence != null) confs.push(Number(t.confidence)); }
  return { total: demoTickets.length, by_category, by_status, ai_resolved, human_resolved, resolution_rate: demoTickets.length ? Math.round(by_status.resolved / demoTickets.length * 1000) / 10 : 0, avg_confidence: confs.length ? Math.round(confs.reduce((a,b)=>a+b,0) / confs.length * 1000) / 1000 : null };
}
const api = async (path, options = {}) => {
  await new Promise(resolve => setTimeout(resolve, 180));
  const method = options.method || 'GET'; const body = options.body ? JSON.parse(options.body) : {};
  if (path === '/stats' && method === 'GET') return demoStats();
  if (path === '/tickets' && method === 'GET') return [...demoTickets].sort((a,b)=>b.id-a.id);
  if (path === '/tickets' && method === 'POST') {
    const content = String(body.content || '').trim();
    const lower = content.toLowerCase();
    const category = /refund|cancel|return/.test(lower) ? 'refund' : /invoice|payment|charged|billing|bill/.test(lower) ? 'billing' : /password|login|log in|account|website|error|technical/.test(lower) ? 'technical' : /angry|furious|complaint|disappointed|unacceptable|awful/.test(lower) ? 'complaint' : 'general';
    const sensitive = /lawyer|legal|sue|court|fraud|scam|police|chargeback|stolen|hacked|unauthorized|unauthorised/.test(lower);
    const escalated = sensitive || category === 'complaint'; const id = Math.max(1048, ...demoTickets.map(t=>Number(t.id)||0)) + 1;
    const ticket = { id, content, category, confidence: 0.86, status: escalated ? 'escalated' : 'resolved', reply: escalated ? null : 'Thanks for contacting support. Your request has been recorded. This is a frontend demo response; the AI agent will generate the real response when the backend is connected.', reason: escalated ? 'Demo rule: this request needs human review.' : null, handled_by: escalated ? null : 'ai', created_at: new Date().toISOString() };
    demoTickets = [ticket, ...demoTickets]; saveDemoTickets(); return ticket;
  }
  const detailMatch = path.match(/^\/tickets\/(\d+)$/);
  if (detailMatch && method === 'GET') { const found = demoTickets.find(t=>t.id===Number(detailMatch[1])); if (!found) throw new Error('Ticket not found'); return found; }
  if (detailMatch && method === 'PATCH') { const id = Number(detailMatch[1]); let updated; demoTickets = demoTickets.map(t=>{ if(t.id!==id) return t; updated = { ...t, ...body }; if(body.status !== undefined) updated.handled_by = body.status === 'resolved' ? (body.reply !== undefined || body.status === 'resolved' ? 'human' : t.handled_by) : null; if(body.reply !== undefined && body.status === undefined) updated.handled_by = 'human'; return updated; }); if(!updated) throw new Error('Ticket not found'); saveDemoTickets(); return updated; }
  throw new Error('Unsupported demo action');
};
const statusLabel = s => ({ resolved: 'Resolved', pending: 'Pending', escalated: 'Escalated' }[s] || (s || 'Unknown').replaceAll('_', ' '));
const categoryLabel = s => ({ technical: 'Technical support', general: 'General inquiry', billing: 'Billing', refund: 'Refund', complaint: 'Complaint' }[s] || s || 'Uncategorized');
const shortDate = value => {
  if (!value) return '—';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? '—' : new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(d);
};
const initials = t => (t || 'Customer').trim().split(/\s+/).slice(0, 2).map(x => x[0]).join('').toUpperCase();

function Badge({ children, tone = 'neutral' }) { return <span className={`badge badge-${tone}`}>{children}</span>; }
function StatusBadge({ status }) { return <Badge tone={status === 'resolved' ? 'green' : status === 'escalated' ? 'red' : 'amber'}><span className="status-dot" />{statusLabel(status)}</Badge>; }
function EmptyState({ icon: Icon = Inbox, title, text }) { return <div className="empty-state"><span className="empty-icon"><Icon size={23}/></span><strong>{title}</strong><p>{text}</p></div>; }
function StatCard({ title, value, note, icon: Icon, color, trend }) {
  return <div className="stat-card"><div className="stat-top"><span>{title}</span><span className={`stat-icon ${color}`}><Icon size={19}/></span></div><div className="stat-value">{value ?? '—'}</div><div className="stat-foot"><span className="stat-note">{note}</span>{trend && <span className="trend"><ArrowUpRight size={14}/>{trend}</span>}</div></div>;
}

function DashboardApp({ admin, onLogout })  {
  const [page, setPage] = useState('dashboard');
  const [mobileNav, setMobileNav] = useState(false);
  const [stats, setStats] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [showNewTicket, setShowNewTicket] = useState(false);
  const [customerText, setCustomerText] = useState('');
  const [customerResult, setCustomerResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [replyText, setReplyText] = useState('');
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState('');

  const loadData = useCallback(async (quiet = false) => {
    if (!quiet) setLoading(true); else setRefreshing(true);
    setError('');
    try {
      const [s, t] = await Promise.all([api('/stats'), api('/tickets')]);
      setStats(s || {}); setTickets(Array.isArray(t) ? t : []);
    } catch (e) { setError(e.message || 'Could not connect to the API.'); }
    finally { setLoading(false); setRefreshing(false); }
  }, []);
  useEffect(() => { loadData(); }, [loadData]);
  useEffect(() => { if (!toast) return; const timer = setTimeout(() => setToast(''), 3200); return () => clearTimeout(timer); }, [toast]);

  const filteredTickets = useMemo(() => tickets.filter(t => {
    const haystack = `${t.id} ${t.content || ''} ${t.category || ''} ${t.reply || ''}`.toLowerCase();
    return haystack.includes(query.toLowerCase()) && (statusFilter === 'all' || t.status === statusFilter) && (categoryFilter === 'all' || t.category === categoryFilter);
  }), [tickets, query, statusFilter, categoryFilter]);
  const escalated = useMemo(() => tickets.filter(t => t.status === 'escalated'), [tickets]);
  const categoryEntries = Object.entries(stats?.by_category || {}).sort((a,b) => b[1]-a[1]);
  const maxCategory = Math.max(1, ...categoryEntries.map(([,v]) => v));

  const openTicket = async ticket => {
    setSelected(ticket); setReplyText(ticket.reply || '');
    try { const fresh = await api(`/tickets/${ticket.id}`); setSelected(fresh); setReplyText(fresh.reply || ''); }
    catch { /* list row is still usable if detail endpoint is unavailable */ }
  };
  const createTicket = async e => {
    e.preventDefault(); if (customerText.trim().length < 3) return;
    setSubmitting(true); setError('');
    try {
      const result = await api('/tickets', { method: 'POST', body: JSON.stringify({ content: customerText.trim() }) });
      setCustomerResult(result); setCustomerText(''); await loadData(true); if (showNewTicket) { setShowNewTicket(false); setToast(`Ticket #${result.id} submitted successfully`); }
    } catch (e) { setError(e.message || 'Ticket could not be submitted.'); }
    finally { setSubmitting(false); }
  };
  const saveTicket = async (fields, message) => {
    if (!selected) return;
    setSaving(true);
    try {
      const updated = await api(`/tickets/${selected.id}`, { method: 'PATCH', body: JSON.stringify(fields) });
      setSelected(updated || { ...selected, ...fields });
      setTickets(old => old.map(t => t.id === selected.id ? { ...t, ...(updated || fields) } : t));
      setReplyText((updated || fields).reply ?? replyText);
      await loadData(true); setToast(message); 
    } catch (e) { setToast(`Could not save: ${e.message}`); }
    finally { setSaving(false); }
  };

  const go = p => { setPage(p); setMobileNav(false); setSelected(null); setError(''); };
  const navItems = [
    { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
    { id: 'tickets', label: 'All tickets', icon: Ticket, count: tickets.length },
    { id: 'escalations', label: 'Escalations', icon: ShieldCheck, count: escalated.length },
  ];

  return <div className="app-shell">
    <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
      <div className="brand"><span className="brand-mark"><Sparkles size={21}/></span><span>resolve<span className="brand-light">ai</span><small>SUPPORT WORKSPACE</small></span><button className="mobile-close icon-button" onClick={() => setMobileNav(false)} aria-label="Close menu"><X size={18}/></button></div>
      <div className="workspace-switch"><span className="workspace-avatar">R</span><span className="workspace-copy"><strong>ResolveAI Support</strong><small>Workspace</small></span><ChevronDown size={16}/></div>
      <div className="nav-label">WORKSPACE</div>
      <nav className="nav-list">{navItems.map(item => <button key={item.id} className={`nav-item ${page === item.id ? 'active' : ''}`} onClick={() => go(item.id)}><item.icon size={18}/><span>{item.label}</span>{item.count !== undefined && <span className={`nav-count ${item.id === 'escalations' && item.count ? 'count-alert' : ''}`}>{item.count}</span>}</button>)}</nav>
      <div className="nav-label nav-label-spaced">TOOLS</div>
      <nav className="nav-list"><button className={`nav-item ${page === 'customer' ? 'active' : ''}`} onClick={() => go('customer')}><MessageSquareText size={18}/><span>Customer portal</span></button><button className={`nav-item ${page === 'knowledge' ? 'active' : ''}`} onClick={() => go('knowledge')}><FileText size={18}/><span>Knowledge base</span><span className="soon-tag">API</span></button></nav>
      <div className="sidebar-bottom"><div className="help-card"><span className="help-icon"><LifeBuoy size={18}/></span><strong>Need a hand?</strong><p>Keep your support workflow running smoothly.</p><button onClick={() => setToast('Connect your support documentation in the project README.')}>View setup guide <ChevronRight size={14}/></button></div><div className="profile"><div className="profile-avatar">
    {(admin.email || 'AD').slice(0, 2).toUpperCase()}
  </div>

  <div className="profile-text">
    <strong>{admin.name || 'Administrator'}</strong>
    <small>{admin.email}</small>
  </div>

  <button
    className="icon-button"
    title="Sign out"
    onClick={onLogout}
  >
    <LogOut size={18}/>
  </button>
</div> </div>
    </aside>
    {mobileNav && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}

    <main className="main-area">
      <header className="topbar"><div className="topbar-left"><button className="icon-button mobile-menu" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={20}/></button><div className="breadcrumb">Workspace <ChevronRight size={14}/> <strong>{page === 'dashboard' ? 'Overview' : page === 'tickets' ? 'All tickets' : page === 'escalations' ? 'Escalations' : page === 'customer' ? 'Customer portal' : 'Knowledge base'}</strong></div></div><div className="topbar-actions"><div className="api-status"><span className={`api-pulse ${error ? 'offline' : loading ? 'checking' : 'online'}`}/>{loading ? 'Loading demo…' : 'Demo workspace'}</div><button className="icon-button" title="Refresh data" onClick={() => loadData(true)} disabled={refreshing}>{refreshing ? <LoaderCircle className="spin" size={18}/> : <RefreshCw size={18}/>}</button><div className="top-avatar">AD</div></div></header>
      <div className="page-content">
        {error && <div className="error-banner"><CircleAlert size={18}/><div><strong>Could not load demo data</strong><span>{error}</span></div><button className="icon-button" onClick={() => loadData()}><RefreshCw size={17}/></button></div>}
        {page === 'dashboard' && <>
          <div className="page-heading"><div><div className="eyebrow"><span className="eyebrow-dot"/>SUPPORT OPERATIONS</div><h1>Good morning, Admin <span className="wave">✦</span></h1><p>Here's what's happening with your customer support today.</p></div><div className="heading-actions"><button className="button button-secondary" onClick={() => loadData(true)}><RefreshCw size={16}/> Refresh</button><button className="button button-primary" onClick={() => {setCustomerResult(null);setShowNewTicket(true);}}><Plus size={17}/> New ticket</button></div></div>
          <div className="stats-grid"><StatCard title="Total tickets" value={stats?.total ?? tickets.length} note="Tickets in workspace" icon={Inbox} color="violet"/><StatCard title="AI resolved" value={stats?.ai_resolved ?? 0} note="Handled automatically" icon={Bot} color="blue"/><StatCard title="Needs attention" value={stats?.by_status?.escalated ?? escalated.length} note="Escalated to a human" icon={CircleAlert} color="orange"/><StatCard title="Resolution rate" value={`${stats?.resolution_rate ?? 0}%`} note="Tickets marked resolved" icon={Activity} color="green"/></div>
          <div className="dashboard-grid"><section className="panel ticket-panel"><div className="panel-header"><div><h2>Recent tickets</h2><p>Latest customer conversations</p></div><button className="text-button" onClick={() => go('tickets')}>View all <ChevronRight size={15}/></button></div><TicketTable tickets={tickets.slice(0,6)} onOpen={openTicket} loading={loading}/></section>
            <section className="panel category-panel"><div className="panel-header"><div><h2>Ticket categories</h2><p>Distribution by topic</p></div><span className="panel-icon"><Activity size={17}/></span></div>{categoryEntries.length ? <div className="category-list">{categoryEntries.map(([name,value],i) => <div className="category-row" key={name}><div className="category-meta"><span className={`category-dot dot-${i%5}`}/><span>{categoryLabel(name)}</span><strong>{value}</strong></div><div className="bar-track"><div className={`bar-fill fill-${i%5}`} style={{width:`${value/maxCategory*100}%`}}/></div></div>)}</div> : <EmptyState icon={Activity} title="No category data yet" text="Categories will appear after tickets are processed."/>}<div className="category-footer"><span>Average classifier confidence</span><strong>{stats?.avg_confidence == null ? '—' : `${Math.round(stats.avg_confidence*100)}%`}</strong></div></section></div>
            <section className="panel attention-panel"><div className="panel-header"><div className="attention-title"><span className="attention-icon"><ShieldCheck size={18}/></span><div><h2>Needs human attention</h2><p>Tickets flagged for support staff</p></div></div><button className="text-button" onClick={() => go('escalations')}>Review queue <ChevronRight size={15}/></button></div>{escalated.length ? <TicketTable tickets={escalated.slice(0,3)} onOpen={openTicket} compact/> : <div className="clear-queue"><span><CheckCheck size={19}/></span><div><strong>You're all caught up</strong><p>No escalated tickets are waiting in the current ticket list.</p></div></div>}</section>
          </>}

        {(page === 'tickets' || page === 'escalations') && <><div className="page-heading"><div><div className="eyebrow"><span className="eyebrow-dot"/>{page === 'escalations' ? 'HUMAN REVIEW QUEUE' : 'INBOX MANAGEMENT'}</div><h1>{page === 'escalations' ? 'Escalations' : 'All tickets'}</h1><p>{page === 'escalations' ? 'Review complex or sensitive cases that need a human.' : 'Search, filter, and manage incoming customer requests.'}</p></div><button className="button button-primary" onClick={() => {setCustomerResult(null);setShowNewTicket(true);}}><Plus size={17}/> New ticket</button></div><section className="panel full-table-panel"><div className="filters-row"><div className="search-field"><Search size={17}/><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search tickets, keywords, categories…"/></div><div className="filter-select"><Filter size={16}/><select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}><option value="all">All statuses</option><option value="pending">Pending</option><option value="resolved">Resolved</option><option value="escalated">Escalated</option></select></div><div className="filter-select"><select value={categoryFilter} onChange={e => setCategoryFilter(e.target.value)}><option value="all">All categories</option>{[...new Set(tickets.map(t => t.category).filter(Boolean))].sort().map(c => <option key={c} value={c}>{categoryLabel(c)}</option>)}</select></div></div><div className="table-caption"><span><strong>{(page === 'escalations' ? filteredTickets.filter(t=>t.status==='escalated') : filteredTickets).length}</strong> tickets</span><button className="small-refresh" onClick={() => loadData(true)}><RefreshCw size={14}/> Refresh</button></div><TicketTable tickets={page === 'escalations' ? filteredTickets.filter(t=>t.status==='escalated') : filteredTickets} onOpen={openTicket} loading={loading}/></section></>}

        {page === 'customer' && <><div className="customer-hero"><div className="customer-orb"><Headphones size={28}/></div><div className="eyebrow centered">WE'RE HERE TO HELP</div><h1>How can we help you?</h1><p>Tell us what's going on. Submit a request and preview how the support workflow looks.</p></div><div className="customer-form-wrap"><form className="panel customer-form" onSubmit={createTicket}><label htmlFor="ticket-content">Describe your issue</label><textarea id="ticket-content" rows="5" maxLength={2000} minLength={3} required value={customerText} onChange={e=>setCustomerText(e.target.value)} placeholder="For example: I need help finding the invoice for my recent order…"/><div className="form-hint"><span>Be as specific as you can.</span><span>{customerText.length}/2000</span></div><button className="button button-primary submit-ticket" disabled={submitting || customerText.trim().length<3}>{submitting ? <LoaderCircle className="spin" size={17}/> : <Send size={16}/>} {submitting ? 'Submitting ticket…' : 'Submit support ticket'}</button></form>{customerResult && <div className="result-card"><span className="result-check"><Check size={20}/></span><div><h3>Ticket submitted successfully</h3><p>Your ticket <strong>#{customerResult.id}</strong> has been processed.</p>{customerResult.status && <StatusBadge status={customerResult.status} />}{customerResult.reply && <div className="ai-reply"><span><Bot size={15}/> AI response</span><p>{customerResult.reply}</p></div>}{customerResult.status==='escalated' && <p className="escalation-note">Your request needs additional attention and has been flagged for a human support agent.</p>}</div></div>}<div className="customer-note"><ShieldCheck size={16}/> Sensitive or complex issues may be routed to a human support agent.</div></div></>}

        {page === 'knowledge' && <><div className="page-heading"><div><div className="eyebrow"><span className="eyebrow-dot"/>AI RESOURCES</div><h1>Knowledge base</h1><p>Preview the knowledge-base section of the support workspace.</p></div></div><div className="panel knowledge-card"><span className="knowledge-icon"><FileText size={23}/></span><h2>Knowledge base preview</h2><p>This is a frontend-only placeholder for the knowledge resources section. Your teammate can connect it to the actual knowledge retrieval system later.</p><div className="knowledge-steps"><div><CheckCircleIcon/><span><strong>Source configured</strong><small>Support articles and answers</small></span></div><div><CheckCircleIcon/><span><strong>Search method</strong><small>Search and retrieve relevant help content</small></span></div><div><CircleAlert size={17}/><span><strong>Recommended improvement</strong><small>Backend connection will be added separately.</small></span></div></div><p className="muted-note">Demo content only — no backend or database is connected in this frontend version.</p></div></>}
      </div>
      <footer className="footer"><span><span className="footer-dot"/> ResolveAI Support Workspace</span><span>Frontend demo <span className="footer-sep">·</span> Built for better support</span></footer>
    </main>

    {selected && <div className="drawer-backdrop" onMouseDown={e => {if(e.target===e.currentTarget)setSelected(null);}}><aside className="ticket-drawer"><div className="drawer-header"><div><div className="eyebrow">TICKET #{selected.id}</div><h2>Ticket details</h2></div><button className="icon-button" onClick={() => setSelected(null)} aria-label="Close ticket"><X size={19}/></button></div><div className="drawer-content"><div className="drawer-status-row"><StatusBadge status={selected.status}/><span className="ticket-date"><Clock3 size={14}/>{shortDate(selected.created_at || selected.createdAt)}</span></div><div className="detail-section"><div className="section-kicker">CUSTOMER MESSAGE</div><div className="customer-message">{selected.content || 'No ticket content available.'}</div></div><div className="detail-grid"><div><span>Category</span><strong>{categoryLabel(selected.category)}</strong></div><div><span>Classifier confidence</span><strong>{selected.confidence == null ? '—' : `${Math.round(Number(selected.confidence)*100)}%`}</strong></div><div><span>Handled by</span><strong>{selected.handled_by === 'ai' ? 'AI assistant' : selected.handled_by === 'human' ? 'Human agent' : 'Unassigned'}</strong></div><div><span>Ticket ID</span><strong>#{selected.id}</strong></div></div>{selected.reason && <div className="reason-box"><CircleAlert size={16}/><div><strong>Escalation / processing note</strong><p>{selected.reason}</p></div></div>}<div className="detail-section"><div className="section-kicker">AI RESPONSE / HUMAN REPLY</div><textarea className="reply-editor" rows="5" value={replyText} onChange={e=>setReplyText(e.target.value)} placeholder="Write a reply to the customer…"/><div className="reply-actions"><button className="button button-secondary" disabled={saving} onClick={() => saveTicket({reply:replyText}, 'Reply saved')}>Save reply</button><button className="button button-primary" disabled={saving || !replyText.trim()} onClick={() => saveTicket({reply:replyText,status:'resolved'}, 'Reply saved and ticket resolved')}><Send size={15}/> Send & resolve</button></div></div><div className="detail-section"><div className="section-kicker">UPDATE STATUS</div><div className="status-actions"><button className={`status-action ${selected.status==='pending'?'chosen':''}`} disabled={saving} onClick={() => saveTicket({status:'pending'},'Ticket marked pending')}><Clock3 size={16}/> Pending</button><button className={`status-action ${selected.status==='resolved'?'chosen':''}`} disabled={saving} onClick={() => saveTicket({status:'resolved'},'Ticket resolved')}><CheckCheck size={16}/> Resolved</button><button className={`status-action ${selected.status==='escalated'?'chosen':''}`} disabled={saving} onClick={() => saveTicket({status:'escalated'},'Ticket escalated')}><ShieldCheck size={16}/> Escalated</button></div></div></div></aside></div>}

    {showNewTicket && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowNewTicket(false);}}><section className="modal"><div className="modal-heading"><div><span className="modal-icon"><Plus size={19}/></span><h2>Create a ticket</h2><p>Create a sample ticket in this frontend demo.</p></div><button className="icon-button" onClick={()=>setShowNewTicket(false)}><X size={19}/></button></div><form onSubmit={async e=>{await createTicket(e);}}><label htmlFor="new-ticket">Customer issue</label><textarea id="new-ticket" rows="5" maxLength={2000} required minLength={3} value={customerText} onChange={e=>setCustomerText(e.target.value)} placeholder="Describe the customer's issue…"/><div className="modal-actions"><button type="button" className="button button-secondary" onClick={()=>setShowNewTicket(false)}>Cancel</button><button className="button button-primary" disabled={submitting || customerText.trim().length<3}>{submitting?<LoaderCircle className="spin" size={16}/>:<Send size={16}/>} Submit ticket</button></div></form></section></div>}
    {toast && <div className="toast"><CheckCircleIcon/>{toast}<button className="icon-button" onClick={()=>setToast('')}><X size={15}/></button></div>}
  </div>;
}
function CheckCircleIcon(){return <span className="check-circle-small"><Check size={12}/></span>}

function TicketTable({ tickets, onOpen, loading, compact = false }) {
  if (loading && !tickets.length) return <div className="table-loading"><LoaderCircle className="spin" size={20}/> Loading tickets…</div>;
  if (!tickets.length) return <EmptyState icon={Inbox} title="No tickets to show" text="New customer tickets will appear here once submitted."/>;
  return <div className="table-wrap"><table className="ticket-table"><thead><tr><th>Ticket</th><th>Category</th><th>Status</th>{!compact && <th>Confidence</th>}<th>Created</th><th></th></tr></thead><tbody>{tickets.map(t=><tr key={t.id} onClick={()=>onOpen(t)} tabIndex={0} onKeyDown={e=>{if(e.key==='Enter')onOpen(t);}}><td><div className="ticket-cell"><span className={`ticket-avatar avatar-${String(t.category||'').length%5}`}>{t.category==='complaint'?<CircleAlert size={16}/>:t.category==='billing'?<FileText size={16}/>:t.category==='technical'?<Zap size={16}/>:<MessageSquareText size={16}/>}</span><span className="ticket-cell-copy"><strong>#{t.id} <span className="ticket-subject">{(t.content || 'Untitled ticket').replace(/\s+/g,' ').slice(0, compact ? 45 : 58)}{(t.content||'').length>(compact?45:58)?'…':''}</span></strong><small>{t.handled_by==='ai'?'AI assistant':t.handled_by==='human'?'Human agent':'Awaiting assignment'}</small></span></div></td><td><span className="category-pill">{categoryLabel(t.category)}</span></td><td><StatusBadge status={t.status}/></td>{!compact && <td><span className={`confidence ${Number(t.confidence)<0.6?'confidence-low':''}`}>{t.confidence == null ? '—' : `${Math.round(Number(t.confidence)*100)}%`}</span></td>}<td><span className="date-cell">{shortDate(t.created_at || t.createdAt)}</span></td><td><button className="row-open" title="Open ticket" onClick={e=>{e.stopPropagation();onOpen(t);}}><ChevronRight size={17}/></button></td></tr>)}</tbody></table></div>;
}
export default function App() {
  const [admin, setAdmin] = React.useState(() => {
    try {
      return JSON.parse(
        sessionStorage.getItem('resolveai-admin')
      );
    } catch {
      return null;
    }
  });

  const handleLogin = (data) => {
    sessionStorage.setItem(
      'resolveai-admin',
      JSON.stringify(data)
    );

    setAdmin(data);
  };

  const handleLogout = () => {
    sessionStorage.removeItem('resolveai-admin');
    setAdmin(null);
  };

  if (!admin?.access_token) {
    return <Login onLogin={handleLogin} />;
  }

  return (
    <DashboardApp
      admin={admin.admin || {}}
      onLogout={handleLogout}
    />
  );
}