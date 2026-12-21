import {useState,useEffect} from 'react'; import {createRoot} from 'react-dom/client'; import Orb from './Orb'; import './style.css'
const api=async(u,o)=>{const r=await fetch(u,o),d=await r.json().catch(()=>({error:'Server error. Check the Flask terminal.'}));if(!r.ok)throw Error(d.error);return d}
const Bar=({label,got,max})=><div className="bar"><span>{label}</span><b>{got}/{max}</b><i><em style={{width:`${max?got/max*100:0}%`}}/></i></div>
const Chips=({title,list,bad})=><section><h2>{title} ({list.length})</h2>{list.map(k=><span key={k} className={bad?'chip bad':'chip'}>{k}</span>)}{!list.length&&<p>None</p>}</section>
function App(){
  const [results,setResults]=useState([]),[cur,setCur]=useState(null),[hist,setHist]=useState([]),[busy,setBusy]=useState(''),[err,setErr]=useState(''),[gen,setGen]=useState(null)
  const refresh=()=>api('/api/history').then(setHist).catch(e=>setErr(e.message))
  useEffect(()=>{refresh()},[])
  const run=async(label,fn)=>{setBusy(label);setErr('');try{await fn()}catch(e){setErr(e.message)}setBusy('')}
  const show=r=>{setCur(r);setGen(null)}
  const submit=e=>{e.preventDefault();const body=new FormData(e.target);run('Analyzing…',async()=>{const d=await api('/api/analyze',{method:'POST',body});setResults(d);show(d[0]);refresh()})}
  const make=k=>run('Writing…',async()=>setGen(await api(`/api/generate/${cur.id}/${k}`,{method:'POST'})))
  return <main>
    <header><Orb score={cur?.score}/><div><h1>See your resume the way the filter does</h1>
      <form onSubmit={submit}>
        <label>Resumes (pick several to compare)<input type="file" name="resumes" accept=".pdf" multiple required/></label>
        <label>Job description<input type="file" name="jd" accept=".pdf" required/></label>
        <button disabled={!!busy}>{busy||'Check match'}</button>
      </form>{err&&<p role="alert">{err}</p>}</div></header>
    {results.length>1&&<section><h2>Resume comparison</h2>{results.map(r=><button className="row" key={r.id} onClick={()=>show(r)}><Bar label={r.name} got={r.score} max={100}/></button>)}</section>}
    {cur&&<div className="grid" key={cur.id}>
      <section className="center"><h2>ATS match score</h2><div className="ring" style={{'--v':cur.score}}><strong>{cur.score}</strong></div><p>{cur.name} for {cur.role}</p><a href={`/api/report/${cur.id}`}>Download PDF report</a></section>
      <section><h2>Score breakdown</h2>{cur.breakdown.map(b=><Bar key={b.label} {...b}/>)}</section>
      <Chips title="Matched keywords" list={cur.matched}/><Chips title="Missing keywords" list={cur.missing} bad/>
      <section><h2>Resume sections</h2>{Object.entries(cur.sections).map(([k,v])=><span key={k} className={v?'chip':'chip bad'}>{v?'✓':'✗'} {k}</span>)}</section>
      <section><h2>Skills gap</h2>{cur.gap.map(g=><Bar key={g.group} label={g.group} got={g.have} max={g.need}/>)}</section>
      <section className="wide"><h2>Improve and prepare</h2><ul>{cur.tips.map(t=><li key={t}>{t}</li>)}</ul>
        {[['suggest','Get AI suggestions'],['cover','Write cover letter'],['questions','Generate interview questions']].map(([k,t])=><button key={k} disabled={!!busy} onClick={()=>make(k)}>{t}</button>)}
        {gen&&<><p>{gen.source}</p><pre>{gen.text}</pre></>}</section>
    </div>}
    <section><h2>Analysis history</h2>{hist.map(h=><button className="row" key={h.id} onClick={()=>run('Loading…',async()=>show(await api('/api/history/'+h.id)))}><Bar label={`${h.name} · ${h.role} · ${h.at}`} got={h.score} max={100}/></button>)}{!hist.length&&<p>Your checks will appear here.</p>}</section>
  </main>
}
createRoot(document.getElementById('root')).render(<App/>)
