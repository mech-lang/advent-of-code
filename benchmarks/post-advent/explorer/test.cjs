// Run with node --test explorer/test.cjs after rebuilding the study.
const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');
const read = p => readFileSync(join(__dirname, p), 'utf8');
const context = vm.createContext({});
vm.runInContext(read('benchmark.js')+'\n'+read('model.js')+'\n'+read('language-groups.js')+'\n'+read('rankings.js')+'\nthis.languageGroups=languageGroups;this.rankingMetrics=rankingMetrics;', context);
const {normalize, project, timingRows, fastestPerDay, filterGolf, byLanguage, eligibleRows, summarize, observations, boxStats, partition,
       domainFor, countsByLanguage, spread, darkColor, dotPositions} = context;
const html = read('../cumulative/explorer.html');
const {entries,colors} = JSON.parse(html.match(/<script id="aoc-data" type="application\/json">([^<]*)<\/script>/)[1]);
normalize(entries);
const days = new Set(Array.from({length:12},(_,i)=>i+1));
const timed = eligibleRows(entries, 'timed');
const points = project(timed,'loc','speed');
const all = byLanguage(timed,days,1,false);
const excludedKeys = new Set(entries.filter(r=>!r.eligible).map(r=>r.key));
const historical = Object.values(JSON.parse(read('../cumulative/submissions.json'))).flat()
  .filter(r=>r.timed).map(r=>({day:r.day,lang:r.language,speed:r.measurement.time_times_fastest}));
const historicalByLanguage = byLanguage(historical,days,1,false);

test('density matches the Benchmarks Game grid, kernel and relative color scale',()=>{
  const {densityGrid,densityColor}=context;
  const field=densityGrid([{x:2,y:4,language:'A',program:'a',weight:1}],{xMin:0,xMax:4,yMin:0,yMax:9});
  assert.equal(field.cells.length,48*36);
  assert.equal(field.bandwidth_x,4/48*1.25);
  assert.equal(field.bandwidth_y,9/36*1.25);
  assert.equal(densityColor(0,0),'rgb(21,27,33)');
  assert.equal(densityColor(1,9),'rgb(30,92,122)');
  assert.equal(densityColor(4,9),'rgb(48,176,160)');
  assert.equal(densityColor(9,9),'rgb(246,192,78)');
});

test('density offers equal total weight per language or per submission',()=>{
  const {densityPoints,registerRuntimeVariants}=context;
  registerRuntimeVariants([{lang:'Density test',runtime:'A',strategy:'native'},{lang:'Density test',runtime:'B',strategy:'vm'}]);
  const rows=[{lang:'Density test · A',x:1,y:2,key:'a'},{lang:'Density test · A',x:2,y:3,key:'b'},
    {lang:'Density test · B',x:3,y:4,key:'c'},{lang:'Other test',x:4,y:5,key:'d'}];
  const weighted=densityPoints(rows,'language');
  assert.deepEqual(Array.from(weighted,p=>p.weight),[1/3,1/3,1/3,1]);
  assert.equal(weighted.reduce((sum,p)=>sum+p.weight,0),2);
  assert.deepEqual(Array.from(densityPoints(rows,'submission'),p=>p.weight),[1,1,1,1]);
});

test('balanced density divides by day, base language, then submission',()=>{
  const {densityPoints,registerRuntimeVariants}=context;
  registerRuntimeVariants([{lang:'Common',runtime:'A',strategy:'native'},{lang:'Common',runtime:'B',strategy:'vm'}]);
  const rows=[
    {day:1,lang:'Common · A',key:'1a'},{day:1,lang:'Common · B',key:'1b'},
    {day:1,lang:'Rare',key:'1c'},{day:3,lang:'Common · A',key:'3a'}
  ].map((r,i)=>({...r,x:1+i,y:2+i}));
  const weights=rs=>Array.from(densityPoints(rs,'balanced'),p=>p.weight);
  assert.deepEqual(weights(rows),[1/8,1/8,1/4,1/2]);
  assert.deepEqual(weights(rows.slice(0,3)),[1/4,1/4,1/2]);
  assert.deepEqual(weights(rows.filter(r=>r.lang!=='Rare')),[1/4,1/4,1/2]);
  assert.deepEqual(weights([]),[]);
  const duplicate={...rows[3],key:'3b'};
  assert.deepEqual(weights([...rows,duplicate]),[1/8,1/8,1/4,1/4,1/4]);
  assert.deepEqual(Array.from(densityPoints(rows,'language'),p=>p.weight),[1/3,1/3,1,1/3]);
  assert.deepEqual(Array.from(densityPoints(rows,'submission'),p=>p.weight),[1,1,1,1]);
});

test('build target menu includes only distinct multi-language measured targets',()=>{
  const rows=[{compileTarget:'native',lang:'C',compileMs:1,bytes:3},
    {compileTarget:'native',lang:'Rust',compileMs:2,bytes:5},
    {compileTarget:'Julia image',lang:'Julia',compileMs:2,bytes:4},
    {compileTarget:'Julia image',lang:'Julia',compileMs:3,bytes:6},
    {compileTarget:'JavaScript',lang:'Gleam',compileMs:1},
    {compileTarget:'JavaScript',lang:'TypeScript',compileMs:2},
    {compileTarget:'Raku bytecode',lang:'Raku',compileMs:1},
    {compileTarget:'Raku bytecode',lang:'Other'}];
  assert.deepEqual([...context.sharedBuildTargets(rows,'compileMs')],['native','JavaScript']);
  assert.deepEqual([...context.sharedBuildTargets(rows,'bytes')],['native']);
  assert.equal(context.selectBuilds(rows,'all').length,rows.length);
});

test('reviewed incomplete submissions remain outside all chart populations',()=>{
  for(const r of entries.filter(r=>r.scope==='incomplete source')){
    assert.equal(r.eligible,false);
    for(const key of ['ms','rss','loc','windows','compileMs','bytes'])assert.equal(r[key],undefined);
    assert.ok(r.notes.length>0);
  }
  for(const scope of ['all','eligible','timed'])assert.ok(eligibleRows(entries,scope).every(r=>r.eligible));
});

test('full-day baselines, fixed scale, and direct links',()=>{
  assert.equal(new Set(entries.map(r=>r.key)).size, entries.length);
  for(const r of entries){
    assert.match(darkColor(colors[r.lang]),/^#[0-9a-f]{6}$/i);
    assert.match(r.url,/^https:\/\/www\.reddit\.com\/r\/adventofcode\/comments\/[a-z0-9]+\/[^/]+\/(?:[a-z0-9]+\/)?$/, r.key);
    for(const link of [r.url,r.source].filter(Boolean))assert.equal(new URL(link).protocol,'https:');
  }
  for(const d of days){
    const rows=timed.filter(r=>r.day===d);
    for(const field of ['speed','memory','length']){
      const xs=rows.map(r=>r[field]).filter(Boolean);
      assert.equal(Math.min(...xs),1);
    }
    const loc=Math.min(...rows.map(r=>r.loc).filter(Boolean));
    assert.ok(rows.every(r=>r.loc?r.length===r.loc/loc:!r.length));
  }
  const domain=domainFor(points,false);
  assert.ok(points.every(r=>Math.log2(r.x)<=domain.xMax&&Math.log2(r.y)<=domain.yMax));
  const a=[{day:1,lang:'A',loc:4,speed:1},{day:1,lang:'B',loc:12,speed:2}];
  normalize(a);
  assert.equal(byLanguage(a,new Set([1]),1,false).get('B')[0].length,3);
});
test('ratio domains are bounded by one and each measured maximum',()=>{
  const rows=[{x:1,y:2},{x:3,y:64},{x:16,y:4}];
  const bounds=domainFor(rows,false);
  assert.equal(bounds.xMin,0);assert.equal(bounds.yMin,0);
  assert.equal(bounds.xMax,4);assert.equal(bounds.yMax,6);
  const focused=domainFor(rows,true,[{x:16,y:64}]);
  assert.ok(focused.xMin>=0&&focused.yMin>=0&&focused.xMax<=4&&focused.yMax<=6);
  const narrow=domainFor([{x:1.00001,y:1}],false);
  assert.equal(narrow.xMax,Math.log2(1.00001));
  assert.ok(narrow.yMax>narrow.yMin);
});
test('reviewed flags apply before language filters and rebase adjusted results without changing the original',()=>{
  const reviews=JSON.parse(read('golf.json'));
  const flagged=entries.filter(r=>r.golf);
  assert.ok(flagged.length>0);
  assert.deepEqual(flagged.map(r=>r.key).sort(), reviews.map(r=>r.key).sort());
  const justGolf=filterGolf(entries,'only');
  assert.deepEqual(justGolf.map(r=>r.key),flagged.map(r=>r.key));
  assert.equal(filterGolf(entries,'all'),entries);
  assert.equal(filterGolf(entries,'invalid'),entries);
  const kept=filterGolf(entries,'exclude');
  assert.ok(kept.some(r=>r.loc===1));
  assert.ok(kept.every(r=>!r.golf));
  for(const scope of ['all','eligible','timed']){
    assert.equal(eligibleRows(kept,scope).length+eligibleRows(flagged,scope).length,eligibleRows(entries,scope).length);
  }
  const demo=[
    {day:1,lang:'A',loc:1,speed:1,memory:1,ms:2,golf:'golfed'},
    {day:1,lang:'B',loc:4,speed:2,memory:6,ms:8},
    {day:1,lang:'B',loc:6,speed:3,memory:3,ms:6},
    {day:2,lang:'A',loc:5,speed:1,memory:1,ms:3}
  ];
  normalize(demo);
  const clean=filterGolf(demo,'exclude');
  assert.deepEqual(project(clean,'loc','speed').map(r=>[r.x,r.y,r.speed,r.memory,r.ms]),[[1,1,1,2,8],[1.5,1.5,1.5,1,6],[1,1,1,1,3]]);
  assert.equal(demo[1].length,4);
  assert.equal(demo[1].speed,2);
  assert.equal(demo[1].memory,6);
  assert.deepEqual([...byLanguage(clean,days,2,false).keys()],['B']);
});
test('minimum is for selected days, full-season check uses the whole population',()=>{
  const complete=[...days].map(day=>({day,lang:'all'}));
  const samples=[...complete,{day:1,lang:'one'},{day:1,lang:'one'},{day:1,lang:'one'}];
  assert.deepEqual([...byLanguage(samples,new Set([1]),3,false).keys()],['one']);
  assert.deepEqual([...byLanguage(samples,new Set([1]),1,true).keys()],['all']);
  assert.equal(byLanguage(samples,new Set(),1,false).size,0);
  assert.equal(byLanguage(samples,new Set([1]),3,true).size,0);
  assert.ok([...byLanguage(timed,days,1,true).values()].every(v=>new Set(v.map(r=>r.day)).size===12));
});
test('six submissions on four days satisfy only the submission threshold of six',()=>{
  const rows=[1,1,2,4,4,5].map(day=>({lang:'D',day,speed:1}));
  assert.equal(byLanguage(rows,days,6,false,true).has('D'),false);
  assert.equal(byLanguage(rows,days,4,false,true).has('D'),true);
  assert.equal(byLanguage(rows,days,6,false,false).get('D').length,6);
  assert.equal(observations(rows,'speed','day').length,4);
});
test('each day has equal weight, even when authors and lengths vary',()=>{
  const rows = [{day:1,x:2,speed:1},{day:1,x:6,speed:2},{day:1,x:10,speed:3},{day:2,x:4,speed:8}].map(r=>({...r,y:r.speed}));
  const s=summarize('test',rows);
  assert.equal(s.x,5);
  assert.equal(s.y,5);
  assert.equal(boxStats(observations(rows,'speed','submission')).mid,2.5);
  assert.equal(spread([{x:1,y:1}]),null);
  assert.equal(spread([{x:1,y:1},{x:2,y:2}]).area,0);
});
test('distribution dots preserve the selected population and the box median',()=>{
  const {distributionPoints}=context;
  const rows=[{day:1,speed:1},{day:1,speed:5},{day:2,speed:null},{day:3,speed:3}];
  const daily=distributionPoints(rows,'speed','day');
  assert.deepEqual(Array.from(daily,p=>[p.day,p.value,p.items.length]),[[1,3,2],[3,3,1]]);
  const pooled=distributionPoints(rows,'speed','submission');
  assert.equal(pooled[2].items[0],rows[1]);
  for(const series of all.values())for(const metric of ['speed','memory','compile','binary','loc']){
    for(const mode of ['day','submission']){
      const points=distributionPoints(series,metric,mode);
      const values=observations(series,metric,mode).sort((a,b)=>a-b);
      assert.deepEqual(points.map(p=>p.value),values);
      assert.equal(boxStats(points.map(p=>p.value)).mid,boxStats(values).mid);
    }
  }
});
test('dot stacks have bounded height, preserve exact x and separate repeated measurements',()=>{
  for(const n of [1,4,5,12,80,500]){
    const points=Array.from({length:n},()=>({value:2}));
    const layout=context.stripLayout(points,v=>v*10);
    assert.equal(layout.dots.length,n);
    assert.equal(new Set(layout.dots.map(p=>p.cy)).size,n);
    assert.ok(layout.height<=72.001);
    assert.ok(layout.dots.every(p=>p.cx===20&&p.cy>=layout.radius&&p.cy+layout.radius<=layout.height));
  }
  const {dots}=context.stripLayout([{value:1},{value:1.1},{value:1.9}],v=>v*10);
  assert.notEqual(dots[0].cy,dots[1].cy);
  assert.equal(dots[0].cy,dots[2].cy);
});
test('show one dot per observation below five, including ties',()=>{
  for(let n=1;n<=4;n++){
    const values=Array(n).fill(2);
    const b=boxStats(values);
    assert.equal(b.n,n);
    assert.equal(b.mid,2);
    assert.equal(b.q1,undefined);
    assert.equal(b.outliers,undefined);
    const dots=dotPositions(b.dots,x=>x*10);
    assert.equal(new Set(dots.map(p=>p.cy)).size,n);
    assert.ok(dots.every(p=>p.cx===20&&p.cy>3&&p.cy<29));
  }
  assert.equal(boxStats([1,2]).mid,1.5);
  const five=boxStats([1,1,1,1,8]);
  assert.equal(five.dots,undefined);
  assert.equal(five.q1,1);
  assert.equal(five.outliers.length,1);
});
test('all distributions retain observations and agree with the static CSV',()=>{
  for(const series of all.values())for(const metric of ['speed','memory','loc'])for(const mode of ['day','submission']){
    const values=observations(series,metric,mode);
    if(!values.length) continue;
    const {n,low,q1,mid,q3,high,outliers,dots}=boxStats(values);
    assert.equal(n,values.length);
    if(n<5){
      assert.deepEqual([...dots],[...values].sort((x,y)=>x-y));
      continue;
    }
    assert.ok(low<=q1&&q1<=mid&&mid<=q3&&q3<=high);
    assert.equal(outliers.length,values.filter(v=>v<low||v>high).length);
  }
  // CSV has no commas in the language names used in this study.
  for(const row of read('../cumulative/speed-boxplot.csv').trim().split('\n').slice(1)){
    const [lang,mode,...fields]=row.split(',');
    const b=boxStats(observations(historicalByLanguage.get(lang),'speed',mode));
    [b.n,b.low,b.q1,b.mid,b.q3,b.high,b.outliers?.length].forEach((v,i)=>{
      if(v===undefined)assert.equal(fields[i],'');
      else assert.ok(Math.abs(v-fields[i])<1e-8);
    });
  }
});
test('histogram and pie agree before and after drilling into Other',()=>{
  for(const scope of ['all','timed','eligible']){
    const pool=eligibleRows(entries,scope),counts=countsByLanguage(byLanguage(pool,days,1,false));
    const sum=items=>items.reduce((a,b)=>a+b.n,0);
    for(let n=1;n<=counts.length;n++){
      const slices=partition(counts,n,false);
      assert.equal(sum(slices),pool.length);
      if(n<counts.length){
        const rest=partition(counts,n,true);
        assert.equal(sum(rest),slices.at(-1).n);
        assert.deepEqual(rest,counts.slice(n));
      }
    }
  }
});
test('each timing has its own full-day baseline and leaves absent results out',()=>{
  const demo=[
    {lang:'A',day:1,loc:3,memory:1,speed:1,ms:10,windows:{resident:{ms:4,runs:3}}},
    {lang:'B',day:1,loc:6,memory:2,speed:2,ms:20,windows:{resident:{ms:2,runs:5}}},
    {lang:'A',day:2,loc:6,memory:1,speed:1,ms:2,windows:{resident:{ms:1,runs:9}}},
    {lang:'C',day:2,loc:12,memory:4,speed:2,ms:8}
  ];
  normalize(demo);
  assert.equal(timingRows(demo,'launch'),demo);
  const ready=timingRows(demo,'resident');
  assert.deepEqual(Array.from(ready,r=>[r.ms,r.runs,r.speed]),[[4,3,2],[2,5,1],[1,9,1]]);
  assert.equal(byLanguage(ready,new Set([1]),1,false).get('A')[0].speed,2);
  assert.equal(demo[1].ms,20);
  assert.equal(demo[1].speed,2);
  assert.equal(project(demo,'memory','loc').length,4);
});
test('all six projections transpose the points and their daily medians',()=>{
  for(const [x,y] of [['loc','speed'],['loc','memory'],['speed','memory']]){
    const values=project(timed,x,y),reverse=project(timed,y,x);
    assert.equal(values.length,x==='loc'?points.length:timed.length);
    assert.ok(values.every((r,i)=>r.key===reverse[i].key&&r.x===reverse[i].y&&r.y===reverse[i].x));
    const a=summarize('all',values),b=summarize('all',reverse);
    assert.equal(a.x,b.y);assert.equal(a.y,b.x);
    assert.equal(a.speed,b.speed);assert.equal(a.length,b.length);
  }
});
test('no timing is inferred from a launch or copied between windows',()=>{
  const data=JSON.parse(read('timings.json'));
  const mode='resident';
  const measured=timingRows(timed,mode);
  const source=new Map(data.filter(r=>r[mode]&&!excludedKeys.has(r.key)).map(r=>[r.key,r[mode]]));
  assert.equal(measured.length,source.size);
  for(const r of measured){
    const ns=source.get(r.key).ns.slice().sort((a,b)=>a-b);
    assert.equal(source.get(r.key).timer,'waiting-reader-v1');
    assert.equal(r.windows.resident.timer,source.get(r.key).timer);
    assert.equal(r.windows.resident.transport||'pipe',source.get(r.key).transport||'pipe');
    assert.equal(r.runs,ns.length);
    assert.equal(r.ms,(ns[(ns.length-1)>>1]+ns[ns.length>>1])/2e6);
  }
  for(const day of days){
    const rs=measured.filter(r=>r.day===day);
    if(rs.length)assert.equal(Math.min(...rs.map(r=>r.speed)),1);
  }
});

test('binary size joins exact file totals and omits unmeasured submissions',()=>{
  const builds=JSON.parse(read('binary-sizes.json')).filter(r=>!excludedKeys.has(r.key));
  const bytes=new Map(builds.map(b=>[b.key,b.files.reduce((n,f)=>n+f.bytes,0)]));
  const sized=timed.filter(r=>r.bytes>0);
  assert.equal(sized.length,builds.length);
  assert.equal(bytes.size,builds.length);
  assert.ok(builds.some(b=>b.files.length>1));
  for(const r of sized)assert.equal(bytes.get(r.key),r.bytes);
  for(const d of days){
    const rs=sized.filter(r=>r.day===d);
    const base=Math.min(...rs.map(r=>r.bytes));
    assert.ok(rs.length>0);
    assert.ok(rs.every(r=>r.binary===r.bytes/base));
  }
  for(const axis of ['memory','speed','loc']){
    const values=project(timed,'binary',axis),reverse=project(timed,axis,'binary');
    assert.equal(values.length,sized.filter(r=>r[axis]>0).length);
    assert.ok(values.every((r,i)=>r.x===reverse[i].y&&r.y===reverse[i].x));
  }
  const demo=[{lang:'A',day:1,bytes:6,golf:true},{lang:'B',day:1,bytes:12},{lang:'B',day:2,bytes:24},{lang:'A',day:1}];
  normalize(demo);
  assert.equal(demo[1].binary,2);
  assert.equal(filterGolf(demo,'exclude')[0].binary,1);
  assert.equal(demo[3].binary,undefined);
});

test('compile times are raw wall time, with separate baselines and no inferred samples',()=>{
  const builds=JSON.parse(read('compile-times.json')).filter(r=>!excludedKeys.has(r.key));
  const byKey=new Map(builds.map(b=>[b.key,b]));
  const ready=timed.filter(r=>r.compileMs>0);
  assert.equal(ready.length,builds.length);
  assert.equal(ready.filter(r=>r.lang==='Mech').length,12);
  for(const r of ready){
    const b=byKey.get(r.key);
    assert.equal(r.compileMs,b.ns/1e6);
    assert.equal(r.compileTarget,b.target);
    assert.equal(r.compileSteps,b.steps);
    if(['JavaScript','Uiua assembly'].includes(b.target))assert.equal(r.bytes,undefined);
    if(b.target==='native')assert.ok(r.bytes>0);
  }
  for(const d of days){
    const rs=ready.filter(r=>r.day===d);
    const best=Math.min(...rs.map(r=>r.compileMs));
    assert.ok(rs.every(r=>r.compile===r.compileMs/best));
  }
  for(const axis of ['speed','binary','loc','memory']){
    const pairs=project(timed,'compile',axis);
    assert.equal(pairs.length,ready.filter(r=>r[axis]).length);
    assert.ok(pairs.every(r=>r.x===r.compile));
  }
});

test('golf-only baselines come from reviewed entries for the same day',()=>{
  const sample=[
    {day:1,ms:2,loc:2,speed:1,memory:1,compileMs:12,bytes:20},
    {day:1,ms:8,loc:8,speed:4,memory:3,compileMs:24,bytes:40,golf:'yes'},
    {day:1,ms:12,loc:4,speed:6,memory:6,compileMs:48,bytes:20,golf:'yes'},
    {day:2,ms:5,loc:4,speed:5,memory:2,compileMs:7,bytes:60,golf:'yes'}
  ];
  normalize(sample);
  const original=JSON.stringify(sample);
  const [first,second,third]=filterGolf(sample,'only');
  const ratios=r=>[r.speed,r.length,r.memory,r.compile,r.binary];
  assert.deepEqual(ratios(first),[1,2,1,1,2]);
  assert.deepEqual(ratios(second),[1.5,1,2,2,1]);
  assert.deepEqual(ratios(third),[1,1,1,1,1]);
  assert.equal(JSON.stringify(sample),original);
});

test('daily minimum counts observations after selecting days',()=>{
  const rows=Array.from({length:8},(_,i)=>({day:i%4+1,lang:'D',speed:i+1}));
  assert.equal(byLanguage(rows,days,6,false,true).size,0);
  assert.equal(byLanguage(rows,days,6,false,false).get('D').length,8);
  assert.equal(byLanguage(rows,new Set([1,2]),3,false,true).size,0);
  assert.equal(byLanguage(rows,days,4,false,true).get('D').length,8);
});


test('fastest mode keeps one real submission per language and day, ranked by the active speed window',()=>{
  const rows=[
    {key:'a',lang:'A',day:1,ms:2,speed:1,loc:20,rss:100,windows:{resident:{ms:8,runs:3}}},
    {key:'b',lang:'A',day:1,ms:5,speed:2.5,loc:2,rss:20,windows:{resident:{ms:3,runs:3}}},
    {key:'c',lang:'A',day:2,ms:3,speed:1,loc:30,rss:200},
    {key:'d',lang:'B',day:1,ms:2,speed:1,loc:8,rss:50,windows:{resident:{ms:4,runs:3}}},
    {key:'e',lang:'A',day:1,ms:1,speed:0,loc:1},
    {key:'f',lang:'A',day:1,ms:2,speed:1,loc:1},
  ];
  const launch=fastestPerDay(rows);
  assert.deepEqual(Array.from(launch,r=>r.key),['a','c','d']);
  assert.equal(launch[0],rows[0]);
  assert.equal(summarize('A',launch.filter(r=>r.lang==='A')).loc,25);
  const resident=fastestPerDay(timingRows(rows,'resident'));
  assert.deepEqual(Array.from(resident,r=>r.key),['b','d']);
  assert.equal(resident[0].rss,20);
  assert.equal(resident[0].speed,1);
  const season=fastestPerDay(timingRows(timed,'resident'));
  assert.equal(new Set(season.map(r=>`${r.lang}/${r.day}`)).size,season.length);
  assert.ok([...byLanguage(season,days,1,false)].every(([,v])=>v.length<=12));
});


test('execution strategy covers every language exactly once',()=>{
  const {languageGroups,languageGroup,matchesLanguageGroups,defaultLanguageGroups}=context;
  assert.deepEqual(Object.keys(languageGroups),['execution']);
  const names=Object.values(languageGroups.execution).flatMap(g=>g.languages);
  assert.equal(new Set(names).size,names.length);
  for(const lang of Object.keys(colors))assert.ok(names.includes(lang),lang);
  assert.equal(languageGroup('Mech','execution'),'native');
  assert.equal(languageGroup('Goose','execution'),'native');
  assert.equal(languageGroup('Smalltalk','execution'),'vm');
  assert.equal(languageGroup('Wolfram Language','execution'),'interpreted');
  assert.equal(languageGroup('Scratch','execution'),'interpreted');
  assert.equal(languageGroup('Desmos','execution'),'vm');
  assert.deepEqual(Object.keys(languageGroups.execution).sort(),['interpreted','native','vm']);
  const sql=[{lang:'SQL',runtime:'DuckDB',strategy:'interpreted'},{lang:'SQL',runtime:'SQLite',strategy:'vm'}];
  context.registerRuntimeVariants(sql);
  assert.equal(languageGroup(context.runtimeAlias(sql[0]),'execution'),'interpreted');
  assert.equal(languageGroup(context.runtimeAlias(sql[1]),'execution'),'vm');
  const filters=defaultLanguageGroups();filters.execution=new Set(['interpreted']);
  assert.ok(matchesLanguageGroups('APL',filters));
  assert.ok(!matchesLanguageGroups('Mech',filters));
  assert.ok(matchesLanguageGroups('Mech',defaultLanguageGroups()));
});

test('rankings include all six metrics independently with equal day weights and log distances',()=>{
  const {rankingSeries,rankingStats,rankingLayout,rankingLanguages}=context;
  const base=[{key:'a1',day:1,lang:'A',ms:1,speed:1,length:3,memory:2,compile:2,compileMs:2,bytes:20,binary:2,compileTarget:'native',windows:{resident:{ms:3,runs:2}}},
    {key:'a2',day:1,lang:'A',ms:9,speed:9,length:1,memory:4,compile:1,compileMs:1,bytes:10,binary:1,compileTarget:'native'},
    {key:'a3',day:2,lang:'A',ms:4,speed:4,length:6,memory:5,windows:{resident:{ms:4,runs:2}}},
    {key:'b1',day:1,lang:'B',ms:2,speed:2,length:9,memory:1,windows:{resident:{ms:1,runs:2}}},
    {key:'c1',day:2,lang:'C',length:1}];
  const selected=new Set([1,2]);
  const series=rankingSeries(base,selected,1,false,'default','median');
  assert.equal(series.length,6);const get=(metric,lang)=>series.find(r=>r.key===metric).entries.find(r=>r.lang===lang);
  assert.equal(get('launch','A').value,4.5);assert.equal(get('launch','A').days,2);
  assert.equal(get('resident','A').value,2);assert.equal(get('memory','B').value,1);
  assert.equal(get('loc','C').value,1);assert.equal(get('compile','A').value,1.5);assert.equal(get('binary','B'),undefined);
  const best=rankingSeries(base,selected,1,false,'default','best');
  assert.equal(best.find(r=>r.key==='launch').entries.find(r=>r.lang==='A').value,2.5);
  assert.ok(rankingLanguages(series,base,selected).has('C'));
  assert.equal(rankingSeries(base,selected,2,false,'default','median').find(x=>x.key==='compile').entries.length,0);
  const stats=rankingStats([{lang:'A',value:1},{lang:'B',value:4},{lang:'C',value:16}]);
  assert.equal(stats.midpoint,4);assert.equal(stats.sd,2);assert.deepEqual([...stats.rows.map(r=>r.distance)],[-1,0,1]);
  assert.equal(rankingStats([{lang:'A',value:1}],'B').reference,null);
  const layout=rankingLayout([{lang:'A',distance:0},{lang:'B',distance:0}],3,100,(_r,x)=>[x-10,x+10]);
  assert.equal(layout.lanes,2);assert.equal(layout.points[0].x,50);
});


test('percentile ranks preserve ties and spread distinct ratios',()=>{
  const rank=context.percentileRank([1,1,2,4,100]);
  assert.equal(rank(1),12.5);
  assert.equal(rank(2),50);
  assert.equal(rank(4),75);
  assert.equal(rank(100),100);
  assert.equal(rank(3),62.5);
  assert.equal(context.percentileRank([3,3])(3),50);
  assert.equal(context.percentileRank([3])(3),50);
  const domain=context.percentileDomain([],false,rank,rank);
  assert.equal(domain.xMin,0);
  assert.equal(domain.xMax,100);
  const projected=project(timed,'loc','speed');
  const values=projected.map(p=>p.x);
  const percentile=context.percentileRank(values);
  assert.ok(projected.every(p=>percentile(p.x)>=0&&percentile(p.x)<=100));
});


test('verified runtime variants and strategy medians use separate language observations',()=>{
  const {registerRuntimeVariants,runtimeAlias,languageGroup,rowLanguageGroup,baseLanguage,executionStrategySummaries}=context;
  const rows=[{lang:'Python',runtime:'CPython',strategy:'interpreted'}, {lang:'Python',runtime:'PyPy',strategy:'vm'}];
  registerRuntimeVariants(rows);
  assert.equal(languageGroup(runtimeAlias(rows[0]),'execution'),'interpreted');
  assert.equal(languageGroup(runtimeAlias(rows[1]),'execution'),'vm');
  assert.equal(rowLanguageGroup(rows[1]),'vm');
  assert.equal(baseLanguage(runtimeAlias(rows[0])),'Python');
  const result=executionStrategySummaries([{lang:'Python · CPython',x:10,y:4,points:Array(40).fill({})},
    {lang:'Bash',x:2,y:6,points:[{}]},{lang:'Python · PyPy',x:4,y:8,points:[{}]}]);
  const interpreter=result.find(g=>g.id==='interpreted');
  assert.equal(interpreter.x,6);assert.equal(interpreter.y,5);assert.equal(interpreter.submissions,41);
  assert.equal(result.find(g=>g.id==='vm').x,4);
});
