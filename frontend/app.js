/* Jarvis frontend. Configure API_BASE to point at your Python backend.
   Expected endpoints:
   GET  /api/articles -> { articles: [{id,title,source,category,published,summary,url}] }
   GET  /api/stats    -> { articles, sources, subjects }
   GET  /api/health   -> { status: "ok", model: "qwen3:8b" }
   POST /api/ask      -> { answer: "..." }
   POST /api/lesson   -> { lesson: "..." }

   If these endpoints are not implemented yet, the UI falls back to sample data
   and direct Ollama calls from the browser (only suitable for local development).
*/
const CONFIG = {
  API_BASE: "",
  OLLAMA_BASE: "http://localhost:11434",
  OLLAMA_MODEL: "qwen3",
  USE_DIRECT_OLLAMA: false
};

const sampleArticles = [
 {title:"India's semiconductor ambitions enter a new phase",source:"The Hindu",category:"Engineering & Industry",published:"Today",summary:"A look at the supply chain, talent, capital intensity and strategic dependencies behind semiconductor manufacturing."},
 {title:"How monsoon variability reshapes India's water security",source:"NASA Earth Observatory",category:"Geography & Environment",published:"Today",summary:"Connects atmospheric circulation, ocean temperatures, agriculture and regional water management."},
 {title:"AI infrastructure spending and the economics of compute",source:"BBC Business",category:"Economics & Finance",published:"Today",summary:"Why data-centre investment depends on chips, energy, networks, capital expenditure and demand forecasts."},
 {title:"A new observation offers clues about galaxy formation",source:"ScienceDaily",category:"Science & Technology",published:"Yesterday",summary:"A research update with foundational context on gravity, light, stellar evolution and observational limits."},
 {title:"The strategic geography of the Indian Ocean",source:"Jarvis Knowledge",category:"Geography & Environment",published:"Yesterday",summary:"Trade routes, chokepoints, ports and maritime security shape the region's economic importance."},
 {title:"What a central bank actually controls",source:"RBI",category:"Economics & Finance",published:"Yesterday",summary:"A primer on monetary policy, liquidity, inflation expectations and the transmission mechanism."},
 {title:"The evolution of India's railway network",source:"Indian Express",category:"History & Civilization",published:"Yesterday",summary:"How geography, colonial-era infrastructure, industrial policy and public investment shaped the rail network."},
 {title:"Why energy storage is central to the clean-energy transition",source:"BBC Science",category:"Engineering & Industry",published:"2 days ago",summary:"Intermittency, grid balancing, battery chemistry and the economics of electricity storage."},
 {title:"The basics of ocean currents and global climate",source:"NOAA",category:"Geography & Environment",published:"2 days ago",summary:"A foundational look at heat transport, salinity, wind and the global ocean circulation system."}
];
const subjects = [
 ["01","Science & Technology","Physics, biology, space, computing and emerging research.","⚛"],
 ["02","Geography & Environment","Places, climate, resources, ecosystems and spatial relationships.","⌖"],
 ["03","History & Civilization","Timelines, institutions, ideas, cultures and long-term change.","▤"],
 ["04","Economics & Finance","Markets, money, trade, productivity, policy and incentives.","◒"],
 ["05","Politics & Geopolitics","States, power, diplomacy, conflict, governance and strategy.","♜"],
 ["06","Engineering & Industry","Infrastructure, manufacturing, energy, transport and technology systems.","⚙"],
 ["07","India & Tamil Nadu","Indian public policy, institutions, economy, geography and regional developments.","✧"]
];
let articles = [];
const $ = (s,root=document)=>root.querySelector(s);
const $$ = (s,root=document)=>[...root.querySelectorAll(s)];

function escapeHTML(value="") { return String(value).replace(/[&<>"']/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function setStatus(ok,label){const dot=$("#statusDot");dot.className="status-dot "+(ok?"online":"offline");$("#connectionLabel").textContent=label;$("#ollamaStatus").textContent=label;}
function goTo(page){$$('.page').forEach(p=>p.classList.toggle('active',p.id===`page-${page}`));$$('.nav-item').forEach(b=>b.classList.toggle('active',b.dataset.page===page));const names={overview:"Overview",briefing:"Today's briefing",news:"News intelligence",ask:"Ask Jarvis",subjects:"World & subjects",learning:"Learning studio",system:"System monitor"};$("#breadcrumb").innerHTML=`${names[page]} <span>/</span> ${page==='overview'?'Daily briefing':'Jarvis workspace'}`;if(page==='briefing')renderBriefing();window.scrollTo({top:0,behavior:'smooth'});}
function storyCard(a){return `<article class="story-card"><div class="story-meta">${escapeHTML(a.source||'Unknown source')}　·　${escapeHTML(a.category||'Unclassified')}　·　${escapeHTML(a.published||'')}</div><div class="story-title">${escapeHTML(a.title)}</div><div class="story-summary">${escapeHTML(a.summary||'No summary available.')}</div>${a.url?`<a class="tag" href="${escapeHTML(a.url)}" target="_blank" rel="noopener">OPEN SOURCE ↗</a>`:`<span class="tag">${escapeHTML(a.category||'NEWS')}</span>`}</article>`;}
function render(){
 const sources=[...new Set(articles.map(a=>a.source||'Unknown'))].sort();const cats=[...new Set(articles.map(a=>a.category||'Unclassified'))].sort();
 $("#metricArticles").textContent=articles.length;$("#metricSources").textContent=sources.length;$("#metricSubjects").textContent=cats.length;
 const todaysBriefing=articles.filter(a=>a.analyzed_today&&a.analysis?.headline_summary);
 $("#overviewStories").innerHTML=todaysBriefing.length?todaysBriefing.slice(0,3).map(a=>`<article class="briefing-preview"><div class="story-meta">${escapeHTML(a.source)} · ${escapeHTML(a.category)}</div><h3>${escapeHTML(a.title)}</h3><p>${escapeHTML(a.analysis.headline_summary)}</p><button class="text-link" data-goto="briefing">Read full insight →</button></article>`).join(''):'<div class="briefing-preview-empty"><span class="briefing-spark">✦</span><h3>No briefing yet today</h3><p>Build today’s briefing to turn your latest stories into clear, connected insights.</p><button class="btn btn-primary" data-build-briefing>Build today’s briefing</button></div>';
 $$("[data-goto]",$("#overviewStories")).forEach(b=>b.addEventListener('click',()=>goTo(b.dataset.goto)));
 const buildBrief=$("#overviewStories [data-build-briefing]");if(buildBrief)buildBrief.addEventListener('click',()=>runBackendTask('run'));
 const counts=cats.map(c=>[c,articles.filter(a=>(a.category||'Unclassified')===c).length]).sort((a,b)=>b[1]-a[1]).slice(0,7);const max=Math.max(1,...counts.map(x=>x[1]));
 $("#categoryBars").innerHTML=counts.map(([name,n])=>`<div><div class="bar-label"><span>${escapeHTML(name)}</span><b>${n}</b></div><div class="bar-track"><div class="bar-fill" style="width:${n/max*100}%"></div></div></div>`).join('');
 $("#sourceFilter").innerHTML='<option value="all">All sources</option>'+sources.map(s=>`<option value="${escapeHTML(s)}">${escapeHTML(s)}</option>`).join('');
 $("#categoryFilter").innerHTML='<option value="all">All subjects</option>'+cats.map(c=>`<option value="${escapeHTML(c)}">${escapeHTML(c)}</option>`).join('');
 $("#lessonTopic").innerHTML=articles.map((a,i)=>`<option value="${i}">${escapeHTML(a.title)}</option>`).join('');
 renderNews();
 renderBriefing();
 $("#dbArticleCount").textContent=articles.length;$("#dbSourceCount").textContent=sources.length;$("#dbStatus").textContent="Articles loaded into the interface.";
}
function renderBriefing(){const ready=articles.filter(a=>a.analyzed_today&&a.analysis?.headline_summary);const host=$("#briefingStories");if(!host)return;$("#briefingMeta").textContent=ready.length?`${ready.length} stories · ${new Intl.DateTimeFormat(undefined,{dateStyle:"full"}).format(new Date())}`:"";if(!ready.length){host.innerHTML='<div class="panel briefing-empty"><div class="chat-symbol">✦</div><h2>No briefing generated today</h2><p>Build a fresh briefing to see analyzed stories, why they matter, and the foundational ideas they connect to.</p><button class="btn btn-primary" data-build-briefing>Collect stories and build today’s briefing</button></div>';host.querySelector('[data-build-briefing]').addEventListener('click',()=>runBackendTask('run'));return;}host.innerHTML=ready.map((a,i)=>{const x=a.analysis||{};const section=(title,value)=>value?`<section class="briefing-section"><h3>${title}</h3><p>${escapeHTML(value)}</p></section>`:'';const list=(title,items)=>Array.isArray(items)&&items.length?`<section class="briefing-section"><h3>${title}</h3><ul>${items.map(v=>`<li>${escapeHTML(v)}</li>`).join('')}</ul></section>`:'';return `<article class="panel briefing-story"><div class="eyebrow">${String(i+1).padStart(2,'0')} · ${escapeHTML(a.source||'Source')} · ${escapeHTML(a.category||'Unclassified')}</div><h2>${escapeHTML(a.title)}</h2>${section('In one minute',x.headline_summary)}${section('What happened',x.what_happened)}${section('Why it matters',x.why_it_matters)}${list('Connect to foundational knowledge',x.static_connections)}${list('Key concepts',x.key_concepts)}${list('Test yourself',x.questions)}${x.confidence_note?`<div class="briefing-note">Evidence note: ${escapeHTML(x.confidence_note)}</div>`:''}<a class="tag" href="${escapeHTML(a.url||'#')}" target="_blank" rel="noopener">OPEN ORIGINAL SOURCE →</a></article>`;}).join('');}
function renderNews(){const q=$("#searchInput").value.toLowerCase();const s=$("#sourceFilter").value;const c=$("#categoryFilter").value;const filtered=articles.filter(a=>(s==='all'||a.source===s)&&(c==='all'||a.category===c)&&(`${a.title} ${a.summary} ${a.source} ${a.category}`).toLowerCase().includes(q));$("#newsCount").textContent=`${filtered.length} STORIES`;$("#newsStories").innerHTML=filtered.length?filtered.map(storyCard).join(''):'<div class="panel">No stories match those filters.</div>';}
async function api(path,options={}){const response=await fetch(`${CONFIG.API_BASE}${path}`,{headers:{'Content-Type':'application/json',...(options.headers||{})},...options});if(!response.ok)throw new Error(`${response.status} ${response.statusText}`);return response.json();}
async function loadBackend(){try{const data=await api('/api/articles');articles=Array.isArray(data)?data:(data.articles||[]);render();return true;}catch(e){console.info('Backend articles unavailable.',e.message);articles=[];render();return false;}}
async function checkOllama(){try{const data=await api('/api/health');CONFIG.OLLAMA_BASE=data.ollama;CONFIG.OLLAMA_MODEL=data.model;$("#dbStatus").textContent="Connected to local SQLite database.";setStatus(data.model_available, data.model_available ? `${data.model} · model available` : (data.ollama_available ? `${data.model} · model not installed` : "Ollama unavailable"));$("#modelLabel").textContent=data.model;$("#modelMetric").textContent=data.model+" · Ollama";$("#ollamaEndpoint").textContent=data.ollama;$("#ollamaModel").textContent=data.model;return true;}catch(e){setStatus(false,"Local backend unavailable");$("#ollamaEndpoint").textContent="Start with python serve_frontend.py";$("#ollamaModel").textContent="Unavailable";$("#dbStatus").textContent="Local backend is not responding.";return false;}}
async function askLocal(question){
 // Prefer your own API if it exists; otherwise call Ollama directly for local development.
 try{const data=await api('/api/ask',{method:'POST',body:JSON.stringify({question})});return data.answer||data.response||JSON.stringify(data);}catch(apiError){if(!CONFIG.USE_DIRECT_OLLAMA)throw apiError;}
 const context=articles.slice(0,35).map(a=>`- ${a.title} | ${a.source} | ${a.category} | ${a.summary||''}`).join('\n');
 const res=await fetch(`${CONFIG.OLLAMA_BASE}/api/chat`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model:CONFIG.OLLAMA_MODEL,stream:false,messages:[{role:'system',content:'You are Jarvis, a careful personal learning assistant. Separate established facts from interpretation. Do not invent citations. If the supplied context is insufficient, say what is missing. Explain foundations and connect relevant subjects.'},{role:'user',content:`QUESTION:\n${question}\n\nRECENT NEWS CONTEXT:\n${context}`}],options:{temperature:0.3}})});
 if(!res.ok)throw new Error(`Ollama request failed: ${res.status} ${res.statusText}`);const data=await res.json();return data.message?.content||'The model returned an empty response.';
}
function addMessage(role,text){const el=document.createElement('div');el.className=`message ${role}`;el.innerHTML=`<div class="message-label">${role==='user'?'YOU':'Jarvis · QWEN'}</div>${escapeHTML(text)}`;$("#chatMessages").append(el);el.scrollIntoView({behavior:'smooth',block:'nearest'});return el;}
async function submitQuestion(question){if(!question.trim())return;addMessage('user',question);const pending=addMessage('assistant','Thinking…');try{const answer=await askLocal(question);pending.innerHTML=`<div class="message-label">Jarvis · QWEN</div>${escapeHTML(answer)}`;}catch(e){pending.innerHTML=`<div class="message-label">CONNECTION ISSUE</div>${escapeHTML(e.message)}<br><br>Check that Ollama is running and that the browser can reach its local API. If your browser blocks cross-origin requests, route this through your Python backend instead.`;}}
async function runBackendTask(kind){const buttons=[$("#collectFeeds"),$("#buildBriefing"),$("#briefingAction")];buttons.forEach(b=>b.disabled=true);try{await api("/api/task",{method:"POST",body:JSON.stringify({kind})});const poll=setInterval(async()=>{try{const s=await api("/api/status");if(!s.running){clearInterval(poll);buttons.forEach(b=>b.disabled=false);await loadBackend();if(s.message.startsWith("Task failed:"))alert(s.message);else alert(s.message||"Task complete.");}}catch(e){clearInterval(poll);buttons.forEach(b=>b.disabled=false);alert(e.message);}},1600);}catch(e){buttons.forEach(b=>b.disabled=false);alert(e.message);}}
function renderSubjects(){$("#subjectGrid").innerHTML=subjects.map(([n,t,d,icon])=>`<article class="subject-card"><div class="subject-number">SUBJECT ${n}</div><div class="subject-watermark">${icon}</div><h2>${t}</h2><p>${d}</p></article>`).join('');}
async function createLesson(){const idx=Number($("#lessonTopic").value||0);const a=articles[idx];if(!a){$("#lessonOutput").textContent="Load your local articles first.";return;}const level=$("#lessonLevel").value;const output=$("#lessonOutput");output.textContent="Building your lesson with the local model…";try{const data=await api("/api/lesson",{method:"POST",body:JSON.stringify({topic:a.title,level})});output.textContent=data.lesson||data.answer||"No lesson returned.";}catch(e){output.textContent="Could not create lesson: "+e.message;}}

// Navigation and interactions
$$(".nav-item").forEach(b=>b.addEventListener('click',()=>goTo(b.dataset.page)));
$$('[data-goto]').forEach(b=>b.addEventListener('click',()=>goTo(b.dataset.goto)));
$("#searchInput").addEventListener('input',renderNews);$("#sourceFilter").addEventListener('change',renderNews);$("#categoryFilter").addEventListener('change',renderNews);
$("#askForm").addEventListener('submit',e=>{e.preventDefault();const input=$("#questionInput");const q=input.value.trim();input.value='';submitQuestion(q);});
$$('.prompt-suggestion').forEach(b=>b.addEventListener('click',()=>{const q=b.textContent.trim();goTo('ask');$("#questionInput").value=q;$("#questionInput").focus();}));
$("#createLesson").addEventListener('click',createLesson);$("#testOllama").addEventListener('click',checkOllama);$("#refreshBtn").addEventListener('click',async()=>{await loadBackend();await checkOllama();});
$("#todayLabel").textContent=new Intl.DateTimeFormat(undefined,{weekday:'short',day:'2-digit',month:'short',year:'numeric'}).format(new Date()).toUpperCase();
$("#briefingAction").addEventListener("click",()=>runBackendTask("run"));$("#collectFeeds").addEventListener("click",()=>runBackendTask("collect"));$("#buildBriefing").addEventListener("click",()=>runBackendTask("run"));
renderSubjects();render();loadBackend();checkOllama();
