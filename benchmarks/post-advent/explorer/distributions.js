const namesByView={speed:'Speed',memory:'Peak resident memory',loc:'Source length',binary:'Binary size',compile:'Compile time',histogram:'Submissions by language'};
const populations={eligible:'Eligible submissions',timed:'Timed submissions',all:'Full index, including exclusions'};
const valueOf=(metric,v)=>['loc','histogram'].includes(metric)?num(v):ratio(v);
const share=(n,total)=>total?(n/total*100).toFixed(n/total<.01?2:1)+'%':'—';
let rankSummary=new Map(),pieTotal=0;
function renderRanks(metric){
  const isCount=metric==='histogram',mode=model.fastest?'day':$('aggregation').value,wrap=$('chart-wrap');
  const showPoints=!isCount&&$('distribution').value==='points';
  $('outliers').parentElement.hidden=showPoints;
  const binary=metric==='binary',compile=metric==='compile';
  const measured=compile?'1× is the fastest measured build for the day':binary?'1× is the smallest measured output for the day':metric==='loc'?'nonblank source lines':metric==='memory'?'1× is the smallest median peak RSS for the day':'1× is the '+model.timing.base+' for the day';
  const title=metric==='speed'?model.timing.title:namesByView[metric];
  $('plot-title').textContent=isCount?title:title+(showPoints?' · data points':' · box plot');
  $('subtitle').textContent=isCount?populations[model.scope]+' · One entry per author, day and language.':
    (metric==='speed'?model.timing.description+' ':'')+(model.fastest?'One winning submission per measured day':mode==='day'?'Each day has equal weight':'Each submission has equal weight')+' · '+measured+'.';
  const ranks=isCount?model.counts:model.summaries.map(s=>{
    const points=showPoints?distributionPoints(s.rows,metric,mode):null;
    const values=points?points.map(p=>p.value):observations(s.rows,metric,mode);
    return values.length?{lang:s.lang,points,...boxStats(values)}:null;
  }).filter(Boolean);
  if(!isCount)ranks.sort((a,b)=>{
    const compare=$('box-order').value;
    return (compare==='name'?0:compare==='low'?a.mid-b.mid:b.mid-a.mid)||a.lang.localeCompare(b.lang);
  });
  rankSummary=new Map(ranks.map(r=>[r.lang,r]));
  const base=median(ranks.map(r=>isCount?r.n:r.mid));
  const log=!isCount||$('scale').value==='log';
  const unit=model.fastest?'fastest submission per day':mode==='day'?'daily median':'submission';
  hint(isCount?'Select a bar to see every submission in that language.':showPoints?
    'One dot per '+unit+'. Hover for the day and value. Select a row to see its submissions.':
    '1–4 observations appear as solid dots. Boxes start at 5. Hollow dots are outliers.');
  $('caption').innerHTML=`<span>${log?'Log₂':'Linear'} scale · ${isCount?'Entries per language':mode==='day'?'n = measured days':'n = measured submissions'}</span>`+
    (showPoints?'<span>● One '+unit+' &nbsp; │ Language median</span>':'')+
    (base?`<span style="color:var(--cyan)">┄ Median across languages · ${valueOf(metric,base)}${metric==='loc'?' LOC':''}</span>`:'');
  if(!ranks.length)return;
  const values=isCount?ranks.map(r=>r.n):model.rows.map(r=>r[metric]);
  const max=Math.max(...values);
  const start=0;
  const extent=log?Math.max(start+1,Math.ceil(Math.log2(max))):max;
  // One entry must be visible at the 1× tick in the count histogram.
  const offset=isCount&&log ? .5 : -start;
  const fraction=v=>((log?Math.log2(v):v)+offset)/(extent+offset);
  const container=document.createElement('div');container.className='ranking';
  const head=document.createElement('div');head.className='rank-head';
  head.innerHTML=`<span><span class="row-number" title="Row number">#</span>Language</span><span>${isCount?'Share':'n'}</span><svg></svg><span>${isCount?'Count':'Median'}</span>`;
  container.append(head);wrap.append(container);
  const ticks=head.querySelector('svg');
  const width=Math.max(60,ticks.clientWidth),pos=v=>5+fraction(v)*(width-10);
  const step=log?Math.max(1,Math.ceil(((binary||compile)?80:62)*(extent-start)/width)):Math.max(1,Math.ceil(extent/Math.max(2,Math.floor(width/56))));
  const guides=[];
  for(let k=start;k<=extent;k+=step){
    const v=log?2**k:k,x=pos(v);
    guides.push(x);
    const tick=num(v);
    text(ticks,tick+(isCount||metric==='loc'?'':'×'),x,25,{
      'text-anchor':x<34?'start':x>width-34?'end':'middle'});
  }
  // Anchoring the last tick at the edge can push a wide label into its
  // neighbor. Keep the endpoints and omit only colliding interior labels.
  const labels=[...ticks.children].map(el=>({el,box:el.getBBox()}));
  let edge=-Infinity;
  for(const {el,box} of labels){
    const last=labels.at(-1);
    if(box.x<edge||edge>-Infinity&&el!==last.el&&box.x+box.width+6>last.box.x)el.remove();
    else edge=box.x+box.width+6;
  }
  for(const [index,row] of ranks.entries()){
    const {lang,n}=row,button=document.createElement('button');
    button.className='rank-row'+(lang==='Mech'?' highlight':'');
    button.dataset.inspect=lang;
    button.innerHTML=`<span><span class="row-number">${index+1}</span>${dot(lang)}<b title="${esc(lang)}">${esc(lang)}</b></span><span>${isCount?share(n,model.rows.length):n}</span>
      <svg aria-hidden="true"></svg><span>${valueOf(metric,isCount?n:row.mid)}</span>`;
    const svg=button.querySelector('svg'),color=col(lang);
    const line=(x1,x2,y1,y2,stroke,sw=1)=>node('line',{x1,x2,y1,y2,stroke,'stroke-width':sw},svg);
    const strip=showPoints?stripLayout(row.points,pos):null;
    const height=strip?.height??32;
    for(const x of guides)line(x,x,0,height+1,'#2f3944');
    const guide=line(pos(base),pos(base),0,height+1,'#8ce4d1',1.55);
    guide.setAttribute('stroke-dasharray','4 4');
    let label=isCount?lang+', '+plural(n,'submission')+', '+share(n,model.rows.length):
      lang+', '+plural(n,mode==='day'?'measured day':'submission')+', median '+valueOf(metric,row.mid)+(metric==='loc'?' LOC':'');
    if(isCount){
      node('rect',{x:0,y:8,width:Math.max(2,pos(n)),height:16,rx:2,fill:color,opacity:.86},svg);
    } else if(strip){
      button.style.height=(height+1)+'px';
      svg.style.height=height+'px';
      const mid=pos(row.mid);
      strip.dots.forEach(({cx,cy},i)=>{
        const p=row.points[i];
        node('circle',{class:'observation distribution-point',cx,cy,r:strip.radius,fill:color,
          'data-inspect':lang,'data-point':i,'data-day':p.day,'data-value':p.value,
          'data-key':p.items.length===1?p.items[0].key:null},svg);
      });
      line(mid,mid,height/2-10,height/2+10,'#fff',1.35);
    } else if(row.dots){
      label+=', observations '+row.dots.map(v=>valueOf(metric,v)).join(', ');
      for(const {cx,cy,value} of dotPositions(row.dots,pos)){
        node('circle',{class:'observation',cx,cy,r:3.6,fill:color,stroke:'#0d1117','stroke-width':.7,'data-value':value},svg);
      }
    } else {
      const {low,high,q1,q3,mid,outliers}=row;
      line(pos(low),pos(high),16,16,color,1.3);
      for(const v of [low,high])line(pos(v),pos(v),11,21,color,1.4);
      node('rect',{x:pos(q1),y:8,width:Math.max(.6,pos(q3)-pos(q1)),height:16,fill:color,'fill-opacity':.7,stroke:color},svg);
      line(pos(mid),pos(mid),6,26,'#0d1117',4);
      line(pos(mid),pos(mid),6,26,'#fff',2);
      if($('outliers').checked){
        let last=-10,lane=0;
        for(const v of outliers){
          const cx=pos(v);
          lane=cx-last<7?(lane+1)%3:0;last=cx;
          node('circle',{cx,cy:16+[0,-6,6][lane],r:2.7,fill:'#111921',stroke:color,'stroke-width':1.1},svg);
        }
      }
    }
    if(!row.dots&&!strip)svg.append(guide);
    button.setAttribute('aria-label','Row '+(index+1)+', '+label);
    container.append(button);
  }
}
function renderPie(){
  const wrap=$('chart-wrap'),counts=model.counts,slider=$('top-n');
  $('plot-title').textContent='Language share';
  $('subtitle').textContent=populations[model.scope]+' · One entry per author, day and language.';
  slider.max=Math.max(1,counts.length);
  const n=Math.min(state.top,counts.length);
  slider.value=n||1;$('top-value').textContent=n;
  const slices=partition(counts,n,state.other);
  pieTotal=slices.reduce((a,b)=>a+b.n,0);
  const hasOther=slices.some(s=>s.remaining);
  hint(state.other?'Showing the languages grouped into Other. Percentages are relative to this group.':
    hasOther?'Select Other to break it down by language. Select any language for its submissions.':'Select a language to see its submissions.');
  $('caption').innerHTML=`<span>${state.other?'Other · '+plural(slices.length,'language'):'Top '+n+' of '+counts.length+' languages'}</span><span>${plural(pieTotal,'submission')} · ${share(pieTotal,model.rows.length)} of selection</span>`;
  if(!slices.length)return;
  const container=document.createElement('div');container.className='pie';
  const svg=node('svg',{'aria-label':'Submission share by language'},container);
  const list=document.createElement('div');list.className='pie-list';
  if(state.other)list.innerHTML='<button class="link back" data-back>← All languages</button>';
  container.append(list);wrap.append(container);
  const width=svg.clientWidth,height=svg.clientHeight,cy=height/2;
  let cx=width/2;
  const font=Math.max(12,Math.min(15,Math.round(width/46))),line=font+3;
  const at=(angle,r)=>[cx+Math.cos(angle)*r,cy+Math.sin(angle)*r];
  // Start at three o'clock to place the small wedges along the left edge.
  let start=0;
  const wedges=slices.map(({lang,n,remaining},index)=>{
    const end=start+n/pieTotal*2*Math.PI,mid=(start+end)/2;
    const shareText=share(n,pieTotal),desc=lang+(remaining?' ('+remaining+')':'');
    const group=node('g',{'data-slice':lang,'data-inspect':lang,role:'button',tabindex:0,
      'aria-label':`${desc}, ${n}, ${shareText}`},svg);
    const path=node('path',{fill:col(lang),'stroke-width':Math.min(1.7,(end-start)*32)},group);
    const button=document.createElement('button');button.className='slice-row'+(remaining?' other':'');
    button.dataset.inspect=lang;
    // The breakout continues the list. The combined Other slice has no position of its own.
    const position=remaining?'':(state.other?counts.length-slices.length:0)+index+1;
    button.innerHTML=`<span><span class="row-number">${position}</span>${dot(lang)}<b title="${esc(desc)}">${esc(desc)}${remaining?' →':''}</b></span><span>${num(n)}</span><em>${shareText}</em>`;
    list.append(button);
    const wedge={lang,start,end,mid,path,side:Math.cos(mid)<0?-1:1};
    start=end;
    // A dense breakdown keeps the ten largest labels and the complete adjacent list.
    if(index<10||remaining){
      const label=node('g',{class:'pie-label','font-size':font,'aria-hidden':true},group);
      const title=text(label,lang,0,-line/2,{'font-weight':650});
      const percent=text(label,shareText,0,line/2,{'font-weight':500});
      const maxWidth=Math.max(60,width*.24);
      if(title.getComputedTextLength()>maxWidth){
        title.setAttribute('lengthAdjust','spacingAndGlyphs');title.setAttribute('textLength',maxWidth);
      }
      wedge.label=label;wedge.width=Math.max(title.getComputedTextLength(),percent.getComputedTextLength());
    }
    return wedge;
  });

  // Test the actual label box against the circle and both edges of its sector.
  function inside(w,r){
    const x=w.width/2+4,y=line+3;
    for(const k of [.64,.72,.79,.55,.44]){
      const [px,py]=at(w.mid,k*r);
      if([-x,x].every(dx=>[-y,y].every(dy=>{
        const u=px+dx-cx,v=py+dy-cy;
        const offset=Math.atan2(v,u)-w.mid;
        return Math.hypot(u,v)<r && Math.abs(Math.atan2(Math.sin(offset),Math.cos(offset)))<(w.end-w.start)/2;
      })))return [px,py];
    }
    return null;
  }
  const labels=wedges.filter(w=>w.label);
  const lead=width<400?32:43;
  let radius=Math.min(cx,cy)-8;
  // Only reserve gutters for labels that need to sit outside the pie.
  let left=6,right=6;
  for(let pass=0;pass<=labels.length;pass++){
    for(const w of labels){
      if(inside(w,radius))continue;
      if(w.side<0)left=Math.max(left,w.width+lead+6);
      else right=Math.max(right,w.width+lead+6);
    }
    const next=Math.min(radius,(width-left-right)/2,cy-18);
    if(next===radius)break;
    radius=next;
  }
  cx=Math.max(left+radius,Math.min(cx,width-right-radius));
  const calls=[];
  for(const w of wedges){
    const end=Math.min(w.end,w.start+2*Math.PI-.00001);
    w.path.setAttribute('d',`M${cx} ${cy} L${at(w.start,radius)} A${radius} ${radius} 0 ${+(end-w.start>Math.PI)} 1 ${at(end,radius)}Z`);
    if(!w.label)continue;
    const position=inside(w,radius);
    if(position){
      w.label.setAttribute('transform',`translate(${position})`);
      w.label.style.fill=luminance(col(w.lang).match(/[\da-f]{2}/ig).map(s=>parseInt(s,16)))>.179?'#080b0d':'#fff';
    }else{
      w.y=at(w.mid,radius+line*2)[1];
      calls.push(w);
    }
  }
  // Keep the angular order on each side. Two sweeps separate neighbors and
  // keep the first and last labels clear of the edges on narrow displays.
  for(const side of [-1,1]){
    const column=calls.filter(w=>w.side===side).sort((a,b)=>a.y-b.y);
    const gap=Math.min(2*line+6,(height-2*line-4)/Math.max(1,column.length-1));
    if(!column.length)continue;
    let edge=line+2,shift=0;
    for(const w of column){
      shift+=Math.max(0,edge-w.y);
      w.y=Math.max(w.y,edge);edge=w.y+gap;
    }
    shift=Math.min(shift/column.length,column[0].y-line-2);
    edge=height-line-2;
    for(const w of column.reverse()){
      w.y=Math.min(w.y-shift,edge);edge=w.y-gap;
      const x=cx+side*(radius+lead);
      w.label.classList.add('callout');
      w.label.style.textAnchor=side===1?'start':'end';
      w.label.setAttribute('transform',`translate(${x},${w.y})`);
      const tip=at(w.mid,radius+2),elbow=at(w.mid,radius+6);
      node('polyline',{points:`${tip} ${elbow} ${x-side*12},${w.y} ${x-side*4},${w.y}`,
        fill:'none',stroke:col(w.lang),'stroke-width':1.4,'stroke-linejoin':'round'},w.path.parentNode);
    }
  }
}
function lightPie(lang){
  if(state.view!=='pie')return;
  for(const el of document.querySelectorAll('[data-slice]'))el.style.opacity=lang&&el.dataset.slice!==lang ? .28 : 1;
  for(const el of document.querySelectorAll('.slice-row'))el.classList.toggle('lit',el.dataset.inspect===lang);
}
