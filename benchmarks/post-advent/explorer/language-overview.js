// A shareable language page uses the full eligible population of the chosen
// dataset, independent of the explorer's day, language and golf filters.
let overviewLanguage=null,overviewSelected=null,overviewRows=[],overviewField=[];
const overviewSort={order:'day',asc:true};
const overviewColumns={day:'Day',author:'Author',url:'Post',source:'Code',loc:'LOC',ms:'Launch',residentMs:'Resident',rss:'Peak RSS',compileMs:'Compile time',bytes:'Binary size',scope:'Status'};
const overviewControls=['series','x','y','timing','scale'];
function overviewLink(url,label){
  return url&&/^https?:\/\//i.test(url)?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`:'';
}
function overviewPopulation(){
  const series=$('overview-series').value;
  const source=series==='retiming'?retimeSurvey:series==='release'?releaseRows[$('dataset-input').value]:
    series==='paired'?replayRows:series==='adjusted'?entries:rawSurvey;
  const launch=eligibleRows(source,'eligible');
  const resident=new Map(timingRows(launch,'resident').map(r=>[r.key,r]));
  return launch.map(r=>({...r,residentMs:resident.get(r.key)?.ms,residentRatio:resident.get(r.key)?.speed,
    residentRuns:resident.get(r.key)?.runs}));
}
function overviewURL(push){
  const url=new URL(location.href);
  for(const key of ['language','submission',...overviewControls.map(k=>'language-'+k)])url.searchParams.delete(key);
  if(overviewLanguage){
    url.searchParams.set('language',overviewLanguage);
    if(overviewSelected)url.searchParams.set('submission',overviewSelected);
    for(const key of overviewControls)url.searchParams.set('language-'+key,$('overview-'+key).value);
  }
  if(url.href!==location.href)try{history[push?'pushState':'replaceState'](null,'',url)}catch{}
  updateStandaloneLinks();
}
function openLanguageOverview(lang,key=null,push=true,params=null){
  if(!names.includes(lang))return;
  if(standaloneChart&&push){
    const url=chartURL();url.searchParams.delete('embed');url.searchParams.set('language',lang);
    if(key)url.searchParams.set('submission',key);else url.searchParams.delete('submission');
    window.open(url.href,'_blank','noopener');return;
  }
  clearHover();
  if($('inspector').open)$('inspector').close();
  if(document.body.classList.contains('expanded'))setFullscreen(false);
  document.body.classList.remove('open');
  overviewLanguage=lang;overviewSelected=key;
  for(const control of overviewControls){
    const select=$('overview-'+control);
    const inherited=control==='series'?model.series:control==='timing'?model.window:control==='scale'?$('scatter-scale').value:$('axis-'+control).value;
    const value=params?.get('language-'+control)||inherited;
    if([...select.options].some(o=>o.value===value&&!o.disabled))select.value=value;
    else select.selectedIndex=0;
  }
  $('overview-search').value='';
  $('overview-head').closest('.submissions-scroll').scrollTop=0;
  $('explorer-home').hidden=true;$('language-overview').hidden=false;
  $('overview-heading').innerHTML=colorName(lang);
  $('overview-classification').innerHTML=languageClassification(lang);
  document.title=lang+' · Advent of Code 2026 · Mech Benchmark Explorer';
  renderLanguageOverview();
  if(push)overviewURL(true);else updateStandaloneLinks();
  window.scrollTo(0,0);$('overview-heading').focus({preventScroll:true});
}
function closeLanguageOverview(push=true){
  if(!overviewLanguage)return;
  overviewLanguage=null;overviewSelected=null;
  $('language-overview').hidden=true;$('explorer-home').hidden=false;
  document.title='Advent of Code 2026 · Mech Benchmark Explorer';
  if(push)overviewURL(true);
  draw();window.scrollTo(0,0);
}
function overviewStatistics(values){
  if(!values.length)return {median:null,sd:null};
  const mean=values.reduce((sum,value)=>sum+value,0)/values.length;
  return {median:median(values),sd:values.length<2?null:Math.sqrt(values.reduce((sum,value)=>sum+(value-mean)**2,0)/(values.length-1))};
}
function overviewStat(field,format,zero){
  const stats=overviewStatistics(observations(overviewRows,field));
  if(stats.median===null)return '—';
  const spread=stats.sd===null?'—':stats.sd===0?zero:format(stats.sd);
  return format(stats.median)+' ± '+spread;
}
function overviewHasRuntime(row){return runtimeStrategies.has(overviewLanguage)?runtimeAlias(row)===overviewLanguage:row.lang===overviewLanguage}
function renderLanguageOverview(){
  overviewField=overviewPopulation();
  overviewRows=overviewField.filter(overviewHasRuntime).sort((a,b)=>a.day-b.day||a.author.localeCompare(b.author));
  const measured=overviewRows.filter(r=>r.ms>0&&r.residentMs>0);
  $('overview-coverage').textContent=plural(overviewRows.length,'submission')+' · '+new Set(overviewRows.map(r=>r.day)).size+'/12 days · '+measured.length+' with both timing windows';
  $('overview-summary').innerHTML='<h2>Across measured days</h2>'+infoStats([
    ['Launch time',overviewStat('ms',time,'0 ms')],['Launch / fastest',overviewStat('speed',ratio,'0.00×')],
    ['Resident time',overviewStat('residentMs',time,'0 ms')],['Resident / fastest',overviewStat('residentRatio',ratio,'0.00×')],
    ['LOC',overviewStat('loc',num,'0')],['Peak RSS',overviewStat('rss',memory,'0 MiB')],
    ['Compile time',overviewStat('compileMs',buildTime,'0 ms')],['Binary size',overviewStat('bytes',fileSize,'0 KiB')]
  ])+'<p class="quiet">Median ± sample standard deviation of daily medians. A single measured day has no standard deviation (—). Ratios use the day’s minimum in the selected dataset. All build targets are included.</p>';
  renderOverviewChart();renderOverviewTable();
}
function overviewPlotRows(){
  const x=$('overview-x').value,y=$('overview-y').value,resident=$('overview-timing').value==='resident';
  const rows=resident?overviewField.map(r=>({...r,speed:r.residentRatio})):overviewField;
  return project(rows,x,y);
}
function renderOverviewChart(){
  const wrap=$('overview-chart');wrap.replaceChildren();
  const field=overviewPlotRows(),points=field.filter(overviewHasRuntime);
  const x=$('overview-x').value,y=$('overview-y').value,percentile=$('overview-scale').value==='percentile';
  const missing=overviewRows.length-points.length;
  $('overview-caption').textContent=plural(points.length,'plotted submission')+(missing?' · '+plural(missing,'missing axis measurement'):'')+
    (percentile?' · Percentiles among all eligible submissions with both measurements.':' · Ratios to each day’s minimum.');
  if(!points.length){wrap.textContent='No submissions have both selected measurements.';return;}
  const tx=percentile?percentileRank(field.map(r=>r.x)):Math.log2,ty=percentile?percentileRank(field.map(r=>r.y)):Math.log2;
  const domain=percentile?percentileDomain([],false,tx,ty):domainFor(points,false);
  const width=Math.max(300,wrap.clientWidth),height=420,left=64,right=20,top=16,bottom=56;
  const w=width-left-right,h=height-top-bottom;
  const cx=v=>left+(v-domain.xMin)/(domain.xMax-domain.xMin)*w,cy=v=>top+h-(v-domain.yMin)/(domain.yMax-domain.yMin)*h;
  const svg=node('svg',{viewBox:`0 0 ${width} ${height}`,'aria-label':overviewLanguage+' submission scatter plot'},wrap);
  for(const [axis,min,max,pos] of [['x',domain.xMin,domain.xMax,cx],['y',domain.yMin,domain.yMax,cy]]){
    const step=percentile?20:Math.max(1,Math.ceil((max-min)/7));
    const start=percentile?0:Math.ceil(min);
    for(let v=start;v<=Math.min(max,percentile?100:Infinity);v+=step){
      const at=pos(v),label=percentile?v+'%':ratio(2**v);
      if(axis==='x'){node('line',{x1:at,x2:at,y1:top,y2:top+h,class:'grid-line'},svg);text(svg,label,at,top+h+20,{'text-anchor':'middle',class:'tick'});}
      else{node('line',{x1:left,x2:left+w,y1:at,y2:at,class:'grid-line'},svg);text(svg,label,left-8,at+4,{'text-anchor':'end',class:'tick'});}
    }
  }
  text(svg,metrics[x].title+(percentile?' · percentile':' · ratio'),left+w/2,height-10,{'text-anchor':'middle',class:'axis-title'});
  text(svg,metrics[y].title+(percentile?' · percentile':' · ratio'),0,0,{'text-anchor':'middle',class:'axis-title',transform:`translate(13 ${top+h/2}) rotate(-90)`});
  for(const r of points){
    const selected=r.key===overviewSelected;
    const details=`Day ${r.day} · ${r.author} · ${metrics[x].title} ${ratio(r.x)} · ${metrics[y].title} ${ratio(r.y)}`;
    const dot=node('circle',{cx:cx(tx(r.x)),cy:cy(ty(r.y)),r:selected?7:4.5,fill:col(r.lang),
      stroke:selected?'#fff':'none','stroke-width':2,class:'overview-point','data-overview-entry':r.key,role:'button',tabindex:0,'aria-label':details},svg);
    node('title',{},dot).textContent=details;
  }
}
const overviewMeasure=(value,relative,format)=>value>0?format(value)+'<small>'+ratio(relative)+'</small>':'—';
function overviewMatches(){
  const q=$('overview-search').value.trim().toLowerCase();
  return sortSubmissions(overviewRows.filter(r=>(r.author+' day '+r.day).toLowerCase().includes(q)),overviewSort);
}
function renderOverviewTable(){
  const rows=overviewMatches();
  submissionHead('overview-head',overviewColumns,overviewSort);
  $('overview-table-heading').textContent=plural(rows.length,'submission');
  $('overview-table').innerHTML=rows.map((r,i)=>`<tr class="${r.key===overviewSelected?'selected-submission':''}">
    <td class="row-number">${num(i+1)}</td>
    <td>${r.day}</td><td><button class="link" data-overview-entry="${esc(r.key)}" title="Submission details for ${esc(r.author)}">${esc(r.author)}</button>${entryFlag(r)}</td>
    ${submissionLinks(r)}<td>${overviewMeasure(r.loc,r.length,num)}</td><td>${overviewMeasure(r.ms,r.speed,time)}</td>
    <td>${overviewMeasure(r.residentMs,r.residentRatio,time)}</td><td>${overviewMeasure(r.rss,r.memory,memory)}</td>
    <td>${overviewMeasure(r.compileMs,r.compile,buildTime)}</td><td>${overviewMeasure(r.bytes,r.binary,fileSize)}</td>
    <td>${esc(submissionStatus(r))}</td></tr>`).join('');
}
function inspectOverviewEntry(key){
  const r=overviewRows.find(r=>r.key===key);if(!r)return;
  overviewSelected=key;overviewURL(false);renderOverviewChart();renderOverviewTable();
  dialog('Day '+r.day+' · '+r.lang,`<p>${esc(r.author)} · ${overviewLink(r.url,'Reddit post')} ${overviewLink(r.source,'Source')}</p>`+
    languageClassification(r.runtime?runtimeAlias(r):r.lang)+infoStats([
      ['LOC',lines(r.loc)],['Launch to exit',time(r.ms)+' · '+ratio(r.speed)],['Launch samples',r.runs??'—'],
      ['Resident execution',time(r.residentMs)+' · '+ratio(r.residentRatio)],['Resident samples',r.residentRuns??'—'],
      ['Peak RSS',memory(r.rss)+' · '+ratio(r.memory)],['Compile time',buildTime(r.compileMs)+' · '+ratio(r.compile)],
      ['Binary size',fileSize(r.bytes)+' · '+ratio(r.binary)],['Exact bytes',r.bytes?num(r.bytes):'—'],['Build / fastest',ratio(r.compile)],['Build target',r.compileTarget??'—']
    ])+`<p>${esc(submissionStatus(r))}</p>`+
    submissionNotes(r)+
    (r.runNote?'<p>'+esc(r.runNote)+'</p>':'')+
    (r.replay?.executable?'<code class="build-hash">Executable SHA-256 '+esc(r.replay.executable)+'</code>':r.runtimeIdentity?'<code class="build-hash">Observation identity '+esc(r.runtimeIdentity)+'</code>':''));
}
function downloadLanguageOverview(){
  const cols=['day','lang','author','loc','length','ms','speed','runs','residentMs','residentRatio','residentRuns','rss','memory','compileMs','compile','bytes','binary','compileTarget','scope','url','source','key'];
  const quote=value=>{const s=String(value??'');return '"'+(/^[=+@-]/.test(s)?"'":"")+s.replaceAll('"','""')+'"';};
  const csv=[cols.join(','),...overviewMatches().map(r=>cols.map(k=>quote(r[k])).join(','))].join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  a.download='advent-2026-'+overviewLanguage+'-submissions.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function initLanguageOverview(){
  for(const control of ['series','timing','x','y']){
    const origin=control==='series'||control==='timing'?control:'axis-'+control;
    $('overview-'+control).innerHTML=$(origin).innerHTML;
  }
  for(const control of overviewControls)$('overview-'+control).onchange=()=>{
    if(control==='x'||control==='y'){
      const other=control==='x'?'y':'x';
      if($('overview-'+control).value===$('overview-'+other).value)$('overview-'+other).value=$('overview-'+control).value==='speed'?'loc':'speed';
    }
    overviewURL(false);renderLanguageOverview();
  };
  $('overview-search').oninput=()=>{$('overview-head').closest('.submissions-scroll').scrollTop=0;renderOverviewTable()};
  $('overview-back').onclick=()=>closeLanguageOverview();
  window.addEventListener('popstate',()=>{
    const params=new URLSearchParams(location.search);
    if(names.includes(params.get('language')))openLanguageOverview(params.get('language'),params.get('submission'),false,params);
    else closeLanguageOverview(false);
  });
  new ResizeObserver(()=>{if(overviewLanguage)renderOverviewChart();}).observe($('overview-chart'));
}
