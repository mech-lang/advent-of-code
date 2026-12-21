// Editorial language classifications for exploring regions of the scatter plot.
// A primary paradigm gives each language one color. Secondary paradigms can
// be selected independently; the execution strategy describes the survey's
// implementations, with a mixed group for languages using multiple strategies.
const languageGroups = {
  paradigm: {
    array: {label:'Array-oriented', color:'#52d8b9', languages:['APL','Amber','Anathame','BQN','Futhark','Goal','Ivy','J','K','R','Uiua']},
    functional: {label:'Functional', color:'#bba0ff', languages:['Admiran','Clojure','Common Lisp','Elixir','Emacs Lisp','F#','Fuzion','Gleam','Haskell','Lean 4','Lisp','Nix','OCaml','Quest','Racket','Roc','Scala','Scheme','Tinsel']},
    imperative: {label:'Imperative', color:'#6aabff', languages:['Ada','Andy C++','Assembly','Bash','Batchfile','C','C++','COBOL','Chatter','Easylang','Elle','Go','IBM RPG IV','JavaScript','Jou','Julia','Lobster','Lua','Mojo','Nilang','Nim','Odin','Pascal','Perl','PonieScript','PowerShell','Python','Raku','Rockstar','Rust','Scratch','Shell','Tcl','TypeScript','Vim','Zig','awk','m4']},
    object: {label:'Object-oriented', color:'#efaa67', languages:['C#','Ceylon','Crystal','D','Dart','Eiffel','Hack','Java','Kotlin','PHP','Ruby','Smalltalk','Swift']},
    dataflow: {label:'Dataflow / reactive', color:'#f4d66b', languages:['Blender Geometry Nodes','Mech']},
    logic: {label:'Logic / constraint', color:'#f08cad', languages:['Prolog','Z3']},
    declarative: {label:'Query / declarative', color:'#ef8c82', languages:['Desmos','Excel','Graphviz','LaTeX','SQL','Wolfram Language','jq']},
    stack: {label:'Stack / concatenative', color:'#9db8dc', languages:['Factor','Forth','PFCL','dc']},
    other: {label:'Other / unclassified', color:'#9ba5b0', languages:['Befunge','Goose','Intcode','Sabre','almac']}
  },
  execution: {
    native: {label:'Native AOT', color:'#58d9be', languages:['Ada','Admiran','Assembly','C','C++','COBOL','Crystal','D','Dart','Eiffel','Elle','Futhark','Fuzion','Go','Haskell','Jou','Mech','Mojo','Nim','OCaml','Odin','Pascal','PonieScript','Quest','Roc','Rust','Swift','Zig']},
    vm: {label:'Managed VM / JIT', color:'#bb9aff', languages:['C#','Ceylon','Common Lisp','Elixir','F#','Factor','Gleam','Java','JavaScript','Julia','Kotlin','Lobster','Racket','Raku','Scala','Tinsel','TypeScript']},
    interpreted: {label:'Interpreted', color:'#f2ab64', languages:['APL','Amber','Anathame','Andy C++','BQN','Bash','Batchfile','Befunge','Chatter','Easylang','Emacs Lisp','Forth','Goal','Intcode','Ivy','J','K','Lisp','Nilang','Nix','PFCL','PHP','Perl','PowerShell','Prolog','R','Rockstar','Ruby','Sabre','Shell','Tcl','Uiua','Vim','awk','dc','jq','m4']},
    mixed: {label:'Mixed strategies', color:'#7caeff', languages:['Clojure','Lean 4','Lua','Python','Scheme']},
    other: {label:'Specialized / unverified', color:'#9ba5b0', languages:['Blender Geometry Nodes','Desmos','Excel','Goose','Graphviz','Hack','IBM RPG IV','LaTeX','SQL','Scratch','Smalltalk','Wolfram Language','Z3','almac']}
  }
};
// Secondary memberships describe facilities or widely used idioms, rather than
// reassigning a language's primary plot color or duplicating its observations.
const extraParadigms = {
  array:['Julia','Mech','Wolfram Language'],
  functional:['Amber','Anathame','BQN','C#','C++','D','Futhark','Goal','J','JavaScript','Julia','K','Kotlin','Mech','Nim','Python','R','Raku','Ruby','Rust','Swift','TypeScript','Uiua','Wolfram Language','jq'],
  imperative:['C#','Ceylon','Common Lisp','Crystal','D','Dart','Eiffel','F#','Fuzion','Hack','Java','Kotlin','OCaml','PHP','Quest','R','Racket','Ruby','Scala','Scheme','Smalltalk','Swift'],
  object:['Ada','C++','Common Lisp','F#','JavaScript','Nim','OCaml','Perl','PowerShell','Python','R','Racket','Raku','Scala','TypeScript'],
  declarative:['Blender Geometry Nodes','Lean 4','Mech','Nix','Prolog','Z3'],
  dataflow:['Excel','Scratch'],
  stack:['Befunge','Intcode']
};
const groupLookup=Object.fromEntries(Object.entries(languageGroups).map(([dimension,groups])=>[dimension,
  new Map(Object.entries(groups).flatMap(([id,g])=>g.languages.map(lang=>[lang,id])))]));
function languageGroup(lang,dimension){return groupLookup[dimension]?.get(lang)??'other'}
function paradigmTags(lang){return [...new Set([languageGroup(lang,'paradigm'),...Object.entries(extraParadigms).filter(([,langs])=>langs.includes(lang)).map(([id])=>id)])]}
function groupLabel(lang,dimension){return languageGroups[dimension][languageGroup(lang,dimension)].label}
function languageGroupColor(lang,dimension){return languageGroups[dimension]?.[languageGroup(lang,dimension)]?.color}
function matchesLanguageGroups(lang,filters,tag='all'){
  return Object.keys(languageGroups).every(dimension=>filters[dimension].has(languageGroup(lang,dimension)))&&
    (tag==='all'||paradigmTags(lang).includes(tag));
}
function defaultLanguageGroups(){return Object.fromEntries(Object.entries(languageGroups).map(([d,gs])=>[d,new Set(Object.keys(gs))]))}
