import React from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Service = {id:number;name:string;url:string;status:string;last_checked_at:string|null;interval_seconds:number};

function App(){
 const [services,setServices]=React.useState<Service[]>([]);
 const [email,setEmail]=React.useState(""); const [password,setPassword]=React.useState("");
 const [token,setToken]=React.useState(localStorage.getItem("token")||"");
 const [message,setMessage]=React.useState("");
 const load=React.useCallback(async()=>{if(!token)return; const r=await fetch("/api/services",{headers:{Authorization:`Bearer ${token}`}}); if(r.ok)setServices(await r.json())},[token]);
 React.useEffect(()=>{load()},[load]);
 React.useEffect(()=>{if(!token)return; const ws=new WebSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/ws?token=${token}`); ws.onmessage=()=>load(); return ()=>ws.close()},[token,load]);
 async function auth(path:string){const r=await fetch(`/api/auth/${path}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password})}); const d=await r.json(); if(r.ok){localStorage.setItem("token",d.access_token);setToken(d.access_token);setMessage("Signed in")}else setMessage(d.detail||"Authentication failed")}
 if(!token)return <main className="auth"><h1>NetPulse</h1><p>Distributed API Monitoring & Incident Detection</p><input placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)}/><input placeholder="Password" type="password" value={password} onChange={e=>setPassword(e.target.value)}/><div><button onClick={()=>auth("login")}>Login</button><button onClick={()=>auth("register")}>Create admin</button></div><small>{message}</small></main>;
 return <main><header><div><h1>NetPulse</h1><p>Distributed API Monitoring & Incident Detection</p></div><button onClick={()=>{localStorage.removeItem("token");setToken("")}}>Logout</button></header><section className="grid">{services.map(s=><article key={s.id}><div className="top"><b>{s.name}</b><span className={`status ${s.status.toLowerCase()}`}>{s.status}</span></div><small>{s.url}</small><div className="meta">Every {s.interval_seconds}s · Last check: {s.last_checked_at?new Date(s.last_checked_at).toLocaleString():"never"}</div><button onClick={()=>fetch(`/api/services/${s.id}/check`,{method:"POST",headers:{Authorization:`Bearer ${token}`}})}>Check now</button></article>)}</section></main>
}
createRoot(document.getElementById("root")!).render(<App/>);
