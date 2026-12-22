// Mech Benchmark Explorer scatter layers, adapted to author/day submissions.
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
  const {points,groups,svg,samplePlot,entries,ticks}=current;
  const {width,height,left,top,w,h}=bounds;
  const medians=[],samples=[];
  function add(key,median){
    const p=points.get(key),prior=previous.points.get(key);
    if(!p)return;
    const from=prior||previous.points.get('median:'+p.lang)||p;
    const m={p,x:p.x,y:p.y,dx:from.x-p.x,dy:from.y-p.y,alpha:prior?.alpha??0,end:p.alpha};
    if(median){
      m.label=groups.get(p.lang).label;
      medians.push(m);
    }else samples.push(m);
  }
  for(const e of entries)add('median:'+e.lang,true);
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
    else{
      canvas?.remove();
      samplePlot.removeAttribute('display');
      current.frame=null;
      svg.removeAttribute('data-moving');
    }
  }
  paint(0);
  current.frame=requestAnimationFrame(step);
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
  const domain=percentile?percentileDomain(entries,fit,transformX,transformY):domainFor(model.rows,fit,entries);
  const {xMin:xmin,xMax,yMin:ymin,yMax}=domain,dx=xMax-xmin,dy=yMax-ymin;
  const CX=x=>margins.left+(x-xmin)/dx*w,CY=y=>margins.top+h-(y-ymin)/dy*h;
  const X=x=>CX(transformX(x)),Y=y=>CY(transformY(y));
  const svg=node('svg',{id:'chart',viewBox:`0 0 ${width} ${height}`,'aria-label':ax.title+' and '+ay.title+(percentile?' on percentile axes':' on logarithmic base-2 axes')},wrap);
  const defs=node('defs',{},svg),clip=node('clipPath',{id:'plot-clip'},defs);
  node('rect',{x:margins.left,y:margins.top,width:w,height:h},clip);
  $('plot-title').textContent=ax.title+' vs. '+ay.title.toLowerCase();
  $('subtitle').textContent=(model.speed?model.timing.description+' ':'')+'1× is the day’s '+ax.base+' or '+ay.base+'.'+(percentile?' Percentiles rank visible submissions.':'');
  hint('Hover a median to highlight its submissions. Select a point to explore its language.');
  const inFrame=r=>X(r.x)>=margins.left&&X(r.x)<=margins.left+w&&Y(r.y)>=margins.top&&Y(r.y)<=margins.top+h;
  const cropped=model.rows.filter(r=>!inFrame(r)).length;
  const missing=model.omitted;
  $('caption').innerHTML=`<span><b>${ax.better} left · ${ay.better} below</b> · ${fit?'Median':'Selection'} · ${percentile?'percentile':'log₂'} axes</span><span>${cropped?num(cropped)+' outside frame · ':''}${missing?missing+' missing an axis value · ':''}${state.pinned.size?state.pinned.size+' pinned · ':''}Pin σ with the oval beside a language</span>`;
  if(!entries.length||w<=0||h<=0)return;
  if(!Object.values(layers).some(l=>l.visible)&&!$('show-global').checked){
    empty('Enable points, medians, density or the global layer.');return;
  }
  if(layers.density.visible){
    const field=densityGrid(model.rows.map(r=>({x:r.x,y:r.y,weight:1,language:r.lang,program:r.key})),
      domain,{columns:60,rows:40,bandwidthCells:1.4,transformX,transformY});
    const heat=node('g',{'data-layer':'density','pointer-events':'none',opacity:layers.density.opacity},svg);
    for(const cell of field.cells){
      if(cell.value<.002*field.peak)continue;
      const v=Math.sqrt(cell.value/field.peak);
      node('rect',{x:margins.left+w*cell.column/field.columns,y:margins.top+h*(1-(cell.row+1)/field.rows),
        width:w/field.columns+.2,height:h/field.rows+.2,fill:v>.75?'#e2bc59':v>.4?'#4fc6a4':'#4598cd',
        opacity:.59*v},heat);
    }
  }
  const axes={x:{origin:CX(0),step:CX(1)-CX(0)},y:{origin:CY(0),step:CY(1)-CY(0)}},ticks=[];
  function tickGroup(axis,exponent,at){
    const el=node('g',{'data-axis':axis,'data-exponent':exponent},svg);
    ticks.push({el,axis,exponent,at});
    return el;
  }
  function tick(v){
    const digits=v.toLocaleString('en-US');
    return digits.length>(compact?5:8)?'2^'+Math.log2(v)+'×':digits+'×';
  }
  const widest=Math.max(...[dx,dy].map(d=>tick(2**Math.floor(d)).length));
  const xStep=percentile?(compact?20:10):Math.max(1,Math.ceil(dx*Math.max(compact?38:48,widest*7+5)/w));
  const yStep=percentile?10:Math.max(1,Math.ceil(dy*18/h));
  function axisTicks(axis,min,max,step,coordinate){
    const horizontal=axis==='x';
    const start=percentile?Math.max(0,Math.ceil(min/step)*step):Math.ceil(min);
    for(let exponent=start;exponent<=Math.min(max,percentile?100:Infinity);exponent+=step){
      const at=coordinate(exponent),g=tickGroup(axis,exponent,at);
      const label=percentile?exponent+'%':tick(2**exponent);
      if(horizontal){
        node('line',{x1:at,x2:at,y1:margins.top,y2:margins.top+h,class:'grid-line'},g);
        text(g,label,Math.min(at,width-4-label.length*3.6),margins.top+h+21,{class:'tick','text-anchor':'middle'});
      }else{
        node('line',{x1:margins.left,x2:margins.left+w,y1:at,y2:at,class:'grid-line'},g);
        text(g,label,margins.left-9,at+4,{class:'tick','text-anchor':'end'});
      }
    }
  }
  axisTicks('x',xmin,xMax,xStep,CX);
  axisTicks('y',ymin,yMax,yStep,CY);
  const suffix=percentile?' · percentile':' · log₂';
  text(svg,ax.axis+suffix,margins.left+w/2,height-10, {'text-anchor':'middle',class:'axis-title'});
  text(svg,ay.axis+suffix,0,0,{class:'axis-title','text-anchor':'middle',
    transform:`translate(${compact?10:15} ${margins.top+h/2}) rotate(-90)`});
  const plot=node('g',{'clip-path':'url(#plot-clip)'},svg);
  const contours=node('g',{'data-layer':'ellipses','pointer-events':'none'},plot);
  const samplePlot=node('g',{'data-layer':'samples'},plot);
  const medianPlot=node('g',{'data-layer':'medians'},plot);
  const labels=node('g',{'data-layer':'names'},plot);
  const groups=new Map(),summaryByLanguage=new Map(entries.map(s=>[s.lang,s]));
  const marks=[],points=new Map();
  scatterState={scale,transformX,transformY,CX,CY,svg,axes,ticks,domain,samplePlot,points,groups,entries,summaryByLanguage,marks,layers,contours,X,Y,active:null,regions:new Map()};
  if($('show-global').checked){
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
  if(layers.medians.visible&&$('labels').checked){
    const visible=entries.filter(inFrame);
    const obstacles=visible.map(e=>({x:X(e.x)-6,y:Y(e.y)-6,width:12,height:12}));
    const place=createLabelPlacer({...margins,width:w,height:h,obstacles});
    const ctx=document.createElement('canvas').getContext('2d');ctx.font=`600 ${compact?11:12}px system-ui`;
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
      el.setAttribute('r',p.radius);
      el.setAttribute('cx',x);el.setAttribute('cy',y);
      el.setAttribute('data-ratio-x',r.x);el.setAttribute('data-ratio-y',r.y);
      samples.append(el);
    }
  };
  drawEllipses(null);
  moveScatter(previous,scatterState,{width,height,...margins,w,h});
  if(scatterState.frame==null)scatterState.prepareSamples(1);
}
function drawEllipses(focus){
  if(!scatterState)return;
  const {contours,summaryByLanguage,CX,CY,transformX,transformY,entries,regions}=scatterState;
  contours.replaceChildren();
  const mode=$('sigma').value;
  if(mode==='off')return;
  function add(lang,points,center,color,opacity){
    if(points.length<2)return;
    for(const sigma of mode==='both'?[2,1]:[+mode]){
      const key=JSON.stringify([lang,sigma]);
      if(!regions.has(key)){
        const region=coordinateSpread(points.map(p=>({x:transformX(p.x),y:transformY(p.y)})),{sigma});
        const path=region.boundary.map((p,i)=>
          `${i?'L':'M'}${CX(p.x+transformX(center.x)-region.center.x).toFixed(2)},${CY(p.y+transformY(center.y)-region.center.y).toFixed(2)}`).join('')+'Z';
        regions.set(key,path);
      }
      node('path',{d:regions.get(key),class:'sigma','data-sigma':sigma,'data-language':lang||'global',
        fill:color,'fill-opacity':sigma===1 ? .1 : .035,stroke:color,'stroke-opacity':sigma===1 ? .89 : .64,
        'stroke-dasharray':sigma===2?'6 4':null,opacity},contours);
    }
  }
  if($('show-global').checked)add(null,entries,reference(entries),'#88ddcb',focus ? .25 : 1);
  for(const k of new Set([...state.pinned,focus])){
    const s=summaryByLanguage.get(k);
    if(s)add(k,s.points,s,col(k),focus&&k!==focus ? .14 : 1);
  }
}
function highlight(lang){
  const s=scatterState;
  if(!s||s.active===lang)return;
  s.active=lang;
  for(const [name,g] of s.groups){
    const match=lang===name;
    g.samples.setAttribute('opacity',lang?(match?1:.035):s.layers.samples.opacity);
    for(const el of [g.medians,g.label])if(el)el.setAttribute('opacity',lang?(match?1:.13):s.layers.medians.opacity);
  }
  drawEllipses(lang);
}
