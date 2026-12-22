// Execution strategies describe the survey's measured implementation families.
const languageGroups = {
  execution: {
    native: {label:'Native AOT', color:'#58d9be', languages:['Ada','Admiran','Assembly','C','C++','COBOL','Crystal','D','Dart','Eiffel','Elle','Futhark','Fuzion','Go','Haskell','Jou','Mech','Mojo','Nim','OCaml','Odin','Pascal','PonieScript','Quest','Roc','Rust','Swift','Zig']},
    vm: {label:'Managed VM / JIT', color:'#bb9aff', languages:['C#','Ceylon','Common Lisp','Elixir','F#','Factor','Gleam','Java','JavaScript','Julia','Kotlin','Lobster','Racket','Raku','Scala','Tinsel','TypeScript']},
    interpreted: {label:'Interpreted', color:'#f2ab64', languages:['APL','Amber','Anathame','Andy C++','BQN','Bash','Batchfile','Befunge','Chatter','Easylang','Emacs Lisp','Forth','Goal','Intcode','Ivy','J','K','Lisp','Nilang','Nix','PFCL','PHP','Perl','PowerShell','Prolog','R','Rockstar','Ruby','Sabre','Shell','Tcl','Uiua','Vim','awk','dc','jq','m4']},
    mixed: {label:'Mixed strategies', color:'#7caeff', languages:['Clojure','Lean 4','Lua','Python','Scheme']},
    other: {label:'Specialized / unverified', color:'#9ba5b0', languages:['Blender Geometry Nodes','Desmos','Excel','Goose','Graphviz','Hack','IBM RPG IV','LaTeX','SQL','Scratch','Smalltalk','Wolfram Language','Z3','almac']}
  }
};
const groupLookup=Object.fromEntries(Object.entries(languageGroups).map(([dimension,groups])=>[dimension,
  new Map(Object.entries(groups).flatMap(([id,g])=>g.languages.map(lang=>[lang,id])))]));
function languageGroup(lang,dimension){return groupLookup[dimension]?.get(lang)??'other'}
function groupLabel(lang,dimension){return languageGroups[dimension][languageGroup(lang,dimension)].label}
function languageGroupColor(lang,dimension){return languageGroups[dimension]?.[languageGroup(lang,dimension)]?.color}
function matchesLanguageGroups(lang,filters){
  return filters.execution.has(languageGroup(lang,'execution'));
}
function defaultLanguageGroups(){return Object.fromEntries(Object.entries(languageGroups).map(([d,gs])=>[d,new Set(Object.keys(gs))]))}
