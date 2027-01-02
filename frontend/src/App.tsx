import { useState, type FormEvent, type ReactNode, useRef, useEffect } from 'react';
import {
  BookOpen, Bot, Send, Settings, ChevronRight, ExternalLink, ShieldCheck,
  UploadCloud, LibraryBig, LoaderCircle, AlertCircle, CircleCheck, ArrowLeft,
  RotateCcw, Globe2
} from 'lucide-react';

type Source = {id: number; title: string; campus: string; page: number | null; authority_status: string; url: string | null};
type Msg = {role: 'user'|'assistant'; content: string; sources?: Source[]};
type Doc = {id: number; title: string; filename: string; campus: string; status: string; authority_status: string; char_count: number; chunk_count: number; supersedes_document_id: number|null;};
const STARS = ['Como faço para renovar um livro?', 'Como pesquisar artigos científicos?', 'Quais são os serviços da biblioteca?', 'O que você pode fazer?'];
const API_ERROR = 'Não foi possível conectar ao serviço. Verifique se o servidor está no ar.';

async function jsonResponse(res: Response) {
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = payload.detail;
    const message = typeof detail === 'string' ? detail
      : 'Não foi possível gerar a resposta agora. Tente novamente em instantes.';
    throw new Error(message);
  }
  return payload;
}

function renderInline(text: string, keyPrefix: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\(https?:\/\/[^)]+\)|`[^`]+`)/g);
  return parts.map((part, i) => {
    const key = `${keyPrefix}-${i}`;
    if (part.startsWith('**') && part.endsWith('**')) return <strong key={key}>{renderInline(part.slice(2, -2), key)}</strong>;
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) return <em key={key}>{renderInline(part.slice(1, -1), key)}</em>;
    if (part.startsWith('`') && part.endsWith('`')) return <code key={key}>{part.slice(1, -1)}</code>;
    const link = part.match(/^\[([^\]]+)\]\((https?:\/\/[^)]+)\)$/);
    if (link) return <a key={key} href={link[2]} target="_blank" rel="noreferrer">{link[1]}</a>;
    return <span key={key}>{part}</span>;
  });
}

function Markdown({text}: {text: string}) {
  const lines = text.replace(/\]\s*\n\s*\(/g, '](').split('\n');
  const blocks: ReactNode[] = [];
  let list: {ordered: boolean; items: string[]} | null = null;
  const flushList = () => {
    if (!list) return;
    const items = list.items.map((item, i) => <li key={i}>{renderInline(item, `li${blocks.length}-${i}`)}</li>);
    blocks.push(list.ordered ? <ol key={blocks.length} className="md-list">{items}</ol>
                             : <ul key={blocks.length} className="md-list">{items}</ul>);
    list = null;
  };
  lines.forEach((raw, idx) => {
    const line = raw.trim();
    const heading = line.match(/^#{1,4}\s+(.*)$/);
    const ordered = line.match(/^\d+[.)]\s+(.*)$/);
    const bullet = line.match(/^[-*•]\s+(.*)$/);
    if (heading) { flushList(); blocks.push(<div key={idx} className="md-heading">{renderInline(heading[1], `h${idx}`)}</div>); }
    else if (ordered) { if (!list?.ordered) { flushList(); list = {ordered: true, items: []}; } list.items.push(ordered[1]); }
    else if (bullet) { if (list?.ordered !== false) { flushList(); list = {ordered: false, items: []}; } list.items.push(bullet[1]); }
    else if (line) { flushList(); blocks.push(<p key={idx} className="md-p">{renderInline(line, `p${idx}`)}</p>); }
    else flushList();
  });
  flushList();
  return <div className="md">{blocks}</div>;
}

function App() {
  const [adminMode, setAdminMode] = useState(false);
  return adminMode ? <Admin onExit={() => setAdminMode(false)} /> : <Chat onAdmin={() => setAdminMode(true)} />;
}

type Conversation = {id: string; title: string; campus: string; messages: Msg[]; updatedAt: number};
const LS_CONVS='bia-conversas-v1'; const LS_CAMPUS='bia-campus-v1';
function loadConvs(): Conversation[] { try { return JSON.parse(localStorage.getItem(LS_CONVS)||'[]'); } catch { return []; } }

function Chat({onAdmin}: {onAdmin: () => void}) {
  const [convs, setConvs] = useState<Conversation[]>(loadConvs);
  const [activeId, setActiveId] = useState<string>('');
  const [campus, setCampus] = useState<string>(() => localStorage.getItem(LS_CAMPUS)||'');
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [prefs, setPrefs] = useState(() => { try { return JSON.parse(localStorage.getItem('bia-prefs-v1')||'{}'); } catch { return {}; } });
  useEffect(()=>{ localStorage.setItem('bia-prefs-v1', JSON.stringify(prefs));
    const r=document.documentElement;
    r.dataset.theme = prefs.theme==='dark' ? 'dark' : 'light';
    r.dataset.font = prefs.font || 'padrao';
    r.dataset.size = prefs.size || 'normal';
    r.dataset.contrast = prefs.contrast ? 'alto' : 'normal';
    r.dataset.motion = prefs.motion ? 'reduzido' : 'normal';
    if(prefs.bg) r.style.setProperty('--bg', prefs.bg); else r.style.removeProperty('--bg');
    if(prefs.fg) r.style.setProperty('--ink', prefs.fg); else r.style.removeProperty('--ink');
  },[prefs]);
  const pending = useRef<string>('');
  const end = useRef<HTMLDivElement>(null);
  const active = convs.find(c=>c.id===activeId);
  const messages = active?.messages || [];

  useEffect(()=>{ localStorage.setItem(LS_CONVS, JSON.stringify(convs.slice(0,50))); },[convs]);
  useEffect(()=>{ if(campus) localStorage.setItem(LS_CAMPUS,campus); },[campus]);
  useEffect(()=>{ end.current?.scrollIntoView({behavior:'smooth'}); },[messages,busy]);

  function ensureConv(firstText: string): string {
    if (activeId && convs.some(c=>c.id===activeId)) return activeId;
    const id = Math.random().toString(36).slice(2)+Date.now().toString(36);
    const conv: Conversation = {id, title:firstText.slice(0,60), campus, messages:[], updatedAt:Date.now()};
    setConvs(prev=>[conv,...prev]); setActiveId(id); return id;
  }
  function append(id:string, msg:Msg, newCampus?:string){
    setConvs(prev=>prev.map(c=>c.id===id?{...c,messages:[...c.messages,msg],campus:newCampus||c.campus,updatedAt:Date.now()}:c));
  }
  async function ask(_id:string, question:string, useCampus:string, history:Msg[]){
    const res = await fetch(`${import.meta.env.VITE_API_BASE ?? ''}/api/chat`,{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({campus:useCampus||undefined,message:question,history:history.map(m=>({role:m.role,content:m.content.slice(0,1200)})).slice(-6)})});
    return jsonResponse(res);
  }
  async function send(text=input){
    const question=text.trim(); if(!question||busy) return;
    const id=ensureConv(question);
    const history=[...messages];
    append(id,{role:'user',content:question}); setInput(''); setBusy(true);
    try{
      let data=await ask(id,question,campus,history);
      if(data.campus){
        const name=String(data.campus);
        const pretty=name==='fortaleza'?'Fortaleza':name==='acopiara'?'Acopiara':name==='juazeiro do norte'?'Juazeiro do Norte':name;
        if(pretty!==campus) setCampus(pretty);
        if(pending.current && !data.needs_campus){
          const original=pending.current; pending.current='';
          append(id,{role:'assistant',content:data.answer,sources:data.sources||[]},pretty);
          data=await ask(id,original,pretty,[...history,{role:'user',content:question}]);
          append(id,{role:'assistant',content:data.answer,sources:data.sources||[]},pretty);
          return;
        }
      }
      if(data.needs_campus) pending.current=question;
      append(id,{role:'assistant',content:data.answer,sources:data.sources||[]});
    }catch(e){ append(id,{role:'assistant',content:e instanceof Error?e.message:API_ERROR}); }
    finally{setBusy(false);}
  }
  function newChat(){ setActiveId(''); pending.current=''; setSidebarOpen(false); }
  function openConv(id:string){ setActiveId(id); const c=convs.find(x=>x.id===id); if(c?.campus) setCampus(c.campus); setSidebarOpen(false); }
  function removeConv(id:string){ setConvs(prev=>prev.filter(c=>c.id!==id)); if(id===activeId) setActiveId(''); }
  function submit(e:FormEvent){e.preventDefault(); void send();}
  return <div className="layout">
    {sidebarOpen && <button className="sidebar-backdrop" aria-label="Fechar conversas" onClick={()=>setSidebarOpen(false)}/>}
    <aside className={`sidebar ${sidebarOpen?'open':''}`}>
      <div className="side-brand"><span className="brand-icon"><LibraryBig size={20}/></span><strong>Bia</strong><button className="conv-del side-close" aria-label="Fechar conversas" onClick={()=>setSidebarOpen(false)}>×</button></div>
      <button className="new-chat" onClick={newChat}><RotateCcw size={15}/> Nova conversa</button>
      <div className="side-label">Conversas anteriores</div>
      <div className="conv-list">
        {convs.length===0 && <p className="side-empty">Nenhuma conversa ainda. Suas conversas ficam salvas neste aparelho.</p>}
        {convs.map(c=><div key={c.id} className={`conv-item ${c.id===activeId?'active':''}`}>
          <button className="conv-open" onClick={()=>openConv(c.id)}>{c.title||'Conversa'}</button>
          <button className="conv-del" aria-label="Apagar conversa" onClick={()=>removeConv(c.id)}>×</button>
        </div>)}
      </div>
      {campus && <div className="side-campus">Campus salvo: <strong>{campus}</strong>
        <button onClick={()=>{setCampus('');localStorage.removeItem(LS_CAMPUS);}}>trocar</button></div>}
      <button className="link-button" onClick={()=>{setSidebarOpen(false);setSettingsOpen(true);}}><Settings size={16}/> Configurações</button>
      <button className="link-button side-admin" onClick={()=>{setSidebarOpen(false);onAdmin();}}><Settings size={16}/> Administração</button>
    </aside>
    <div className="shell main-col">
      <header className="topbar">
        <button className="link-button only-mobile" onClick={()=>setSidebarOpen(!sidebarOpen)}>☰ Conversas</button>
        <span className="brand-mini"><strong>Bia</strong><small> Bibliotecas do IFCE</small></span>
        <span/>
      </header>
      <main className="chat-main">
        {messages.length===0 && <section className="hero">
          <img className="bia-logo" src={`${import.meta.env.BASE_URL}bia-logo.jpg`} alt="Bia, assistente virtual das bibliotecas do IFCE"/>
          <p className="hero-sub">Oi, eu sou a Bia. Tire dúvidas sobre as bibliotecas do IFCE, serviços, trabalhos acadêmicos e bases científicas.</p>
          <div className="suggestions"><div className="suggestions-label">Algumas perguntas para começar</div>
            <div className="suggest-grid">{STARS.map((s,i)=><button key={s} className="suggest" onClick={()=>void send(s)}>
              {i===0?<BookOpen size={18}/>:i===1?<Globe2 size={18}/>:<Bot size={18}/>}<span>{s}</span><ChevronRight size={16}/>
            </button>)}</div></div>
        </section>}
        <section className="conversation" aria-label="Conversa com a Bia" aria-live="polite">
          {messages.map((m,i)=><article key={i} className={`chat-bubble ${m.role}`}>
            {m.role==='assistant' && <img className="avatar-img" src={`${import.meta.env.BASE_URL}bia-logo.jpg`} alt=""/>}
            <div className="bubble-body"><div className="bubble-role">{m.role==='user'?'Você':'Bia'}</div><div className="bubble-text">{m.role==='assistant' ? <Markdown text={m.content}/> : m.content}</div>
            {m.sources && m.sources.length>0 && <div className="sources"><div className="sources-title">Fontes recuperadas</div>
              {m.sources.map(s=><div key={s.id} className="source"><span>[{s.id}] {s.title} {s.page?`· p. ${s.page}`:''}</span>
                {s.url?.startsWith('https://') && <a target="_blank" rel="noopener noreferrer" href={s.url} aria-label={`Abrir fonte ${s.title}`}><ExternalLink size={14}/></a>}
              </div>)}
            </div>}</div>
          </article>)}
          {busy && <div className="working"><LoaderCircle size={16} className="spin"/> Pesquisando nas fontes disponíveis...</div>}
          <div ref={end}/>
        </section>
      </main>
      <div className="composer-shell">
        <form className="composer" onSubmit={submit}>
          <input value={input} onChange={e=>setInput(e.target.value)} maxLength={2400} placeholder="Pergunte para a Bia..." aria-label="Sua pergunta"/>
          <button aria-label="Enviar pergunta" disabled={busy||!input.trim()} type="submit"><Send size={19}/></button>
        </form>
        <div className="footnote"><ShieldCheck size={14}/> A Bia usa IA e pode cometer erros. Confirme informações importantes com a biblioteca. Conversas salvas neste aparelho.</div>
      </div>
    </div>
      {settingsOpen && <div className="modal-backdrop" onClick={()=>setSettingsOpen(false)}>
        <div className="modal" role="dialog" aria-modal="true" aria-label="Configurações de acessibilidade" onClick={e=>e.stopPropagation()}>
          <div className="modal-head"><h2>Configurações</h2>
            <button className="conv-del" aria-label="Fechar configurações" onClick={()=>setSettingsOpen(false)}>×</button></div>
          <p className="muted">Ajustes de acessibilidade salvos neste aparelho.</p>
          <div className="pref"><span>Tema</span><div className="seg">
            <button className={!prefs.theme||prefs.theme==='light'?'on':''} onClick={()=>setPrefs({...prefs,theme:'light'})}>Claro</button>
            <button className={prefs.theme==='dark'?'on':''} onClick={()=>setPrefs({...prefs,theme:'dark'})}>Escuro</button></div></div>
          <div className="pref"><span>Tamanho da letra</span><div className="seg">
            {[['normal','Normal'],['grande','Grande'],['extra','Extra grande']].map(([v,l])=>
              <button key={v} className={(prefs.size||'normal')===v?'on':''} onClick={()=>setPrefs({...prefs,size:v})}>{l}</button>)}</div></div>
          <div className="pref"><span>Fonte</span><div className="seg">
            {[['padrao','Padrão'],['serifa','Com serifa'],['legivel','Mais legível']].map(([v,l])=>
              <button key={v} className={(prefs.font||'padrao')===v?'on':''} onClick={()=>setPrefs({...prefs,font:v})}>{l}</button>)}</div></div>
          <div className="pref"><span>Cor de fundo</span><div className="swatches">
            {['','#ffffff','#f7f3e8','#eef6ff','#101613'].map(c=>
              <button key={c||'auto'} aria-label={c?`Fundo ${c}`:'Fundo automático'} className={`swatch ${(prefs.bg||'')===c?'on':''}`}
                style={{background:c||'linear-gradient(135deg,#fff 50%,#101613 50%)'}} onClick={()=>setPrefs({...prefs,bg:c})}/>)}</div></div>
          <div className="pref"><span>Cor do texto</span><div className="swatches">
            {['','#14231b','#000000','#1a3a5c','#f2f7f2'].map(c=>
              <button key={c||'auto'} aria-label={c?`Texto ${c}`:'Texto automático'} className={`swatch ${(prefs.fg||'')===c?'on':''}`}
                style={{background:c||'linear-gradient(135deg,#14231b 50%,#f2f7f2 50%)'}} onClick={()=>setPrefs({...prefs,fg:c})}/>)}</div></div>
          <label className="pref-check"><input type="checkbox" checked={!!prefs.contrast}
            onChange={e=>setPrefs({...prefs,contrast:e.target.checked})}/> Alto contraste</label>
          <label className="pref-check"><input type="checkbox" checked={!!prefs.motion}
            onChange={e=>setPrefs({...prefs,motion:e.target.checked})}/> Reduzir animações</label>
          <button className="primary modal-reset" onClick={()=>setPrefs({})}>Voltar ao padrão</button>
        </div></div>}
  </div>;
}

function Admin({onExit}: {onExit:()=>void}) {
  const [token,setToken] = useState('');
  const [authed,setAuthed] = useState(false);
  const [docs,setDocs] = useState<Doc[]>([]);
  const [error,setError] = useState('');
  const [info,setInfo] = useState('');
  const [busy,setBusy] = useState(false);
  const [title,setTitle] = useState('');
  const [campus,setCampus] = useState('geral');
  const [topic,setTopic] = useState('servicos');
  const [authority,setAuthority] = useState('aprovado');
  const [file,setFile] = useState<File|null>(null);
  const [supersedes,setSupersedes] = useState(0);

  async function call(url: string, method='GET', body?: BodyInit) {
    return jsonResponse(await fetch(`${import.meta.env.VITE_API_BASE ?? ''}${url}`, {method, headers:{Authorization:`Bearer ${token}`}, body}));
  }
  async function load() {
    try {const response = await call('/api/admin/documents'); setDocs(response.documents); setAuthed(true); setError('');}
    catch(e){setError(e instanceof Error?e.message:API_ERROR);setAuthed(false);}
  }
  async function upload(e:FormEvent){ e.preventDefault(); if(!file || busy)return;
    setBusy(true);setError('');setInfo('');
    try {
      const body=new FormData(); body.append('file',file);body.append('title',title||file.name);body.append('campus',campus);
      body.append('topic',topic);body.append('authority_status',authority);body.append('source_type','documento');
      body.append('supersedes_document_id',String(supersedes));
      const result=await call('/api/admin/documents','POST',body);
      setInfo(result.warning || 'Arquivo cadastrado. Revise e publique para incluí-lo na busca.');setTitle('');setFile(null);setSupersedes(0);
      const input=document.getElementById('document-file') as HTMLInputElement; if(input)input.value='';
      await load();
    } catch(e){setError(e instanceof Error?e.message:API_ERROR);} finally{setBusy(false);}
  }
  async function action(id:number, type:'publish'|'archive'){
    if(type==='archive' && !confirm('Arquivar esta fonte? Ela deixará de ser recuperada nas próximas respostas.'))return;
    setBusy(true);setError('');setInfo('');try{await call(`/api/admin/documents/${id}/${type}`,'POST');setInfo(type==='publish'?'Documento indexado e publicado.':'Documento arquivado.');await load();}
    catch(e){setError(e instanceof Error?e.message:API_ERROR);}finally{setBusy(false);}
  }
  return <div className="shell admin-shell">
    <header className="topbar"><div className="brand"><span className="brand-icon"><Settings size={22}/></span><span><strong>Bia</strong><small>Painel de fontes</small></span></div>
      <button className="link-button" onClick={onExit}><ArrowLeft size={16}/> Voltar ao chat</button></header>
    <main className="admin-main"><h1>Gestão do conhecimento</h1><p className="muted">Cadastre documentos, revise a autoridade da fonte e publique somente o conteúdo validado. As credenciais não são salvas no navegador.</p>
      {!authed ? <div className="panel login-panel"><h2>Acesso administrativo</h2><label htmlFor="admin-token">Token de administração</label><input id="admin-token" type="password" autoComplete="off" value={token} onChange={e=>setToken(e.target.value)} placeholder="Token do ambiente"/>
        <button className="primary" onClick={()=>void load()}>Entrar</button></div> : <>
        <div className="panel"><h2><UploadCloud size={21}/> Adicionar documento</h2>
          <form onSubmit={upload} className="admin-form">
            <label>Arquivo PDF, DOCX, TXT ou MD<input id="document-file" type="file" required accept=".pdf,.docx,.txt,.md" onChange={e=>setFile(e.target.files?.[0]||null)}/></label>
            <label>Título<input value={title} onChange={e=>setTitle(e.target.value)} placeholder="Título ou identificação"/></label>
            <div className="grid-2"><label>Campus<select value={campus} onChange={e=>setCampus(e.target.value)}><option value="geral">Todos os campi (geral)</option><option value="fortaleza">Fortaleza</option><option value="juazeiro do norte">Juazeiro do Norte</option><option value="acopiara">Acopiara</option></select></label>
              <label>Classificação<select value={authority} onChange={e=>setAuthority(e.target.value)}><option value="aprovado">Regulamento confirmado</option><option value="material_didatico">Material didático</option><option value="minuta">Minuta (não publicável sem revisão)</option><option value="nao_verificado">Não verificado</option></select></label></div>
            <label>Assunto<input value={topic} onChange={e=>setTopic(e.target.value)} placeholder="ex.: emprestimos"/></label>
            <label>Substitui documento (opcional)<select value={supersedes} onChange={e=>setSupersedes(Number(e.target.value))}><option value={0}>Nenhum — nova fonte</option>{docs.filter(d=>d.status==='published'&&d.campus===campus).map(d=><option value={d.id} key={d.id}>{d.title}</option>)}</select></label>
            <button className="primary" type="submit" disabled={busy || !file}>{busy?<LoaderCircle size={17} className="spin"/>:<UploadCloud size={17}/>} Cadastrar</button>
          </form></div>
        <section className="panel"><h2><BookOpen size={21}/> Documentos cadastrados ({docs.length})</h2>
          {docs.length===0?<p className="muted">Nenhuma fonte cadastrada. Importe os documentos para começar.</p>:
          <div className="doc-list">{docs.map(d=><div className="doc-row" key={d.id}><div className="doc-title"><strong>{d.title}</strong>
            <small>Campus: {d.campus} · {d.authority_status} · {d.char_count.toLocaleString('pt-BR')} caracteres · {d.chunk_count} trechos</small>
            <span className={d.status==='published'?'status published':'status'}>{d.status==='published'?'Publicado':d.status==='archived'?'Arquivado':'Rascunho'}</span>
          </div><div className="doc-actions">{d.status==='draft' && <button disabled={busy || d.char_count<100 || ['minuta','nao_verificado'].includes(d.authority_status)} onClick={()=>void action(d.id,'publish')}><CircleCheck size={15}/> Publicar</button>}
            {d.status!=='archived' && <button disabled={busy} onClick={()=>void action(d.id,'archive')}>Arquivar</button>}
          </div></div>)}</div>}
        </section>
      </>}
      {error && <div className="alert error" role="alert"><AlertCircle size={18}/>{error}</div>}
      {info && <div className="alert success" role="status"><CircleCheck size={18}/>{info}</div>}
      <p className="muted tiny">O painel usa token único de manutenção nesta versão piloto; antes da operação institucional, implementar perfis individuais e controles adicionais.</p>
    </main>
  </div>;
}
export default App;
