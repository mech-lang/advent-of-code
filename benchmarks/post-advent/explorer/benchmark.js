// Adapted from mech-lang/benchmarks site/src/{math,labels,app}.mjs (Apache-2.0).
// Retains the original layer modes, density, covariance, label placement and contrast.
function median(values){
  if(!values.length)return null;
  const sorted=values.slice().sort((a,b)=>a-b),middle=Math.floor(sorted.length/2);
  return sorted.length%2?sorted[middle]:(sorted[middle-1]+sorted[middle])/2;
}
function layerPresentation(mode){
  if(!['off','dim','highlight'].includes(mode))throw new Error('Unknown chart layer mode.');
  return {visible:mode!=='off',opacity:mode==='off'?0:mode==='dim'?.15:1};
}

// Same relative intensity scale as the Benchmarks Game explorer. Use these
// stops for both the heatmap and its legend, including in standalone charts.
const densityStops=[[21,27,33],[30,92,122],[48,176,160],[246,192,78]];
function densityColor(value,peak){
  const scaled=peak?Math.sqrt(value/peak)*(densityStops.length-1):0;
  const index=Math.min(densityStops.length-2,Math.floor(scaled)),fraction=scaled-index;
  return 'rgb('+densityStops[index].map((v,i)=>Math.round(v+(densityStops[index+1][i]-v)*fraction)).join(',')+')';
}
function densityGrid(points,domain,{columns=48,rows=36,bandwidthCells=1.25,transformX=Math.log2,transformY=Math.log2}={}){
  const {xMin,xMax,yMin,yMax}=domain;
  if(![xMin,xMax,yMin,yMax].every(Number.isFinite)||xMax<=xMin||yMax<=yMin||
    ![columns,rows].every(value=>Number.isInteger(value)&&value>0&&value<=120)||!Number.isFinite(bandwidthCells)||bandwidthCells<=0)
    throw new Error('Invalid density grid.');
  const inputs=points.filter(point=>[point.x,point.y,point.weight].every(value=>Number.isFinite(value)&&value>0))
    .map(point=>({...point,lx:transformX(point.x),ly:transformY(point.y)}));
  const bandwidth_x=(xMax-xMin)/columns*bandwidthCells,bandwidth_y=(yMax-yMin)/rows*bandwidthCells;
  const scale=1/(2*Math.PI*bandwidth_x*bandwidth_y),cells=[];
  // The Gaussian is separable: reuse its horizontal and vertical factors
  // instead of evaluating exp once per observation in every grid cell.
  // Every recorded observation still contributes to every cell, in order.
  const count=inputs.length,xWeights=new Float64Array(columns*count),yWeights=new Float64Array(rows*count);
  for(let column=0;column<columns;column++){
    const lx=xMin+(column+.5)*(xMax-xMin)/columns;
    for(let i=0;i<count;i++)xWeights[column*count+i]=inputs[i].weight*Math.exp(-.5*((lx-inputs[i].lx)/bandwidth_x)**2);
  }
  for(let row=0;row<rows;row++){
    const ly=yMin+(row+.5)*(yMax-yMin)/rows;
    for(let i=0;i<count;i++)yWeights[row*count+i]=Math.exp(-.5*((ly-inputs[i].ly)/bandwidth_y)**2);
  }
  let peak=0;
  for(let row=0;row<rows;row++)for(let column=0;column<columns;column++){
    let sum=0;
    const xOffset=column*count,yOffset=row*count;
    for(let i=0;i<count;i++)sum+=xWeights[xOffset+i]*yWeights[yOffset+i];
    const value=sum*scale;
    cells.push({row,column,value});peak=Math.max(peak,value);
  }
  return {columns,rows,cells,peak,bandwidth_x,bandwidth_y,runs:inputs.length,programs:new Set(inputs.map(point=>point.program)).size,
    variants:new Set(inputs.map(point=>point.language)).size,total_sample_weight:inputs.reduce((sum,point)=>sum+point.weight,0)};
}

function coordinateSpread(points,{sigma=1}={}){
  if(!Number.isFinite(sigma)||sigma<=0)throw new Error('Covariance radius must be positive.');
  if(points.length<2)return null;
  const coordinates=points.map(p=>[p.x,p.y]),n=coordinates.length;
  const center=[0,1].map(i=>coordinates.reduce((s,p)=>s+p[i],0)/n);
  const cov=(i,j)=>coordinates.reduce((s,p)=>s+(p[i]-center[i])*(p[j]-center[j]),0)/(n-1);
  const a=cov(0,0),b=cov(0,1),d=cov(1,1),delta=Math.hypot(a-d,2*b);
  const radii=[Math.sqrt(Math.max(0,(a+d+delta)/2)),Math.sqrt(Math.max(0,(a+d-delta)/2))];
  const angle=.5*Math.atan2(2*b,a-d),ca=Math.cos(angle),sa=Math.sin(angle);
  const boundary=Array.from({length:121},(_,i)=>{
    const t=2*Math.PI*i/120,u=sigma*radii[0]*Math.cos(t),v=sigma*radii[1]*Math.sin(t);
    return {x:center[0]+ca*u-sa*v,y:center[1]+sa*u+ca*v};
  });
  // Two observations have rank-one covariance and exactly zero ellipse area.
  const area=n===2?0:Math.PI*sigma**2*radii[0]*radii[1];
  return {n,sigma,area,center:{x:center[0],y:center[1]},covariance:[[a,b],[b,d]],boundary};
}
function spread(points,{sigma=1}={}){
  const region=coordinateSpread(points.map(p=>({x:Math.log2(p.x),y:Math.log2(p.y)})),{sigma});
  if(!region)return null;
  const ratio=p=>({x:2**p.x,y:2**p.y});
  return {...region,log_base:2,area_units:'squared_doublings',center:ratio(region.center),boundary:region.boundary.map(ratio)};
}

// Keep the existing label candidates and scores, while testing overlap only
// against nearby rectangles. Summing matches in insertion order preserves the
// original floating-point result and the first-candidate tie rule.
const overlap=(a,b)=>Math.max(0,Math.min(a.x+a.width,b.x+b.width)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.y+a.height,b.y+b.height)-Math.max(a.y,b.y));
const fractions=[.5,.7,.3,.9,.1],distances=[12,-12,23,-23,36,-36,51,-51],sides=[0,1,-1];

class RectangleIndex {
  constructor(rectangles=[]){
    this.rectangles=[];this.cells=new Map();this.unindexed=[];this.seen=[];this.epoch=0;
    for(const rectangle of rectangles)this.add(rectangle);
  }
  range(rectangle){
    const x0=Math.floor(rectangle.x/64),x1=Math.floor((rectangle.x+rectangle.width)/64);
    const y0=Math.floor(rectangle.y/64),y1=Math.floor((rectangle.y+rectangle.height)/64);
    if(![x0,x1,y0,y1].every(Number.isFinite)||x1<x0||y1<y0||(x1-x0+1)*(y1-y0+1)>4096)return null;
    return {x0,x1,y0,y1};
  }
  add(rectangle){
    const id=this.rectangles.length;this.rectangles.push(rectangle);
    const range=this.range(rectangle);
    if(!range){this.unindexed.push(id);return;}
    for(let y=range.y0;y<=range.y1;y++)for(let x=range.x0;x<=range.x1;x++){
      const key=`${x}:${y}`;
      if(!this.cells.has(key))this.cells.set(key,[]);
      this.cells.get(key).push(id);
    }
  }
  sum(rectangle){
    const range=this.range(rectangle);
    if(this.rectangles.length<=12||!range){
      let total=0;for(const other of this.rectangles)total+=overlap(rectangle,other);
      return total;
    }
    const hits=[],epoch=++this.epoch;
    const visit=ids=>{
      if(!ids)return;
      for(const id of ids){
        if(this.seen[id]===epoch)continue;
        this.seen[id]=epoch;
        const other=this.rectangles[id];
        if(rectangle.x>=other.x+other.width||other.x>=rectangle.x+rectangle.width||
          rectangle.y>=other.y+other.height||other.y>=rectangle.y+rectangle.height)continue;
        hits.push(id);
      }
    };
    for(let y=range.y0;y<=range.y1;y++)for(let x=range.x0;x<=range.x1;x++)visit(this.cells.get(`${x}:${y}`));
    visit(this.unindexed);
    hits.sort((a,b)=>a-b);
    let total=0;for(const id of hits)total+=overlap(rectangle,this.rectangles[id]);
    return total;
  }
}

function createLabelPlacer({left,top,width,height,obstacles=[]}){
  const placed=new RectangleIndex(),marks=new RectangleIndex(obstacles);
  return (item,box)=>{
    const lw=box.width,lh=box.height;
    const vx=item.b.x-item.a.x,vy=item.b.y-item.a.y,length=Math.hypot(vx,vy);
    const nx=length>1?-vy/length:0,ny=length>1?vx/length:-1;
    let best=null;
    // A point has no segment. All anchors coincide, and the midpoint
    // has the lowest penalty, so the other fractions cannot improve it.
    for(const t of length===0?[.5]:fractions)for(const distance of distances){
      const anchor={x:item.a.x+vx*t,y:item.a.y+vy*t};
      const center={x:anchor.x+nx*distance,y:anchor.y+ny*distance};
      for(const side of sides){
        const x=Math.max(left+2,Math.min(left+width-lw-2,center.x-lw/2+side*(lw/2+8)));
        const y=Math.max(top+2,Math.min(top+height-lh-2,center.y-lh/2));
        const padded={x:x-3,y:y-2,width:lw+6,height:lh+4};
        const collisions=placed.sum(padded);
        // Every remaining score component is nonnegative. A candidate that
        // already ties or exceeds the best cannot win the strict comparison.
        if(best&&collisions*1000>=best.score)continue;
        const markOverlap=marks.sum(padded),base=collisions*1000+markOverlap*20;
        if(best&&base>=best.score)continue;
        const offset=Math.hypot(x+lw/2-anchor.x,y+lh/2-anchor.y);
        const score=base+offset+Math.abs(t-.5)*5;
        if(!best||score<best.score)best={x,y,width:lw,height:lh,score,padded,anchor,collisions};
      }
    }
    if(!(width<500&&best.collisions>0))placed.add(best.padded);
    return best;
  };
}


const svgNS='http://www.w3.org/2000/svg';

function node(tag,attributes={},parent){
  const element=document.createElementNS(svgNS,tag);
  for(const [key,value] of Object.entries(attributes))if(value!==null&&value!==undefined)element.setAttribute(key,String(value));
  if(parent)parent.append(element);
  return element;
}
function text(parent,value,x,y,attributes={}){
  const element=node('text',{x,y,...attributes},parent);element.textContent=value;return element;
}
function luminance(rgb){return rgb.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);}
function darkColor(hex){
  const original=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
  const background=luminance([21,27,33]);
  for(let tint=0;tint<=1;tint+=.025){
    const rgb=original.map(v=>Math.round(v+(255-v)*tint));
    if((luminance(rgb)+.05)/(background+.05)>=4.2)return '#'+rgb.map(v=>v.toString(16).padStart(2,'0')).join('');
  }
  return hex;
}
