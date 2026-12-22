// Execution strategies describe the survey's measured implementation families.
const languageGroups = {
  execution: {
    native: {label:'Native AOT', color:'#36d9f3', languages:['Ada','Admiran','Assembly','C','C++','COBOL','Crystal','D','Dart','Eiffel','Elle','Futhark','Fuzion','Go','Goose','Haskell','IBM RPG IV','Lean 4','Jou','Mech','Mojo','Nim','OCaml','Odin','Pascal','PonieScript','Quest','Roc','Rust','Swift','Zig']},
    vm: {label:'Managed VM / JIT', color:'#ffad43', languages:['C#','Ceylon','Clojure','Common Lisp','Elixir','F#','Factor','Gleam','Hack','Java','JavaScript','Julia','Kotlin','Lobster','Racket','Raku','Scala','Scheme','Smalltalk','Tinsel','TypeScript','almac']},
    interpreted: {label:'Interpreted', color:'#8bdb59', languages:['APL','Amber','Anathame','Andy C++','BQN','Bash','Batchfile','Befunge','Chatter','Easylang','Emacs Lisp','Forth','Goal','Intcode','Ivy','J','K','LaTeX','Lisp','Lua','Nilang','Nix','PFCL','PHP','Perl','PowerShell','Python','Prolog','R','Rockstar','Ruby','Sabre','Scratch','Shell','Tcl','Uiua','Vim','Wolfram Language','awk','dc','jq','m4']},
    other: {label:'Specialized engines', color:'#b9c2ce', languages:['Blender Geometry Nodes','Desmos','Excel','Graphviz','SQL','Z3']}
  }
};
const groupLookup=Object.fromEntries(Object.entries(languageGroups).map(([dimension,groups])=>[dimension,
  new Map(Object.entries(groups).flatMap(([id,g])=>g.languages.map(lang=>[lang,id])))]));
const runtimeStrategies=new Map();
function registerRuntimeVariants(rows){
  for(const r of rows){if(r.runtime&&r.strategy)runtimeStrategies.set(runtimeAlias(r),{parent:r.lang,strategy:r.strategy});}
}
function runtimeAlias(row){return row.runtime?`${row.lang} · ${row.runtime}`:row.lang}
function baseLanguage(lang){return runtimeStrategies.get(lang)?.parent??lang}
function densityPoints(rows,mode){
  const points=rows.map(r=>({x:r.x,y:r.y,day:r.day,weight:1,language:baseLanguage(r.lang),program:r.key}));
  if(mode==='submission')return points;
  // Only populated days and languages participate. Runtime variants share
  // their parent language's allocation, even when displayed separately.
  const balanced=mode==='balanced';
  const buckets=balanced?[...group(points,'day').values()]:[points];
  for(const bucket of buckets){
    const languages=group(bucket,'language');
    const share=balanced?1/(buckets.length*languages.size):1;
    for(const submissions of languages.values()){
      for(const point of submissions)point.weight=share/submissions.length;
    }
  }
  return points;
}
function rowLanguageGroup(row){return row.strategy??languageGroup(row.lang,'execution')}
function languageGroup(lang,dimension){return runtimeStrategies.get(lang)?.strategy??groupLookup[dimension]?.get(lang)??'other'}
function groupLabel(lang,dimension){return languageGroups[dimension][languageGroup(lang,dimension)].label}
function languageGroupColor(lang,dimension){return languageGroups[dimension]?.[languageGroup(lang,dimension)]?.color}
function matchesLanguageGroups(lang,filters){
  return filters.execution.has(languageGroup(lang,'execution'));
}
function defaultLanguageGroups(){return Object.fromEntries(Object.entries(languageGroups).map(([d,gs])=>[d,new Set(Object.keys(gs))]))}

// A strategy median gives each represented language one equal observation.
function executionStrategySummaries(entries){
  return Object.entries(languageGroups.execution).flatMap(([id,g])=>{
    const members=entries.filter(e=>languageGroup(e.lang,'execution')===id&&e.x>0&&e.y>0);
    if(!members.length)return [];
    return [{id,label:g.label,color:g.color,members,
      x:median(members.map(e=>e.x)),y:median(members.map(e=>e.y)),
      submissions:members.reduce((sum,e)=>sum+e.points.length,0)}];
  });
}
