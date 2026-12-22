// Mech Benchmark Explorer scatter layers, adapted to author/day submissions.
let scatterViewport=null,suppressScatterClickUntil=0;
const lastScatterFrames=new Map();
function scatterCoordinates(domain,bounds){
  const {left,top,w,h}=bounds;
  return {
    x:value=>left+(value-domain.xMin)/(domain.xMax-domain.xMin)*w,
    y:value=>top+(domain.yMax-value)/(domain.yMax-domain.yMin)*h
  };
}
function cameraDomain(domain,fitted,limits,bounds,from,to,factor=1){
  const {left,top,w,h}=bounds;
  const dx=domain.xMax-domain.xMin,dy=domain.yMax-domain.yMin;
  const baseX=fitted.xMax-fitted.xMin,baseY=fitted.yMax-fitted.yMin;
  const maxX=limits.xMax-limits.xMin,maxY=limits.yMax-limits.yMin;
  factor=Math.max(dx/maxX,dy/maxY,Math.min(dx/(baseX/64),factor));
  const nextX=Math.min(maxX,dx/factor),nextY=Math.min(maxY,dy/factor);
  const x=domain.xMin+(from.x-left)*dx/w-(to.x-left)*nextX/w;
  const y=domain.yMax-(from.y-top)*dy/h+(to.y-top)*nextY/h;
  const xMin=Math.max(limits.xMin,Math.min(limits.xMax-nextX,x));
  const yMax=Math.max(limits.yMin+nextY,Math.min(limits.yMax,y));
  return {xMin,xMax:Math.min(limits.xMax,xMin+nextX),yMin:Math.max(limits.yMin,yMax-nextY),yMax};
}
function clampScatterDomain(domain,limits){
  if(!domain||![domain.xMin,domain.xMax,domain.yMin,domain.yMax].every(Number.isFinite)||domain.xMax<=domain.xMin||domain.yMax<=domain.yMin)return null;
  if(domain.xMin>=limits.xMin&&domain.xMax<=limits.xMax&&domain.yMin>=limits.yMin&&domain.yMax<=limits.yMax)return domain;
  const width=Math.min(domain.xMax-domain.xMin,limits.xMax-limits.xMin);
  const height=Math.min(domain.yMax-domain.yMin,limits.yMax-limits.yMin);
  const xMin=Math.max(limits.xMin,Math.min(limits.xMax-width,domain.xMin));
  const yMin=Math.max(limits.yMin,Math.min(limits.yMax-height,domain.yMin));
  return {xMin,xMax:Math.min(limits.xMax,xMin+width),yMin,yMax:Math.min(limits.yMax,yMin+height)};
}
function zoomScatter(factor){
  const s=scatterState;if(!s)return;
  const {left,top,w,h}=s.bounds,center={x:left+w/2,y:top+h/2};
  scatterViewport=cameraDomain(s.domain,s.fitted,s.limits,s.bounds,center,center,factor);
  draw(true,false);syncLocation();
}
function attachScatterGestures(s){
  const {svg,domain,fitted,limits,bounds,plotContent,heat,updateTicks}=s;
  const {left,top,w,h}=bounds;
  const pointers=new Map();
  let frame=null,wheelTimer=null,start=null,active=false;
  const local=e=>{
    const rect=svg.getBoundingClientRect();
    return {x:(e.clientX-rect.left)*bounds.width/rect.width,y:(e.clientY-rect.top)*bounds.height/rect.height};
  };
  const inside=p=>p.x>=left&&p.x<=left+w&&p.y>=top&&p.y<=top+h;
  const center=ps=>({x:ps.reduce((a,p)=>a+p.x,0)/ps.length,y:ps.reduce((a,p)=>a+p.y,0)/ps.length});
  const separation=ps=>ps.length===2?Math.max(1,Math.hypot(ps[0].x-ps[1].x,ps[0].y-ps[1].y)):1;
  function begin(){
    if(active)return;
    s.finishMotion?.();
    clearHover();active=s.gesturing=true;svg.setAttribute('data-gesturing','');
  }
  function paint(){
    frame=null;
    if(scatterState!==s||!scatterViewport)return;
    const d=scatterViewport,c=scatterCoordinates(d,bounds);
    const sx=(domain.xMax-domain.xMin)/(d.xMax-d.xMin);
    const sy=(domain.yMax-domain.yMin)/(d.yMax-d.yMin);
    const matrix=`matrix(${sx} 0 0 ${sy} ${c.x(domain.xMin)-sx*left} ${c.y(domain.yMax)-sy*top})`;
    plotContent.setAttribute('transform',matrix);
    heat?.setAttribute('transform',matrix);
    updateTicks(d,true);
  }
  function move(from,to,factor){
    begin();
    scatterViewport=cameraDomain(scatterViewport||domain,fitted,limits,bounds,from,to,factor);
    if(frame===null)frame=requestAnimationFrame(paint);
  }
  function finish(){
    clearTimeout(wheelTimer);wheelTimer=null;
    if(frame!==null)cancelAnimationFrame(frame);
    if(!active||scatterState!==s)return;
    active=s.gesturing=false;
    draw(true,false);syncLocation();
  }
  svg.addEventListener('wheel',e=>{
    const p=local(e);if(!inside(p))return;
    e.preventDefault();
    const unit=e.deltaMode===1?16:e.deltaMode===2?h:1;
    if(e.ctrlKey||e.metaKey){
      // Trackpad pinch is delivered as a control-modified wheel event.
      move(p,p,Math.exp(-e.deltaY*unit*.008));
    }else{
      move(p,{x:p.x-e.deltaX*unit,y:p.y-e.deltaY*unit},1);
    }
    clearTimeout(wheelTimer);wheelTimer=setTimeout(finish,100);
  },{passive:false});
  svg.addEventListener('pointerdown',e=>{
    const p=local(e);
    if(e.button!==0||!inside(p)||pointers.size>=2)return;
    clearTimeout(wheelTimer);
    pointers.set(e.pointerId,p);
    start=center([...pointers.values()]);
  });
  svg.addEventListener('pointermove',e=>{
    if(!pointers.has(e.pointerId))return;
    const before=[...pointers.values()];
    pointers.set(e.pointerId,local(e));
    const after=[...pointers.values()],from=center(before),to=center(after);
    if(!active&&after.length===1&&Math.hypot(to.x-start.x,to.y-start.y)<4)return;
    if(!active){
      for(const id of pointers.keys())try{svg.setPointerCapture(id)}catch{}
    }
    move(active?from:start,to,separation(after)/separation(before));
    e.preventDefault();
  });
  function release(e){
    if(!pointers.delete(e.pointerId))return;
    if(pointers.size){start=center([...pointers.values()]);return;}
    if(active){
      suppressScatterClickUntil=performance.now()+200;
      finish();
    }
  }
  svg.addEventListener('pointerup',release);
  svg.addEventListener('pointercancel',release);
  svg.addEventListener('lostpointercapture',release);
}

// Use stable, evenly spaced observations per language. Small groups
// get one place before a second pass through the larger groups.
function motionSample(entries,limit=120){
  const keys=[];
  for(let pass=0;keys.length<limit;pass++){
    const before=keys.length;
    for(const {points} of entries){
      if(pass>=points.length)continue;
      const mid=Math.floor(points.length/2);
      const offset=pass%2?-(pass+1)/2:pass/2;
      keys.push(points[mid+offset].key);
      if(keys.length===limit)break;
    }
    if(keys.length===before)break;
  }
  return keys;
}

// One animation clock for the grid, medians and sample. Retain the last
// painted positions so a second filter can interrupt the first immediately.
function moveScatter(previous,current,bounds){
  if(!previous||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  const {points,groups,strategyGroups,svg,samplePlot,entries,ticks}=current;
  const {width,height,left,top,w,h}=bounds;
  const medians=[],samples=[];
  function add(key,median){
    const p=points.get(key),prior=previous.points.get(key);
    if(!p)return;
    const from=prior||previous.points.get('median:'+p.lang)||p;
    const m={p,x:p.x,y:p.y,dx:from.x-p.x,dy:from.y-p.y,alpha:prior?.alpha??0,end:p.alpha};
    if(median){
      m.label=p.strategy?strategyGroups.get(p.strategy)?.label:groups.get(p.lang)?.label;
      medians.push(m);
    }else samples.push(m);
  }
  for(const e of entries)add('median:'+e.lang,true);
  for(const id of strategyGroups.keys())add('strategy:'+id,true);
  if(current.layers.samples.visible)for(const key of motionSample(entries))add(key,false);
  const changed=m=>m.dx||m.dy||m.alpha!==m.end;
  const sameScale=previous.scale===current.scale;
  const movingTicks=(sameScale?ticks:[]).map(tick=>{
    const {axis,exponent}=tick;
    const old=previous.axes[axis];
    return {...tick,delta:old.origin+old.step*exponent-tick.at};
  }).filter(t=>Math.abs(t.delta)>.01);
  if(!movingTicks.length&&!medians.some(changed)&&!samples.some(changed))return;

  const from=sameScale?previous.axes:current.axes,goal=current.axes;
  const scale=Math.min(devicePixelRatio||1,2);
  let canvas,ctx;
  if(samples.length){
    canvas=document.createElement('canvas');
    canvas.width=Math.ceil(w*scale);canvas.height=Math.ceil(h*scale);
    canvas.style.cssText=`position:absolute;pointer-events:none;left:${left}px;top:${top}px;width:${w}px;height:${h}px`;
    canvas.setAttribute('aria-hidden','true');
    canvas.className='moving-samples';
    ctx=canvas.getContext('2d');
    if(!ctx)return;
    ctx.setTransform(scale,0,0,scale,-left*scale,-top*scale);
    svg.before(canvas);
    samplePlot.setAttribute('display','none');
  }
  svg.setAttribute('data-moving','');
  const duration=155;
  let start;
  function position(m,t){
    const p=m.p;
    p.x=m.x+(1-t)*m.dx;p.y=m.y+(1-t)*m.dy;
    p.alpha=m.alpha+(m.end-m.alpha)*t;
  }
  function paint(t){
    if(ctx){
      ctx.clearRect(left,top,w,h);
      for(const m of samples){
        position(m,t);
        const {x,y,alpha,lang,radius}=m.p;
        ctx.globalAlpha=alpha;
        ctx.fillStyle=col(lang);
        ctx.beginPath();ctx.arc(x,y,radius,0,2*Math.PI);ctx.fill();
      }
    }
    for(const m of medians){
      position(m,t);
      const {el,x,y,alpha}=m.p;
      if(t===1){
        el.removeAttribute('transform');
        el.removeAttribute('opacity');
        m.label?.removeAttribute('transform');
      }else{
        const shift=`translate(${x-m.x} ${y-m.y})`;
        el.setAttribute('transform',shift);
        m.label?.setAttribute('transform',shift);
        if(m.alpha!==1)el.setAttribute('opacity',alpha);
      }
    }
    // The map from log values to pixels is affine. Interpolating the
    // origin and step keeps fixed observations on their ticks throughout.
    current.axes={};
    for(const axis of ['x','y']){
      const a=from[axis],b=goal[axis];
      current.axes[axis]={origin:b.origin+(a.origin-b.origin)*(1-t),step:b.step+(a.step-b.step)*(1-t)};
    }
    for(const {el,axis,at,delta} of movingTicks){
      const horizontal=axis==='x',shift=delta*(1-t);
      const offset=at+shift-(horizontal?left:top),extent=horizontal?w:h;
      el.style.visibility=offset<0||offset>extent?'hidden':'';
      if(t===1)el.removeAttribute('transform');
      else el.setAttribute('transform',horizontal?`translate(${shift} 0)`:`translate(0 ${shift})`);
    }
  }
  function step(now){
    start??=now;
    const t=Math.min(1,(now-start)/duration);
    // Build the hidden hit targets over the first 120 ms. A superseding
    // draw cancels this callback and reuses any circles already prepared.
    // The initial pose was already painted synchronously. Avoid doing
    // it twice when the animation clock starts on the first frame.
    if(t>0){
      paint(t*(2-t));
      current.prepareSamples(Math.min(1,t*duration/120));
    }
    if(t<1)current.frame=requestAnimationFrame(step);
    else current.finishMotion();
  }
  current.finishMotion=()=>{
    if(current.frame!=null)cancelAnimationFrame(current.frame);
    paint(1);current.prepareSamples(1);
    canvas?.remove();
    samplePlot.removeAttribute('display');
    current.frame=null;
    svg.removeAttribute('data-moving');
    current.finishMotion=null;
  };
  paint(0);
  current.frame=requestAnimationFrame(step);
}

function renderDensity(svg,domain,bounds,layer,transformX,transformY,percentile){
  const {left,top,w,h}=bounds,mode=$('density-weight').value;
  const field=densityGrid(densityPoints(model.rows,mode),domain,{transformX,transformY});
  const clip=node('g',{'clip-path':'url(#plot-clip)'},svg);
  const heat=node('g',{'data-layer':'density','pointer-events':'none',opacity:layer.opacity,
    'data-density-weight':mode,'data-density-submissions':field.programs,
    'data-density-languages':field.variants,'data-density-peak':field.peak},clip);
  const dx=w/field.columns,dy=h/field.rows;
  for(const cell of field.cells){
    node('rect',{x:left+cell.column*dx,y:top+h-(cell.row+1)*dy,width:dx+.25,height:dy+.25,
      fill:densityColor(cell.value,field.peak)},heat);
  }
  const colors=densityStops.map(stop=>'rgb('+stop.join(',')+')');
  $('density-colorbar').style.backgroundImage='linear-gradient(to right,'+colors.join(',')+')';
  const population=[plural(field.programs,'submission'),plural(field.variants,'language'),plural(new Set(model.rows.map(r=>r.day)).size,'day')];
  // A position is a submission, even if it has more timing rounds than its peers.
  if(model.speed&&model.rows.every(r=>Number.isInteger(r.runs)&&r.runs>0)){
    population.unshift(plural(model.rows.reduce((n,r)=>n+r.runs,0),'timed run'));
  }
  const bandwidth=n=>Number(n.toPrecision(2));
  const weighting={language:'equal language weights',submission:'equal submission weights',
    balanced:'equal days, then equal language shares within each day'};
  population.push(weighting[mode],
    'smoothing '+bandwidth(field.bandwidth_x)+' × '+bandwidth(field.bandwidth_y)+(percentile?' percentile points':' log₂ doublings'));
  $('density-population').textContent=population.join(' · ')+'. Hiding dots leaves density unchanged.';
  return heat;
}

function renderScatter(previous){
  const wrap=$('chart-wrap'),width=wrap.clientWidth,height=wrap.clientHeight;
  const compact=width<610,{x:ax,y:ay}=model;
  const margins={left:compact?60:86,right:compact?15:22,top:15,bottom:58};
  const w=width-margins.left-margins.right,h=height-margins.top-margins.bottom;
  const entries=model.summaries.filter(s=>s.x).sort((a,b)=>
    Number(b.lang==='Mech')-Number(a.lang==='Mech')||b.days-a.days||b.points.length-a.points.length);
  const layers={samples:layerPresentation($('show-samples').value),medians:layerPresentation($('show-medians').value),
    density:layerPresentation($('show-density').value)};
  const fit=$('chart-axes').value==='means'||(!layers.samples.visible&&!layers.density.visible);
  const scale=$('scatter-scale').value,percentile=scale==='percentile';
  const transformX=percentile?percentileRank(model.rows.map(r=>r.x)):Math.log2;
  const transformY=percentile?percentileRank(model.rows.map(r=>r.y)):Math.log2;
  const frameKey=JSON.stringify([scale,$('axis-x').value,$('axis-y').value,model.series,model.window,model.dataset]);
  const last=lastScatterFrames.get(frameKey),hasData=model.rows.length>0;
  const limits=percentile?{xMin:0,xMax:100,yMin:0,yMax:100}:hasData?ratioDomainLimits(model.rows):
    last?.limits||(scatterViewport?{xMin:0,xMax:Math.max(1/1024,scatterViewport.xMax),yMin:0,yMax:Math.max(1/1024,scatterViewport.yMax)}:
      model.coverageRows.length?ratioDomainLimits(model.coverageRows):{xMin:0,xMax:2,yMin:0,yMax:2});
  const fitted=hasData?(fit?(percentile?percentileDomain(entries,true,transformX,transformY):domainFor(model.rows,true,entries)):limits):last?.fitted||limits;
  if(!hasData&&!scatterViewport&&last)scatterViewport=last.domain;
  scatterViewport=clampScatterDomain(scatterViewport,limits);
  const domain=scatterViewport||fitted,bounds={width,height,...margins,w,h};
  if(hasData)lastScatterFrames.set(frameKey,{limits,fitted,domain});
  const coordinates=scatterCoordinates(domain,bounds);
  const CX=coordinates.x,CY=coordinates.y;
  const X=x=>CX(transformX(x)),Y=y=>CY(transformY(y));
  const svg=node('svg',{id:'chart',class:'scatter-chart',viewBox:`0 0 ${width} ${height}`,'aria-label':ax.title+' and '+ay.title+(percentile?' on percentile axes':' on logarithmic base-2 axes')},wrap);
  const defs=node('defs',{},svg),clip=node('clipPath',{id:'plot-clip'},defs);
  node('rect',{x:margins.left,y:margins.top,width:w,height:h},clip);
  const title=axis=>axis.title==='Launch to exit'?'Launch time':axis.title;
  $('plot-title').textContent=title(ax)+' vs. '+title(ay).toLowerCase();
  $('subtitle').textContent=percentile?'Each axis ranks the visible submissions by percentile.':'Each day’s '+ax.base+' and '+ay.base+' set the 1× baselines.';
  $('density-weight').parentElement.hidden=!layers.density.visible;
  const densityOnly=layers.density.visible&&!layers.samples.visible&&!layers.medians.visible;
  $('density-legend').classList.toggle('density-only',densityOnly);
  hint('Pinch to zoom · Drag or scroll to pan'+(densityOnly?'':' · Select a point to explore its language.'));
  const inFrame=r=>X(r.x)>=margins.left&&X(r.x)<=margins.left+w&&Y(r.y)>=margins.top&&Y(r.y)<=margins.top+h;
  const cropped=model.rows.filter(r=>!inFrame(r)).length;
  const missing=model.omitted;
  const pinnedCount=state.pinned.size+(state.colorMode==='execution'?[...state.pinnedStrategies].filter(id=>state.strategyMedians.has(id)).length:0);
  const detail=[cropped&&num(cropped)+' outside frame',missing&&missing+' missing an axis value',
    !densityOnly&&pinnedCount&&pinnedCount+' pinned',!densityOnly&&!document.body.classList.contains('chart-only')&&'Hover or pin σ with the oval in the sidebar'];
  $('caption').innerHTML=`<span><b>${ax.better} left · ${ay.better} below</b> · ${fit?'Median':'Selection'} · ${percentile?'percentile':'log₂'} axes</span><span>${detail.filter(Boolean).join(' · ')}</span>`;
  if(w<=0||h<=0)return;
  if(hasData&&!Object.values(layers).some(l=>l.visible)&&!$('show-global').checked){
    empty('Enable points, medians, density or the global layer.');return;
  }
  const heat=hasData&&layers.density.visible?
    renderDensity(svg,domain,bounds,layers.density,transformX,transformY,percentile):null;
  const axes={x:{origin:CX(0),step:CX(1)-CX(0)},y:{origin:CY(0),step:CY(1)-CY(0)}},ticks=[];
  const axisGrid=node('g',{'data-layer':'axes','pointer-events':'none'},svg);
  function tickGroup(axis,exponent,at){
    const el=node('g',{'data-axis':axis,'data-exponent':exponent},axisGrid);
    ticks.push({el,axis,exponent,at});
    return el;
  }
  function tick(v){
    const digits=Number.isInteger(v)?num(v):v.toLocaleString('en-US',{maximumSignificantDigits:4});
    return digits.length>(compact?5:8)?'2^'+Math.log2(v)+'×':digits+'×';
  }
  function updateTicks(d,interactive=false){
    axisGrid.replaceChildren();ticks.length=0;
    const {xMin:xmin,xMax,yMin:ymin,yMax}=d,dx=xMax-xmin,dy=yMax-ymin;
    const c=scatterCoordinates(d,bounds);
    const widest=Math.max(...[dx,dy].map(span=>tick(2**Math.floor(span)).length));
    const zoomed=interactive||scatterViewport!==null;
    const stepFor=(span,pixels,spacing)=>{
      const step=span*spacing/pixels;
      return zoomed?2**Math.ceil(Math.log2(step)):Math.max(1,Math.ceil(step));
    };
    const xStep=percentile&&!zoomed?(compact?20:10):stepFor(dx,w,Math.max(compact?38:48,widest*7+5));
    const yStep=percentile&&!zoomed?10:stepFor(dy,h,18);
    function axisTicks(axis,min,max,step,coordinate){
      const horizontal=axis==='x';
      const start=percentile?Math.max(0,Math.ceil(min/step)*step):zoomed?Math.ceil(min/step)*step:Math.ceil(min);
      for(let exponent=start;exponent<=Math.min(max,percentile?100:Infinity);exponent+=step){
        const at=coordinate(exponent),g=tickGroup(axis,exponent,at);
        const label=percentile?Number(exponent.toPrecision(4))+'%':tick(2**exponent);
        if(horizontal){
          node('line',{x1:at,x2:at,y1:margins.top,y2:margins.top+h,class:'grid-line'},g);
          text(g,label,Math.min(at,width-4-label.length*3.6),margins.top+h+21,{class:'tick','text-anchor':'middle'});
        }else{
          node('line',{x1:margins.left,x2:margins.left+w,y1:at,y2:at,class:'grid-line'},g);
          text(g,label,margins.left-9,at+4,{class:'tick','text-anchor':'end'});
        }
      }
    }
    axisTicks('x',xmin,xMax,xStep,c.x);
    axisTicks('y',ymin,yMax,yStep,c.y);
  }
  updateTicks(domain);
  const suffix=percentile?' · percentile':' · log₂';
  text(svg,ax.axis+suffix,margins.left+w/2,height-10, {'text-anchor':'middle',class:'axis-title'});
  text(svg,ay.axis+suffix,0,0,{class:'axis-title','text-anchor':'middle',
    transform:`translate(${compact?10:15} ${margins.top+h/2}) rotate(-90)`});
  const clipPlot=node('g',{'clip-path':'url(#plot-clip)'},svg);
  const plot=node('g',{},clipPlot);
  const contours=node('g',{'data-layer':'ellipses','pointer-events':'none'},plot);
  const samplePlot=node('g',{'data-layer':'samples'},plot);
  const medianPlot=node('g',{'data-layer':'medians'},plot);
  const labels=node('g',{'data-layer':'names'},plot);
  const strategyPlot=node('g',{'data-layer':'strategy-medians'},plot);
  const strategyLabels=node('g',{'data-layer':'strategy-names'},plot);
  const strategies=state.colorMode==='execution'?executionStrategySummaries(entries).filter(s=>state.strategyMedians.has(s.id)):[];
  const strategyGroups=new Map(strategies.map(summary=>[summary.id,{summary}]));
  const groups=new Map(),summaryByLanguage=new Map(entries.map(s=>[s.lang,s]));
  const marks=[],points=new Map();
  scatterState={scale,transformX,transformY,CX,CY,svg,axes,ticks,domain,samplePlot,points,groups,strategyGroups,entries,summaryByLanguage,marks,layers,contours,X,Y,active:null,regions:new Map(),bounds,fitted,limits,plotContent:plot,heat,updateTicks};
  if(entries.length&&$('show-global').checked){
    // Each visible language contributes once. Dispersion is in log coordinates.
    const p=reference(entries),x=X(p.x),y=Y(p.y);
    node('line',{class:'guide',x1:x,x2:x,y1:margins.top,y2:margins.top+h},plot);
    node('line',{class:'guide',x1:margins.left,x2:margins.left+w,y1:y,y2:y},plot);
    node('path',{class:'guide',d:`M${x-6},${y}h12m-6,-6v12`,style:'stroke-width:2;stroke-dasharray:none'},plot);
    $('caption').firstChild.textContent=`Global median · ${ratio(p.x)} ${ax.unit} · ${ratio(p.y)} ${ay.unit}`;
  }
  for(const e of entries.slice().reverse()){
    const color=col(e.lang),samples=node('g',{opacity:layers.samples.opacity,'data-series':e.lang,fill:color},samplePlot);
    const medians=node('g',{opacity:layers.medians.opacity,'data-series':e.lang},medianPlot);
    groups.set(e.lang,{samples,medians});
    if(layers.samples.visible)for(const r of e.points){
      const x=X(r.x),y=Y(r.y);
      const radius=compact?2.9:3.55;
      const p={x,y,lang:e.lang,el:previous?.points.get(r.key)?.el,radius,alpha:layers.samples.opacity};
      marks.push({x,y,r,p,samples});
      points.set(r.key,p);
    }
    if(!layers.medians.visible)continue;
    const x=X(e.x),y=Y(e.y),d=compact?4.1:5.4;
    const attrs={fill:color,'data-inspect':e.lang,'data-ratio-x':e.x,'data-ratio-y':e.y,
      class:'median-dot',tabindex:0,role:'button','aria-label':`${e.lang} median, ${ratio(e.x)} ${ax.unit} and ${ratio(e.y)} ${ay.unit}`};
    const el=e.lang==='Mech'?node('path',{...attrs,d:`M${x},${y-d-2}l${d+2},${d+2}l-${d+2},${d+2}l-${d+2},-${d+2}z`},medians)
      :node('circle',{...attrs,cx:x,cy:y,r:d},medians);
    points.set('median:'+e.lang,{x,y,lang:e.lang,el,median:true,radius:e.lang==='Mech'?d+2:d,alpha:1});
  }
  if(layers.medians.visible)for(const strategy of strategies){
    const x=X(strategy.x),y=Y(strategy.y),radius=compact?7:9;
    const marker=node('g',{opacity:layers.medians.opacity},strategyPlot);
    const el=node('g',{'data-strategy':strategy.id,'data-ratio-x':strategy.x,'data-ratio-y':strategy.y,
      class:'strategy-median',tabindex:0,role:'button','aria-label':`${strategy.label} strategy median, ${ratio(strategy.x)} ${ax.unit} and ${ratio(strategy.y)} ${ay.unit}`},marker);
    node('circle',{cx:x,cy:y,r:radius,fill:'var(--panel)',stroke:strategy.color,'stroke-width':2.6},el);
    node('circle',{cx:x,cy:y,r:radius*.34,fill:strategy.color},el);
    strategyGroups.get(strategy.id).el=el;
    strategyGroups.get(strategy.id).marker=marker;
    points.set('strategy:'+strategy.id,{x,y,strategy:strategy.id,el,median:true,radius,alpha:1});
  }
  if(layers.medians.visible&&$('labels').checked){
    const visible=entries.filter(inFrame),visibleStrategies=strategies.filter(inFrame);
    const obstacles=visible.map(e=>({x:X(e.x)-6,y:Y(e.y)-6,width:12,height:12}));
    for(const e of visibleStrategies)obstacles.push({x:X(e.x)-10,y:Y(e.y)-10,width:20,height:20});
    const place=createLabelPlacer({...margins,width:w,height:h,obstacles});
    const ctx=document.createElement('canvas').getContext('2d');
    ctx.font=`750 ${compact?11:13}px system-ui`;
    for(const e of visibleStrategies){
      const a={x:X(e.x),y:Y(e.y)},bw=Math.ceil(ctx.measureText(e.label).width)+6;
      const b=place({a,b:a},{width:bw,height:17});
      const g=node('g',{'data-strategy':e.id,class:'strategy-label',opacity:layers.medians.opacity},strategyLabels);
      strategyGroups.get(e.id).label=g;
      if(b.score>18)node('line',{x1:a.x,y1:a.y,x2:b.x+bw/2,y2:b.y+8,stroke:e.color,'stroke-opacity':.75,'pointer-events':'none'},g);
      text(g,e.label,b.x+bw/2,b.y+13,{fill:e.color,class:'plot-label strategy-name','text-anchor':'middle'});
    }
    ctx.font=`600 ${compact?11:12}px system-ui`;
    for(const e of visible){
      const a={x:X(e.x),y:Y(e.y)},bw=Math.ceil(ctx.measureText(e.lang).width)+3;
      const b=place({a,b:a},{width:bw,height:15});
      if(b.collisions>1||b.score>130)continue;
      const g=node('g',{'data-inspect':e.lang,class:'series',opacity:layers.medians.opacity},labels);
      groups.get(e.lang).label=g;
      if(b.score>18)node('line',{x1:a.x,y1:a.y,x2:b.x+bw/2,y2:b.y+7,stroke:col(e.lang),'stroke-opacity':.58,'pointer-events':'none'},g);
      text(g,e.lang,b.x+bw/2,b.y+12,{fill:col(e.lang),class:'plot-label','text-anchor':'middle'});
    }
  }
  // Keep the destination separate from the animated sample position.
  // No per-submission SVG writes are needed before the first frame.
  let ready=0;
  scatterState.prepareSamples=fraction=>{
    const count=Math.ceil(marks.length*fraction);
    while(ready<count){
      const {x,y,r,p,samples}=marks[ready++];
      const el=p.el??=node('circle',{'data-key':r.key,'data-language':r.lang,class:'mark hoverable'});
      el.setAttribute('data-language',r.lang);
      el.setAttribute('r',p.radius);
      el.setAttribute('cx',x);el.setAttribute('cy',y);
      el.setAttribute('data-ratio-x',r.x);el.setAttribute('data-ratio-y',r.y);
      samples.append(el);
    }
  };
  drawEllipses(null);
  moveScatter(previous,scatterState,{width,height,...margins,w,h});
  if(scatterState.frame==null)scatterState.prepareSamples(1);
  attachScatterGestures(scatterState);
}
function drawEllipses(focus,strategyFocus=null){
  if(!scatterState)return;
  const {contours,summaryByLanguage,strategyGroups,CX,CY,transformX,transformY,entries,regions}=scatterState;
  contours.replaceChildren();
  const mode=$('sigma').value;
  if(mode==='off')return;
  function add(lang,points,center,color,opacity,strategy=null){
    if(points.length<2)return;
    for(const sigma of mode==='both'?[2,1]:[+mode]){
      const key=JSON.stringify([lang,sigma]);
      if(!regions.has(key)){
        const region=coordinateSpread(points.map(p=>({x:transformX(p.x),y:transformY(p.y)})),{sigma});
        const path=region.boundary.map((p,i)=>
          `${i?'L':'M'}${CX(p.x+transformX(center.x)-region.center.x).toFixed(2)},${CY(p.y+transformY(center.y)-region.center.y).toFixed(2)}`).join('')+'Z';
        regions.set(key,path);
      }
      node('path',{d:regions.get(key),class:strategy?'sigma strategy-sigma':'sigma','data-sigma':sigma,'data-language':strategy?null:(lang||'global'),'data-strategy-ellipse':strategy,
        fill:color,'fill-opacity':strategy?(sigma===1?.095:.025):(sigma===1?.1:.035),stroke:color,'stroke-opacity':sigma===1 ? .89 : .64,'stroke-width':strategy?1.8:null,
        'stroke-dasharray':sigma===2?'6 4':null,opacity},contours);
    }
  }
  if($('show-global').checked)add(null,entries,reference(entries),'#88ddcb',(focus||strategyFocus) ? .25 : 1);
  for(const [id,g] of strategyGroups){
    if(id!==strategyFocus&&!state.pinnedStrategies.has(id))continue;
    const e=g.summary;
    const relevant=strategyFocus?id===strategyFocus:!focus||languageGroup(focus,'execution')===id;
    add('strategy:'+id,e.members,e,e.color,relevant?1:.12,id);
  }
  for(const k of new Set([...state.pinned,focus])){
    const s=summaryByLanguage.get(k);
    if(s)add(k,s.points,s,col(k),((focus&&k!==focus)||(strategyFocus&&languageGroup(k,'execution')!==strategyFocus)) ? .14 : 1);
  }
}
function highlight(lang,strategy=null){
  const s=scatterState,active=strategy?'strategy:'+strategy:lang;
  if(!s||s.active===active)return;
  s.active=active;
  for(const [name,g] of s.groups){
    const match=strategy?languageGroup(name,'execution')===strategy:lang===name;
    g.samples.setAttribute('opacity',active?(match?1:.035):s.layers.samples.opacity);
    for(const el of [g.medians,g.label])if(el)el.setAttribute('opacity',active?(match?1:.13):s.layers.medians.opacity);
  }
  for(const [id,g] of s.strategyGroups){
    const match=strategy?id===strategy:!lang||languageGroup(lang,'execution')===id;
    for(const el of [g.marker,g.label])if(el)el.setAttribute('opacity',active?(match?1:.18):s.layers.medians.opacity);
  }
  drawEllipses(lang,strategy);
}
