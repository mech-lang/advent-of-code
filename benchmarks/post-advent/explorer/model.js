// Each population has fixed full-day denominators, even for a single selected language.
const DAYS=Array.from({length:12},(_,i)=>i+1);
function group(rows, by) {
  const groups=new Map();
  for (const r of rows) {
    const key=r[by];
    if (!groups.has(key)) groups.set(key,[]);
    groups.get(key).push(r);
  }
  return groups;
}
// The target selector defines the build population. Apply it before day,
// language and minimum-count filters, leaving timing and LOC baselines intact.
const standardTargets=new Set(['native','JVM','.NET','RV64','JavaScript']);
function sharedBuildTargets(rows,metric){
  const languages=new Map();
  for(const row of rows){
    if(!row.compileTarget||!row.lang||!(row[metric]>0))continue;
    if(!languages.has(row.compileTarget))languages.set(row.compileTarget,new Set());
    languages.get(row.compileTarget).add(row.lang);
  }
  return new Set([...languages].filter(([,langs])=>langs.size>1).map(([target])=>target));
}
function selectBuilds(rows,target){
  if(target==='all')return rows;
  const kept=rows.filter(r=>target==='standard'?standardTargets.has(r.compileTarget):r.compileTarget===target);
  const result=kept.map(r=>({...r}));
  normalize(result,true);
  return result;
}
function normalize(rows,buildsOnly=false){
  for(const day of group(rows,'day').values()){
    const baseline=Math.min(...day.filter(r=>r.loc>0).map(r=>r.loc));
    const quickest=Math.min(...day.filter(r=>r.compileMs>0).map(r=>r.compileMs));
    const smallest=Math.min(...day.filter(r=>r.bytes>0).map(r=>r.bytes));
    for(const r of day){
      if(!buildsOnly&&r.loc>0)r.length=r.loc/baseline;
      if(r.compileMs>0)r.compile=r.compileMs/quickest;
      if(r.bytes>0)r.binary=r.bytes/smallest;
    }
  }
}
function filterGolf(rows,mode){
  if(mode!=='exclude'&&mode!=='only')return rows;
  const kept=rows.filter(r=>Boolean(r.golf)===(mode==='only')).map(r=>({...r}));
  for(const day of group(kept.filter(r=>r.ms>0),'day').values()){
    // Preserve adjustment across timing batches. Raw milliseconds aren't comparable across runs.
    const fastest=Math.min(...day.map(r=>r.speed));
    const smallest=Math.min(...day.map(r=>r.memory));
    for(const r of day){
      r.speed/=fastest;
      if(r.memory>0)r.memory/=smallest;
    }
  }
  normalize(kept);
  return kept;
}
// Keep actual metrics separate from chart coordinates. The selected timing
// never substitutes another window when an entry has no sample.
function timingRows(rows,window){
  if(window==='launch')return rows;
  const result=[];
  for(const day of group(rows.filter(r=>r.windows?.[window]),'day').values()){
    const fastest=Math.min(...day.map(r=>r.windows[window].ms));
    for(const r of day){
      const {ms,runs}=r.windows[window];
      result.push({...r,ms,runs,speed:ms/fastest});
    }
  }
  return result;
}
// Pick one measured program per language and puzzle using the active speed ratio.
// The daily baselines and other metrics belong to the original selected program.
function fastestPerDay(rows,languageKey=lang=>lang){
  const winners=[],languages=new Map();
  for(const row of rows.filter(r=>r.ms>0&&r.speed>0)){
    const key=languageKey(row.lang),bucket=languages.get(key)??[];
    bucket.push(row);languages.set(key,bucket);
  }
  for(const language of languages.values()){
    for(const day of group(language,'day').values()){
      winners.push(day.reduce((best,r)=>r.speed<best.speed||
        (r.speed===best.speed&&r.key<best.key)?r:best));
    }
  }
  return winners;
}
function project(rows,x,y){
  const field=axis=>axis==='loc'?'length':axis;
  return rows.filter(r=>r[field(x)]>0&&r[field(y)]>0)
    .map(r=>({...r,x:r[field(x)],y:r[field(y)]}));
}
function eligibleRows(rows,scope){
  return rows.filter(r=>r.eligible!==false&&(scope==='timed'?r.ms>0:scope==='eligible'?r.eligible:true));
}
function sampleCount(rows,daily){
  return daily?new Set(rows.map(r=>r.day)).size:rows.length;
}
function byLanguage(rows,days,min,every,daily=false){
  const groups=group(rows,'lang'),matching=new Map();
  for(const [lang,all] of groups){
    if(every && new Set(all.map(r=>r.day)).size!==DAYS.length) continue;
    const hits=all.filter(r=>days.has(r.day));
    if(sampleCount(hits,daily)>=min) matching.set(lang,hits);
  }
  return matching;
}
function observations(rows,field,mode='day'){
  const values=rs=>rs.map(r=>r[field]).filter(v=>v>0);
  return mode==='day'?[...group(rows,'day').values()].map(v=>median(values(v))).filter(v=>v!==null):values(rows);
}
function summarize(lang,rows,axesOnly=false){
  const points=rows.filter(r=>r.x>0&&r.y>0);
  const stats={lang,rows,days:new Set(rows.map(r=>r.day)).size,points};
  for(const k of axesOnly?['x','y']:['x','y','speed','loc','length','ms','memory','rss','binary','bytes','compile','compileMs']){
    stats[k]=median(observations(k==='x'||k==='y'?points:rows,k));
  }
  return stats;
}
const MIN_BOX_N=5;
function boxStats(values){
  const sorted=values.slice().sort((a,b)=>a-b);
  if(sorted.length<MIN_BOX_N) return {n:sorted.length,mid:median(sorted),dots:sorted};
  const quantile=p=>{
    const i=(sorted.length-1)*p,lo=Math.floor(i);
    return sorted[lo]+(i-lo)*(sorted[Math.ceil(i)]-sorted[lo]);
  };
  const q1=quantile(.25),q3=quantile(.75),mid=median(sorted),margin=1.5*(q3-q1);
  const low=Math.min(q1,sorted.find(v=>v>=q1-margin));
  const high=Math.max(q3,sorted.slice().reverse().find(v=>v<=q3+margin));
  return {n:sorted.length,q1,mid,q3,low,high,outliers:sorted.filter(v=>v<low||v>high)};
}
// Separate coincident or nearly coincident observations vertically. Their
// horizontal positions remain exact, even when all four values are equal.
function dotPositions(values,position){
  const xs=values.map(position),points=[];
  for(let i=0;i<xs.length;){
    let end=i+1;
    while(end<xs.length&&xs[end]-xs[end-1]<8) end++;
    const center=(i+end-1)/2;
    for(;i<end;i++)points.push({cx:xs[i],cy:16+(i-center)*7.5,value:values[i]});
  }
  return points;
}
// Preserve the day and contributing rows for inspection, even when values tie.
function distributionPoints(rows,field,mode){
  const measured=rows.filter(r=>r[field]>0);
  const sets=mode==='day'?[...group(measured,'day').values()]:measured.map(r=>[r]);
  return sets.map(items=>({day:items[0].day,items,value:median(items.map(r=>r[field]))}))
    .sort((a,b)=>a.value-b.value||a.day-b.day);
}
// Pack sorted observations into the nearest free lane on either side of
// the center. Dense stacks share the available height. Never jitter the x value.
function stripLayout(points,position){
  const spacing=points.length>50?5:7;
  const ends=[];
  const dots=points.map(({value})=>{
    const cx=position(value);
    let i=0;
    while(i<ends.length&&cx-ends[i]<spacing)i++;
    ends[i]=cx;
    return {cx,lane:i%2?-(i+1)/2:i/2};
  });
  const depth=Math.floor(ends.length/2);
  const pitch=Math.min(spacing,30/Math.max(depth,1));
  const height=Math.max(32,2*depth*pitch+12);
  const radius=Math.max(1.6,Math.min(spacing/2-.3,pitch/2));
  return {height,radius,dots:dots.map(({cx,lane})=>({cx,cy:height/2+pitch*lane}))};
}
function countsByLanguage(groups){
  return [...groups].map(([lang,rows])=>({lang,rows,n:rows.length}))
    .sort((a,b)=>b.n-a.n||a.lang.localeCompare(b.lang));
}
function partition(counts,top,other){
  const rest=counts.slice(top);
  if(other&&rest.length) return rest;
  const visible=counts.slice(0,top);
  if(rest.length) visible.push({lang:'Other',n:rest.reduce((a,b)=>a+b.n,0),remaining:rest.length});
  return visible;
}
function reference(points){
  return {x:median(points.map(p=>p.x)),y:median(points.map(p=>p.y))};
}
// Filter changes can zoom the plot without changing the daily baselines.
// Use the summaries already computed for the language markers.
// The data extent is the hard bound for both ratio axes. A tiny extent is
// necessary only when every observation on an axis has exactly the ratio 1.
function ratioDomainLimits(rows){
  const maximum=axis=>Math.max(0,...rows.map(r=>Math.log2(r[axis])).filter(Number.isFinite))||1/1024;
  return {xMin:0,xMax:maximum('x'),yMin:0,yMax:maximum('y')};
}
function domainFor(rows,focus,medians){
  const limits=ratioDomainLimits(rows);
  if(!focus)return limits;
  const members=medians??[...group(rows,'lang')].map(([lang,v])=>summarize(lang,v));
  function span(axis,pad){
    const max=limits[axis+'Max'];
    const values=members.map(r=>Math.log2(r[axis])).filter(Number.isFinite);
    if(!values.length)return [0,max];
    const lo=Math.min(...values),hi=Math.max(...values);
    const width=Math.min(max,Math.max(2.3,hi-lo+pad+.25));
    const min=Math.max(0,Math.min(max-width,(lo+hi+.25-pad-width)/2));
    return [min,Math.min(max,min+width)];
  }
  const [xMin,xMax]=span('x',.15),[yMin,yMax]=span('y',.18);
  return {xMin,xMax,yMin,yMax};
}

// Empirical ranks of the selected observations. Equal ratios share a midrank;
// interpolation places a median between its neighboring observed ratios.
function percentileRank(values){
  const sorted=values.filter(v=>Number.isFinite(v)&&v>0).slice().sort((a,b)=>a-b);
  if(sorted.length<2)return ()=>50;
  const ranks=[];
  for(let first=0;first<sorted.length;){
    let end=first+1;
    while(end<sorted.length&&sorted[end]===sorted[first])end++;
    ranks.push({value:sorted[first],rank:50*(first+end-1)/(sorted.length-1)});
    first=end;
  }
  if(ranks.length===1)return ()=>50;
  return value=>{
    if(!Number.isFinite(value)||value<=0)return NaN;
    if(value<ranks[0].value)return 0;
    if(value>ranks.at(-1).value)return 100;
    let lo=0,hi=ranks.length-1;
    while(lo<hi){
      const mid=Math.floor((lo+hi)/2);
      if(ranks[mid].value<value)lo=mid+1;else hi=mid;
    }
    const upper=ranks[lo];
    if(upper.value===value)return upper.rank;
    const lower=ranks[lo-1];
    const fraction=(value-lower.value)/(upper.value-lower.value);
    return lower.rank+fraction*(upper.rank-lower.rank);
  };
}
function percentileDomain(medians,focus,transformX,transformY){
  function span(axis,transform){
    if(!focus)return [0,100];
    const values=medians.map(r=>transform(r[axis])).filter(Number.isFinite);
    if(!values.length)return [0,100];
    const lo=Math.min(...values),hi=Math.max(...values),width=Math.min(100,Math.max(15,hi-lo+6));
    const min=Math.max(0,Math.min(100-width,(lo+hi-width)/2));
    return [min,min+width];
  }
  const [xMin,xMax]=span('x',transformX),[yMin,yMax]=span('y',transformY);
  return {xMin,xMax,yMin,yMax};
}

// Preserve every archived ratio. The raw view divides only like windows.
function rawRatios(rows){
  const copies=rows.map(row=>({...row}));
  for(const day of group(copies.filter(r=>r.ms>0),'day').values()){
    const min=Math.min(...day.map(r=>r.ms));
    for(const r of day)r.speed=r.ms/min;
  }
  return copies;
}

function pairedRows(entries,observations){
  const source=new Map(entries.map(r=>[r.key,r]));
  const rows=[];
  for(const sample of observations){
    if(sample.profile==='retained-tuned'||sample.excluded)continue;
    const {key,day,author,lang,url,source:link,eligible,scope,loc,golf,file,notes}=source.get(sample.key);
    // The survey memory, size, and build data can belong to other binaries.
    const labels=notes.filter(label=>label!=='Tuned compiler campaign'&&!(sample.caveat&&label==='Example override'));
    if(sample.profile==='thin-general-v1')labels.unshift('Restricted compiler');
    if(sample.profile==='short-standard')labels.unshift('Short Mech source · Standard compiler');
    if(sample.caveat)labels.unshift(sample.caveat);
    rows.push({key,day,author,lang,url,source:sample.source??link,eligible,scope,loc:sample.loc??loc,
      golf,file:sample.file??file,notes:labels,
      replay:sample,ms:sample.launch.ns/1e6,runs:sample.launch.runs,
      windows:{resident:{ms:sample.resident.ns/1e6,runs:sample.resident.runs,timer:sample.timer??'native-paired-v1'}}});
  }
  normalize(rows);
  return rawRatios(rows);
}
