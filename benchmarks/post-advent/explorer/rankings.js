// The rankings reuse the explorer's per-day ratios and give every measured
// language one vote, regardless of the number of authors or timing rounds.
const rankingMetrics=[
  {key:'launch',title:'Launch speed',field:'speed',better:'Faster',worse:'Slower',baseline:'fastest launch'},
  {key:'resident',title:'Resident speed',field:'speed',better:'Faster',worse:'Slower',baseline:'fastest resident'},
  {key:'memory',title:'Peak memory',field:'memory',better:'Less memory',worse:'More memory',baseline:'lowest peak RSS'},
  {key:'loc',title:'Source length',field:'length',better:'Shorter',worse:'Longer',baseline:'shortest source'},
  {key:'compile',title:'Compile time',field:'compile',better:'Faster builds',worse:'Slower builds',baseline:'fastest build'},
  {key:'binary',title:'Binary size',field:'binary',better:'Smaller binaries',worse:'Larger binaries',baseline:'smallest output'}
];
function rankingSeries(base,days,min,every,target,statistic,selected=()=>true){
  return rankingMetrics.map(metric=>{
    const {key,field}=metric;
    const rows=key==='resident'?timingRows(base,'resident'):
      key==='compile'?selectBuilds(base,target==='default'?'standard':target):
      key==='binary'?selectBuilds(base,target==='default'?'native':target):base;
    const measured=rows.filter(r=>Number.isFinite(r[field])&&r[field]>0&&selected(r));
    const languages=byLanguage(measured,days,min,every,true);
    const entries=[...languages].map(([lang,bucket])=>{
      const daily=[...group(bucket,'day').values()].map(rs=>{
        const values=rs.map(r=>r[field]);
        return statistic==='best'?Math.min(...values):median(values);
      });
      return {lang,rows:bucket,value:median(daily),days:daily.length,submissions:bucket.length};
    });
    return {...metric,entries};
  });
}
function rankingLanguages(series,base,days){
  const keys=new Set(series.flatMap(metric=>metric.entries.flatMap(entry=>entry.rows.map(r=>r.key))));
  return group(base.filter(r=>days.has(r.day)&&keys.has(r.key)),'lang');
}
function rankingStats(entries,referenceLanguage=''){
  const values=entries.map(r=>r.value),n=values.length;
  if(!n)return {n,midpoint:null,reference:null,sd:0,maxDistance:0,rows:[]};
  const midpoint=median(values),logs=values.map(Math.log2),mean=logs.reduce((sum,v)=>sum+v,0)/n;
  const sd=n<2?0:Math.sqrt(logs.reduce((sum,v)=>sum+(v-mean)**2,0)/(n-1));
  const reference=referenceLanguage?entries.find(r=>r.lang===referenceLanguage)?.value??null:midpoint;
  if(reference===null)return {n,midpoint,reference,sd,maxDistance:0,rows:[]};
  const rows=entries.map((r,i)=>({...r,distance:sd===0?0:(logs[i]-Math.log2(reference))/sd}));
  return {n,midpoint,reference,sd,maxDistance:Math.max(...rows.map(r=>Math.abs(r.distance))),rows};
}
// Pack horizontally overlapping dot labels into vertical lanes using the same
// interval strategy as the Benchmark Game rankings.
function rankingLayout(rows,extent,width,boundsFor){
  const lanes=[],points=[];
  for(const row of rows.slice().sort((a,b)=>a.distance-b.distance||a.lang.localeCompare(b.lang))){
    const x=(row.distance+extent)/(2*extent)*width;
    const [start,end]=boundsFor(row,x);
    let lane=lanes.findIndex(last=>start-last>=12);
    if(lane<0){lane=lanes.length;lanes.push(end);}else lanes[lane]=end;
    points.push({row,x,lane});
  }
  return {points,lanes:lanes.length};
}
const rankingDistance=z=>(z>0?'+':'')+z.toFixed(2)+'σ';
let rankingRenderStats=new Map();
function rankingCard(container,metric,stats,extent){
  const card=document.createElement('section');card.className='ranking-card';card.dataset.rankingMetric=metric.key;
  container.append(card);
  const head=document.createElement('div');head.className='ranking-heading';
  const label=state.rankingReference||'Language median';
  const units=stats.rows.some(r=>baseLanguage(r.lang)!==r.lang)?'language runtime':'language';
  head.innerHTML=`<h3>${esc(metric.title)}</h3><span>${stats.reference===null?'—':`${esc(label)} ${ratio(stats.reference)} ${esc(metric.baseline)} · ${plural(stats.n,units)}`}</span>`;
  card.append(head);
  if(!stats.rows.length){
    const empty=document.createElement('p');empty.className='quiet';empty.textContent=stats.n?'The selected reference language has no measurement in this dimension.':'No eligible measurements for this dimension.';card.append(empty);return;
  }
  const directions=document.createElement('div');directions.className='ranking-directions';directions.innerHTML=`<span>${esc(metric.better)} ←</span><span>→ ${esc(metric.worse)}</span>`;card.append(directions);
  const width=Math.max(290,card.clientWidth-24),left=25,right=22,plotWidth=width-left-right;
  const chart=node('svg',{class:'ranking-chart',viewBox:`0 0 ${width} 100`,role:'group','aria-label':`${metric.title}, log₂ sample standard deviations from ${label}`,'data-ranking-metric':metric.key,'data-ranking-extent':extent},card);
  const labels=new Map(stats.rows.map(row=>[row.lang,{node:text(chart,row.lang,0,0,{class:'ranking-language-label',visibility:'hidden'})}]));
  for(const label of labels.values())label.width=label.node.getBBox().width;
  const labelPosition=(row,x)=>{
    const w=labels.get(row.lang).width,offset=9;
    if(x+offset+w<=plotWidth)return {anchor:'start',x:x+offset,dy:0,start:x-5,end:x+offset+w};
    if(x-offset-w>=0)return {anchor:'end',x:x-offset,dy:0,start:x-offset-w,end:x+5};
    const lx=Math.max(0,Math.min(x-w/2,plotWidth-w));return {anchor:'start',x:lx,dy:-13,start:Math.min(x-5,lx),end:Math.max(x+5,lx+w)};
  };
  const layout=rankingLayout(stats.rows,extent,plotWidth,(r,x)=>{const p=labelPosition(r,x);return [p.start,p.end]});
  const top=16,laneGap=27,plotHeight=Math.max(42,layout.lanes*laneGap+10),height=top+plotHeight+32;
  chart.setAttribute('viewBox',`0 0 ${width} ${height}`);chart.dataset.rankingLanes=layout.lanes;
  const X=z=>left+(z+extent)/(2*extent)*plotWidth;
  // Draw bands below the labels and markers.
  const bands=node('g',{'pointer-events':'none'},chart);chart.prepend(bands);
  for(let z=-extent;z<extent;z++)node('rect',{x:X(z),y:top,width:plotWidth/(2*extent),height:plotHeight,class:'ranking-band',opacity:Math.ceil(Math.abs(z+.5))%2?.7:.28},bands);
  const tickStep=Math.max(1,Math.ceil(34*2*extent/plotWidth));
  for(let z=-extent;z<=extent;z++){
    node('line',{x1:X(z),x2:X(z),y1:top,y2:top+plotHeight,class:z===0?'ranking-zero':'grid-line'},bands);
    if(z===0||z%tickStep===0)text(bands,`${z>0?'+':''}${z}σ`,X(z),top+plotHeight+19,{class:'tick','text-anchor':'middle'});
  }
  for(const point of layout.points){
    const {row,x,lane}=point,p=labelPosition(row,x),y=top+13+lane*laneGap,color=col(row.lang);
    const description=`${row.lang} · ${ratio(row.value)} ${metric.baseline} · ${rankingDistance(row.distance)} · ${row.days}/${state.days.size} days`;
    const mark=node('g',{class:'ranking-mark',tabindex:0,role:'button','aria-label':description,'data-inspect':row.lang,'data-ranking-metric':metric.key,'data-ranking-value':row.value,'data-sigma-distance':row.distance},chart);
    node('circle',{cx:left+x,cy:y,r:4.5,fill:color,stroke:row.lang===state.rankingReference?'var(--accent)':'var(--panel)','stroke-width':row.lang===state.rankingReference?2.4:1},mark);
    const t=labels.get(row.lang).node;t.setAttribute('x',left+p.x);t.setAttribute('y',y+p.dy);t.setAttribute('text-anchor',p.anchor);t.setAttribute('dominant-baseline','central');t.setAttribute('fill',color);t.removeAttribute('visibility');mark.append(t);
  }
}
function renderRankings(){
  const wrap=$('chart-wrap');$('plot-title').textContent='Language rankings';
  const stat=$('ranking-statistic').value;$('subtitle').textContent=`Median of ${stat==='best'?'best daily values':'daily medians'} · equal weight per measured day`;
  hint('Hover or focus a language for its ratio, σ distance and measured-day coverage. Select it for submissions.');
  const reference=$('ranking-reference'),langs=[...model.active.keys()].sort((a,b)=>a.localeCompare(b));
  if(state.rankingReference&&!langs.includes(state.rankingReference))langs.push(state.rankingReference);
  const options='<option value="">Language median</option>'+langs.map(l=>`<option value="${esc(l)}">${esc(l)}${model.active.has(l)?'':' (filtered)'}</option>`).join('');
  if(reference.innerHTML!==options)reference.innerHTML=options;reference.value=state.rankingReference;
  const series=model.ranks.map(metric=>({...metric,stats:rankingStats(metric.entries.filter(r=>model.active.has(r.lang)),state.rankingReference)}));
  rankingRenderStats=new Map(series.map(m=>[m.key,m]));
  const extent=Math.max(3,Math.ceil(Math.max(...series.map(m=>m.stats.maxDistance))));
  const container=document.createElement('div');container.className='ranking-cards';wrap.append(container);
  for(const metric of series)rankingCard(container,metric,metric.stats,extent);
  $('caption').innerHTML='<span>Distances use log₂ sample SD around the selected reference. Each dimension uses its own measured languages and daily baseline.</span><span>Default build outputs: standard compile targets and native binary size.</span>';
}
