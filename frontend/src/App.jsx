import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ArrowDownLeft, ArrowLeftRight, ArrowRight, ArrowUpRight, Bell, BookOpen,
  CalendarDays, ChartColumnIncreasing, Check, CheckCheck, ChevronDown,
  CircleHelp, Coffee, Download, FileSpreadsheet, FileText, GraduationCap,
  Home, KeyRound, LogOut, Mail, Menu, MoreHorizontal, Pencil, Plus, Search, Send, Settings,
  ShoppingBag, Sparkles, Target, Trash2, TrendingUp, Wallet, WalletCards, X,
} from 'lucide-react';

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '');
const EXPENSE_CATEGORIES = ['Food', 'Travel', 'Shopping', 'Education', 'Entertainment', 'Miscellaneous'];
const INCOME_CATEGORIES = ['Pocket Money', 'Scholarship', 'Freelance', 'Other'];
const COLORS = ['#6a67ed', '#36b9a0', '#f3a858', '#e97391', '#55a3dc', '#a19aff'];
const localDate = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
};
const monthNow = () => localDate().slice(0, 7);
const dateToday = () => localDate();
const defaultDateForMonth = (month) => month === monthNow() ? dateToday() : `${month}-01`;
const currencySymbol = (currency) => ({ INR: '₹', USD: '$', EUR: '€', GBP: '£' }[currency] || currency);

async function api(path, { token, ...options } = {}) {
  const headers = { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers };
  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((item) => item.msg).join(' ') : data.detail;
    throw new Error(detail || `Request failed (${response.status}).`);
  }
  return data;
}

function money(value, currency = 'INR') {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency, maximumFractionDigits: 0 }).format(Number(value || 0));
}
function monthLabel(month) {
  if (!month) return 'This month';
  const [year, m] = month.split('-').map(Number);
  return new Date(year, m - 1, 1).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
}
function transactionDate(value) {
  return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}

function AuthPage({ onAuthenticated, notify }) {
  const [mode, setMode] = useState('register');
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const update = (key) => (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const payload = mode === 'register'
        ? await api('/auth/register', { method: 'POST', body: JSON.stringify(form) })
        : await api('/auth/login', { method: 'POST', body: JSON.stringify({ email: form.email, password: form.password }) });
      onAuthenticated(payload);
    } catch (error) {
      notify(error.message, 'error');
    } finally { setBusy(false); }
  }

  return (
    <main className="auth-layout">
      <section className="auth-story">
        <div className="auth-brand"><span className="brand-mark"><WalletCards size={21} /></span><span>budgetbuddy</span></div>
        <div className="story-copy">
          <div className="eyebrow"><Sparkles size={14} /> A little more clarity, every day</div>
          <h1>Your money.<br /><em>Your plans.</em><br />Your kind of progress.</h1>
          <p>A friendly place to keep your student budget on track, one small decision at a time.</p>
        </div>
        <div className="hero-card" aria-label="Illustration of monthly spending progress">
          <div className="hero-card-top"><span>MONTHLY OVERVIEW</span><span className="hero-card-dots">•••</span></div>
          <div className="hero-card-value">₹18,420 <span>spent this month</span></div>
          <div className="hero-sparkline"><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /></div>
          <div className="hero-card-footer"><span>Looking good</span><span><ArrowUpRight size={14} /> 12% under budget</span></div>
        </div>
        <div className="auth-orbit orbit-one" /><div className="auth-orbit orbit-two" />
        <div className="auth-footnote">A calmer relationship with money starts here.</div>
      </section>
      <section className="auth-panel">
        <div className="auth-panel-top"><span>Already have an account?</span><button className="text-button" onClick={() => setMode(mode === 'register' ? 'login' : 'register')}>{mode === 'register' ? 'Sign in' : 'Create account'}</button></div>
        <form className="auth-form" onSubmit={submit}>
          <div className="auth-form-kicker">WELCOME TO BUDGETBUDDY</div>
          <h2>{mode === 'register' ? 'Make room for your plans.' : 'Good to see you again.'}</h2>
          <p className="muted">{mode === 'register' ? 'Set up your free account and start with a clearer picture.' : 'Sign in to pick up where you left off.'}</p>
          {mode === 'register' && <label className="field-label">Your name<input required minLength="2" autoComplete="name" placeholder="e.g. Alex Morgan" value={form.full_name} onChange={update('full_name')} /></label>}
          <label className="field-label">Email address<input required type="email" autoComplete="email" placeholder="you@university.edu" value={form.email} onChange={update('email')} /></label>
          <label className="field-label">Password<div className="password-input"><input required minLength={mode === 'register' ? 8 : 1} type={showPassword ? 'text' : 'password'} autoComplete={mode === 'register' ? 'new-password' : 'current-password'} placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'} value={form.password} onChange={update('password')} /><button type="button" onClick={() => setShowPassword((show) => !show)}>{showPassword ? 'Hide' : 'Show'}</button></div></label>
          <button className="button button-primary auth-submit" disabled={busy}>{busy ? 'One moment…' : mode === 'register' ? 'Create my account' : 'Sign in'} <ArrowRight size={17} /></button>
          <div className="auth-note"><span className="note-check"><Check size={13} /></span> Your financial data stays private to your account.</div>
        </form>
        <div className="auth-panel-bottom">Built for real student life <span>·</span> Take it one step at a time</div>
      </section>
    </main>
  );
}

function App() {
  const [token, setToken] = useState(() => localStorage.getItem('budgetbuddy_token'));
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState({ currency: 'INR', monthly_income: null });
  const [page, setPage] = useState('dashboard');
  const [month, setMonth] = useState(monthNow());
  const [summary, setSummary] = useState(null);
  const [expenses, setExpenses] = useState([]);
  const [incomes, setIncomes] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [goals, setGoals] = useState([]);
  const [notifications, setNotifications] = useState({ items: [], unread_count: 0 });
  const [reports, setReports] = useState([]);
  const [modal, setModal] = useState(null);
  const [toast, setToast] = useState(null);
  const [busy, setBusy] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const [notificationOpen, setNotificationOpen] = useState(false);

  const notify = useCallback((message, type = 'success') => {
    setToast({ message, type });
    window.clearTimeout(window.__bbToastTimer);
    window.__bbToastTimer = window.setTimeout(() => setToast(null), 3600);
  }, []);

  const signOut = useCallback(() => {
    localStorage.removeItem('budgetbuddy_token');
    setToken(null); setUser(null); setSummary(null); setExpenses([]); setIncomes([]);
    setAnalytics(null); setGoals([]); setNotifications({ items: [], unread_count: 0 }); setReports([]);
    setPage('dashboard'); setModal(null);
  }, []);

  const refreshData = useCallback(async (authToken = token, activeMonth = month) => {
    if (!authToken) return;
    setBusy(true);
    try {
      const [me, overview, expenseRows, incomeRows, analyticsData, goalRows, notificationData, reportRows] = await Promise.all([
        api('/auth/me', { token: authToken }),
        api(`/summary?month=${activeMonth}`, { token: authToken }),
        api(`/expenses?month=${activeMonth}`, { token: authToken }),
        api(`/incomes?month=${activeMonth}`, { token: authToken }),
        api(`/analytics?months=6&end_month=${activeMonth}`, { token: authToken }),
        api('/goals', { token: authToken }),
        api('/notifications', { token: authToken }),
        api('/reports', { token: authToken }),
      ]);
      setUser(me.user); setProfile(me.profile || { currency: 'INR' });
      setSummary(overview); setExpenses(expenseRows); setIncomes(incomeRows);
      setAnalytics(analyticsData); setGoals(goalRows); setNotifications(notificationData); setReports(reportRows);
    } catch (error) {
      if (/sign in|session|account is no longer/i.test(error.message)) signOut();
      else notify(error.message, 'error');
    } finally { setBusy(false); }
  }, [token, month, notify, signOut]);

  useEffect(() => { if (token) refreshData(token, month); }, [token, month, refreshData]);

  function handleAuthenticated(result) {
    localStorage.setItem('budgetbuddy_token', result.access_token);
    setToken(result.access_token); setUser(result.user); setPage('dashboard');
  }

  const currency = profile.currency || 'INR';
  const allTransactions = useMemo(() => [
    ...expenses.map((item) => ({ ...item, kind: 'expense', label: item.description })),
    ...incomes.map((item) => ({ ...item, kind: 'income', label: item.source })),
  ].sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id), [expenses, incomes]);

  async function saveTransaction(payload, kind, record) {
    const plural = kind === 'income' ? 'incomes' : 'expenses';
    const path = `/${plural}${record ? `/${record.id}` : ''}`;
    await api(path, { token, method: record ? 'PUT' : 'POST', body: JSON.stringify(payload) });
    setModal(null); notify(record ? 'Transaction updated.' : 'Transaction added.');
    await refreshData(token, month);
  }

  async function deleteTransaction(record) {
    if (!window.confirm(`Delete this ${record.kind}? This cannot be undone.`)) return;
    try {
      await api(`/${record.kind === 'income' ? 'incomes' : 'expenses'}/${record.id}`, { token, method: 'DELETE' });
      notify('Transaction deleted.'); await refreshData(token, month);
    } catch (error) { notify(error.message, 'error'); }
  }

  async function saveBudget(payload) {
    await api('/budgets', { token, method: 'POST', body: JSON.stringify(payload) });
    setModal(null); notify('Your budget is saved.');
    if (payload.month !== month) setMonth(payload.month);
    else await refreshData(token, payload.month);
  }

  async function deleteBudget(id) {
    if (!window.confirm('Remove this category budget?')) return;
    try { await api(`/budgets/${id}`, { token, method: 'DELETE' }); notify('Budget removed.'); await refreshData(token, month); }
    catch (error) { notify(error.message, 'error'); }
  }

  async function saveProfile(payload) {
    try {
      const saved = await api('/profile', { token, method: 'PUT', body: JSON.stringify(payload) });
      setProfile(saved); notify('Your preferences have been saved.'); setPage('dashboard');
    } catch (error) { notify(error.message, 'error'); }
  }

  async function changePassword(payload) {
    await api('/auth/change-password', { token, method: 'POST', body: JSON.stringify(payload) });
    notify('Password changed. A security email is being sent.');
  }

  async function sendTestEmail() {
    await api('/auth/test-email', { token, method: 'POST' });
    notify(`Test email sent to ${user?.email}.`);
  }

  async function saveGoal(payload, goal) {
    await api(`/goals${goal ? `/${goal.id}` : ''}`, {
      token, method: goal ? 'PUT' : 'POST', body: JSON.stringify(payload),
    });
    setModal(null); notify(goal ? 'Savings goal updated.' : 'Savings goal created.');
    await refreshData(token, month);
  }

  async function contributeToGoal(goal, amount) {
    await api(`/goals/${goal.id}/contributions`, {
      token, method: 'POST', body: JSON.stringify({ amount: Number(amount) }),
    });
    setModal(null); notify('Goal progress updated.'); await refreshData(token, month);
  }

  async function deleteGoal(goal) {
    if (!window.confirm(`Remove “${goal.name}” from your goals?`)) return;
    try {
      await api(`/goals/${goal.id}`, { token, method: 'DELETE' });
      notify('Savings goal removed.'); await refreshData(token, month);
    } catch (error) { notify(error.message, 'error'); }
  }

  async function markNotificationRead(item) {
    try {
      await api(`/notifications/${item.id}/read`, { token, method: 'PATCH' });
      const updated = await api('/notifications', { token });
      setNotifications(updated);
    } catch (error) { notify(error.message, 'error'); }
  }

  async function markAllNotificationsRead() {
    try {
      await api('/notifications/read-all', { token, method: 'POST' });
      setNotifications(await api('/notifications', { token }));
    } catch (error) { notify(error.message, 'error'); }
  }

  async function downloadReport(format) {
    try {
      const response = await fetch(`${API_URL}/reports/generate`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ month, format }),
      });
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || 'Could not generate this report.');
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url; anchor.download = `budgetbuddy-report-${month}.${format}`;
      document.body.appendChild(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(url);
      notify(`${format.toUpperCase()} report downloaded.`);
      setReports(await api('/reports', { token }));
      setNotifications(await api('/notifications', { token }));
    } catch (error) { notify(error.message, 'error'); }
  }

  if (!token) return <><AuthPage onAuthenticated={handleAuthenticated} notify={notify} />{toast && <Toast toast={toast} onClose={() => setToast(null)} />}</>;

  const nav = [
    { id: 'dashboard', label: 'Overview', icon: Home },
    { id: 'transactions', label: 'Transactions', icon: ArrowLeftRight },
    { id: 'budgets', label: 'My budgets', icon: WalletCards },
    { id: 'goals', label: 'Savings goals', icon: Target },
    { id: 'analytics', label: 'Insights & reports', icon: ChartColumnIncreasing },
  ];

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? 'sidebar-open' : ''}`}>
        <div className="side-brand"><span className="brand-mark"><WalletCards size={20} /></span><span>budgetbuddy</span></div>
        <div className="side-workspace"><div className="workspace-avatar">{(user?.full_name || 'S').slice(0, 1).toUpperCase()}</div><div><strong>{user?.full_name || 'Student'}</strong><small>Student account</small></div><ChevronDown size={15} /></div>
        <div className="nav-label">MENU</div>
        <nav className="side-nav">{nav.map(({ id, label, icon: Icon }) => <button key={id} className={`nav-item ${page === id ? 'active' : ''}`} onClick={() => { setPage(id); setMobileNav(false); }}><Icon size={18} /><span>{label}</span>{id === 'transactions' && <small className="nav-count">{allTransactions.length}</small>}</button>)}</nav>
        <div className="side-tip"><span className="tip-icon"><Sparkles size={16} /></span><strong>Small steps count</strong><p>A quick check-in today can make the rest of the month feel easier.</p><button onClick={() => setPage('budgets')}>Review my budgets <ArrowRight size={14} /></button><div className="tip-decoration" /></div>
        <div className="sidebar-bottom"><button className={`nav-item ${page === 'settings' ? 'active' : ''}`} onClick={() => { setPage('settings'); setMobileNav(false); }}><Settings size={18} /><span>Settings</span></button><button className="nav-item logout-item" onClick={signOut}><LogOut size={18} /><span>Sign out</span></button><div className="sidebar-version">BudgetBuddy <span>·</span> Milestones 1–4</div></div>
      </aside>
      {mobileNav && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)} />}
      <main className="main-area">
        <header className="topbar"><button className="mobile-menu" aria-label="Open navigation" onClick={() => setMobileNav(true)}><Menu size={20} /></button><div className="breadcrumb">Your money <span>/</span> <strong>{nav.find((item) => item.id === page)?.label || 'Settings'}</strong></div><div className="topbar-right"><div className="month-picker"><span>{monthLabel(month)}</span><input aria-label="Choose month" type="month" value={month} onChange={(event) => setMonth(event.target.value)} /><ChevronDown size={14} /></div><div className="notification-wrap"><button className="icon-button notification-button" aria-label="Open notifications" aria-expanded={notificationOpen} onClick={() => setNotificationOpen((open) => !open)}><Bell size={18} />{notifications.unread_count > 0 && <i />}</button>{notificationOpen && <NotificationPopover notifications={notifications} onRead={markNotificationRead} onReadAll={markAllNotificationsRead} />}</div><button className="top-avatar" title={user?.full_name}>{(user?.full_name || 'S').slice(0, 1).toUpperCase()}</button></div></header>
        <div className="page-wrap">
          {busy && !summary ? <div className="loading-state"><span className="spinner" />Getting your numbers ready…</div> : null}
          {page === 'dashboard' && <Dashboard user={user} summary={summary} analytics={analytics} goals={goals} transactions={allTransactions} currency={currency} month={month} busy={busy} onAdd={(kind = 'expense') => setModal({ type: 'transaction', kind })} onPage={setPage} />}
          {page === 'transactions' && <TransactionsPage transactions={allTransactions} currency={currency} busy={busy} onAdd={(kind) => setModal({ type: 'transaction', kind })} onEdit={(record) => setModal({ type: 'transaction', kind: record.kind, record })} onDelete={deleteTransaction} />}
          {page === 'budgets' && <BudgetsPage summary={summary} currency={currency} month={month} onAdd={() => setModal({ type: 'budget' })} onDelete={deleteBudget} />}
          {page === 'goals' && <GoalsPage goals={goals} currency={currency} onAdd={() => setModal({ type: 'goal' })} onEdit={(goal) => setModal({ type: 'goal', goal })} onContribute={(goal) => setModal({ type: 'contribution', goal })} onDelete={deleteGoal} />}
          {page === 'analytics' && <InsightsPage analytics={analytics} goals={goals} reports={reports} currency={currency} month={month} onDownload={downloadReport} />}
          {page === 'settings' && <SettingsPage user={user} profile={profile} onSave={saveProfile} onChangePassword={changePassword} onTestEmail={sendTestEmail} onLogout={signOut} />}
        </div>
      </main>
      {modal?.type === 'transaction' && <TransactionModal kind={modal.kind} record={modal.record} month={month} currency={currency} onClose={() => setModal(null)} onSave={saveTransaction} />}
      {modal?.type === 'budget' && <BudgetModal month={month} currency={currency} onClose={() => setModal(null)} onSave={saveBudget} />}
      {modal?.type === 'goal' && <GoalModal goal={modal.goal} currency={currency} onClose={() => setModal(null)} onSave={saveGoal} />}
      {modal?.type === 'contribution' && <ContributionModal goal={modal.goal} currency={currency} onClose={() => setModal(null)} onSave={contributeToGoal} />}
      {toast && <Toast toast={toast} onClose={() => setToast(null)} />}
    </div>
  );
}

function Dashboard({ user, summary, analytics, goals, transactions, currency, month, busy, onAdd, onPage }) {
  const firstName = user?.full_name?.split(' ')[0] || 'there';
  const budgetUsed = summary?.budget > 0 ? Math.min(Number(summary.expenses) / Number(summary.budget) * 100, 100) : 0;
  const categories = summary?.category_totals || [];
  const budgets = summary?.budgets || [];
  const recent = transactions.slice(0, 5);
  const cards = [
    { title: 'Money in', value: summary?.income, icon: ArrowDownLeft, tone: 'mint', hint: 'Income this month', trend: 'Inflow' },
    { title: 'Money out', value: summary?.expenses, icon: ArrowUpRight, tone: 'rose', hint: 'Expenses this month', trend: 'Outflow' },
    { title: 'Budget remaining', value: summary?.budget ? summary.remaining_budget : 0, icon: Wallet, tone: 'violet', hint: summary?.budget && Number(summary.remaining_budget) < 0 ? 'Over planned category limits' : summary?.budget ? `${Math.max(0, 100 - budgetUsed).toFixed(0)}% of budget remaining` : 'Set your first budget', trend: summary?.budget ? `${budgetUsed.toFixed(0)}% used` : 'Get started' },
    { title: 'Net savings', value: summary?.saved, icon: TrendingUp, tone: 'blue', hint: 'Income minus expenses', trend: Number(summary?.saved || 0) >= 0 ? 'On track' : 'Take a look' },
  ];

  return <>
    <section className="welcome-row"><div><div className="eyebrow welcome-eyebrow"><span className="eyebrow-dot" /> YOUR MONTH AT A GLANCE</div><h1>Hey, {firstName} <span className="wave">✳</span></h1><p>Here’s how things are looking for <strong>{monthLabel(month)}.</strong></p></div><div className="welcome-actions"><button className="button button-quiet" onClick={() => onPage('transactions')}><ArrowLeftRight size={16} /> View activity</button><button className="button button-primary" onClick={() => onAdd('expense')}><Plus size={18} /> Add a transaction</button></div></section>
    <section className="stat-grid">{cards.map(({ title, value, icon: Icon, tone, hint, trend }) => <article className="stat-card" key={title}><div className="stat-card-top"><span>{title}</span><span className={`stat-icon ${tone}`}><Icon size={18} /></span></div><strong className="stat-value">{money(value, currency)}</strong><div className="stat-foot"><span>{hint}</span><span className={`stat-chip ${tone}`}>{trend}</span></div></article>)}</section>
    <section className="overview-grid">
      <article className="panel spending-panel"><div className="panel-heading"><div><h2>Where it’s going</h2><p>Your spending, by category</p></div><button className="more-button" title="See all transactions" onClick={() => onPage('transactions')}><MoreHorizontal size={20} /></button></div>
        {categories.length ? <div className="category-chart">{categories.map((item, index) => { const total = Number(summary?.expenses || 0); const percent = total ? Number(item.amount) / total * 100 : 0; return <div className="category-line" key={item.category}><div className="category-line-head"><span className="category-name"><i style={{ background: COLORS[index % COLORS.length] }} />{item.category}</span><strong>{money(item.amount, currency)}</strong></div><div className="track"><span style={{ width: `${percent}%`, background: COLORS[index % COLORS.length] }} /></div></div>; })}</div> : <EmptyState icon={ShoppingBag} title="No spending to show yet" message="Add your first expense and your category view will appear here." action="Add expense" onClick={() => onAdd('expense')} />}
        {categories.length > 0 && <div className="chart-footnote"><span className="footnote-dot" /> {money(summary?.expenses, currency)} spent across {categories.length} {categories.length === 1 ? 'category' : 'categories'}</div>}
      </article>
      <article className="panel budget-panel"><div className="panel-heading"><div><h2>Budget check-in</h2><p>{summary?.budget ? 'A little progress goes a long way' : 'Give your money a gentle plan'}</p></div><button className="link-button" onClick={() => onPage('budgets')}>See all <ArrowRight size={14} /></button></div>
        {summary?.budget ? <><div className="budget-total"><div><strong className={Number(summary.remaining_budget) < 0 ? 'negative' : ''}>{money(summary.remaining_budget, currency)}</strong><span>{Number(summary.remaining_budget) < 0 ? 'over planned limits' : 'left to spend'}</span></div><span className={`percent-badge ${budgetUsed >= 90 ? 'warning' : ''}`}>{budgetUsed.toFixed(0)}% used</span></div><div className="budget-progress"><span style={{ width: `${budgetUsed}%` }} /></div><div className="budget-caption"><span>{money(summary.expenses, currency)} spent</span><span>{money(summary.budget, currency)} total</span></div><div className="budget-mini-list">{budgets.slice(0, 3).map((item, index) => { const used = Number(categories.find((row) => row.category === item.category)?.amount || 0); const ratio = Math.min(used / Number(item.amount) * 100, 100); const remaining = Number(item.amount) - used; return <div className="budget-mini" key={item.id}><div><span className="mini-color" style={{ background: COLORS[index % COLORS.length] }} />{item.category}<strong className={remaining < 0 ? 'negative' : ''}>{remaining < 0 ? `${money(Math.abs(remaining), currency)} over` : money(remaining, currency)}</strong></div><div className="mini-track"><span style={{ width: `${ratio}%`, background: COLORS[index % COLORS.length] }} /></div></div>; })}</div></> : <EmptyState icon={WalletCards} title="Start with one category" message="Set a monthly limit for the things you spend on most." action="Create a budget" onClick={() => onPage('budgets')} />}
      </article>
    </section>
    <section className="analytics-home-grid">
      <article className="panel trend-panel"><div className="panel-heading"><div><h2>Six-month money trend</h2><p>Compare the money coming in with what you spend</p></div><button className="link-button" onClick={() => onPage('analytics')}>Full insights <ArrowRight size={14} /></button></div><MonthlyTrendChart trends={analytics?.monthly_trends || []} currency={currency} /></article>
      <article className="panel goals-glance"><div className="panel-heading"><div><h2>Savings goals</h2><p>Keep your bigger plans in sight</p></div><button className="more-button" title="View goals" onClick={() => onPage('goals')}><ArrowRight size={17} /></button></div>{goals.length ? <div className="goal-glance-list">{goals.slice(0, 2).map((goal, index) => <div className="goal-glance-item" key={goal.id}><div className="goal-glance-head"><span className="goal-dot" style={{ background: COLORS[(index + 1) % COLORS.length] }} /><strong>{goal.name}</strong><small>{goal.progress_percent}%</small></div><div className="track"><span style={{ width: `${goal.progress_percent}%`, background: COLORS[(index + 1) % COLORS.length] }} /></div><div className="goal-glance-amount"><span>{money(goal.current_amount, currency)} saved</span><span>of {money(goal.target_amount, currency)}</span></div></div>)}<button className="link-button goal-glance-link" onClick={() => onPage('goals')}>View all goals <ArrowRight size={14} /></button></div> : <EmptyState icon={Target} title="Give one of your plans a name" message="A goal helps you see each small saving add up." action="Create a savings goal" onClick={() => onPage('goals')} />}</article>
    </section>
    <section className="panel recent-panel"><div className="panel-heading recent-heading"><div><h2>Recent activity</h2><p>Your latest ins and outs</p></div><button className="link-button" onClick={() => onPage('transactions')}>All transactions <ArrowRight size={14} /></button></div>
      {recent.length ? <TransactionList transactions={recent} currency={currency} compact /> : <EmptyState icon={ArrowLeftRight} title="Your activity will show up here" message="Add income or expenses to see where your month is heading." action="Add your first transaction" onClick={() => onAdd('expense')} />}
    </section>
    {busy && summary && <div className="refresh-indicator"><span className="spinner" />Updating your month…</div>}
  </>;
}

function MonthlyTrendChart({ trends, currency }) {
  const maxValue = Math.max(1, ...trends.flatMap((item) => [Number(item.income), Number(item.expenses)]));
  const plotWidth = 600;
  const baseline = 145;
  const barHeight = 108;
  const groupWidth = trends.length ? plotWidth / trends.length : plotWidth;
  const width = Math.min(18, groupWidth * 0.25);
  return <div className="trend-chart-wrap">
    {trends.length ? <svg className="trend-chart" viewBox="0 0 640 190" role="img" aria-label="Income and expense totals by month for the last six months">
      {[0, 1, 2, 3].map((line) => { const y = 16 + line * 43; return <g key={line}><line x1="26" x2="625" y1={y} y2={y} stroke="#eef0f5" strokeDasharray={line ? '3 4' : '0'} /><text x="4" y={y + 3} fill="#abb0bc" fontSize="7">{line === 0 ? money(maxValue, currency) : line === 1 ? money(maxValue * .66, currency) : line === 2 ? money(maxValue * .33, currency) : '0'}</text></g>; })}
      {trends.map((item, index) => { const center = 33 + index * groupWidth + groupWidth / 2; const incomeHeight = Number(item.income) / maxValue * barHeight; const expenseHeight = Number(item.expenses) / maxValue * barHeight; const [year, monthNumber] = item.month.split('-'); const label = new Date(Number(year), Number(monthNumber) - 1, 1).toLocaleDateString('en-IN', { month: 'short' }); return <g key={item.month}><rect x={center - width - 2} y={baseline - incomeHeight} width={width} height={incomeHeight} rx="4" fill="#807cf0"><title>{`${label}: income ${money(item.income, currency)}`}</title></rect><rect x={center + 2} y={baseline - expenseHeight} width={width} height={expenseHeight} rx="4" fill="#42b99c"><title>{`${label}: spending ${money(item.expenses, currency)}`}</title></rect><text x={center} y="169" textAnchor="middle" fill="#8f96a6" fontSize="9">{label}</text></g>; })}
      <line x1="26" x2="625" y1={baseline} y2={baseline} stroke="#e7e9f0" />
    </svg> : <div className="chart-empty">Add a few transactions and the month-by-month trend will build here.</div>}
    <div className="trend-legend"><span><i className="legend-income" />Money in</span><span><i className="legend-expense" />Money out</span></div>
  </div>;
}

function GoalsPage({ goals, currency, onAdd, onEdit, onContribute, onDelete }) {
  const saved = goals.reduce((sum, goal) => sum + Number(goal.current_amount), 0);
  const target = goals.reduce((sum, goal) => sum + Number(goal.target_amount), 0);
  const completed = goals.filter((goal) => goal.is_completed).length;
  return <>
    <section className="page-title-row"><div><div className="eyebrow welcome-eyebrow"><span className="eyebrow-dot" /> MAKE SPACE FOR A BIGGER PLAN</div><h1>Savings goals</h1><p>Turn “someday” into a number you can work toward.</p></div><button className="button button-primary" onClick={onAdd}><Plus size={17} /> Create a goal</button></section>
    <section className="goal-summary-strip"><div className="goal-summary-intro"><span className="summary-icon goal-summary-icon"><Target size={19} /></span><div><strong>{goals.length} {goals.length === 1 ? 'goal' : 'goals'} in motion</strong><small>{completed} completed so far</small></div></div><div><small>SAVED SO FAR</small><strong>{money(saved, currency)}</strong></div><div><small>COMBINED TARGET</small><strong>{money(target, currency)}</strong></div><div><small>LEFT TO SAVE</small><strong>{money(Math.max(target - saved, 0), currency)}</strong></div></section>
    {goals.length ? <section className="goal-card-grid">{goals.map((goal, index) => <article className={`panel goal-card ${goal.is_completed ? 'goal-complete' : ''}`} key={goal.id}><div className="goal-card-head"><span className="goal-category-icon" style={{ color: COLORS[(index + 1) % COLORS.length], background: `${COLORS[(index + 1) % COLORS.length]}18` }}>{goal.is_completed ? <Check size={19} /> : <Target size={19} />}</span><div className="goal-card-actions"><button className="more-button" aria-label={`Edit ${goal.name}`} onClick={() => onEdit(goal)}><Pencil size={15} /></button><button className="more-button danger-more" aria-label={`Remove ${goal.name}`} onClick={() => onDelete(goal)}><Trash2 size={15} /></button></div></div><div className="goal-card-title-row"><div><h2>{goal.name}</h2><p>{goal.deadline ? `Target date ${transactionDate(goal.deadline)}` : 'No target date set'}</p></div>{goal.is_completed && <span className="completed-badge"><Check size={12} /> Complete</span>}</div><div className="goal-card-numbers"><strong>{money(goal.current_amount, currency)}</strong><span>of {money(goal.target_amount, currency)}</span></div><div className="budget-progress goal-progress"><span style={{ width: `${goal.progress_percent}%`, background: COLORS[(index + 1) % COLORS.length] }} /></div><div className="goal-card-progress-foot"><span>{goal.progress_percent}% saved</span><span>{goal.is_completed ? 'You did it!' : `${money(goal.remaining_amount, currency)} to go`}</span></div>{!goal.is_completed && <button className="button button-soft goal-contribute-button" onClick={() => onContribute(goal)}><Plus size={15} /> Add progress</button>}</article>)}<button className="add-budget-card add-goal-card" onClick={onAdd}><span><Plus size={20} /></span><strong>Make room for another plan</strong><small>Your next goal can start small</small></button></section> : <section className="panel first-budget-panel goal-empty-panel"><div className="first-budget-art goal-empty-art"><div className="art-circle circle-large" /><div className="art-circle circle-small" /><Target size={32} /></div><div className="first-budget-copy"><div className="eyebrow">A SMALL STEP WITH A NAME</div><h2>What would you like to save for?</h2><p>A new laptop, a weekend away, a little peace of mind. Pick a target that feels real and track your progress as you go.</p><button className="button button-primary" onClick={onAdd}><Plus size={17} /> Create your first goal</button></div></section>}
  </>;
}

function InsightsPage({ analytics, goals, reports, currency, month, onDownload }) {
  const categories = analytics?.category_totals || [];
  const totalCategorySpend = categories.reduce((total, row) => total + Number(row.amount), 0);
  return <>
    <section className="page-title-row"><div><div className="eyebrow welcome-eyebrow"><span className="eyebrow-dot" /> SEE THE SHAPE OF YOUR MONTH</div><h1>Insights & reports</h1><p>Patterns make it easier to plan your next step.</p></div><div className="title-actions"><button className="button button-soft" onClick={() => onDownload('xlsx')}><FileSpreadsheet size={16} /> Excel report</button><button className="button button-primary" onClick={() => onDownload('pdf')}><FileText size={16} /> PDF report</button></div></section>
    <section className="insight-stat-grid"><article className="panel insight-stat"><span className="insight-stat-icon mint"><ArrowDownLeft size={17} /></span><small>INCOME · LAST {analytics?.month_count || 6} MONTHS</small><strong>{money(analytics?.total_income, currency)}</strong><span>Across your recorded income</span></article><article className="panel insight-stat"><span className="insight-stat-icon rose"><ArrowUpRight size={17} /></span><small>SPENDING · LAST {analytics?.month_count || 6} MONTHS</small><strong>{money(analytics?.total_expenses, currency)}</strong><span>Across your recorded expenses</span></article><article className="panel insight-stat"><span className="insight-stat-icon violet"><CalendarDays size={17} /></span><small>AVERAGE MONTHLY SPEND</small><strong>{money(analytics?.average_monthly_expenses, currency)}</strong><span>Including months with no entries</span></article><article className="panel insight-stat"><span className="insight-stat-icon blue"><TrendingUp size={17} /></span><small>AVERAGE MONTHLY SAVINGS</small><strong>{money(analytics?.average_monthly_savings, currency)}</strong><span>Income minus expenses</span></article></section>
    <section className="panel insight-trend-panel"><div className="panel-heading"><div><h2>Money in and money out</h2><p>Monthly totals for the six months ending {monthLabel(month)}</p></div><span className="trend-period-badge">6 MONTHS</span></div><MonthlyTrendChart trends={analytics?.monthly_trends || []} currency={currency} /></section>
    <section className="insight-lower-grid"><article className="panel insight-category-panel"><div className="panel-heading"><div><h2>Spending mix</h2><p>By category in {monthLabel(month)}</p></div></div>{categories.length ? <div className="insight-category-list">{categories.map((item, index) => { const percent = totalCategorySpend ? Number(item.amount) / totalCategorySpend * 100 : 0; return <div className="insight-category-row" key={item.category}><div className="category-line-head"><span className="category-name"><i style={{ background: COLORS[index % COLORS.length] }} />{item.category}</span><strong>{money(item.amount, currency)}</strong></div><div className="track"><span style={{ width: `${percent}%`, background: COLORS[index % COLORS.length] }} /></div></div>; })}</div> : <EmptyState icon={ShoppingBag} title="No category pattern yet" message="Record an expense in this month to see where it is going." />}<div className="top-category-note"><span className="note-check"><TrendingUp size={13} /></span>{analytics?.top_category ? `${analytics.top_category} is your highest spending category this month.` : 'Your top category will appear when you record expenses.'}</div></article>
      <article className="panel insight-goals-panel"><div className="panel-heading"><div><h2>Savings progress</h2><p>Across your current goals</p></div></div>{goals.length ? <div className="insight-goal-list">{goals.slice(0, 4).map((goal, index) => <div className="insight-goal-row" key={goal.id}><div><span className="mini-color" style={{ background: COLORS[(index + 1) % COLORS.length] }} />{goal.name}<strong>{goal.progress_percent}%</strong></div><div className="mini-track"><span style={{ width: `${goal.progress_percent}%`, background: COLORS[(index + 1) % COLORS.length] }} /></div><small>{money(goal.current_amount, currency)} of {money(goal.target_amount, currency)}</small></div>)}</div> : <EmptyState icon={Target} title="No goals in progress" message="Create a goal to include your plans in this view." />}<div className="goals-note">Savings goal progress is a manual tracker and does not move money between accounts.</div></article></section>
    <section className="panel report-history-panel"><div className="panel-heading"><div><h2>Report history</h2><p>Your recent PDF and Excel downloads</p></div></div>{reports.length ? <div className="report-history-list">{reports.map((report) => <div className="report-history-row" key={report.id}><span className={`report-file-icon ${report.format}`}>{report.format === 'pdf' ? <FileText size={17} /> : <FileSpreadsheet size={17} />}</span><div><strong>{monthLabel(report.month)} report</strong><small>Created {new Date(report.generated_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</small></div><span className="report-format-tag">{report.format.toUpperCase()}</span></div>)}</div> : <EmptyState icon={Download} title="No reports yet" message="Create a PDF or Excel file to keep a copy of your monthly summary." />}</section>
  </>;
}

function NotificationPopover({ notifications, onRead, onReadAll }) {
  return <section className="notification-popover" aria-label="Notifications"><div className="notification-popover-head"><div><strong>Your notifications</strong><small>{notifications.unread_count ? `${notifications.unread_count} unread` : 'You’re all caught up'}</small></div>{notifications.unread_count > 0 && <button className="link-button" onClick={onReadAll}><CheckCheck size={14} /> Mark all read</button>}</div>{notifications.items.length ? <div className="notification-items">{notifications.items.map((item) => <button className={`notification-item ${item.read_at ? '' : 'unread'}`} key={item.id} onClick={() => !item.read_at && onRead(item)}><span className={`notification-item-icon ${item.kind}`}><NotificationIcon kind={item.kind} /></span><span className="notification-item-copy"><strong>{item.title}</strong><small>{item.message}</small><time>{new Date(item.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}</time></span>{!item.read_at && <i className="unread-dot" />}</button>)}</div> : <div className="notifications-empty"><span className="empty-icon"><Bell size={19} /></span><strong>No notifications yet</strong><p>Budget nudges and goal milestones will show here.</p></div>}</section>;
}

function NotificationIcon({ kind }) {
  if (kind === 'budget_exceeded') return <Wallet size={16} />;
  if (kind === 'budget_near_limit') return <Bell size={16} />;
  if (kind === 'goal_completed') return <Check size={16} />;
  if (kind === 'report_ready') return <FileText size={16} />;
  if (kind === 'goal_reminder') return <CalendarDays size={16} />;
  return <Target size={16} />;
}

function GoalModal({ goal, currency, onClose, onSave }) {
  const [form, setForm] = useState({ name: goal?.name || '', target_amount: goal?.target_amount || '', deadline: goal?.deadline || '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('');
    try { await onSave({ ...form, target_amount: Number(form.target_amount), deadline: form.deadline || null }, goal); }
    catch (saveError) { setError(saveError.message); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}><section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="goal-title"><div className="modal-heading"><div><div className="eyebrow">A PLAN WITH A NAME</div><h2 id="goal-title">{goal ? 'Update your goal' : 'Create a savings goal'}</h2></div><button className="icon-button" aria-label="Close" onClick={onClose}><X size={19} /></button></div><form className="modal-form" onSubmit={submit}><label className="field-label">What are you saving for?<input required minLength="2" maxLength="100" autoFocus placeholder="e.g. A new laptop" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label><label className="field-label">Target amount<div className="money-input"><span>{currencySymbol(currency)}</span><input required type="number" min="0.01" step="0.01" placeholder="e.g. 50000" value={form.target_amount} onChange={(event) => setForm({ ...form, target_amount: event.target.value })} /></div></label><label className="field-label">Target date <span className="optional-label">OPTIONAL</span><input type="date" value={form.deadline} onChange={(event) => setForm({ ...form, deadline: event.target.value })} /></label>{error && <div className="form-error">{error}</div>}<div className="modal-actions"><button className="button button-quiet" type="button" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={busy}>{busy ? 'Saving…' : goal ? 'Save goal' : 'Create goal'} <ArrowRight size={16} /></button></div></form></section></div>;
}

function ContributionModal({ goal, currency, onClose, onSave }) {
  const [amount, setAmount] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('');
    try { await onSave(goal, amount); }
    catch (saveError) { setError(saveError.message); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}><section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="contribution-title"><div className="modal-heading"><div><div className="eyebrow">A LITTLE PROGRESS COUNTS</div><h2 id="contribution-title">Add to {goal.name}</h2></div><button className="icon-button" aria-label="Close" onClick={onClose}><X size={19} /></button></div><div className="contribution-summary"><span>{money(goal.current_amount, currency)} saved</span><span>{goal.progress_percent}% of {money(goal.target_amount, currency)}</span><div className="budget-progress goal-progress"><span style={{ width: `${goal.progress_percent}%` }} /></div></div><form className="modal-form" onSubmit={submit}><label className="field-label">Amount to add<div className="money-input"><span>{currencySymbol(currency)}</span><input required autoFocus type="number" min="0.01" step="0.01" placeholder="e.g. 500" value={amount} onChange={(event) => setAmount(event.target.value)} /></div></label><p className="modal-helper">This updates your savings tracker. It does not move money between accounts.</p>{error && <div className="form-error">{error}</div>}<div className="modal-actions"><button className="button button-quiet" type="button" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Add progress'} <ArrowRight size={16} /></button></div></form></section></div>;
}

function TransactionsPage({ transactions, currency, busy, onAdd, onEdit, onDelete }) {
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');
  const filtered = transactions.filter((row) => (filter === 'all' || row.kind === filter) && `${row.label} ${row.category}`.toLowerCase().includes(search.toLowerCase()));
  return <>
    <section className="page-title-row"><div><div className="eyebrow welcome-eyebrow"><span className="eyebrow-dot" /> YOUR MONEY, IN MOTION</div><h1>Transactions</h1><p>Every little thing adds up. Keep it all in one place.</p></div><div className="title-actions"><button className="button button-soft" onClick={() => onAdd('income')}><Plus size={17} /> Add income</button><button className="button button-primary" onClick={() => onAdd('expense')}><Plus size={17} /> Add expense</button></div></section>
    <section className="panel transaction-panel"><div className="list-toolbar"><div className="filter-tabs"><button className={filter === 'all' ? 'selected' : ''} onClick={() => setFilter('all')}>All activity</button><button className={filter === 'expense' ? 'selected' : ''} onClick={() => setFilter('expense')}>Expenses</button><button className={filter === 'income' ? 'selected' : ''} onClick={() => setFilter('income')}>Income</button></div><label className="search-box"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search transactions" /></label></div>
      {filtered.length ? <TransactionList transactions={filtered} currency={currency} onEdit={onEdit} onDelete={onDelete} /> : <EmptyState icon={Search} title={search ? 'Nothing matches that search' : 'No transactions yet'} message={search ? 'Try another name or clear the search.' : 'Add income or expenses and they’ll be listed here.'} action={search ? 'Clear search' : 'Add expense'} onClick={() => search ? setSearch('') : onAdd('expense')} />}
      {busy && <div className="refresh-indicator"><span className="spinner" />Updating your activity…</div>}
    </section>
  </>;
}

function TransactionList({ transactions, currency, compact = false, onEdit, onDelete }) {
  return <div className={`transaction-list ${compact ? 'compact-list' : ''}`}>
    {!compact && <div className="transaction-list-head"><span>DETAILS</span><span>CATEGORY</span><span>DATE</span><span>AMOUNT</span><span /></div>}
    {transactions.map((row) => <div className="transaction-row" key={`${row.kind}-${row.id}`}>
      <span className={`transaction-symbol ${row.kind}`}>{row.kind === 'income' ? <ArrowDownLeft size={17} /> : <Coffee size={17} />}</span>
      <div className="transaction-main"><strong>{row.label}</strong><small>{row.category}</small></div>
      {!compact && <span className="transaction-category">{row.category}</span>}
      <span className="transaction-date">{transactionDate(row.date)}</span>
      <strong className={`transaction-amount ${row.kind}`}>{row.kind === 'income' ? '+' : '−'}{money(row.amount, currency)}</strong>
      {!compact && <div className="row-actions"><button title="Edit" onClick={() => onEdit(row)}><Pencil size={15} /></button><button title="Delete" onClick={() => onDelete(row)}><Trash2 size={15} /></button></div>}
      {compact && <span className={`transaction-kind-tag ${row.kind}`}>{row.kind === 'income' ? 'In' : 'Out'}</span>}
    </div>)}
  </div>;
}

function BudgetsPage({ summary, currency, month, onAdd, onDelete }) {
  const budgets = summary?.budgets || [];
  const totals = budgets.reduce((acc, budget) => {
    const actual = summary?.category_totals?.find((row) => row.category === budget.category)?.amount || 0;
    acc.planned += Number(budget.amount); acc.spent += Number(actual); return acc;
  }, { planned: 0, spent: 0 });
  return <>
    <section className="page-title-row"><div><div className="eyebrow welcome-eyebrow"><span className="eyebrow-dot" /> A PLAN THAT CAN FLEX</div><h1>My budgets</h1><p>Give each category a limit that feels right for you.</p></div><button className="button button-primary" onClick={onAdd}><Plus size={18} /> Create a budget</button></section>
    <section className="budget-summary-strip"><div className="budget-summary-intro"><span className="summary-icon"><WalletCards size={19} /></span><div><strong>{monthLabel(month)}</strong><small>Category budgets</small></div></div><div><small>PLANNED</small><strong>{money(totals.planned, currency)}</strong></div><div><small>SPENT</small><strong>{money(totals.spent, currency)}</strong></div><div><small>AVAILABLE</small><strong className={totals.planned - totals.spent < 0 ? 'negative' : 'positive'}>{money(Math.max(totals.planned - totals.spent, 0), currency)}</strong></div></section>
    {budgets.length ? <section className="budget-card-grid">{budgets.map((budget, index) => { const spent = Number(summary?.category_totals?.find((row) => row.category === budget.category)?.amount || 0); const amount = Number(budget.amount); const progress = amount ? Math.min(spent / amount * 100, 100) : 0; return <article className="panel budget-detail-card" key={budget.id}><div className="budget-detail-head"><span className="budget-category-icon" style={{ color: COLORS[index % COLORS.length], background: `${COLORS[index % COLORS.length]}18` }}><CategoryIcon category={budget.category} /></span><button className="more-button" aria-label={`Remove ${budget.category} budget`} onClick={() => onDelete(budget.id)}><MoreHorizontal size={20} /></button></div><span className="budget-detail-category">{budget.category}</span><div className="budget-detail-number"><strong>{money(spent, currency)}</strong><span>of {money(amount, currency)}</span></div><div className="budget-progress detail-progress"><span style={{ width: `${progress}%`, background: COLORS[index % COLORS.length] }} /></div><div className="budget-detail-foot"><span>{progress.toFixed(0)}% used</span><span>{spent > amount ? `${money(spent - amount, currency)} over` : `${money(amount - spent, currency)} left`}</span></div></article>; })}<button className="add-budget-card" onClick={onAdd}><span><Plus size={20} /></span><strong>Add another category</strong><small>Plan one category at a time</small></button></section> : <section className="panel first-budget-panel"><div className="first-budget-art"><div className="art-circle circle-large" /><div className="art-circle circle-small" /><div className="art-paper"><div /><div /><div /></div><WalletCards size={29} /></div><div className="first-budget-copy"><div className="eyebrow">A PLAN, NOT PRESSURE</div><h2>Your budget can start small.</h2><p>Pick one spending category and a monthly amount that feels comfortable. You can adjust it any time.</p><button className="button button-primary" onClick={onAdd}><Plus size={17} /> Create your first budget</button></div></section>}
  </>;
}

function CategoryIcon({ category }) {
  if (category === 'Education') return <BookOpen size={18} />;
  if (category === 'Food') return <Coffee size={18} />;
  if (category === 'Shopping') return <ShoppingBag size={18} />;
  if (category === 'Travel') return <ArrowRight size={18} />;
  return <Wallet size={18} />;
}

function SettingsPage({ user, profile, onSave, onChangePassword, onTestEmail, onLogout }) {
  const [form, setForm] = useState({ monthly_income: profile?.monthly_income || '', currency: profile?.currency || 'INR' });
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '', confirm_password: '' });
  const [passwordBusy, setPasswordBusy] = useState(false);
  const [passwordError, setPasswordError] = useState('');
  const [testBusy, setTestBusy] = useState(false);
  const [testError, setTestError] = useState('');
  useEffect(() => setForm({ monthly_income: profile?.monthly_income || '', currency: profile?.currency || 'INR' }), [profile]);
  async function submitPassword(event) {
    event.preventDefault(); setPasswordError('');
    if (passwords.new_password !== passwords.confirm_password) { setPasswordError('The new passwords do not match.'); return; }
    setPasswordBusy(true);
    try {
      await onChangePassword({ current_password: passwords.current_password, new_password: passwords.new_password });
      setPasswords({ current_password: '', new_password: '', confirm_password: '' });
    } catch (error) { setPasswordError(error.message); }
    finally { setPasswordBusy(false); }
  }
  async function sendTest() {
    setTestError(''); setTestBusy(true);
    try { await onTestEmail(); }
    catch (error) { setTestError(error.message); }
    finally { setTestBusy(false); }
  }
  return <>
    <section className="page-title-row"><div><div className="eyebrow welcome-eyebrow"><span className="eyebrow-dot" /> YOUR ACCOUNT</div><h1>Settings</h1><p>Make BudgetBuddy feel a little more like yours.</p></div></section>
    <section className="panel settings-card"><div className="settings-section-heading"><span className="settings-icon"><GraduationCap size={19} /></span><div><h2>Your profile</h2><p>These details help personalize your experience.</p></div></div><div className="profile-readonly"><div><small>FULL NAME</small><strong>{user?.full_name}</strong></div><div><small>EMAIL ADDRESS</small><strong>{user?.email}</strong></div></div><form className="settings-form" onSubmit={(event) => { event.preventDefault(); onSave({ ...form, monthly_income: form.monthly_income === '' ? null : Number(form.monthly_income) }); }}><label className="field-label">Typical monthly income <div className="money-input"><span>{form.currency === 'INR' ? '₹' : form.currency}</span><input type="number" min="0" step="0.01" placeholder="e.g. 12000" value={form.monthly_income} onChange={(event) => setForm({ ...form, monthly_income: event.target.value })} /></div><small className="field-hint">An estimate is fine. You can change it whenever you need.</small></label><label className="field-label">Display currency<select value={form.currency} onChange={(event) => setForm({ ...form, currency: event.target.value })}><option value="INR">Indian Rupee (INR)</option><option value="USD">US Dollar (USD)</option><option value="EUR">Euro (EUR)</option><option value="GBP">British Pound (GBP)</option></select></label><div className="settings-actions"><button className="button button-primary" type="submit"><Check size={16} /> Save preferences</button></div></form></section>
    <section className="panel settings-card email-settings-card"><div className="settings-section-heading"><span className="settings-icon mail-settings-icon"><Mail size={18} /></span><div><h2>Email notifications</h2><p>Get an email when your account, transactions, budgets, or savings goals change.</p></div></div><div className="email-settings-row"><div><strong>{user?.email}</strong><small>SMTP settings are managed by the app administrator in <code>backend/.env</code>.</small></div><button className="button button-soft" type="button" onClick={sendTest} disabled={testBusy}><Send size={15} />{testBusy ? 'Sending…' : 'Send test email'}</button></div>{testError && <p className="form-error email-form-error">{testError}</p>}</section>
    <section className="panel settings-card password-settings-card"><div className="settings-section-heading"><span className="settings-icon password-settings-icon"><KeyRound size={18} /></span><div><h2>Change password</h2><p>We’ll send a security email after your password changes.</p></div></div><form className="password-settings-form" onSubmit={submitPassword}><label className="field-label">Current password<input type="password" autoComplete="current-password" required minLength="1" maxLength="128" value={passwords.current_password} onChange={(event) => setPasswords({ ...passwords, current_password: event.target.value })} /></label><label className="field-label">New password<input type="password" autoComplete="new-password" required minLength="8" maxLength="128" value={passwords.new_password} onChange={(event) => setPasswords({ ...passwords, new_password: event.target.value })} /></label><label className="field-label">Confirm new password<input type="password" autoComplete="new-password" required minLength="8" maxLength="128" value={passwords.confirm_password} onChange={(event) => setPasswords({ ...passwords, confirm_password: event.target.value })} /></label>{passwordError && <p className="form-error email-form-error">{passwordError}</p>}<div className="settings-actions"><button className="button button-primary" disabled={passwordBusy}><KeyRound size={15} />{passwordBusy ? 'Updating…' : 'Update password'}</button></div></form></section>
    <section className="panel signout-card"><div><h3>Need a break?</h3><p>You can safely sign out of this device at any time.</p></div><button className="button button-quiet" onClick={onLogout}><LogOut size={16} /> Sign out</button></section>
  </>;
}

function EmptyState({ icon: Icon, title, message, action, onClick }) {
  return <div className="empty-state"><span className="empty-icon"><Icon size={20} /></span><strong>{title}</strong><p>{message}</p>{action && <button className="link-button empty-action" onClick={onClick}>{action} <ArrowRight size={14} /></button>}</div>;
}

function TransactionModal({ kind: initialKind, record, month, currency, onClose, onSave }) {
  const [kind, setKind] = useState(record?.kind || initialKind);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    description: record?.description || '', source: record?.source || '', category: record?.category || (record?.kind === 'income' || initialKind === 'income' ? 'Pocket Money' : 'Food'),
    amount: record?.amount || '', date: record?.date || defaultDateForMonth(month),
  });
  const income = kind === 'income';
  useEffect(() => { function close(event) { if (event.key === 'Escape') onClose(); } window.addEventListener('keydown', close); return () => window.removeEventListener('keydown', close); }, [onClose]);
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('');
    const payload = income
      ? { source: form.source, category: form.category, amount: Number(form.amount), date: form.date }
      : { description: form.description, category: form.category, amount: Number(form.amount), date: form.date };
    try { await onSave(payload, kind, record); }
    catch (saveError) { setError(saveError.message); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}><section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="transaction-title"><div className="modal-heading"><div><div className="eyebrow">A QUICK MONEY CHECK-IN</div><h2 id="transaction-title">{record ? 'Edit transaction' : 'Add a transaction'}</h2></div><button className="icon-button" aria-label="Close" onClick={onClose}><X size={19} /></button></div>
    {!record && <div className="transaction-type-toggle"><button className={!income ? 'chosen expense-choice' : ''} onClick={() => { setKind('expense'); setForm((prev) => ({ ...prev, category: 'Food' })); }} type="button"><ArrowUpRight size={15} /> Expense</button><button className={income ? 'chosen income-choice' : ''} onClick={() => { setKind('income'); setForm((prev) => ({ ...prev, category: 'Pocket Money' })); }} type="button"><ArrowDownLeft size={15} /> Income</button></div>}
    <form className="modal-form" onSubmit={submit}><label className="field-label">{income ? 'Where did it come from?' : 'What was it for?'}<input autoFocus required maxLength={income ? 80 : 120} placeholder={income ? 'e.g. Monthly pocket money' : 'e.g. Lunch with friends'} value={income ? form.source : form.description} onChange={(event) => setForm({ ...form, [income ? 'source' : 'description']: event.target.value })} /></label>
      <div className="form-two-col"><label className="field-label">Amount<div className="money-input"><span>{currencySymbol(currency)}</span><input required type="number" min="0.01" step="0.01" placeholder="0.00" value={form.amount} onChange={(event) => setForm({ ...form, amount: event.target.value })} /></div></label><label className="field-label">Date<input required type="date" value={form.date} onChange={(event) => setForm({ ...form, date: event.target.value })} /></label></div>
      <label className="field-label">Category<select value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })}>{(income ? INCOME_CATEGORIES : EXPENSE_CATEGORIES).map((item) => <option key={item}>{item}</option>)}</select></label>
      {error && <div className="form-error">{error}</div>}
      <div className="modal-actions"><button className="button button-quiet" type="button" onClick={onClose}>Cancel</button><button className={`button ${income ? 'button-income' : 'button-primary'}`} disabled={busy}>{busy ? 'Saving…' : record ? 'Save changes' : `Add ${income ? 'income' : 'expense'}`} <ArrowRight size={16} /></button></div>
    </form></section></div>;
}

function BudgetModal({ month, currency, onClose, onSave }) {
  const [form, setForm] = useState({ month, category: 'Food', amount: '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('');
    try { await onSave({ ...form, amount: Number(form.amount) }); }
    catch (saveError) { setError(saveError.message); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}><section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="budget-title"><div className="modal-heading"><div><div className="eyebrow">A LITTLE ROOM TO BREATHE</div><h2 id="budget-title">Set a category budget</h2></div><button className="icon-button" aria-label="Close" onClick={onClose}><X size={19} /></button></div><form className="modal-form" onSubmit={submit}><label className="field-label">Category<select value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })}>{EXPENSE_CATEGORIES.map((item) => <option key={item}>{item}</option>)}</select></label><label className="field-label">Monthly limit<div className="money-input"><span>{currencySymbol(currency)}</span><input required type="number" min="0.01" step="0.01" placeholder="e.g. 4000" value={form.amount} onChange={(event) => setForm({ ...form, amount: event.target.value })} /></div></label><label className="field-label">Month<input required type="month" value={form.month} onChange={(event) => setForm({ ...form, month: event.target.value })} /></label><p className="modal-helper">Saving an existing category for this month updates its limit.</p>{error && <div className="form-error">{error}</div>}<div className="modal-actions"><button className="button button-quiet" type="button" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={busy}>{busy ? 'Saving…' : 'Save budget'} <ArrowRight size={16} /></button></div></form></section></div>;
}

function Toast({ toast, onClose }) {
  return <div className={`toast ${toast.type}`} role="status"><span>{toast.type === 'error' ? <CircleHelp size={17} /> : <Check size={17} />}</span><div>{toast.message}</div><button onClick={onClose} aria-label="Dismiss"><X size={15} /></button></div>;
}

export default App;
