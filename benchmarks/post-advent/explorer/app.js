const $=id=>document.getElementById(id);
const {entries,colors,replay,release,retiming=[]}=JSON.parse($('aoc-data').textContent);
normalize(entries);
const rawSurvey=rawRatios(entries);
normalize(retiming);
const retimeSurvey=rawRatios(retiming);
const replayRows=pairedRows(entries,replay.rows);
const releaseRows=Object.fromEntries(Object.entries(release.inputs).map(([key,rows])=>[key,pairedRows(entries,rows)]));
const defaultSeries=retimeSurvey.length?'retiming':'release';
let preferredSeries=defaultSeries;
registerRuntimeVariants(retiming);
const baseNames=Object.keys(colors).sort((a,b)=>a.localeCompare(b));
const names=[...baseNames,...runtimeStrategies.keys()].sort((a,b)=>a.localeCompare(b));
const golfMode=()=>$('golf-filter').querySelector('input:checked').value;
const nonGolf=filterGolf(entries,'exclude');
const golfed=filterGolf(entries,'only').sort((a,b)=>a.day-b.day||a.lang.localeCompare(b.lang));
const palette=Object.fromEntries(names.map(k=>[k,darkColor(colors[baseLanguage(k)])]));
const col=k=>k==='Other'?'#7e909e':state.colorMode==='language'?(palette[k]??'#7e909e'):(languageGroupColor(k,'execution')??'#7e909e');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// Reuse formatters when replacing the visible table during a transition.
const num=new Intl.NumberFormat('en-US',{maximumFractionDigits:2}).format;
const milliseconds=new Intl.NumberFormat('en-US',{maximumFractionDigits:3}).format;
const ratio=v=>!v?'—':(v>1&&v<1.005?v.toPrecision(5):v<100?v.toFixed(2):num(+v.toFixed(1)))+'×';
const lines=n=>n?num(n)+' LOC':'LOC unavailable';
const time=n=>!n?'—':n<.001?num(n*1e6)+' ns':n<1?num(n*1000)+' µs':milliseconds(n)+' ms';
const memory=n=>n?num(n/1048576)+' MiB':'—';
const buildTime=n=>!n?'—':n<1000?num(n)+' ms':num(n/1000)+' s';
const fileSize=n=>!n?'—':n<1048576?num(n/1024)+' KiB':memory(n);
const plural=(n,s)=>num(n)+' '+s+(n===1?'':'s');
const countLanguages=rows=>new Set(rows.map(r=>baseLanguage(r.lang))).size;
const surveyRoster=retimeSurvey.filter(r=>r.eligible);
const surveyPairs=surveyRoster.filter(r=>r.ms>0&&r.windows?.resident?.ms>0);
const dot=lang=>`<i class="swatch" style="--c:${col(lang)}"></i>`;
const colorName=lang=>dot(lang)+' '+esc(lang);
const dayName=d=>'Day '+d;
const tabIcon=path=>`<svg viewBox="0 0 20 20" aria-hidden="true"><path d="${path}"/></svg>`;
// Racing Car, Microsoft Fluent Emoji (High Contrast). Use the tab color and crop empty space.
// https://github.com/microsoft/fluentui-emoji/tree/main/assets/Racing%20car
/*
MIT License

Copyright (c) Microsoft Corporation.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE
*/
const raceCar=`<svg class="race-car" viewBox="1 18 30 13" aria-hidden="true">
<path d="M30 19V23.6713C29.175 22.6518 27.9136 22 26.5 22C26.331 22 26.1642 22.0093 26 22.0275V19H30Z"/>
<path d="M22.7578 29C22.2791 28.285 22 27.4251 22 26.5C22 26.331 22.0093 26.1642 22.0275 26H12.9725C12.9907 26.1642 13 26.331 13 26.5C13 27.4251 12.7209 28.285 12.2422 29H22.7578Z"/>
<path d="M8.5 30C10.433 30 12 28.433 12 26.5C12 24.567 10.433 23 8.5 23C6.567 23 5 24.567 5 26.5C5 28.433 6.567 30 8.5 30ZM8.5 28C7.67157 28 7 27.3284 7 26.5C7 25.6716 7.67157 25 8.5 25C9.32843 25 10 25.6716 10 26.5C10 27.3284 9.32843 28 8.5 28Z"/>
<path d="M26.5 30C28.433 30 30 28.433 30 26.5C30 24.567 28.433 23 26.5 23C24.567 23 23 24.567 23 26.5C23 28.433 24.567 30 26.5 30ZM26.5 28C25.6716 28 25 27.3284 25 26.5C25 25.6716 25.6716 25 26.5 25C27.3284 25 28 25.6716 28 26.5C28 27.3284 27.3284 28 26.5 28Z"/>
<path d="M21 24H22.7578C22.5513 24.3085 22.3819 24.644 22.2561 25H12.7439C12.4953 24.2965 12.0766 23.6732 11.5373 23.1796C12.3503 23.0603 13.1732 23 14 23H16L17 24H19V22C19 21.45 19.45 21 20 21C21.1354 21 22.2429 21.2658 23.2397 21.7643L21 24Z"/>
<path d="M4 26H4.02746C4.00932 26.1642 4 26.331 4 26.5C4 27.4251 4.27914 28.285 4.75777 29H2V27L4 26Z"/>
</svg>`;
const tabs={
 scatter:['Scatter',tabIcon('M3 2v15h15M7 13h.01m4-6h.01m4 3h.01m2-6h.01M6 8h.01M12 14h.01')],
 rankings:['Rankings',tabIcon('M2 10h16M5 7v6m5-8v10m5-8v6M3 5h.01m4 7h.01m8-7h.01')],
 speed:['Speed',raceCar],
 memory:['Memory',tabIcon('M5 5h10v10H5zM8 2v3m4-3v3M8 15v3m4-3v3M2 8h3m-3 4h3m10-4h3m-3 4h3M8 8h4v4H8z')],
 compile:['Compile time',tabIcon('M6 2h8M10 2v3M15 6l2-2M10 8v4l3 1M17 11.5a7 7 0 1 1-14 0 7 7 0 1 1 14 0Z')],
 binary:['Binary size',tabIcon('M4 2h8l4 4v12H4zM12 2v5h4M7 10h2v4H7zM12 10h1v4')],
 loc:['LOC',tabIcon('M7 5l-5 5 5 5m6-10 5 5-5 5M11 3 9 17')],
 histogram:['Histogram',tabIcon('M2 17h16M4 15V9h2v6m3 0V3h2v12m3 0V6h2v9')],
 pie:['Pie',tabIcon('M8 2a8 8 0 1 0 10 10H8V2zm3 0v7h7a8 8 0 0 0-7-7z')]
};
const standaloneChart=new URLSearchParams(location.search).get('embed')==='1';
const state={view:'scatter',days:new Set(DAYS),langs:new Set(names),pinned:new Set(),byCount:true,
 other:false,top:10,page:0,order:'day',asc:true,colorMode:'language',groupFilters:defaultLanguageGroups(),
 strategyMedians:new Set(Object.keys(languageGroups.execution)),pinnedStrategies:new Set(),rankingReference:''};
let model,scatterState,baseHint='';
const collapsedRuntimeGroups=new Set();
const countView=()=>['histogram','pie'].includes(state.view);
const boxView=()=>['speed','memory','compile','binary','loc'].includes(state.view);
const rankingView=()=>state.view==='rankings';
const metrics={
  compile:{title:'Compile time',axis:'Build time / fastest build',base:'fastest build',better:'Faster builds',unit:'build time'},
  binary:{title:'Binary size',axis:'Bytes / smallest binary',base:'smallest measured output',better:'Smaller binaries',unit:'binary size'},
  loc:{title:'Source length',axis:'Lines / fewest lines',base:'shortest source',better:'Fewer lines',unit:'LOC'},
  speed:{title:'Speed',axis:'Time / fastest median',better:'Faster',unit:'time'},
  memory:{title:'Peak memory',axis:'Peak RSS / lowest RSS',base:'lowest peak RSS',better:'Less memory',unit:'RSS'}
};
const timings={
  launch:{title:'Launch to exit',base:'fastest adjusted launch',description:'Process start through exit, including all input and output.'},
  resident:{title:'Resident execution',base:'fastest resident time',description:'Ready process, from input delivery to complete answers.'}
};
// Preserve a submission threshold above 12 across visits to a daily plot.
let requestedMinimum=1;
function makeModel(){
  const scope=countView()?$('scope').value:'timed';
  const golf=golfMode();
  const fullSurvey=golf==='only'?golfed:golf==='exclude'?nonGolf:entries;
  const x=$('axis-x').value,y=$('axis-y').value;
  const ranking=rankingView();
  const scatter=state.view==='scatter',speed=ranking||state.view==='speed'||(scatter&&[x,y].includes('speed'));
  const compile=state.view==='compile'||(scatter&&[x,y].includes('compile'));
  const binary=state.view==='binary'||(scatter&&[x,y].includes('binary'));
  const builds=ranking||compile||binary;
  const menu=$('compile-target');
  if(targets.has(menu.value)&&((binary&&!binaryTargets.has(menu.value))||(compile&&!compileTargets.has(menu.value))))menu.value='default';
  const choice=menu.value;
  const target=ranking||!builds?'all':choice!=='default'?choice:binary?'native':'standard';
  const fastest=!ranking&&!countView()&&$('comparison').value==='fastest';
  const window=!ranking&&(speed||fastest)?$('timing').value:'launch';
  const canPair=speed&&(!scatter||[x,y].includes('loc'));
  const canAdjust=(speed||fastest)&&window==='launch';
  const canRelease=canPair||state.view==='loc';
  const series=preferredSeries==='retiming'&&retimeSurvey.length?'retiming':preferredSeries==='release'&&canRelease?'release':preferredSeries==='paired'&&canPair?'paired':
    preferredSeries==='adjusted'&&canAdjust?'adjusted':'raw';
  const current=series==='release',paired=current||series==='paired',retimed=series==='retiming';
  const dataset=$('dataset-input').value;
  const population=retimed?retimeSurvey:current?releaseRows[dataset]:paired?replayRows:rawSurvey;
  const source=series==='adjusted'?fullSurvey:filterGolf(population,golf);
  const reviewed=series==='adjusted'?golfed:filterGolf(population,'only');
  const days=r=>state.days.has(r.day);
  const metricScope=retimed&&!countView()?'eligible':scope;
  const splitRuntimes=!countView();
  const split=r=>splitRuntimes&&r.runtime?{...r,lang:runtimeAlias(r)}:r;
  const base=eligibleRows(source,metricScope).map(split);
  const inGroups=r=>state.groupFilters.execution.has(rowLanguageGroup(r));
  const filteredBase=base.filter(inGroups);
  const filtered=state.groupFilters.execution.size!==Object.keys(languageGroups.execution).length;
  const measurements=group=>selectBuilds(timingRows(group,window),target);
  const measured=measurements(base);
  const required=boxView()?state.view:null;
  const visible=group=>scatter?project(group,x,y):required?group.filter(r=>r[required]>0):group;
  const select=group=>fastest?fastestPerDay(group,baseLanguage):group;
  const chosen=select(measured);
  const pool=visible(chosen);
  const selectedDays=pool.filter(days);
  const coverageRows=fastest?visible(measured).filter(days):selectedDays;
  const omitted=chosen.filter(days).length-selectedDays.length;
  const flagged=golf==='only'?selectedDays:visible(select(measurements(eligibleRows(reviewed,metricScope)))).filter(days);
  const daily=ranking||fastest||boxView()&&$('aggregation').value==='day';
  const label=daily?'Minimum measured days':countView()?'Minimum submissions':'Minimum measured entries';
  $('minimum-label').textContent=label;
  $('minimum-label').title=daily?'Count distinct selected days with a measurement.':
    scatter?'Count submissions with both selected measurements.':'Count submissions present in this view.';
  $('min-value').setAttribute('aria-label',label+' value');
  const maximum=daily?DAYS.length:50,minimum=Math.min(requestedMinimum,maximum);
  for(const input of [$('minimum'),$('min-value')]){
    input.max=maximum;
    input.value=minimum;
  }
  const rankAll=ranking?rankingSeries(base,state.days,minimum,$('full-season').checked,choice,$('ranking-statistic').value):null;
  const ranks=ranking&&filtered?rankingSeries(base,state.days,minimum,$('full-season').checked,choice,$('ranking-statistic').value,inGroups):rankAll;
  const ungrouped=ranking?rankingLanguages(rankAll,base,state.days):byLanguage(pool,state.days,minimum,$('full-season').checked,daily);
  const all=!filtered?ungrouped:ranking?rankingLanguages(ranks,filteredBase,state.days):byLanguage(visible(select(measured.filter(inGroups))),state.days,minimum,$('full-season').checked,daily);
  const active=new Map([...all].filter(([lang])=>state.langs.has(lang)));
  const rows=[...active.values()].flat();
  const summaries=[...active].map(([lang,bucket])=>summarize(lang,bucket,scatter));
  const byKey=new Map(selectedDays.map(r=>[r.key,r]));
  const timing={...timings[window]};
  if(window==='launch'&&series!=='adjusted')timing.base='lowest raw launch median';
  if(window==='resident'&&paired)timing.description='After the readiness byte, through the final stdout read.';
  const axis=k=>({...metrics[k],...(k==='speed'?timing:{})});
  return {scope,daily,fastest,coverageRows,all,ungrouped,active,rows,ranks,omitted,summaries,selectedDays,counts:countsByLanguage(active),byKey,flagged,golf,
    speed,builds,compile,binary,target,window,timing,series,paired,current,retimed,dataset,population,canRelease,canPair,canAdjust,x:axis(x),y:axis(y),available:measured.filter(days).length,total:(retimed?source.filter(r=>r.eligible):base).filter(days).length};
}
function rail(){
  const q=$('search').value.toLowerCase().trim(),isPlot=state.view==='scatter';
  const counts=new Map([...model.all].map(([lang,rows])=>[lang,sampleCount(rows,model.daily)]));
  const groups=new Map();
  for(const lang of names){
    if(!model.all.has(lang))continue;
    const parent=baseLanguage(lang),list=groups.get(parent)??[];
    list.push(lang);groups.set(parent,list);
  }
  const total=members=>sampleCount(members.flatMap(l=>model.all.get(l)),model.daily);
  const sorted=[...groups].filter(([parent,members])=>parent.toLowerCase().includes(q)||members.some(l=>l.toLowerCase().includes(q)));
  if(state.byCount)sorted.sort((a,b)=>total(b[1])-total(a[1])||a[0].localeCompare(b[0]));
  else sorted.sort((a,b)=>a[0].localeCompare(b[0]));
  $('language-count').textContent=`${new Set([...model.active.keys()].map(baseLanguage)).size}/${groups.size}`;
  $('sort-lang').textContent=state.byCount?'By entries ↓':'Name A–Z';
  $('list-hint').textContent=model.daily?'Measured days':isPlot?'Entries · pin σ':'Entries';
  const list=$('languages'),pos=list.scrollTop;
  function languageRow(l,label=l,child=false){
    const checked=state.langs.has(l),rs=model.all.get(l),a=esc(l),name=esc(label);
    return `<div class="lang ${checked?'':'off'} ${child?'runtime-child':''}" data-rail="${a}" style="--c:${col(l)}">
      <input type="checkbox" data-lang="${a}" aria-label="Show ${a}" ${checked?'checked':''}>
      <button class="language-name" data-language-overview="${a}" title="Explore ${a}">${dot(l)}<span>${name}</span></button>
      <button class="count" data-inspect="${a}" aria-label="Inspect ${a} submissions" title="View submissions">${counts.get(l)}</button>
      ${isPlot?`<button class="oval" aria-pressed="${state.pinned.has(l)}" aria-label="Pin ${a} ellipses" title="${rs.filter(r=>r.x).length<2?'Needs two points':'Pin covariance ellipses'}" data-pin="${a}" ${rs.filter(r=>r.x).length<2?'disabled':''}><svg viewBox="0 0 22 18"><ellipse cx="11" cy="9" rx="9" ry="5"/></svg></button>`:''}</div>`;
  }
  const grouped=sorted.map(([parent,members])=>{
    if(members.length===1&&members[0]===parent)return languageRow(parent);
    const name=esc(parent),shown=members.filter(l=>parent.toLowerCase().includes(q)||l.toLowerCase().includes(q));
    const checked=members.every(l=>state.langs.has(l)),mixed=!checked&&members.some(l=>state.langs.has(l));
    const expanded=!collapsedRuntimeGroups.has(parent)||!!q;
    return `<div class="runtime-group" data-runtime-group="${name}"><div class="lang runtime-parent ${!checked&&!mixed?'off':''}">
      <input type="checkbox" data-runtime-parent="${name}" data-mixed="${mixed}" aria-label="Show all ${name} runtimes" ${checked?'checked':''}>
      <button class="language-name" data-language-overview="${name}" title="Explore all ${name} runtimes"><i class="swatch" style="--c:${palette[parent]??'#7e909e'}"></i><span>${name}</span></button>
      <span class="count" title="Total measured entries">${total(members)}</span>
      <button type="button" class="runtime-disclosure" data-runtime-disclosure="${name}" aria-expanded="${expanded}" aria-label="${expanded?'Collapse':'Expand'} ${name} runtimes"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3 10 8 5 13"/></svg></button></div>
      <div class="runtime-children" ${expanded?'':'hidden'}>${shown.map(l=>languageRow(l,l===parent?'Default':l.slice(parent.length+3),true)).join('')}</div></div>`;
  });
  const html=grouped.join('')||'<p class="quiet">No languages match these filters.</p>';
  if(html!==rail.last){
    list.innerHTML=html;
    rail.last=html;
    if(pos)list.scrollTop=pos;
  }
  for(const el of list.querySelectorAll('[data-runtime-parent]'))el.indeterminate=el.dataset.mixed==='true';
}
function strategyRail(){
  const panel=$('strategy-controls');
  panel.hidden=state.view!=='scatter'||state.colorMode!=='execution';
  if(panel.hidden)return;
  const strategies=executionStrategySummaries(model.summaries);
  const byId=new Map(strategies.map(s=>[s.id,s]));
  const html=Object.entries(languageGroups.execution).map(([id,g])=>{
    const summary=byId.get(id),checked=state.strategyMedians.has(id),pinned=state.pinnedStrategies.has(id);
    const label=esc(g.label),enabled=!!summary;
    return `<div class="lang strategy-row ${checked?'':'off'}" data-strategy-rail="${id}" style="--c:${g.color}">
      <input type="checkbox" data-strategy-visible="${id}" aria-label="Show ${label} median" ${checked?'checked':''} ${enabled?'':'disabled'}>
      <button class="language-name" data-strategy="${id}" ${enabled?'':'disabled'} title="Inspect ${label} median"><i class="swatch"></i><span>${label}</span></button>
      <span class="count" title="Language runtimes">${summary?.members.length??0}</span>
      <button class="oval" data-strategy-pin="${id}" aria-pressed="${pinned}" aria-label="Pin ${label} ellipses" title="${(summary?.members.length??0)<2?'Needs two language medians':'Pin covariance ellipses'}" ${(summary?.members.length??0)<2?'disabled':''}><svg viewBox="0 0 22 18" aria-hidden="true"><ellipse cx="11" cy="9" rx="9" ry="5"/></svg></button></div>`;
  }).join('');
  const list=$('strategy-list');if(list.innerHTML!==html)list.innerHTML=html;
}
function renderGroups(){
  strategyRail();
  for(const [dimension,groups] of Object.entries(languageGroups)){
    const enabled=state.groupFilters[dimension];
    $(dimension+'-selection').textContent=`${enabled.size}/${Object.keys(groups).length}`;
    const counts=Object.fromEntries(Object.keys(groups).map(id=>[id,0]));
    for(const [lang,rows] of model.ungrouped){
      for(const group of new Set(rows.map(r=>rowLanguageGroup(r))))counts[group]++;
    }
    const options=Object.entries(groups).map(([id,g])=>`<label class="group-option" title="${esc(g.label)}"><input type="checkbox" data-group="${dimension}" data-category="${id}" ${enabled.has(id)?'checked':''}><i class="swatch" style="--c:${g.color}"></i><span>${esc(g.label)}</span><small>${counts[id]}</small></label>`).join('');
    const html=`<div class="row group-actions"><span>Strategies</span><div><button class="link" data-group-action="all" data-dimension="${dimension}">All</button><button class="link" data-group-action="none" data-dimension="${dimension}">None</button></div></div>${options}`;
    const elem=$(dimension+'-groups');if(elem.innerHTML!==html)elem.innerHTML=html;
  }
  const mode=state.colorMode,legend=$('group-legend');
  legend.hidden=mode==='language';
  if(mode==='language'){legend.replaceChildren();return;}
  const counts=new Map();for(const lang of model.ungrouped.keys()){
    const group=languageGroup(lang,mode);counts.set(group,(counts.get(group)??0)+1);
  }
  legend.innerHTML=Object.entries(languageGroups[mode]).filter(([id])=>counts.has(id)).map(([id,g])=>`<button type="button" class="group-chip" data-toggle-group="${mode}" data-category="${id}" aria-pressed="${state.groupFilters[mode].has(id)}" title="Toggle ${esc(g.label)} · Shift-click to isolate"><i class="swatch" style="--c:${g.color}"></i>${esc(g.label)} <small>${counts.get(id)}</small></button>`).join('');
}
function render(resetPage=true,resetCamera=true){
  if(resetPage){state.page=0;state.other=false}
  clearHover();model=makeModel();
  if(resetCamera&&(state.view!=='scatter'||model.rows.length))scatterViewport=null;
  const {rows,active,all}=model;
  $('golf-count').textContent=model.flagged.length;
  $('golf-count').disabled=!model.flagged.length;
  const langCount=countLanguages(rows);
  const represented=new Set(rows.map(r=>r.day)).size;
  $('summary').innerHTML=`<b>${num(rows.length)}</b> ${countView()||rankingView()?'submissions':'measurements'}<i>·</i><b>${langCount}</b> language${langCount===1?'':'s'}<i>·</i><b>${represented}</b> of ${DAYS.length} days`;
  const selected=[...state.days].sort((a,b)=>a-b);
  $('standalone-summary').textContent=$('summary').textContent.replaceAll('·',' · ')+
    (selected.length&&selected.length!==DAYS.length?' · '+(selected.length===1?'Day ':'Days ')+selected.join(', '):'');
  $('filters-toggle').textContent=`Filters · ${plural(state.days.size,'day')} · ${plural(langCount,'language')}`;
  for(const button of $('days').children)button.setAttribute('aria-pressed',state.days.has(+button.dataset.day));
  for(const button of $('tabs').children)button.setAttribute('aria-pressed',state.view===button.dataset.view);
  $('measure-tools').hidden=countView();
  $('comparison-tool').hidden=countView()||rankingView();
  $('rankings-tools').hidden=!rankingView();
  $('target-tool').hidden=!model.builds;
  if(model.builds){
    const options=$('compile-target').options;
    options[0].textContent=rankingView()?'Default build targets':model.binary?'Native executables':'Standard builds';
    for(const opt of options)opt.hidden=(targets.has(opt.value)&&((model.binary&&!binaryTargets.has(opt.value))||(model.compile&&!compileTargets.has(opt.value))))||(model.binary&&opt.value==='native'&&options.selectedIndex===0);
  }
  $('axis-tools').hidden=state.view!=='scatter';
  $('timing-tool').hidden=rankingView()||(!model.speed&&!model.fastest);
  $('series-tool').hidden=!(model.speed||model.fastest||model.canRelease||retimeSurvey.length);
  $('series').querySelector('[value="retiming"]').disabled=!retimeSurvey.length;
  $('input-tool').hidden=!model.current;
  $('series').querySelector('[value="release"]').disabled=!model.canRelease;
  $('series').querySelector('[value="paired"]').disabled=!model.canPair;
  $('series').querySelector('[value="adjusted"]').disabled=!model.canAdjust;
  $('evidence').textContent=model.retimed?'Survey details':model.current?'Compare timings':'Compare builds';
  $('series').value=model.series;
  const note=$('study-note');
  note.classList.toggle('survey',!model.paired&&!model.retimed);
  note.classList.toggle('final',model.retimed);
  // Keep historical caveats ahead of those plots. The final survey has a compact footer.
  const anchor=model.retimed?$('caption'):document.querySelector('.chart-card .title');
  if(anchor.nextElementSibling!==note)anchor.after(note);
  $('study-caption').innerHTML=model.retimed?'<strong>Final survey</strong> · Dec 22, 2026':model.current?releaseCaption():model.paired
    ? '<strong>Dec 15 replay · '+esc(replay.cpu)+'</strong> &nbsp; '+replay.rounds+' rounds per window. Restricted Mech compiler. 33 of 34 finalists passed both inputs. Select Historical · raw for the original survey.'
    : '<strong>Historical survey</strong> &nbsp; Includes tuned Mech builds and unverified historical timings. '+
      (model.series==='adjusted'?'Ratios use batch controls. Times are raw.':model.speed&&!model.canPair?
        'The replay covers speed and LOC only. Build and runtime samples can come from different binaries.':
        'Rankings can change with the timing batch.');
  $('coverage').hidden=countView()||rankingView()||(!model.retimed&&!model.builds&&model.window==='launch');
  if(!$('coverage').hidden){
    const langs=countLanguages(model.coverageRows);
    $('coverage').title='Measured for the selected days, metrics and target, before comparison, minimum and language filters';
    $('coverage').textContent=num(model.coverageRows.length)+' of '+num(model.total)+(model.retimed?' eligible submissions · ':' timed submissions · ')+plural(langs,'language');
  }
  $('scatter-tools').hidden=state.view!=='scatter';
  $('box-tools').hidden=!boxView();
  $('aggregation').disabled=model.fastest;
  $('aggregation').parentElement.hidden=model.fastest;
  $('count-tools').hidden=!countView();
  $('scale-tool').hidden=state.view==='pie';
  $('pie-tool').hidden=state.view!=='pie';
  renderGroups();rail();draw();renderTable();syncLocation();
}
function hint(s){baseHint=s;$('readout').textContent=s}
function empty(s){$('empty').textContent=s;$('empty').hidden=false}
function draw(keep=false,animate=true){
  const previous=scatterState;
  if(previous?.frame!=null)cancelAnimationFrame(previous.frame);
  clearHover();scatterState=null;
  const wrap=$('chart-wrap'),prev=wrap.scrollTop;
  wrap.replaceChildren();$('empty').hidden=true;$('caption').replaceChildren();
  const view=state.view;
  $('density-legend').hidden=view!=='scatter'||$('show-density').value==='off'||!model.rows.length;
  if(view==='scatter') renderScatter(animate?previous:null);
  else if(rankingView()) renderRankings();
  else if(boxView()) renderRanks(view);
  else if(view==='pie') renderPie();
  else renderRanks('histogram');
  if(model.fastest)$('subtitle').textContent='Fastest '+model.timing.title.toLowerCase()+' per language/day · '+$('subtitle').textContent;
  if(model.golf!=='all'){
    const subset=model.golf==='only'?'Golfed only':'No golf';
    $('subtitle').textContent=subset+' · '+$('subtitle').textContent;
  }
  if(!model.rows.length) empty(!state.days.size?'Select a day to begin.':model.window!=='launch'&&model.available===0?'No '+model.timing.title.toLowerCase()+' measurements for the selected days. Try a different day or timing.':'No matching submissions. Adjust the filters or reset all.');
  if(prev)wrap.scrollTop=keep?prev:0;
}
function selectLanguage(lang,action){
  const related=runtimeStrategies.has(lang)?[lang]:[lang,...[...runtimeStrategies].filter(([,v])=>v.parent===lang).map(([k])=>k)];
  if(action==='only') state.langs=new Set(related);
  else if(action==='pin'){
    if(state.pinned.has(lang))state.pinned.delete(lang);
    else {state.pinned.add(lang);state.langs.add(lang);if($('sigma').value==='off')$('sigma').value='both'}
  }else if(state.langs.has(lang)) related.forEach(k=>state.langs.delete(k));
  else related.forEach(k=>state.langs.add(k));
  render();
}
function setMinimum(n){
  const slider=$('minimum');
  requestedMinimum=Math.max(1,Math.min(+slider.max,Math.round(n)||1));
  render();
}
function reset(){
  requestedMinimum=1;
  Object.assign(state,{days:new Set(DAYS),langs:new Set(names),pinned:new Set(),byCount:true,top:10,order:'day',asc:true,colorMode:'language',groupFilters:defaultLanguageGroups(),strategyMedians:new Set(Object.keys(languageGroups.execution)),pinnedStrategies:new Set(),rankingReference:''});
  for(const el of document.querySelectorAll('select,input')){
    if(el.id==='series')continue; // Reset filters within the selected study.
    if(el.tagName==='SELECT')el.selectedIndex=Math.max(0,[...el.options].findIndex(o=>o.defaultSelected));
    else if(el.type==='checkbox'||el.type==='radio')el.checked=el.defaultChecked;
    else el.value=el.defaultValue;
  }
  $('languages').scrollTop=0;
  render();
}
