import { useEffect, useState } from "react";
const money = (v, c="INR") => new Intl.NumberFormat("en-IN",{style:"currency",currency:c}).format(Number(v));

export default function App() {
  const [rows,setRows]=useState([]);
  const [summary,setSummary]=useState({total_transactions:0,completed_transactions:0,total_volume:0});
  const [form,setForm]=useState({customer_name:"",transaction_type:"CREDIT",amount:"",currency:"INR"});
  const [error,setError]=useState(""); const [loading,setLoading]=useState(true); const [saving,setSaving]=useState(false);

  async function refresh() {
    setError("");
    try {
      const [a,b]=await Promise.all([fetch("/api/transactions"),fetch("/api/summary")]);
      if(!a.ok||!b.ok) throw new Error("API request failed");
      setRows(await a.json()); setSummary(await b.json());
    } catch { setError("Unable to load data. Check the API and database containers."); }
    finally { setLoading(false); }
  }
  useEffect(()=>{refresh()},[]);
  function change(e){setForm({...form,[e.target.name]:e.target.value})}
  async function submit(e){
    e.preventDefault();setSaving(true);setError("");
    try {
      const r=await fetch("/api/transactions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...form,amount:Number(form.amount)})});
      if(!r.ok){const body=await r.json();throw new Error(body.detail?.[0]?.msg||body.detail||"Create failed")}
      setForm({customer_name:"",transaction_type:"CREDIT",amount:"",currency:"INR"});await refresh();
    } catch(err){setError(String(err.message))} finally{setSaving(false)}
  }
  return <main className="shell">
    <header><div><p className="eyebrow">PAYMENT OPERATIONS</p><h1>Transaction Console</h1></div><span className="live">● API dashboard</span></header>
    {error&&<div className="alert">{error}</div>}
    <section className="stats">
      <article><span>Total transactions</span><strong>{summary.total_transactions}</strong><small>All recorded transactions</small></article>
      <article><span>Completed</span><strong>{summary.completed_transactions}</strong><small>Successfully processed</small></article>
      <article><span>Transaction volume</span><strong>{money(summary.total_volume)}</strong><small>Completed transaction value</small></article>
    </section>
    <section className="grid">
      <section className="panel"><p className="eyebrow">NEW ENTRY</p><h2>Create transaction</h2>
        <form onSubmit={submit}>
          <label>Customer name<input name="customer_name" value={form.customer_name} onChange={change} minLength="2" maxLength="120" required placeholder="e.g. Priya Sharma"/></label>
          <label>Transaction type<select name="transaction_type" value={form.transaction_type} onChange={change}><option>CREDIT</option><option>DEBIT</option></select></label>
          <div className="formrow"><label>Amount<input name="amount" type="number" min="0.01" step="0.01" value={form.amount} onChange={change} required placeholder="1000.00"/></label><label>Currency<select name="currency" value={form.currency} onChange={change}><option>INR</option><option>USD</option><option>EUR</option></select></label></div>
          <button disabled={saving}>{saving?"Saving...":"Create transaction"}</button>
        </form><p className="note">Demo only. This application does not move real money.</p>
      </section>
      <section className="panel"><div className="heading"><div><p className="eyebrow">ACTIVITY</p><h2>Recent transactions</h2></div><button className="refresh" onClick={refresh}>Refresh</button></div>
        {loading?<p className="muted">Loading...</p>:rows.length===0?<p className="muted">No transactions yet. Create your first one.</p>:
        <div className="tablewrap"><table><thead><tr><th>Reference</th><th>Customer</th><th>Type</th><th>Amount</th><th>Status</th></tr></thead><tbody>
        {rows.map(t=><tr key={t.id}><td className="ref">{t.reference}</td><td>{t.customer_name}</td><td>{t.transaction_type}</td><td>{money(t.amount,t.currency)}</td><td><span className="status">{t.status}</span></td></tr>)}
        </tbody></table></div>}
      </section>
    </section>
    <footer>FinTech Transaction Platform · Full-stack learning environment</footer>
  </main>;
}
