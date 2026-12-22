let hovered=null;
function clearHover(){
  if(hovered){
    hovered.classList.remove('lit');
    if(hovered.classList.contains('mark'))hovered.setAttribute('r',hovered.dataset.radius);
  }
  hovered=null;
  $('tooltip').hidden=true;
  $('readout').textContent=baseHint;
  $('readout').classList.remove('active');
  highlight(null);lightPie(null);
}
function axisRatios(p){
  return ratio(p.x)+' '+model.x.unit+' · '+ratio(p.y)+' '+model.y.unit;
}
function showInfo(el){
  if(el===hovered)return;
  clearHover();
  if(!el)return;
  hovered=el;
  const strategy=el.dataset.strategy??el.dataset.strategyRail;
  if(strategy){
    const g=scatterState?.strategyGroups.get(strategy)?.summary;
    if(!g)return;
    highlight(null,g.id);
    const info=axisRatios(g),note=plural(g.members.length,'language runtime')+' · '+plural(g.submissions,'submission')+' · median of runtime medians';
    $('readout').textContent=g.label+' · '+info+' · '+note;
    $('readout').classList.add('active');
    $('tooltip').innerHTML=`<b><i class="dotkey" style="background:${g.color}"></i>${esc(g.label)} · Median</b><div>${esc(info)}</div><small>${esc(note)}</small>`;
    return;
  }
  const r=el.dataset.point===undefined?model.byKey.get(el.dataset.key):null;
  const lang=r?.lang??el.dataset.inspect??el.dataset.rail;
  let title=colorName(lang),info='',note='',summary='';
  if(r){
    el.dataset.radius=el.getAttribute('r');el.setAttribute('r',5.8);
    info=[lines(r.loc),model.timing.title+' '+time(r.ms),memory(r.rss),r.compileMs&&buildTime(r.compileMs)+' build',r.bytes&&fileSize(r.bytes)+' binary'].filter(Boolean).join(' · ');
    title+=` · ${esc(r.author)} · Day ${r.day}`+(r.file?` · ${esc(r.file)}`:'');
    note=axisRatios(r);
    summary=`${r.lang} · ${r.author} · Day ${r.day} · ${info} · ${note}`;
    if(r.golf) title+=' · Golfed';
    highlight(lang);
  }else if(el.dataset.rail){
    el.classList.add('lit');highlight(lang);
    const hits=model.all.get(lang);
    $('readout').textContent=`${lang} · ${plural(hits.length,'submission')} · ${plural(new Set(hits.map(r=>r.day)).size,'day')}`;
    return;
  }else if(rankingView()){
    const metric=rankingRenderStats.get(el.dataset.rankingMetric),r=metric?.stats.rows.find(r=>r.lang===lang);
    if(!r)return;
    title+=' · '+metric.title;info=ratio(r.value)+' '+metric.baseline+' · '+rankingDistance(r.distance);
    note=`${r.days}/${state.days.size} measured days · ${plural(r.submissions,'submission')}`;summary=lang+' · '+info+' · '+note;
  }else if(state.view==='scatter'){
    const median=scatterState.summaryByLanguage.get(lang);
    if(!median)return;
    const s=median.details??=summarize(lang,median.rows);
    highlight(lang);
    title+=' · Median';
    info=axisRatios(s);
    note=`${lines(s.loc)} · ${time(s.ms)} · ${memory(s.rss)} ${s.compileMs?'· '+buildTime(s.compileMs)+' build ':''}${s.bytes?'· '+fileSize(s.bytes)+' binary ':''}· ${plural(s.points.length,'point')} · ${plural(s.days,'day')}`;
    summary=lang+' · '+info+' · '+note;
  }else if(countView()){
    const pie=state.view==='pie';
    if(pie)lightPie(lang);
    const s=(pie?partition(model.counts,+$('top-n').value,state.other):model.counts).find(s=>s.lang===lang);
    if(!s)return;
    info=plural(s.n,'submission')+' · '+share(s.n,pie?pieTotal:model.rows.length);
    note=s.remaining?`Select to explore ${s.remaining} languages`:'Select to view submissions';
    summary=lang+' · '+info;
  }else{
    const stats=rankSummary.get(lang),v=n=>valueOf(state.view,n)+(state.view==='loc'?' LOC':'');
    const point=stats.points?.[el.dataset.point];
    if(point){
      el.classList.add('lit');
      const {day,items,value}=point;
      const daily=!model.fastest&&$('aggregation').value==='day';
      title+=' · Day '+day+(daily?' · Median':' · '+esc(items[0].author));
      const unit={speed:['ms',time],memory:['rss',memory],compile:['compileMs',buildTime],binary:['bytes',fileSize]}[state.view];
      const raw=unit?median(items.map(r=>r[unit[0]]).filter(n=>n>0)):null;
      info=v(value)+(raw?' · '+unit[1](raw):'');
      note=daily?plural(items.length,'submission')+(items.length===1?' · '+items[0].author:''):
        model.fastest?'Fastest submission for this language and day':'Individual submission';
    }else if(stats.points){
      info=`n = ${stats.n} · Median ${v(stats.mid)}`;
      note='Range '+v(stats.points[0].value)+' – '+v(stats.points.at(-1).value);
    }else if(stats.dots){
      info=`n = ${stats.n} · Median ${v(stats.mid)}`;
      note=stats.dots.map(v).join(' · ');
    }else{
      info=`Median ${v(stats.mid)} · Q1 ${v(stats.q1)} · Q3 ${v(stats.q3)}`;
      note=`Whiskers ${v(stats.low)} – ${v(stats.high)} · ${plural(stats.outliers.length,'outlier')}`;
    }
    summary=lang+(point?' · Day '+point.day:'')+' · '+info+' · '+note;
  }
  $('readout').textContent=summary;
  $('readout').classList.add('active');
  $('tooltip').innerHTML=`<b>${title}</b><div>${esc(info)}</div><small>${esc(note)}</small>`;
}
function placeTip(x,y){
  const tip=$('tooltip');
  if(!hovered||hovered.dataset.rail||hovered.closest('#strategy-list'))return;
  tip.hidden=false;
  const w=tip.offsetWidth,h=tip.offsetHeight;
  tip.style.left=Math.max(6,x+w+20>innerWidth?x-w-12:x+14)+'px';
  tip.style.top=Math.max(6,y+h+22>innerHeight?y-h-12:y+15)+'px';
}
function dialog(title,html){
  clearHover();
  $('dialog-heading').textContent=title;
  $('details').innerHTML=html;
  if(!$('inspector').open)$('inspector').showModal();
  $('inspector').scrollTop=0;
  $('close').focus({preventScroll:true});
}
function infoStats(pairs){
  return '<div class="stats">'+pairs.map(([key,value])=>`<div><small>${esc(key)}</small><b>${esc(value)}</b></div>`).join('')+'</div>';
}
function item(r){
  const result=state.view==='compile'?buildTime(r.compileMs)+' · '+ratio(r.compile):
    state.view==='binary'?fileSize(r.bytes)+' · '+ratio(r.binary):r.ms?time(r.ms)+' · '+ratio(r.speed):'View entry';
  return `<button class="item" data-key="${esc(r.key)}"><span>${colorName(r.lang)} · ${esc(r.author)}<small>Day ${r.day} · ${r.ms?lines(r.loc)+(r.golf?' · Golfed':''):esc(submissionStatus(r))}</small></span><span>${result} ›</span></button>`;
}
function inspectGolf(){
  const items=model.flagged.map(r=>`<a class="item" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">
    <span>${colorName(r.lang)} · ${esc(r.author)}<small>${esc(r.golf)}</small></span>
    <span>Day ${r.day} ↗</span></a>`).join('');
  dialog(plural(model.flagged.length,'golfed solution'),
    '<p>These posts match the selected days, view and submission scope before language filters. Select a row to check the original post.</p>'+items);
}
function languageClassification(lang){
  const variants=[...runtimeStrategies].filter(([,entry])=>entry.parent===lang);
  if(variants.length){
    const labels=variants.map(([name,entry])=>`${name.slice(lang.length+3)} (${languageGroups.execution[entry.strategy].label})`);
    return `<p class="classification"><b>Execution ${variants.length===1?'strategy':'strategies'}</b> ${esc(labels.join(', '))}</p>`;
  }
  return `<p class="classification"><b>Execution strategy</b> ${esc(groupLabel(lang,'execution'))}</p>`;
}
function inspectRow(r,fromPlot){
  const link=(url,title)=>url?`<a target="_blank" rel="noopener noreferrer" href="${esc(url)}">${title} ↗</a>`:'';
  let html=`<div class="row"><span>${colorName(r.lang)} · ${esc(r.author)}</span>
    <span>${link(r.url,'Reddit post')} &nbsp; ${link(r.source,'Source')}</span></div>`;
  html+=languageClassification(r.runtime?runtimeAlias({...r,lang:baseLanguage(r.lang)}):r.lang);
  html+=submissionNotes(r);
  if(r.replay)html+='<p>'+(model.current?releaseLabel():'Dec 15 replay')+' · Same executable in both windows</p><code class="build-hash">SHA-256 '+esc(r.replay.executable)+'</code>';
  else if(r.ms&&model.retimed)html+='<code class="build-hash">Observation identity '+esc(r.runtimeIdentity)+'</code>';
  else if(r.ms)html+='<p class="case-note">Historical survey · Build identities can differ across measurements.</p>';
  if(r.golf) html+=`<p><b>Golfed</b> · ${esc(r.golf)}</p>`;
  html+=r.ms?infoStats([[model.timing.title,time(r.ms)],['Time / fastest',ratio(r.speed)],['Source lines',r.loc??'—'],
    ['LOC / shortest',ratio(r.length)],['Peak RSS',memory(r.rss)],['RSS / smallest',ratio(r.memory)]])+
    `<p>${r.file?`<b>${esc(r.file)}</b> · `:''}${r.replay||model.retimed?'Exact output checked':'Historical'} · ${plural(r.runs,'timing sample')}${r.peaks?' · '+plural(r.peaks,'memory sample'):''}. Ratios use Day ${r.day} baselines${model.golf==='only'?' for golfed solutions only':model.golf==='exclude'?' excluding golfed solutions':''}.</p>`
    :`<p>${model.retimed?'No timing recorded for this submission':esc(r.scope)+' · No measurement'}.</p>`;
  if(r.runNote) html+='<p><b>Run details</b> · '+esc(r.runNote)+'</p>';
  if(r.compileMs){
    html+='<h3>Compile time</h3>'+infoStats([['Build time',buildTime(r.compileMs)],['Output',esc(r.compileTarget)],['Build / fastest',ratio(r.compile)]])+
      '<p>'+plural(r.compileSteps,'compiler invocation')+' · One successful build with fresh output, timed before execution.</p>';
  }
  if(r.bytes){
    html+='<h3>Binary size</h3>'+infoStats([['On disk',fileSize(r.bytes)],['Exact bytes',num(r.bytes)],['Bytes / smallest',ratio(r.binary)]])+
      '<p>'+plural(r.executables,'file')+' · '+esc(r.compileTarget)+' · '+(r.build==='rebuilt'?'Rebuilt and answer-checked':r.build==='separate'?'Answer-checked in a separate build':'Archived benchmark build')+'. Shared libraries are excluded.</p>';
  }
  if(r.ms){
    const raw=(r.replay||model.retimed?model.population:entries).find(v=>v.key===r.key);
    if(!r.replay&&!model.retimed)html+='<h3>Historical launch baselines</h3>'+infoStats([['Raw / day minimum',ratio(rawSurvey.find(v=>v.key===r.key).speed)],['Batch-adjusted',ratio(raw.speed)]])+
      '<p>Both ratios use the full historical day before filters. The adjusted ratio uses the Mech control in each batch.</p>';
    const times={launch:raw,...raw.windows};
    html+='<h3>Speed measurements</h3><div class="stats">'+Object.entries(timings).map(([key,t])=>
      '<div><small>'+t.title+'</small><b>'+(times[key]?time(times[key].ms):'Unmeasured')+'</b>'+
      (times[key]?'<small>'+plural(times[key].runs,'sample')+'</small>':'')+'</div>').join('')+'</div>';
    if(r.replay){
      html+='<p>Both windows require exact complete stdout, empty stderr and a successful exit. Resident timing starts just before delivering the remaining input after one readiness byte.</p>';
      if(model.current)html+=orderTable(selectedSplits().filter(p=>p.day===r.day&&(r.lang==='Mech'||p.peer===r.key)));
      if(r.replay[model.window].paired)html+=pairDetails(r.replay[model.window].paired);
    }else if(raw.windows?.resident?.transport==='file')html+='<p>Resident input uses a seekable file. The program acknowledges the first byte, then timing covers writing and publishing the remaining input through receipt of all answers.</p>';
    else if(raw.windows?.resident&&model.retimed)html+='<p>Resident timing starts after the first input byte confirms readiness and ends when the answer arrives. The survey checks complete answers on the puzzle input and a second input.</p>';
    else if(raw.windows?.resident)html+='<p>After the first byte confirms the program is ready, we time delivery of the remaining input until a reader detects the expected patterns. The historical reader could accept wrong answers. We add the intervals for parts that run separately.</p>';
  }
  if(r.comparison){
    html+=`<h3>Same puzzle, different implementations</h3>
      <p>These builds ran together in a separate ${num(r.comparison.runs)}-round comparison. The charts count ${esc(r.file)} once.</p>
      <div class="table-scroll"><table><thead><tr><th>File</th><th>LOC</th><th>Launch</th><th>Peak RSS</th></tr></thead><tbody>`+
      r.comparison.builds.map(b=>`<tr><td>${esc(b.entry)}</td><td>${lines(b.loc)}</td><td>${time(b.ms)}</td><td>${memory(b.rss)}</td></tr>`).join('')+
      '</tbody></table></div>';
  }
  html+=`<button class="bordered" data-language-overview="${esc(r.lang)}">View ${esc(r.lang)} submissions</button>`;
  if(fromPlot&&scatterState&&r.x){
    const {marks,X,Y}=scatterState;
    const near=marks.filter(m=>m.r!==r&&Math.hypot(X(r.x)-m.x,Y(r.y)-m.y)<=5.5);
    if(near.length)html+='<h3>Nearby and overlapping points</h3>'+near.map(m=>item(m.r)).join('');
  }
  dialog('Day '+r.day+' · '+r.lang,html);
}
function inspectStrategy(id){
  const g=scatterState?.strategyGroups.get(id)?.summary??executionStrategySummaries(model.summaries).find(s=>s.id===id);if(!g)return;
  const members=g.members.slice().sort((a,b)=>a.lang.localeCompare(b.lang));
  dialog(g.label,infoStats([[model.x.title,ratio(g.x)],[model.y.title,ratio(g.y)],['Language runtimes',members.length],['Submissions',g.submissions]])+
    '<p>Each represented language runtime contributes one median. The covariance ellipses show the spread of these medians.</p><h3>Language runtimes</h3>'+
    members.map(e=>`<button class="item" data-language-overview="${esc(e.lang)}"><span>${colorName(e.lang)}</span><span>${esc(axisRatios(e))} ›</span></button>`).join(''));
}
function inspectLanguage(lang,fromPlot){
  const rows=model.all.get(lang);
  if(!rows)return;
  const s=summarize(lang,rows);
  const extra=fromPlot&&state.view==='scatter'&&scatterState&&s.x;
  let html=`<div class="row"><span>${colorName(lang)} · ${plural(rows.length,'submission')} · ${plural(s.days,'day')}</span>
    <button class="bordered" data-only="${esc(lang)}">Show only ${esc(lang)}</button></div>`;
  html+=languageClassification(lang);
  if(s.speed){
    html+=model.retimed?'<p>Final survey · Raw medians for timed submissions</p>':model.current?'<p>'+releaseLabel()+' · '+(lang==='Mech'?'Short sources · Standard compiler':'Retained executables')+' · Both orders combined</p>':
      model.paired?'<p>Dec 15 replay · '+(lang==='Mech'?'Restricted compiler':'Retained executable')+' · Same binary across both windows</p>':
      '<p class="case-note">Historical survey · '+(lang==='Mech'?'Tuned compiler campaign · ':'')+
      (model.series==='adjusted'?'Batch-adjusted launch ratios':'Raw medians')+' · Historical output checks had known gaps.</p>';
    if(boxView()&&rankSummary.has(lang)){
      const b=rankSummary.get(lang);
      html+='<h3>'+(state.view==='speed'?model.timing.title:namesByView[state.view])+' · '+(model.fastest?'Daily fastest submissions':$('aggregation').value==='day'?'Daily medians':'Individual submissions')+'</h3>';
      const format=v=>valueOf(state.view,v);
      html+=infoStats(b.dots
        ? [['Observations',b.n],['Median',format(b.mid)],['Values',b.dots.map(format).join(' · ')]]
        : [['Lower quartile',format(b.q1)],['Median',format(b.mid)],['Upper quartile',format(b.q3)]]);
      html+='<h3>Across measured days</h3>';
    }
    html+=infoStats([['Time / fastest',ratio(s.speed)],[model.timing.title,time(s.ms)],['Median LOC',s.loc===null?'—':num(s.loc)],
                     ['LOC / shortest',ratio(s.length)],['Median RSS',ratio(s.memory)],['Median binary',fileSize(s.bytes)],['Median build',buildTime(s.compileMs)]]);
    html+='<small>'+(model.fastest?'Median of the fastest submission on each measured day, selected by '+model.timing.title.toLowerCase()+'.':'Median of the daily medians for each measure.')+' The LOC ratio uses each day’s shortest source.</small>';
  }
  if(extra){
    const {X,Y}=scatterState;
    const near=scatterState.marks.filter(m=>Math.hypot(m.x-X(s.x),m.y-Y(s.y))<=7);
    if(near.length)html+=`<details><summary>${plural(near.length,'submission')} under this marker</summary>${near.map(m=>item(m.r)).join('')}</details>`;
  }
  html+='<h3>Submissions</h3>'+rows.slice().sort((a,b)=>a.day-b.day||a.author.localeCompare(b.author)).map(item).join('');
  dialog(lang,html);
}
function surveyMethod(){
  const timed=surveyPairs.length,total=surveyRoster.length;
  return `<h3>Final survey · Apple M1 · December 22, 2026</h3>
    <p>Across all 12 days, <strong>${num(timed)} of ${num(total)}</strong> eligible submissions have both launch and resident timings (${share(timed,total)}). They span ${plural(countLanguages(surveyPairs),'language')}. We count each language once even when the chart shows several runtimes.</p>
    <p>Each timed program passed answer checks on the puzzle input and a second input. Ratios use each day’s fastest measured median for the selected timing window. Close results can change with run order or measurement batch.</p>
    <p>Memory is peak RSS during launch. Source length can be available even when a program could not be run. Some build measurements come from a separate build of the same submission. Select an author to see build and adaptation notes.</p>`;
}
function showSurvey(){
  const days=group(surveyRoster,'day');
  const pairs=group(surveyPairs,'day');
  const byDay=DAYS.map(day=>{
    const rows=days.get(day)??[],timed=pairs.get(day)?.length??0;
    return `<tr><th scope="row">${day}</th><td>${rows.length}</td><td>${timed}</td><td>${rows.length-timed}</td><td>${share(timed,rows.length)}</td></tr>`;
  }).join('');
  const repo='https://github.com/mech-lang/advent-of-code';
  const path='7872be0f7ef29d8b5e5fee9097925937b5feb489/benchmarks/post-advent/retiming/survey-v1';
  dialog('Survey coverage',surveyMethod()+
    `<h3>${plural(surveyRoster.length-surveyPairs.length,'untimed submission')}</h3>
    <p>We set aside Excel, Batchfile, Nix, Blender Geometry Nodes and IBM RPG IV. The remaining entries lacked accessible source code or a working runtime. Missing times stay out of speed comparisons.</p>
    <table class="survey-days"><thead><tr><th>Day</th><th>Eligible</th><th>Timed</th><th>Untimed</th><th>Coverage</th></tr></thead><tbody>${byDay}</tbody></table>
    <p><a href="${repo}/tree/${path}/recheck-710" target="_blank" rel="noopener noreferrer">Measurements and checks ↗</a> · <a href="${repo}/blob/${path}/outstanding.csv" target="_blank" rel="noopener noreferrer">Untimed submissions ↗</a></p>`);
}
function methodology(){
  dialog('How to read these charts',`<h3>What counts</h3>
    <p>Every entry links to a solution shared in a daily megathread or a standalone post on r/adventofcode. A post sharing a whole season can cover several days. A repository link for one day counts only for that day.</p>
    <p>We count one submission per author, day and language. We exclude incomplete and single-part submissions on days with two parts. Day 12 has one numerical answer. The charts describe these implementations on the inputs used to develop them.</p>
    ${surveyRoster.length?surveyMethod():''}
    <h3>Historical survey</h3><p>The historical index has ${num(entries.length)} records, including ${num(entries.filter(r=>r.ms).length)} timed submissions. Some programs needed adaptations. Legacy output matching allowed extra text, incorrect signs and reversed order. Historical samples lack a complete executable binding.</p>
    <h3>Apple M1 · December 19, 2026</h3>
    ${releaseMethod()}
    <h3>Archived paired replay · December 15, 2026</h3>
    <p>We selected the top two historical results per day by raw launch, adjusted launch and resident median. Their union has 34 submissions. We excluded the Day 1 C finalist from the plot. It passed the puzzle input and failed the original example. Its historical run used a three-digit example. Compare builds retains the failed control. Each replay uses the same pinned native image across both windows on an Apple M1. We compare the restricted Mech profile to retained native peers. We do not have complete historical build recipes for those peers. The Day 4 Odin executable was first pinned in this replay.</p>
    <p>The Mech compiler disables the audited algorithm substitutions, including fused histogram ranking, geometric square counting, periodicity search, graph shortcuts, equality joins and route reuse. Ordinary library operations and general compiler optimizations remain. This is a conservative comparison on known puzzles.</p>
    <p>Each window has 40 rounds after two warmups. Random permutations and their reversals balance order. The collector checks the running path, input, image, complete ordered answers, exit status and stderr. The launch clock includes process checks and exit. Resident timing begins after one readiness byte and ends on the final stdout read. The axes show ratios of raw medians. Compare builds shows uncertainty for paired ratios.</p>
    <h3>Timing windows</h3>
    <p><b>Launch to exit</b> includes starting the program, reading and parsing the puzzle, computing, printing and exiting. Separate processes for the parts count together.</p>
    <p><b>Resident execution</b> starts after the program signals readiness. The timer covers input delivery, processing and the read that completes the answers. This includes data transfer and scheduling. Where parts run separately we sum their intervals within each trial before taking the median.</p>
    <p>The final survey checks complete ordered results. The historical survey used substring matching, which could accept incorrect answers. The CSV identifies the timer and whether the program reads from a pipe or a seekable file.</p>
    <p>Only directly measured submissions enter a timing view. No startup time is subtracted. A 1× result is relative to the available sample on that day, which can be a single entry. Missing timings never count as zero. Memory is the original whole-process peak in every view.</p>
    <h3>Compile time</h3><p>Wall time for a fresh build of the selected program, including required linking and packaging. The clock covers compiler commands, excluding source staging, downloads, execution and answer checks. Separate part builds are summed. Preinstalled libraries and toolchain caches may be reused. Mech includes Cranelift compilation, retained project export and linking a prebuilt host. Export runs alongside linking, which also strips symbols. The host ships with the compiler. JVM and .NET builds emit managed code. The RISC-V build produces an ELF file that runs under an emulator. Standard builds include native, JVM, .NET, RISC-V and JavaScript output. TypeScript timing measures Node type stripping, without type checking. Choose All targets or an individual runtime to include optional bytecode compilation. These builds are measured separately from launching a script. Optional targets include Clojure JVM classes, PHP OPcache files and signed Node single executables with a V8 code cache. Julia package builds precompile the entry point and use strict module loading. Size includes the Julia module cache and shared library. These are separate builds of the submitted scripts. Uiua compiles to text assembly. JavaScript and Uiua text outputs have no binary size. Runtime JIT work is excluded. Compiled files can come from a separate answer-checked build of the same submission. The detail view identifies these files. Each entry has one answer-checked sample. Box plots and Scatter divide by the fastest measured build for each day.</p>
    <h3>Binary size</h3><p>Native executables are selected by default. Choose a target to see the sizes of JVM JAR, CAR or class files, .NET entry assemblies, RISC-V ELF files or runtime-specific compiled files. Node executables include the runtime. PHP bytecode and Clojure classes require a separate runtime. All targets pools these formats, whose runtime dependencies and packaging differ. Separate executables for each part are added together. Repeated calls to the same file count once. Rebuilt programs were checked against the puzzle answers. Files retain their build settings, including any embedded input, symbols or statically linked runtime. Shared libraries, separate debug files, text scripts and interpreters are excluded. JavaScript output has no binary size. Build and size ratios use the daily minimum for the selected output group. Missing measurements are omitted. Box plots and Scatter divide by the smallest measured total for each day.</p>
    <h3>Language groups and rankings</h3><p>Language colors can be switched to execution strategy colors. Execution strategy describes the measured implementation family. Where a language uses multiple runtimes in this survey, those runtimes appear separately under their parent language in measurement views, independently of coloring. Submission counts aggregate by language. DuckDB executes a vectorized query plan (Interpreted). SQLite runs bytecode (JIT / VM). Desmos uses Chrome (JIT / VM). Older SQL entries without engine metadata use Interpreted as a default. Each strategy median gives one equal observation to every visible language runtime; hover its median or pin its covariance ellipses in the sidebar. Rankings use one value per language and dimension, taking the median across daily ratios. Choose the best measured result for each dimension per day to compare best entries. The log₂ distance from the reference is divided by the sample standard deviation of the selected language values in that dimension. Missing values are omitted and coverage is displayed in the details.</p><h3>Daily baselines</h3><p>Both replays and the raw survey divide by the lowest median for the day within the active dataset. Survey · adjusted divides launch medians by the Mech control from the same batch, then by the lowest adjusted value. Resident times use raw medians. The two survey windows, memory, build time and binary size can refer to different builds. Do not subtract windows to estimate startup time. Peak memory uses the day’s smallest median peak RSS. We collect RSS during launch trials or in dedicated runs, separately from resident timing. Source length uses nonblank solution lines. For the scatter, divide each length by that day’s shortest measured source. Only entries with both axis values appear in Scatter. Hiding languages leaves baselines unchanged.</p>
    <p>The original and updated Mech builds ran alongside the finalists for 1,001 rounds on Day 2 and 501 rounds on Days 7 and 9. Earlier batches use the measured ratio between the two Mech builds to put them on the current scale. Their raw times are unchanged.</p>
    <h3>Code golf</h3><p>We flag submissions whose authors describe golfing the solution or minimizing bytes, characters or keystrokes. A short line count alone does not qualify. The count beside the filter opens the reviewed posts. Some unmarked entries may also be golfed.</p>
    <p>Choose <b>Golfed only</b> to compare flagged submissions or <b>No golf</b> to exclude them. Both modes recalculate the daily baselines for every metric before language filters. Raw measurements stay the same.</p>
    <h3>Scatter and spread</h3><p>Choose any two distinct metrics. Picking the other axis’s metric swaps them. On each log₂ axis, doubling the ratio moves one tick at full scale. Lower and further left is better. Each language marker is the median of its daily medians, separately for the two axes. Raw values in the details are summarized independently. The global marker uses one vote per visible language. Axes zoom to the selected points or their language medians. During movement the plot shows the medians and a sample of up to 120 submissions. The full selection returns when the axes settle.</p>
    <p>Colored contours show sample covariance in log₂ units around the coordinate median. Inner solid and outer dashed contours are 1σ and 2σ. Two observations can give a line. A single point has no spread. Hover or pin a language to see its contours.</p>
    <h3>Density weights</h3><p>Each point represents one submission. <b>Equal languages</b> gives each language the same total weight across the selection. <b>Equal days &amp; languages</b> first divides the weight equally among days with data. Within each day, it divides that day's weight equally among the languages present, then among their submissions. Runtime variants share their parent language's allocation. <b>Equal submissions</b> gives every submission the same weight. Filters recalculate the shares using measurements on both axes. Hiding dots has no effect.</p>
    <h3>Fastest submissions</h3><p>Select Fastest per language/day to retain the single fastest measured submission for each language and puzzle, using the chosen timing window and active dataset. All other measures come from that same program. Each language contributes at most 12 observations. Daily baselines and coverage use the field before selecting the winners. The histogram and pie continue to count submissions.</p>
    <h3>Percentile scale</h3><p>Percentiles rank visible submission ratios independently on each axis, with equal values sharing their average rank. The underlying ratios remain available in point details. Ellipses and density use the active coordinates. The language overview ranks against the full eligible field in its dataset.</p>
    <h3>Distributions</h3><p>Choose Data points to see all observations, including outliers. Under Values, Daily medians gives each measured day equal weight. All submissions gives each measured submission equal weight. Each dot shows one of those values. Nearby dots stack vertically to keep their horizontal values exact. The white tick marks the language median. The dashed reference counts each language once.</p>
    <p>Box plots start at five observations. Smaller groups show individual dots. Boxes show the middle half using inclusive quartiles before log scaling. Whiskers reach the most extreme observations within 1.5 interquartile ranges of the box.</p>
    <h3>Filters and counts</h3><p>The minimum uses the observations in the current chart. Daily medians count distinct days with measurements. All submissions counts each matching result. Scatter requires both axis values. The language list uses the same counts. All 12 days requires an entry on every day in that group before filtering by day. Click a day to toggle it or Shift-click to isolate it. Click a language count to inspect its entries. CSV exports include all pages matching the table search.</p>
    <p>Row numbers follow the current sort and filters. Equal values can have different row numbers. The histogram and pie use the same counts. Select Other to continue the numbered list. Percentages inside Other use its own total.</p>
    <small>Explorer ${esc($('build-id').textContent)} · Adapted from <a target="_blank" rel="noopener" href="https://github.com/mech-lang/benchmarks/tree/main/site/src">Mech Benchmark Explorer</a>. Apache License 2.0. This file contains public metadata and no solution code.</small>`);
}
const pageSize=40;
const fields={day:'Day',lang:'Language',author:'Author',url:'Post',source:'Code',loc:'LOC',length:'LOC ×',ms:'Time',speed:'Time ×',rss:'Peak RSS',memory:'RSS ×',bytes:'Binary size',binary:'Binary ×',compileMs:'Build',compile:'Build ×',scope:'Status'};
// Sort the full filtered data before pagination, keeping unavailable values last.
function sortSubmissions(rows,{order,asc}){
  const value=r=>order==='scope'?submissionStatus(r):r[order];
  const missing=v=>v==null||v===''||(typeof v==='number'&&(!Number.isFinite(v)||v<=0));
  return rows.sort((a,b)=>{
    const x=value(a),y=value(b);
    if(missing(x)||missing(y))return Number(missing(x))-Number(missing(y));
    const delta=typeof x==='string'?x.localeCompare(y):x-y;
    return (asc?delta:-delta)||a.day-b.day||a.author.localeCompare(b.author)||a.key.localeCompare(b.key);
  });
}
function submissionStatus(r){
  const status=r.scope==='retimed'?'Timed':!r.ms&&r.eligible?'Untimed':r.scope;
  return status+(r.golf?' · Golfed':'');
}
function submissionNotes(r){
  if(!r.notes?.length)return '';
  const notes=r.notes.map(note=>note==='Fresh survey · validated puzzle and alternate input'
    ?'Final survey · Answers checked on the puzzle input and a second input':note);
  return '<ul class="submission-notes">'+notes.map(note=>'<li>'+esc(note)+'</li>').join('')+'</ul>';
}
// Surface substantive changes in the table. The author opens the full review notes.
function entryFlag(r){
  const notes=r.notes??[];
  const flags=[];
  if(notes.some(n=>/failed the original example|example override/i.test(n)))flags.push('Example exception');
  if(notes.some(n=>/logic repair/i.test(n)))flags.push('Logic repair');
  if(notes.some(n=>/performance (adaptation|and memory repair)/i.test(n)))flags.push('Adapted');
  if(notes.some(n=>/^Completed omitted code/.test(n)))flags.push('Completed');
  if(r.runs===1)flags.push('Single run');
  return flags.length?`<small class="case-note">${flags.join(' · ')}</small>`:'';
}
function submissionHead(id,columns,{order,asc}){
  const head=$(id);
  if(!head.rows.length)head.innerHTML='<tr><th class="row-number" scope="col" aria-label="Row number" title="Row number">#</th>'+Object.keys(columns).map(key=>
    `<th scope="col"><button type="button" data-order="${key}"></button></th>`).join('')+'</tr>';
  for(const button of head.querySelectorAll('button')){
    const key=button.dataset.order,active=key===order,cell=button.parentElement;
    if(active)cell.setAttribute('aria-sort',asc?'ascending':'descending');
    else cell.removeAttribute('aria-sort');
    button.textContent=columns[key];
    button.title='Sort by '+columns[key]+(active&&asc?' descending':' ascending');
  }
}
function submissionLinks(r){
  const link=(url,label)=>{
    if(!url||!/^https?:\/\//i.test(url))return '<td class="entry-link">—</td>';
    const title=esc(`Open ${label} for ${r.author}, Day ${r.day} · ${r.lang}`);
    return `<td class="entry-link"><a href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="${title}" aria-label="${title}"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 12 12 4M4 4h8v8"/></svg></a></td>`;
  };
  return link(r.url,'post')+link(r.source,'code');
}
function filtered(){
  const q=$('find-row').value.trim().toLowerCase();
  const subset=state.view==='pie'&&state.other
    ? model.counts.slice(+$('top-n').value).flatMap(g=>g.rows)
    : model.rows;
  return sortSubmissions(subset.filter(r=>(r.author+' '+r.lang).toLowerCase().includes(q)),state);
}
function renderTable(){
  const records=filtered(),count=records.length;
  state.page=Math.max(0,Math.min(state.page,Math.ceil(count/pageSize)-1));
  const start=state.page*pageSize;
  $('index-title').textContent=plural(count,'submission');
  fields.ms=model.timing.title;
  submissionHead('table-head',fields,state);
  $('table-body').innerHTML=records.slice(start,start+pageSize).map((r,i)=>`<tr>
    <td class="row-number">${num(start+i+1)}</td>
    <td>${r.day}</td><td><button data-language-overview="${esc(r.lang)}">${colorName(r.lang)}</button></td>
    <td><button class="link" data-key="${esc(r.key)}" title="Submission details for ${esc(r.author)}">${esc(r.author)}</button>${entryFlag(r)}</td>
    ${submissionLinks(r)}<td>${r.loc??'—'}</td><td>${ratio(r.length)}</td><td>${time(r.ms)}</td><td>${ratio(r.speed)}</td>
    <td>${memory(r.rss)}</td><td>${ratio(r.memory)}</td>
    <td title="${r.bytes?num(r.bytes)+' bytes':''}">${fileSize(r.bytes)}</td><td>${ratio(r.binary)}</td>
    <td>${buildTime(r.compileMs)}</td><td>${ratio(r.compile)}</td><td>${esc(submissionStatus(r))}</td></tr>`).join('');
  $('page-count').textContent=count?`${num(start+1)}–${num(Math.min(start+pageSize,count))} of ${num(count)}`:'No matching submissions';
  $('prev').disabled=start===0;$('next').disabled=start+pageSize>=count;
}
function download(){
  if(overviewLanguage)return downloadLanguageOverview();
  const quote=value=>{
    const v=String(value??'');
    return '"'+(/^[=+@-]/.test(v)?"'":"")+v.replaceAll('"','""')+'"';
  };
  const cols=['key','day','lang','author','loc','length','ms','speed','rss','memory','scope','url','source','golf'];
  const original=new Map((model.paired||model.retimed?model.population:entries).map(r=>[r.key,r]));
  const csv=['key,day,language,author,loc,loc_times_shortest,ms,time_times_fastest,rss_bytes,rss_times_smallest,scope,url,source,golf_reason,launch_ms,launch_samples,resident_ms,resident_samples,timing_window,timing_samples,binary_bytes,binary_times_smallest,executable_count,binary_build,compile_ms,compile_times_fastest,compile_target,compile_steps,build_population,resident_input,resident_timer,dataset,profile,executable_sha256,review_notes,survey_raw_launch_ratio,survey_adjusted_launch_ratio,input_set,evidence_revision,observation_identity',
    ...filtered().map(row=>{
      const raw=original.get(row.key),{resident}=raw.windows??{};
      return [...cols.map(k=>row[k]),raw.ms,raw.runs,resident?.ms,resident?.runs,
        model.window,row.runs,row.bytes,row.binary,row.executables,row.build,row.compileMs,row.compile,row.compileTarget,row.compileSteps,model.target,resident?(resident.transport||'pipe'):'',resident?.timer,model.series,
        row.replay?.profile,row.replay?.executable,row.notes?.join(' · '),row.replay||model.retimed?'':rawSurvey.find(r=>r.key===row.key)?.speed,row.replay||model.retimed?'':raw.speed,model.current?model.dataset:model.retimed?'original':'',model.current?release.revision:'',model.retimed?(model.window==='resident'?resident?.identity:raw.runtimeIdentity):''].map(quote).join(',');
    })].join('\r\n');
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  a.download='advent-2026-'+state.view+'-'+model.window+(model.current?'-'+model.dataset:'')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}

$('tabs').innerHTML=Object.entries(tabs).map(([k,[title,icon]])=>
  `<button data-view="${k}">${icon}${title}</button>`).join('');
$('days').innerHTML=DAYS.map(d=>`<button data-day="${d}" title="Day ${d} · Shift-click for this day only">${d}</button>`).join('');
$('days').onclick=e=>{
  const d=+e.target.dataset.day;if(!d)return;
  if(e.shiftKey)state.days=new Set([d]);
  else if(!state.days.delete(d))state.days.add(d);
  render();
};
$('tabs').onclick=e=>{
  const b=e.target.closest('[data-view]');if(!b)return;
  state.view=b.dataset.view;render();
};
$('all-days').onclick=()=>{state.days=new Set(DAYS);render()};
$('no-days').onclick=()=>{state.days.clear();render()};
$('all-lang').onclick=()=>{state.langs=new Set(names);render()};
$('no-lang').onclick=()=>{state.langs.clear();render()};
$('mech-only').onclick=()=>{state.groupFilters=defaultLanguageGroups();selectLanguage('Mech','only')};
$('color-mode').onchange=()=>{state.colorMode=$('color-mode').value;render(false,false)};
$('reset-groups').onclick=()=>{state.groupFilters=defaultLanguageGroups();render()};
for(const dimension of Object.keys(languageGroups)){
  const panel=$(dimension+'-groups');
  panel.addEventListener('change',e=>{const id=e.target.dataset.category;if(!id)return;const selected=state.groupFilters[dimension];if(e.target.checked)selected.add(id);else selected.delete(id);render()});
  panel.addEventListener('click',e=>{const action=e.target.closest('[data-group-action]')?.dataset.groupAction;if(!action)return;state.groupFilters[dimension]=new Set(action==='all'?Object.keys(languageGroups[dimension]):[]);render()});
}
function updateStrategyPresentation(){strategyRail();draw();syncLocation()}
$('strategy-controls').addEventListener('change',e=>{
  const id=e.target.dataset.strategyVisible;if(!id)return;
  if(e.target.checked)state.strategyMedians.add(id);
  else state.strategyMedians.delete(id);
  updateStrategyPresentation();
  $('strategy-list').querySelector(`[data-strategy-visible="${id}"]`)?.focus({preventScroll:true});
});
$('strategy-controls').addEventListener('click',e=>{
  const action=e.target.closest('[data-strategy-action]')?.dataset.strategyAction;
  if(action){state.strategyMedians=new Set(action==='all'?Object.keys(languageGroups.execution):[]);updateStrategyPresentation();return;}
  const id=e.target.closest('[data-strategy-pin]')?.dataset.strategyPin;if(!id)return;
  if(!state.pinnedStrategies.delete(id)){state.pinnedStrategies.add(id);state.strategyMedians.add(id);if($('show-medians').value==='off')$('show-medians').value='highlight';if($('sigma').value==='off')$('sigma').value='both';}
  updateStrategyPresentation();
  $('strategy-list').querySelector(`[data-strategy-pin="${id}"]`)?.focus({preventScroll:true});
});
$('group-legend').onclick=e=>{const button=e.target.closest('[data-toggle-group]');if(!button)return;const dimension=button.dataset.toggleGroup,id=button.dataset.category,set=state.groupFilters[dimension];if(e.shiftKey)state.groupFilters[dimension]=new Set([id]);else if(!set.delete(id))set.add(id);render()};
$('ranking-statistic').onchange=()=>render();
$('ranking-reference').onchange=()=>{state.rankingReference=$('ranking-reference').value;draw();syncLocation()};
$('languages').addEventListener('click',e=>{
  const button=e.target.closest('[data-runtime-disclosure]');if(!button)return;
  const parent=button.dataset.runtimeDisclosure;
  if(!collapsedRuntimeGroups.delete(parent))collapsedRuntimeGroups.add(parent);
  rail();
  [...$('languages').querySelectorAll('[data-runtime-disclosure]')].find(b=>b.dataset.runtimeDisclosure===parent)?.focus({preventScroll:true});
});
$('languages').onchange=e=>{
  const parent=e.target.dataset.runtimeParent;
  if(parent){
    const related=[parent,...[...runtimeStrategies].filter(([,v])=>v.parent===parent).map(([k])=>k)];
    for(const name of related){if(e.target.checked)state.langs.add(name);else state.langs.delete(name)}
    render();
    [...$('languages').querySelectorAll('[data-runtime-parent]')].find(b=>b.dataset.runtimeParent===parent)?.focus({preventScroll:true});
    return;
  }
  const lang=e.target.dataset.lang;
  if(!lang)return;
  selectLanguage(lang);
  if(e.detail===0){
    [...$('languages').querySelectorAll('input')].find(b=>b.dataset.lang===lang)?.focus({preventScroll:true});
  }
};
$('search').oninput=()=>{clearHover();rail()};
$('sort-lang').onclick=()=>{state.byCount=!state.byCount;rail()};
$('minimum').oninput=e=>setMinimum(+e.target.value);
$('min-value').onchange=e=>setMinimum(+e.target.value);
$('min-value').onkeydown=e=>{if(e.key==='Enter')e.target.blur()};
$('full-season').onchange=()=>render();
$('golf-filter').onchange=()=>render();
$('golf-count').onclick=inspectGolf;
$('scope').onchange=()=>render();
$('series').onchange=()=>{preferredSeries=$('series').value;render()};
$('dataset-input').onchange=()=>render();
$('evidence').onclick=()=>model.retimed?showSurvey():model.current?showRelease():showEvidence();
$('comparison').onchange=$('compile-target').onchange=$('timing').onchange=()=>render();
function setAxes(x,y){
  scatterViewport=null;$('axis-x').value=x;$('axis-y').value=y;
  // Swapping two axes preserves the population, table and filters.
  if(x===previousAxes['axis-y']&&y===previousAxes['axis-x']){
    for(const r of model.selectedDays)[r.x,r.y]=[r.y,r.x];
    for(const s of model.summaries){
      [s.x,s.y]=[s.y,s.x];
      delete s.details;
    }
    [model.x,model.y]=[model.y,model.x];
    draw();syncLocation();
  }else render();
}
$('swap').onclick=()=>setAxes($('axis-y').value,$('axis-x').value);
for(const [self,other] of [['axis-x','axis-y'],['axis-y','axis-x']]){
  $(self).onchange=()=>{
    if($(self).value===$(other).value)$(other).value=previousAxes[self];
    setAxes($('axis-x').value,$('axis-y').value);
  };
}
$('scatter-tools').onchange=e=>{if(['scatter-scale','chart-axes'].includes(e.target.id))scatterViewport=null;draw();syncLocation()};
$('zoom-in').onclick=()=>zoomScatter(1.5);
$('zoom-out').onclick=()=>zoomScatter(1/1.5);
$('zoom-reset').onclick=()=>{scatterViewport=null;draw(true,false);syncLocation()};
$('scale-tool').onchange=()=>{draw();syncLocation()};
$('box-tools').onchange=e=>{
  if(e.target.id==='aggregation'){render();return;}
  // Switching displays can change row heights. Keep the same language in view.
  const wrap=$('chart-wrap');
  let anchor,offset;
  if(e.target.id==='distribution'&&wrap.scrollTop){
    const rows=[...wrap.querySelectorAll('.rank-row')];
    anchor=rows.findIndex(row=>row.offsetTop>=wrap.scrollTop+wrap.querySelector('.rank-head').offsetHeight);
    if(anchor>=0)offset=rows[anchor].offsetTop-wrap.scrollTop;
  }
  draw(e.target.id==='outliers');
  if(anchor>=0)wrap.scrollTop=wrap.querySelectorAll('.rank-row')[anchor].offsetTop-offset;
  syncLocation();
};
$('top-n').oninput=e=>{state.top=+e.target.value;state.other=false;state.page=0;draw();renderTable();syncLocation()};
$('find-row').oninput=()=>{$('table-head').closest('.submissions-scroll').scrollTop=0;state.page=0;renderTable()};
$('prev').onclick=()=>{$('table-head').closest('.submissions-scroll').scrollTop=0;state.page--;renderTable()};
$('next').onclick=()=>{$('table-head').closest('.submissions-scroll').scrollTop=0;state.page++;renderTable()};
$('export').onclick=download;
$('share-chart').onclick=$('overview-share-chart').onclick=shareChart;
$('help').onclick=methodology;
$('close').onclick=()=>$('inspector').close();
$('inspector').addEventListener('click',e=>{
  if(e.target!==$('inspector'))return;
  const b=e.target.getBoundingClientRect();
  if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$('inspector').close();
});
$('reset').onclick=reset;
$('filters-toggle').onclick=e=>e.currentTarget.setAttribute('aria-expanded',document.body.classList.toggle('open'));
const narrowChart=matchMedia('(max-width: 900px)');
function showChartSettings(on){
  $('settings-toggle').setAttribute('aria-expanded',String(on));
  document.body.classList.toggle('settings-collapsed',!on);
  clearHover();
}
$('settings-toggle').onclick=()=>showChartSettings($('settings-toggle').getAttribute('aria-expanded')!=='true');
narrowChart.addEventListener('change',()=>showChartSettings(!narrowChart.matches));
showChartSettings(!narrowChart.matches);
function setFullscreen(on){
  document.body.classList.toggle('expanded',on);
  document.body.classList.remove('expanded-controls');
  $('fullscreen-controls').hidden=!on;
  $('fullscreen-controls').setAttribute('aria-expanded','false');
  $('fullscreen-controls').textContent='Controls';
  $('fullscreen-label').hidden=!on;
  $('enlarge').setAttribute('aria-pressed',String(on));
  const msg=on?'Exit fullscreen':'Fullscreen chart';$('enlarge').title=msg;$('enlarge').setAttribute('aria-label',msg);
  for(const id of ['filters','filters-toggle','tabs'])$(id).inert=on;
  clearHover();
}
$('enlarge').onclick=()=>setFullscreen(!document.body.classList.contains('expanded'));
$('fullscreen-controls').onclick=()=>{
  const on=document.body.classList.toggle('expanded-controls');
  $('fullscreen-controls').setAttribute('aria-expanded',String(on));
  $('fullscreen-controls').textContent=on?'Hide controls':'Controls';
  clearHover();
};
for(const parent of [$('chart-wrap'),$('languages'),$('strategy-list')]){
  parent.addEventListener('pointermove',e=>{
    if(e.pointerType==='touch'||scatterState?.gesturing)return;
    showInfo(e.target.closest('[data-inspect],[data-key],[data-rail],[data-strategy],[data-strategy-rail]'));
    placeTip(e.clientX,e.clientY);
  });
  parent.addEventListener('pointerleave',clearHover);
  parent.addEventListener('scroll',clearHover,{passive:true});
}
window.addEventListener('scroll',clearHover,{passive:true});
$('chart-wrap').addEventListener('focusin',e=>{
  if(!e.target.matches(':focus-visible'))return;
  const el=e.target.closest('[data-inspect],[data-key],[data-strategy]');
  if(!el)return;
  const b=el.getBoundingClientRect();showInfo(el);placeTip(b.left+b.width/2,b.top+b.height/2);
});
$('chart-wrap').addEventListener('focusout',clearHover);
$('strategy-list').addEventListener('focusin',e=>{if(e.target.matches(':focus-visible'))showInfo(e.target.closest('[data-strategy-rail]'))});
$('strategy-list').addEventListener('focusout',clearHover);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&!$('inspector').open&&document.body.classList.contains('expanded'))$('enlarge').click();
  if(['Enter',' '].includes(e.key)&&e.target.matches('svg [role="button"]')){
    e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}));
  }
});
document.addEventListener('click',e=>{
  if(e.target.closest('#chart-wrap')&&performance.now()<suppressScatterClickUntil)return;
  const target=e.target.closest('[data-order],[data-inspect],[data-key],[data-only],[data-back],[data-pin],[data-language-overview],[data-overview-entry],[data-strategy]');
  if(!target)return;
  const {order,inspect,key,only,back,pin}=target.dataset;
  const plot=!!target.closest('#chart-wrap');
  if(target.dataset.strategy){inspectStrategy(target.dataset.strategy);return;}
  if(target.dataset.overviewEntry){inspectOverviewEntry(target.dataset.overviewEntry);return;}
  if(target.dataset.languageOverview){openLanguageOverview(target.dataset.languageOverview);return;}
  if(order){
    const overview=!!target.closest('#overview-head'),sort=overview?overviewSort:state;
    sort.asc=order===sort.order?!sort.asc:true;
    sort.order=order;
    target.closest('.submissions-scroll').scrollTop=0;
    if(overview)renderOverviewTable();
    else {state.page=0;renderTable();}
  }else if(key){
    const row=model.byKey.get(key);
    if(row){if(plot)openLanguageOverview(row.lang,key);else inspectRow(row,false);}
  }
  else if(pin)selectLanguage(pin,'pin');
  else if(only){$('inspector').close();selectLanguage(only,'only')}
  else if(back!==undefined||inspect==='Other'){
    state.other=inspect==='Other';state.page=0;draw();renderTable();syncLocation();
  }else if(inspect){if(plot)openLanguageOverview(inspect);else inspectLanguage(inspect,false);}
});
let resizeFrame;
new ResizeObserver(()=>{
  cancelAnimationFrame(resizeFrame);resizeFrame=requestAnimationFrame(()=>{if(!overviewLanguage)draw(true)});
}).observe($('chart-wrap'));
const previousAxes={};
// Chart presentation parameters are shared by the full explorer and chart-only view.
const chartOptions=[
  ['frame','chart-axes','samples'],['points','show-samples','dim'],['medians','show-medians','highlight'],
  ['density','show-density','off'],['density-weight','density-weight','language'],['sigma','sigma','both'],['aggregation','aggregation','day'],
  ['distribution','distribution','box'],['box-order','box-order','low'],['scope','scope','eligible'],['count-scale','scale','log']
];
const chartChecks=[['full-season','full-season',false],['labels','labels',true],['global','show-global',false],['outliers','outliers',true]];
function setChartParameter(url,key,value,initial){
  if(value===initial)url.searchParams.delete(key);else url.searchParams.set(key,String(value));
}
function chartURL(){
  const url=new URL(location.href);
  for(const key of ['tag','paradigm'])url.searchParams.delete(key);
  for(const [key,id,value,initial] of [
    ['series',null,preferredSeries,defaultSeries],['input','dataset-input',null,'original'],['view',null,state.view,'scatter'],['timing','timing',null,'launch'],
    ['x','axis-x',null,'loc'],['y','axis-y',null,'speed'],['scatter-scale','scatter-scale',null,'log'],
    ['target','compile-target',null,'default'],['comparison','comparison',null,'all'],
    ['golf',null,golfMode(),'all'],['color',null,state.colorMode,'language'],
    ['ranking-statistic','ranking-statistic',null,'median'],['ranking-reference',null,state.rankingReference,'']
  ]){
    const v=id?$(id).value:value;
    if(id==='axis-x'||id==='axis-y')previousAxes[id]=v;
    setChartParameter(url,key,v,initial);
  }
  for(const [key,id,initial] of chartOptions)setChartParameter(url,key,$(id).value,initial);
  for(const [key,id,initial] of chartChecks)setChartParameter(url,key,$(id).checked?1:0,initial?1:0);
  for(const [dimension,groups] of Object.entries(languageGroups)){
    const selected=state.groupFilters[dimension];
    setChartParameter(url,dimension,selected.size===Object.keys(groups).length?'all':[...selected].join(',')||'none','all');
  }
  setChartParameter(url,'days',state.days.size===DAYS.length?'all':[...state.days].sort((a,b)=>a-b).join(',')||'none','all');
  setChartParameter(url,'languages',state.langs.size===names.length?'all':[...state.langs].sort().join(',')||'none','all');
  setChartParameter(url,'pinned',[...state.pinned].sort().join(','),'');
  setChartParameter(url,'strategy-medians',state.strategyMedians.size===Object.keys(languageGroups.execution).length?'all':[...state.strategyMedians].sort().join(',')||'none','all');
  setChartParameter(url,'strategy-pins',[...state.pinnedStrategies].sort().join(','),'');
  setChartParameter(url,'minimum',requestedMinimum,1);
  setChartParameter(url,'top',+$('top-n').value,10);
  setChartParameter(url,'other',state.view==='pie'&&state.other?1:0,0);
  const zoom=state.view==='scatter'&&scatterViewport;
  setChartParameter(url,'zoom',zoom?[zoom.xMin,zoom.xMax,zoom.yMin,zoom.yMax].map(v=>Number(v.toPrecision(12))).join(','):'','');
  return url;
}
function updateStandaloneLinks(){
  const url=new URL(location.href);url.searchParams.delete('embed');
  for(const id of ['chart-open-explorer','overview-open-explorer'])$(id).href=url.href;
}
function syncLocation(){
  const url=chartURL();
  if(url.href!==location.href)try{history.replaceState(null,'',url)}catch{/* Local previews can disallow URL changes. */}
  updateStandaloneLinks();
}
async function copyChartField(field,status){
  try{
    if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(field.value);}
    else{field.focus();field.select();if(!document.execCommand('copy'))throw Error('Clipboard unavailable');}
    status.textContent='Copied';
  }catch{field.focus();field.select();status.textContent='Selected. Use your copy shortcut.';}
}
function shareChart(){
  const url=chartURL();
  if(overviewLanguage){
    url.searchParams.set('language',overviewLanguage);
    if(overviewSelected)url.searchParams.set('submission',overviewSelected);else url.searchParams.delete('submission');
    for(const key of overviewControls)url.searchParams.set('language-'+key,$('overview-'+key).value);
  }else for(const key of ['language','submission',...overviewControls.map(k=>'language-'+k)])url.searchParams.delete(key);
  url.searchParams.set('embed','1');
  const title=overviewLanguage?overviewLanguage+' · Advent of Code 2026':$('plot-title').textContent+' · Advent of Code 2026';
  dialog('Share chart',`<p>Open the chart on its own or embed this view in another page.</p>
    <label class="share-label" for="chart-link">Chart link</label><div class="share-field"><input id="chart-link" type="url" readonly><button class="bordered" id="copy-chart-link">Copy</button></div>
    <p><a id="open-shared-chart" target="_blank" rel="noopener noreferrer">Open chart ↗</a></p>
    <label class="share-label" for="chart-iframe">HTML embed</label><div class="share-field"><textarea id="chart-iframe" rows="4" readonly></textarea><button class="bordered" id="copy-chart-iframe">Copy</button></div>
    <p id="chart-copy-status" role="status" class="quiet"></p>`);
  $('chart-link').value=url.href;$('open-shared-chart').href=url.href;
  $('chart-iframe').value=`<iframe src="${esc(url.href)}" title="${esc(title)}" width="100%" height="640" loading="lazy" style="border:0"></iframe>`;
  for(const [id,field] of [['copy-chart-link','chart-link'],['copy-chart-iframe','chart-iframe']])$(id).onclick=()=>copyChartField($(field),$('chart-copy-status'));
}
const targetNames={native:'Native executables',Emacs:'Emacs Lisp bytecode'};
const buildRows=[...entries,...retiming];
const compileTargets=sharedBuildTargets(buildRows,'compileMs');
const binaryTargets=sharedBuildTargets(buildRows,'bytes');
const targets=new Set([...compileTargets,...binaryTargets]);
for(const target of [...targets].sort((a,b)=>a.localeCompare(b))){
  $('compile-target').add(new Option(targetNames[target]||target,target));
}
const initial=new URLSearchParams(location.search);
if(Object.hasOwn(release.inputs,initial.get('input')))$('dataset-input').value=initial.get('input');
if(['release','paired','raw','adjusted','retiming'].includes(initial.get('series')))preferredSeries=initial.get('series');
if([...$('compile-target').options].some(o=>o.value===initial.get('target')))$('compile-target').value=initial.get('target');
if(Object.hasOwn(timings,initial.get('timing')))$('timing').value=initial.get('timing');
if(initial.get('comparison')==='fastest')$('comparison').value='fastest';
if(['language','execution'].includes(initial.get('color'))){state.colorMode=initial.get('color');$('color-mode').value=state.colorMode;}
for(const [dimension,groups] of Object.entries(languageGroups)){
  if(initial.has(dimension)){
    const ids=initial.get(dimension).split(',').filter(id=>Object.hasOwn(groups,id));
    if(ids.length||initial.get(dimension)==='none')state.groupFilters[dimension]=new Set(ids);
    $(dimension+'-filter').open=true;
  }
}
if(initial.get('ranking-statistic')==='best')$('ranking-statistic').value='best';
if(names.includes(initial.get('ranking-reference')))state.rankingReference=initial.get('ranking-reference');
for(const k of ['x','y'])if(Object.hasOwn(metrics,initial.get(k)))$('axis-'+k).value=initial.get(k);
if($('axis-x').value===$('axis-y').value)$('axis-y').value=$('axis-x').value==='speed'?'loc':'speed';
if(Object.hasOwn(tabs,initial.get('view')))state.view=initial.get('view');
for(const radio of $('golf-filter').querySelectorAll('input')){
  if(radio.value===initial.get('golf'))radio.checked=true;
}
if(initial.get('scatter-scale')==='percentile')$('scatter-scale').value='percentile';
for(const [key,id] of chartOptions){
  const value=initial.get(key);if([...$(id).options].some(o=>o.value===value))$(id).value=value;
}
for(const [key,id] of chartChecks)if(['0','1'].includes(initial.get(key)))$(id).checked=initial.get(key)==='1';
function selectedFromURL(key,available,convert=x=>x){
  if(!initial.has(key))return null;
  const value=initial.get(key);
  if(value==='none')return new Set();
  const selected=value.split(',').map(convert).filter(x=>available.includes(x));
  return selected.length?new Set(selected):null;
}
state.days=selectedFromURL('days',DAYS,Number)??state.days;
state.langs=selectedFromURL('languages',names)??state.langs;
state.pinned=selectedFromURL('pinned',names)??state.pinned;
const strategyIds=Object.keys(languageGroups.execution);
state.strategyMedians=selectedFromURL('strategy-medians',strategyIds)??state.strategyMedians;
state.pinnedStrategies=selectedFromURL('strategy-pins',strategyIds)??state.pinnedStrategies;
if(initial.has('minimum'))requestedMinimum=Math.max(1,Math.min(50,Math.round(+initial.get('minimum'))||1));
if(initial.has('top')){
  state.top=Math.max(1,Math.min(+$('top-n').max,Math.round(+initial.get('top'))||10));
  $('top-n').value=state.top;
}
state.other=state.view==='pie'&&initial.get('other')==='1';
if(state.view==='scatter'&&initial.has('zoom')){
  const values=initial.get('zoom').split(',').map(Number);
  if(values.length===4&&values.every(Number.isFinite)){
    const [xMin,xMax,yMin,yMax]=values;
    if(xMax>xMin&&yMax>yMin)scatterViewport={xMin,xMax,yMin,yMax};
  }
}
document.body.classList.toggle('chart-only',standaloneChart);
for(const id of ['chart-open-explorer','overview-open-explorer','standalone-summary'])$(id).hidden=!standaloneChart;
render(false,false);
initLanguageOverview();
if(initial.has('language'))openLanguageOverview(initial.get('language'),initial.get('submission'),false,initial);

const pairedRatio=x=>Number(x.toPrecision(5)).toLocaleString('en-US',{maximumSignificantDigits:5})+'×';
function pairDetails([lo,mid,hi]){
  return '<h3>Restricted Mech / this submission</h3>'+
    infoStats([['Paired median',pairedRatio(mid)],['Lower bound',pairedRatio(lo)],['Upper bound',pairedRatio(hi)]])+
    '<p>'+(lo<=1&&hi>=1?'The interval includes parity.':hi<1?'Restricted Mech took less time.':'This submission took less time.')+'</p>';
}

function showEvidence(){
  const w=$('timing').value;
  const title=timings[w].title;
  const rows=replay.rows.filter(r=>r.profile!=='retained-tuned');
  const builds=replay.compiler.rows;
  const source=new Map(entries.map(r=>[r.key,r]));
  const day=r=>source.get(r.key).day;
  const interval=([lo,mid,hi])=>'<b>'+pairedRatio(mid)+'</b><small>'+pairedRatio(lo)+' – '+pairedRatio(hi)+'</small>';
  const cell=r=>'<td>'+time(r[w].ns/1e6)+'</td>';
  const table=(head,body)=>'<div class="table-scroll"><table class="compare"><thead><tr>'+
    head.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+body.join('')+'</tbody></table></div>';
  const days=DAYS.filter(d=>state.days.has(d));
  const candidates=days.flatMap(d=>{
    const mech=rows.find(r=>day(r)===d&&r.profile==='thin-general-v1');
    return rows.filter(r=>day(r)===d&&r.profile==='retained-native').map(peer=>{
      const {lang,author}=source.get(peer.key);
      return '<tr><td>Day '+d+' · '+esc(lang)+'<small>'+esc(author)+'</small>'+(peer.excluded?'<small class="case-note">Excluded · '+esc(peer.excluded)+'</small>':'')+'</td>'+cell(mech)+cell(peer)+
        '<td>'+interval(peer[w].paired)+'</td></tr>';
    });
  });
  const trials=days.map(d=>{
    const general=builds.find(r=>day(r)===d&&r.profile==='thin-general-v1');
    const standard=builds.find(r=>day(r)===d&&r.profile==='retained-tuned');
    return '<tr><td>Day '+d+(general.executable===standard.executable?'<small>Identical file</small>':'')+'</td>'+
      cell(general)+cell(standard)+'<td>'+interval(standard[w].paired)+'</td></tr>';
  });
  dialog(title+' · Paired comparisons',
    '<p>Apple M1 · December 15, 2026 · All finalists for the selected days. The Method panel lists the compiler restrictions.'+
    (days.includes(1)?' One Day 1 C entry failed the original example. We show its puzzle timing here and exclude it from replay rankings.':'')+'</p>'+
    '<p>Times are raw medians. Ratios are medians of round-by-round comparisons, with restricted Mech on top. Below 1× means less time for restricted Mech. An interval crossing 1× is inconclusive.</p>'+
    '<h3>Selected submissions · '+replay.rounds+' rounds</h3>'+
    table(['Day and peer','Mech','Peer','Mech / peer'],candidates)+
    '<h3>Compiler settings · '+replay.compiler.rounds+' separate rounds</h3>'+
    '<p>Both binaries were rebuilt from the same Mech source and configuration. Standard enables the original compiler passes.</p>'+
    table(['Day','Restricted','Standard','Ratio'],trials)+
    '<p>We used sign-test intervals with a 95% familywise target across both windows, corrected separately for 68 peer and control comparisons and 24 compiler comparisons. They assume independent rounds. Shared machine load, selection of finalists and tuning on the same inputs limit what these results can establish.</p>');
}
