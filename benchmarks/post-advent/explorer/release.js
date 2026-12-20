// Daily chart points pool both orders. The comparisons below keep them separate.
function releaseLabel(){
  return 'M1 · Dec 19 · '+esc($('dataset-input').selectedOptions[0].textContent);
}
function selectedSplits(){
  return release.splits.filter(p=>p.input===model.dataset&&p.window===model.window&&state.days.has(p.day));
}
function outcomes(rows){
  const count=result=>rows.filter(p=>p.result===result).length;
  return {total:rows.length,wins:count('win'),open:count('open'),losses:count('loss')};
}
function releaseCaption(){
  const count=release.inputs[model.dataset].length;
  return `<strong>Apple M1 · Dec 19, 2026</strong> &nbsp; ${count} programs · 12 days · Median of 2,048 runs per input across both orders.`;
}
function evidenceLink(path,label){
  return `<a target="_blank" rel="noopener noreferrer" href="https://github.com/mech-lang/advent-of-code/tree/${release.revision}/concise/word-index/${path}">${label} ↗</a>`;
}
function releaseMethod(){
  return `<p>The 12 short Mech programs used the <a target="_blank" rel="noopener noreferrer" href="https://github.com/mech-lang/mech/commit/29094f7deecd7af8b98452b38b82bd245be01aba">standard compiler ↗</a> and thin AOT host. The other 22 programs used retained executables. Every program used the same binary across both timing windows. All four input sets were familiar during development. The machine ran macOS 26B131 with shared cores.</p>
    <p>Launch measures process creation through exit. Resident starts when the parent sends the remaining input after the program consumes one byte and ends at the read completing the answer. Both windows require exact output, empty stderr and successful exit.</p>
    <p>Each program ran eight blocks of 256 measured rounds per input and window. Four warmups per block were excluded. Plots use raw medians over both orders. The comparison tables split each pair by which program ran first and take the median of the 1,024 round-by-round Mech / peer ratios in that order.</p>
    <p>We calculated rank intervals on individual ratios and on 32 groups of 32 ratios, correcting each family for 352 comparisons. Mech was faster if both upper bounds were below 1× and slower if both lower bounds exceeded 1×. All other results are inconclusive. Decisions use unrounded values. The intervals describe these runs on this machine.</p>
    <p>Day 1 includes ednl’s C program. It passed all four timed inputs and failed the original example. The archived December 15 replay excludes it from the chart.</p>
    <p>${evidenceLink('bounds','Results and raw records')} · ${evidenceLink('bounds/REPLAY.md','Reproduction guide')}</p>`;
}
function comparisonTable(head,body,name){
  return `<div class="table-scroll"><table class="compare ${name}"><thead><tr>${head.map(s=>'<th scope="col">'+s+'</th>').join('')}</tr></thead><tbody>${body}</tbody></table></div>`;
}
function verdictCell(p){
  const label={win:'Mech faster',open:'Inconclusive',loss:'Peer faster'}[p.result];
  const [lo,hi]=p.interval,[gl,gm,gh]=p.grouped;
  return `<td><b>${pairedRatio(p.ratio)}</b><small class="result-${p.result}">${label}</small>
    <details><summary>Bounds</summary><small>Individual</small><small>${pairedRatio(lo)} – ${pairedRatio(hi)}</small>
    <small>Grouped · ${pairedRatio(gm)}</small><small>${pairedRatio(gl)} – ${pairedRatio(gh)}</small></details></td>`;
}
function orderTable(rows,exceptions=false){
  if(!rows.length)return '';
  const body=rows.map(p=>{
    const peer=model.population.find(r=>r.key===p.peer);
    const input=$('dataset-input').querySelector(`[value="${p.input}"]`).textContent;
    const label=exceptions?`<small>${esc(input)} · ${p.window}</small>`:'';
    return `<tr><td>Day ${p.day} · ${esc(peer.lang)}${label}<small>${esc(peer.author)}</small><small>${p.first==='mech_first'?'Mech first':'Peer first'}</small></td>
      <td>${time(p.mech/1000)}</td><td>${time(p.other/1000)}</td>${verdictCell(p)}</tr>`;
  }).join('');
  return `${exceptions?'':`<h3>${model.timing.title} by order</h3>`}
    <p>Each time is a median for that order. The ratio is the median of the paired ratios. Below 1× favors Mech.</p>`+
    comparisonTable(['Day and peer','Mech','Peer','Mech / peer'],body,exceptions?'exceptions':'orders');
}
function readerFollowup(){
  const rows=release.focus.filter(p=>p.input===model.dataset&&p.window===model.window&&state.days.has(p.day));
  if(!rows.length)return '';
  const comparisons=release.focus.filter(p=>p.comparison==='after/C');
  const score=outcomes(comparisons);
  const body=rows.filter(p=>p.comparison==='before/C'||p.comparison==='after/C').map(p=>
    `<tr><td>Day ${p.day} · ${p.comparison==='before/C'?'Before':'After'}<small>${p.order}</small></td>
      <td>${time(p.x/1000)}</td><td>${time(p.y/1000)}</td>${verdictCell(p)}</tr>`).join('');
  return `<details class="followup"><summary>Dec 20 · Days 1 and 8 vs C · Separate test</summary>
    <p>We tested a change to the stdin reader in adjacent pairs against ednl’s C programs. Over all four inputs, orders and windows, Mech cleared both bounds in ${score.wins}/${score.total} comparisons both before and after. Direct comparisons between the two Mech builds were inconclusive. These times stay out of the 12-day charts.</p>
    <h3>${esc($('dataset-input').selectedOptions[0].textContent)} · ${model.timing.title}</h3>
    ${comparisonTable(['Mech build','Mech','C','Mech / C'],body,'reader')}
    <p>${evidenceLink('reader-pairs','Full follow-up and controls')}</p></details>`;
}
function showRelease(){
  const all=outcomes(release.splits);
  const summary=['launch','resident'].map(w=>{
    const s=outcomes(release.splits.filter(p=>p.window===w));
    return [w==='launch'?'Launch':'Resident',s.wins+' / '+s.total];
  });
  const rows=selectedSplits(),selected=outcomes(rows);
  dialog('Apple M1 · Dec 19, 2026',`<h3>Clear Mech wins across the full study</h3>
    ${infoStats([...summary,['Both windows',all.wins+' / '+all.total]])}
    <p>All ${all.total} paired medians favored Mech. All ${all.open} inconclusive comparisons occurred when Mech ran first. These results cover 12 Mech programs and 22 competitors on four familiar input sets.</p>
    <details><summary>All ${all.open} inconclusive comparisons</summary>${orderTable(release.splits.filter(p=>p.result==='open'),true)}</details>
    <details><summary>Measurement method and raw results</summary>${releaseMethod()}</details>
    ${readerFollowup()}
    <h3>${esc($('dataset-input').selectedOptions[0].textContent)} · ${plural(state.days.size,'selected day')}</h3>
    <p>All competitors for the selected days. ${selected.wins} clear wins for Mech, ${selected.open} inconclusive, ${selected.losses} clear losses.</p>
    ${state.days.has(1)?'<p class="case-note">Day 1 includes ednl’s C entry. It passed every timed input and failed the original example.</p>':''}
    ${orderTable(rows)}
    <p>${evidenceLink('bounds/TIMINGS.md','All inputs, programs and orders')}</p>`);
}
