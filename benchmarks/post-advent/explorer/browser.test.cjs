// Optional end-to-end checks. Only the test runner needs Playwright.
const test = require("node:test");
const assert = require("node:assert/strict");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

// The sample layer is visible during motion. Inspect the complete SVG
// layer only after the transition, including any interrupted transition.
const settled=page=>page.waitForSelector("#chart[data-moving]",{state:"detached"});
async function numbered(page,selector,start=1){
  const numbers=await page.locator(selector+' .row-number').allTextContents();
  assert.ok(numbers.length);
  assert.deepEqual(numbers,numbers.map((_,i)=>(i+start).toLocaleString('en-US')));
}

test('metric distributions expose all points and preserve grouping, medians and share links',async t=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1350,height:900}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(5000);
  await page.goto(pathToFileURL(join(__dirname,'../cumulative/explorer.html')).href+'?view=speed');
  assert.equal(await page.inputValue('#distribution'),'box');
  await page.uncheck('#outliers');
  const labels=()=>page.locator('.rank-row').evaluateAll(rows=>rows.map(r=>r.innerText));
  for(const metric of ['speed','memory','compile','binary','loc']){
    await page.click('[data-view="'+metric+'"]');
    for(const aggregation of ['day','submission']){
      await page.selectOption('#aggregation',aggregation);
      assert.equal(await page.isVisible('#subtitle'),false);
      const before=await labels();
      assert.ok(before.length>1);
      await page.selectOption('#distribution','points');
      assert.equal(await page.isVisible('#subtitle'),false);
      assert.deepEqual(await labels(),before);
      await numbered(page,'.rank-row');
      assert.equal(await page.locator('#outliers').isVisible(),false);
      assert.equal(await page.locator('.rank-row rect').count(),0);
      const ticks=await page.locator('.rank-head text').evaluateAll(labels=>labels.map(el=>el.getBoundingClientRect().toJSON()));
      assert.ok(ticks.length&&ticks.every((t,i)=>!i||t.left>=ticks[i-1].right+4));
      const match=await page.evaluate(()=>{
        const rows=[...document.querySelectorAll('.rank-row')];
        return rows.every(row=>{
          const values=observations(model.active.get(row.dataset.inspect),state.view,$('aggregation').value).sort((a,b)=>a-b);
          const dots=[...row.querySelectorAll('circle.distribution-point')];
          return dots.length===values.length&&dots.every((dot,i)=>+dot.dataset.value===values[i]&&
            +dot.dataset.day>=1&&+dot.dataset.day<=12&&dot.cy.baseVal.value>0&&dot.cy.baseVal.value<row.clientHeight);
        });
      });
      assert.equal(match,true);
      await page.selectOption('#distribution','box');
      assert.equal(await page.isChecked('#outliers'),false);
    }
  }
  await page.click('[data-view="speed"]');
  await page.selectOption('#aggregation','day');
  await page.selectOption('#distribution','points');
  const daily=page.locator('.rank-row .distribution-point:not([data-key])').first();
  await daily.evaluate(dot=>dot.scrollIntoView({block:'center'}));
  await daily.hover();
  assert.match(await page.innerText('#tooltip'),/Day \d+ · Median/);
  assert.match(await page.innerText('#tooltip'),/\d+ submissions/);
  const language=await daily.getAttribute('data-inspect');
  await daily.click();
  assert.equal(new URL(page.url()).searchParams.get('language'),language);
  assert.equal(new URL(page.url()).searchParams.has('submission'),false);
  await page.click('#overview-back');
  await page.selectOption('#aggregation','submission');
  await page.selectOption('#distribution','box');
  const anchor=page.locator('.rank-row').nth(24);
  await anchor.evaluate(row=>row.scrollIntoView({block:'center'}));
  assert.ok(await page.locator('#chart-wrap').evaluate(el=>el.scrollTop>0));
  await page.selectOption('#distribution','points');
  assert.ok(await anchor.evaluate(row=>{
    const visible=row.closest('#chart-wrap').getBoundingClientRect(),bounds=row.getBoundingClientRect();
    return bounds.top>=visible.top&&bounds.bottom<=visible.bottom;
  }));
  await page.selectOption('#timing','resident');
  const dot=page.locator('.rank-row[data-inspect="Mech"] .distribution-point').first();
  const key=await dot.getAttribute('data-key');
  assert.ok(key);
  await dot.hover();
  const tip=await page.innerText('#tooltip');
  assert.match(tip,/Day \d+/);
  assert.match(tip,/cmontella/);
  assert.match(tip,/×/);
  await dot.click();
  assert.equal(new URL(page.url()).searchParams.get('submission'),key);
  await page.click('#overview-back');
  await page.click('#share-chart');
  const link=new URL(await page.inputValue('#chart-link'));
  assert.equal(link.searchParams.get('distribution'),'points');
  assert.equal(link.searchParams.get('aggregation'),'submission');
  assert.equal(link.searchParams.get('embed'),'1');
  await page.goto(link.href);
  assert.equal(await page.locator('.rank-row .distribution-point').count(),await page.evaluate(()=>model.rows.length));
  assert.deepEqual(errors,[]);
});

test("final survey, chart hierarchy and compact controls", async t => {
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:955}});
  page.setDefaultTimeout(5000);
  const url=pathToFileURL(join(__dirname,'../cumulative/explorer.html')).href;
  await page.goto(url);
  await settled(page);
  const titleSize=()=>page.locator('#plot-title').evaluate(el=>parseFloat(getComputedStyle(el).fontSize));
  assert.ok(await titleSize()>=26);
  assert.match(await page.innerText('#study-caption'),/Final survey/);
  assert.match(await page.innerText('#coverage'),/2,391 of 2,430 eligible submissions · 92 languages/);
  assert.doesNotMatch(await page.innerText('body'),/in progress|field incomplete/i);
  await page.click('#evidence');
  assert.equal(await page.innerText('#dialog-heading'),'Survey coverage');
  assert.match(await page.innerText('#details'),/98\.4%/);
  const totals=await page.locator('.survey-days tbody tr').evaluateAll(rows=>
    rows.reduce((s,row)=>s.map((n,i)=>n+Number(row.cells[i+1].textContent)),[0,0,0]));
  assert.equal(await page.locator('.survey-days tbody tr').count(),12);
  assert.deepEqual(totals,[2430,2391,39]);
  await page.click('#close');
  assert.ok(await page.locator('#table-head [data-order=ms]').evaluate(el=>
    el.getBoundingClientRect().right<=el.closest('.table-scroll').getBoundingClientRect().right));
  await page.locator('#table-body button[data-key]').first().click();
  assert.match(await page.innerText('#details'),/Observation identity/);
  assert.doesNotMatch(await page.innerText('#details'),/in progress|field incomplete|Historical survey/i);
  await page.click('#close');
  await page.setViewportSize({width:390,height:844});
  await page.waitForSelector('#settings-toggle[aria-expanded=false]');
  assert.ok(await titleSize()>=22);
  assert.ok(await page.locator('#chart-wrap').evaluate(el=>el.getBoundingClientRect().top+scrollY<550));
  assert.equal(await page.isVisible('#axis-x'),false);
  await page.click('#settings-toggle');
  assert.ok(await page.isVisible('#axis-x'));
  await page.goto(url+'?embed=1');
  assert.ok(await titleSize()>=22);
  assert.equal(await page.isVisible('#settings-toggle'),false);
  assert.equal(await page.isVisible('.chart-checks'),false);
});

test("interactive Advent report", async t => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  page.setDefaultTimeout(5000);
  const failures = [];
  page.on("pageerror", e => failures.push(e.message));
  await page.goto(pathToFileURL(join(__dirname, "../cumulative/explorer.html")).href);
  const rows = await page.evaluate(() => JSON.parse(document.getElementById("aoc-data").textContent).entries);
  await settled(page);
  assert.equal(await page.inputValue("#series"),"retiming");
  assert.ok(await page.evaluate(()=>model.retimed&&model.rows.length>34));
  assert.equal(await page.locator(".mark").count(),await page.evaluate(()=>model.rows.length));
  assert.equal(new URL(page.url()).searchParams.get('series'),null);
  const originalCount=await page.locator('.mark').count();
  assert.equal(await page.inputValue('#density-weight'),'language');
  assert.equal(await page.isVisible('#density-legend'),false);
  await page.selectOption('#show-density','highlight');
  assert.ok(await page.isVisible('#density-legend'));
  assert.match(await page.innerText('#density-population'),/submissions · [\d,]+ languages · 12 days · equal language weights · smoothing .* log₂ doublings/);
  assert.equal(await page.locator('[data-layer="density"] rect').count(),48*36);
  assert.ok(await page.locator('[data-layer="density"] rect[fill="rgb(246,192,78)"]').count()>0);
  assert.equal(await page.locator('[data-layer="density"]').getAttribute('data-density-submissions'),String(originalCount));
  const equalDensity=await page.locator('[data-layer="density"]').innerHTML();
  await page.selectOption('#show-samples','off');
  await page.selectOption('#show-medians','off');
  assert.equal(await page.locator('[data-layer="density"]').innerHTML(),equalDensity);
  await page.selectOption('#density-weight','balanced');
  assert.equal(new URL(page.url()).searchParams.get('density-weight'),'balanced');
  assert.match(await page.innerText('#density-population'),/equal days, then equal language shares within each day/);
  const balanced=await page.locator('[data-layer="density"]').innerHTML();
  assert.notEqual(balanced,equalDensity);
  await page.reload();
  await settled(page);
  assert.equal(await page.inputValue('#density-weight'),'balanced');
  assert.equal(await page.locator('[data-layer="density"]').innerHTML(),balanced);
  assert.ok(await page.evaluate(()=>{
    const days=group(densityPoints(model.rows,'balanced'),'day');
    const total=points=>points.reduce((s,p)=>s+p.weight,0);
    return days.size===12&&[...days.values()].every(points=>{
      const langs=group(points,'language');
      return Math.abs(total(points)-1/days.size)<1e-12&&[...langs.values()].every(bucket=>
        Math.abs(total(bucket)-1/(days.size*langs.size))<1e-12);
    });
  }));
  await page.selectOption('#scatter-scale','percentile');
  assert.match(await page.innerText('#density-population'),/percentile points/);
  await page.selectOption('#scatter-scale','log');
  await page.selectOption('#show-samples','dim');
  await page.selectOption('#show-medians','highlight');
  await page.selectOption('#density-weight','submission');
  assert.match(await page.innerText('#density-population'),/equal submission weights/);
  assert.equal(new URL(page.url()).searchParams.get('density-weight'),'submission');
  assert.notEqual(await page.locator('[data-layer="density"]').innerHTML(),equalDensity);
  assert.notEqual(await page.locator('[data-layer="density"]').innerHTML(),balanced);
  await page.reload();
  await settled(page);
  assert.equal(await page.inputValue('#density-weight'),'submission');
  await page.selectOption('#density-weight','language');
  assert.equal(new URL(page.url()).searchParams.get('density-weight'),null);
  await page.selectOption('#show-density','off');
  assert.equal(await page.isVisible('#density-legend'),false);
  assert.equal(await page.locator('#paradigm-filter,#paradigm-tag').count(),0);
  assert.deepEqual(await page.locator('#color-mode option').evaluateAll(options=>options.map(o=>o.value)),['language','execution']);
  await page.selectOption('#color-mode','execution');
  await settled(page);
  assert.ok(await page.locator('#group-legend').isVisible());
  assert.equal(await page.evaluate(()=>col('Mech')),await page.evaluate(()=>languageGroups.execution.native.color));
  await page.click('[data-toggle-group="execution"][data-category="native"]',{modifiers:['Shift']});
  await settled(page);
  assert.ok(await page.evaluate(()=>model.rows.every(r=>languageGroup(r.lang,'execution')==='native')));
  await page.click('#reset-groups');
  await page.selectOption('#color-mode','language');
  if(!await page.locator('#execution-filter').evaluate(el=>el.open))await page.locator('#execution-filter summary').click();
  await page.click('[data-group-action="none"][data-dimension="execution"]');
  await page.check('[data-group="execution"][data-category="native"]');
  await settled(page);
  assert.ok(await page.evaluate(()=>model.rows.length>0&&model.rows.every(r=>rowLanguageGroup(r)==='native')));
  assert.equal(await page.evaluate(()=>col('Mech')),await page.evaluate(()=>palette.Mech));
  await page.click('#reset-groups');
  await page.click('[data-view="rankings"]');
  assert.equal(await page.locator('.ranking-card').count(),6);
  assert.ok(await page.locator('.ranking-mark').count()>30);
  await page.selectOption('#ranking-reference','Mech');
  assert.equal(await page.evaluate(()=>rankingRenderStats.get('launch').stats.rows.find(r=>r.lang==='Mech').distance),0);
  await page.selectOption('#ranking-reference','');
  await page.selectOption('#ranking-statistic','best');
  assert.equal(await page.isVisible('#subtitle'),false);
  assert.ok(await page.evaluate(()=>model.ranks.every(metric=>metric.entries.every(entry=>{
    const days=[...group(entry.rows,'day').values()];
    return entry.value===median(days.map(day=>Math.min(...day.map(r=>r[metric.field]))));
  }))));
  await page.selectOption('#ranking-statistic','median');
  assert.equal(await page.isVisible('#subtitle'),false);
  await page.click('[data-view="scatter"]');
  assert.ok(await page.isVisible('#subtitle'));
  await settled(page);
  assert.equal(await page.locator('.mark').count(),originalCount);

  await page.selectOption('#series','release');
  await settled(page);
  assert.equal(new URL(page.url()).searchParams.get('series'),'release');
  await page.reload();
  await settled(page);
  assert.equal(await page.inputValue("#series"),"release");
  assert.equal(await page.locator(".mark").count(),34);
  assert.equal(await page.inputValue("#dataset-input"),"original");
  assert.match(await page.innerText("#study-caption"),/2,048 runs per input across both orders/);
  assert.ok(await page.evaluate(()=>model.rows.every(r=>r.replay&&!r.rss&&!r.bytes&&!r.compileMs&&r.runs===2048)));
  assert.equal(await page.evaluate(()=>model.byKey.get('01/cmontella/mech').ms),2.404125);
  assert.equal(await page.evaluate(()=>model.byKey.get('05/cmontella/mech').loc),40);
  assert.match(await page.evaluate(()=>model.byKey.get('01/ednl/c').notes.join(' ')),/Failed the original example/);
  await page.click('#evidence');
  assert.match(await page.innerText('#details'),/345 \/ 352/);
  assert.equal(await page.locator('.orders tbody tr').count(),44);
  assert.equal(await page.locator('.orders .result-open').count(),1);
  assert.equal(await page.locator('.exceptions tbody tr').count(),7);
  await page.click('.orders summary:first-of-type');
  assert.match(await page.innerText('.orders tbody tr:first-child'),/Grouped/);
  await page.click('.followup summary');
  assert.equal(await page.locator('.reader tbody tr').count(),8);
  assert.match(await page.innerText('.followup'),/25\/32/);
  await page.click('#close');
  await page.selectOption('#dataset-input','changed');
  await page.selectOption('#timing','resident');
  assert.match(page.url(),/input=changed/);
  await page.click('#evidence');
  assert.equal(await page.locator('.orders .result-open').count(),1);
  assert.match(await page.locator('.orders tr:has(.result-open)').innerText(),/Day 7 · Go/);
  await page.click('#close');
  await page.click('#languages [data-inspect="Mech"]');
  await page.click('#details .item[data-key="07/cmontella/mech"]');
  assert.match(await page.innerText('#details'),/day-07\/short.mec/);
  assert.equal(await page.locator('.orders tbody tr').count(),4);
  await page.click('#close');
  const [releaseDownload]=await Promise.all([page.waitForEvent('download'),page.click('#export')]);
  const exported=require("node:fs").readFileSync(await releaseDownload.path(),"utf8").split("\r\n");
  assert.equal(exported.length,35);
  assert.ok(exported.slice(1).every(line=>line.includes('"release"')&&line.includes('"changed"')));
  await page.selectOption('#dataset-input','original');
  await page.selectOption('#timing','launch');
  await page.selectOption('#series','paired');
  await settled(page);
  assert.ok(await page.isHidden('#input-tool'));
  assert.equal(await page.inputValue("#series"),"paired");
  assert.equal(await page.locator(".mark").count(),33);
  assert.ok(await page.evaluate(()=>!model.byKey.has('01/ednl/c')));
  assert.match(await page.innerText("#study-caption"),/Restricted Mech compiler/);
  assert.ok(await page.evaluate(()=>model.rows.every(r=>r.replay&&r.replay.profile!=='retained-tuned'&&!r.rss&&!r.bytes)));
  await page.click('#evidence');
  assert.equal(await page.locator('#details .compare tbody tr').count(),34);
  assert.ok(await page.locator('#details .table-scroll').evaluateAll(els=>els.every(e=>e.scrollWidth<=e.clientWidth)));
  assert.match(await page.innerText('#details'),/Failed original example/);
  await page.click('#close');
  await page.selectOption('#timing','resident');
  await page.click('#languages [data-inspect="Mech"]');
  assert.equal(await page.locator('#details .item').count(),12);
  await page.click('#details .item[data-key="03/cmontella/mech"]');
  assert.match(await page.innerText('#details'),/424[.]12/);
  assert.match(await page.innerText('#details'),/SHA-256/);
  await page.click('#close');
  await page.selectOption('#timing','launch');
  await page.selectOption('#series','raw');
  assert.ok(await page.evaluate(()=>model.rows.every(r=>Math.abs(r.speed-r.ms/Math.min(...model.rows.filter(v=>v.day===r.day).map(v=>v.ms)))<1e-10)));
  await page.selectOption('#series','adjusted');
  const timed = rows.filter(r => r.ms);
  const points = timed.filter(r => r.loc);
  const languages = rs => new Set(rs.map(r => r.lang)).size;
  const view = name => page.click(`[data-view="${name}"]`);
  const aligned = async () => {
    const errors = await page.locator(".rank-head, .rank-row").evaluateAll(rows => {
      const mid = el => {
        const b = el.getBoundingClientRect();
        return (b.top + b.bottom) / 2;
      };
      return rows.filter(row => [...row.children].some(child => Math.abs(mid(row)-mid(child)) > 1.1)).length;
    });
    assert.equal(errors, 0, "Ranked marks and their language labels should be aligned");
  };
  await settled(page);
  assert.equal(await page.locator(".mark").count(), points.length);
  assert.equal(await page.locator(".median-dot").count(), languages(points));
  assert.match(await page.innerText("#build-id"), /^v[0-9a-f]{8}$/);
  // One author shared the season on the subreddit. The discussion and
  // the measured daily source must remain separate destinations.
  await page.click('#languages [data-inspect="Elle"]');
  assert.equal(await page.locator('#details .item').count(),12);
  await page.click('#details .item[data-key="12/acquitelol/elle"]');
  assert.match(await page.getByRole("link",{name:/Reddit post/}).getAttribute("href"),
    /^https:\/\/www\.reddit\.com\/r\/adventofcode\/comments\/1yj2hce\//);
  assert.match(await page.getByRole("link",{name:/Source/}).getAttribute("href"),
    /\/solutions\/day12\/solution\.le$/);
  await page.click("#close");
  const flagged = timed.filter(r => r.golf);
  await page.click("#golf-count");
  assert.equal(await page.locator("#details a.item").count(), flagged.length);
  assert.deepEqual((await page.locator("#details a.item").evaluateAll(links => links.map(a => a.href))).sort(),
    flagged.map(r => r.url).sort());
  await page.click("#close");
  await page.check("#exclude-golf");
  await settled(page);
  assert.equal(await page.locator(".mark").count(), points.filter(r => !r.golf).length);
  for(const [name,population] of [["speed",timed],["memory",timed],["loc",points],["histogram",rows.filter(r=>r.eligible)],["pie",rows.filter(r=>r.eligible)]]){
    await view(name);
    assert.equal(await page.innerText("#golf-count"), String(population.filter(r=>r.golf).length));
    assert.equal(await page.innerText("#summary b:first-child"), population.filter(r=>!r.golf).length.toLocaleString('en-US'));
  }
  await page.selectOption("#scope","eligible");
  assert.equal(await page.innerText("#golf-count"), String(rows.filter(r=>r.eligible&&r.golf).length));
  const [download]=await Promise.all([page.waitForEvent("download"), page.click("#export")]);
  const csv=require("node:fs").readFileSync(await download.path(),"utf8").split("\r\n");
  assert.deepEqual(csv.slice(1).map(line=>line.split('"')[1]).sort(), rows.filter(r=>r.eligible&&!r.golf).map(r=>r.key).sort());
  await page.click("#reset");
  assert.equal(await page.isChecked("#exclude-golf"),false);
  for (const metric of ["speed","memory","loc"]) {
    await view(metric);
    for (const aggregation of ["submission","day"]) {
      await page.selectOption("#aggregation",aggregation);
      const series=await page.locator(".rank-row").evaluateAll(items=>items.map(row=>({
        n:Number(row.children[1].textContent),
        dots:row.querySelectorAll("circle.observation").length,
        boxes:row.querySelectorAll("rect").length
      })));
      assert.ok(series.some(s=>s.n===2)&&series.some(s=>s.n>=5));
      for (const s of series) {
        assert.equal(s.dots,s.n<5?s.n:0);
        assert.equal(s.boxes,s.n<5?0:1);
      }
    }
  }
  await view("speed");
  await page.click("#mech-only");
  await page.click('[data-day="1"]',{modifiers:["Shift"]});
  for (let n=1;n<=5;n++) {
    if(n>1)await page.click('[data-day="'+n+'"]');
    assert.equal(await page.locator(".rank-row circle.observation").count(),n<5?n:0);
  }
  await page.click('[data-day="5"]');
  await page.uncheck("#outliers");
  assert.equal(await page.locator(".rank-row circle.observation").count(),4);
  await page.locator(".rank-row").hover();
  assert.doesNotMatch(await page.innerText("#tooltip"),/Q1|whisker|outlier/i);
  await page.locator(".rank-row").click();
  assert.ok(await page.locator("#language-overview").isVisible());
  assert.match(await page.innerText("#overview-heading"),/Mech/);
  await page.click("#overview-back");
  await page.click("#reset");
  await view("scatter");
  await settled(page);
  assert.equal(await page.locator(".mark").count(), points.length);
  const mech = page.locator('.median-dot[data-inspect="Mech"]');
  await mech.scrollIntoViewIfNeeded();
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  await mech.hover();
  assert.equal(await page.locator(".sigma").count(), 2);
  assert.equal(await page.locator('[data-layer="samples"] [data-series="Mech"]').getAttribute("opacity"), "1");
  assert.ok(Number(await page.locator('[data-layer="samples"] [data-series="Nim"]').getAttribute("opacity")) < .1);
  await mech.click();
  assert.ok(await page.locator("#overview-table tr").count() >= 12);
  assert.equal(new URL(page.url()).searchParams.get('language'),'Mech');
  await page.locator('#overview-table [data-overview-entry^="05/"]').click();
  assert.match(await page.innerText("#details"),/Launch to exit[\s\S]+Resident execution/);
  await page.click("#close");
  await page.click("#overview-back");
  await page.click("#full-season");
  const complete = new Set(timed.map(r => r.lang));
  for (const lang of complete) if (new Set(timed.filter(r => r.lang === lang).map(r => r.day)).size < 12) complete.delete(lang);
  assert.equal(await page.locator(".median-dot").count(), languages(points.filter(r => complete.has(r.lang))));
  await page.click('[data-day="1"]', {modifiers:["Shift"]});
  await page.click("#full-season");
  await page.fill("#min-value", "3");
  await page.press("#min-value", "Enter");
  const first = timed.filter(r => r.day === 1);
  const matches = first.filter(r => r.loc && first.filter(s => s.lang === r.lang).length >= 3);
  await settled(page);
  assert.equal(await page.locator(".mark").count(), matches.length);
  await page.click("#reset");
  const checkMinimum = async value => {
    for (const selector of ["#minimum", "#min-value"]) {
      assert.equal(await page.getAttribute(selector, "min"), "1");
      assert.equal(await page.getAttribute(selector, "max"), "50");
      assert.equal(await page.inputValue(selector), String(value));
    }
  };
  await checkMinimum(1);
  await page.press("#minimum", "End");
  await checkMinimum(50);
  const counts = new Map();
  for (const r of timed) counts.set(r.lang, (counts.get(r.lang) || 0) + 1);
  await settled(page);
  assert.equal(await page.locator(".mark").count(), points.filter(r => counts.get(r.lang) >= 50).length);
  await view("histogram");
  await page.selectOption("#scope", "eligible");
  await checkMinimum(50);
  for (const [input, expected] of [["51", 50], ["0", 1]]) {
    await page.fill("#min-value", input);
    await page.press("#min-value", "Enter");
    await checkMinimum(expected);
  }
  await page.press("#minimum", "ArrowRight");
  await checkMinimum(2);
  await page.click("#reset");
  await checkMinimum(1);
  await view("scatter");
  await page.selectOption("#show-medians", "off");
  await page.click("#mech-only");
  await settled(page);
  await page.locator(".mark").last().click();
  assert.ok(await page.locator("#overview-table a").count());
  assert.equal(await page.locator("#overview-table .selected-submission").count(),1);
  await page.click("#overview-back");
  await page.click("#reset");
  for (const [width, height] of [[1440, 950], [390, 844]]) {
    await page.setViewportSize({width, height});
    for (const name of ["speed","memory","binary","compile","loc","histogram"]) {
      if (name === "speed") {
        await page.locator('[data-view="speed"] svg.race-car').click();
        assert.equal(await page.getByRole("button", {name: "Speed", exact: true}).getAttribute("aria-pressed"), "true");
      } else await view(name);
      const values = name === "histogram" ? rows.filter(r => r.eligible) : name === "loc" ? points : name === "compile" ? timed.filter(r=>r.compileMs&&['native','JVM','.NET','RV64','JavaScript'].includes(r.compileTarget)) : name === "binary" ? timed.filter(r=>r.bytes&&r.compileTarget==='native') : timed;
      assert.equal(await page.locator(".rank-row").count(), languages(values));
      await numbered(page,'.rank-row');
      await aligned();
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await view("pie");
    const labels = await page.locator(".pie>svg").evaluate(svg => {
      const frame = svg.getBoundingClientRect();
      const labels = [...svg.querySelectorAll(".pie-label")];
      const boxes = labels.map(el => el.getBoundingClientRect());
      return {
        names: labels.map(el => [...el.children].map(t => t.textContent)),
        clipped: boxes.some(b => b.left < frame.left || b.right > frame.right ||
          b.top < frame.top || b.bottom > frame.bottom),
        overlap: boxes.some((a,i) => boxes.slice(i+1).some(b =>
          b.left < a.right && a.left < b.right && b.top < a.bottom && a.top < b.bottom))
      };
    });
    const legend = await page.locator(".slice-row").evaluateAll(rows => rows.map(el =>
      [el.classList.contains("other") ? "Other" : el.querySelector("b").textContent, el.querySelector("em").textContent]));
    assert.equal(legend.length, 11);
    await numbered(page,'.slice-row:not(.other)');
    assert.equal(await page.locator('.slice-row.other .row-number').textContent(),'');
    assert.deepEqual(labels.names, legend);
    assert.equal(labels.clipped, false);
    assert.equal(labels.overlap, false);
    const callout = page.locator('[data-slice]:not([data-slice="Other"]) .pie-label.callout').first();
    await callout.locator("text").first().click();
    assert.ok(await page.locator("#language-overview").isVisible());
    await page.click("#overview-back");
    await page.click('[data-slice="Other"] .pie-label text:first-child');
    assert.equal(await page.locator(".slice-row").count(), languages(rows.filter(r => r.eligible))-10);
    await numbered(page,'.slice-row',11);
    await page.click("[data-back]");
    if(width<=900)await page.click("#settings-toggle");
    await page.press("#top-n", "ArrowLeft");
    assert.equal(await page.locator(".slice-row").count(), 10);
    await page.press("#top-n", "ArrowRight");
  }
  const link = new URL(page.url());
  link.searchParams.set("view", "speed");
  await page.goto(link.href);
  assert.equal(await page.locator('[data-view="speed"]').getAttribute("aria-pressed"), "true");
  assert.ok(await page.locator(".rank-row circle.observation").count() > 0);
  assert.deepEqual(failures, []);
});

test("timing windows, all scatter projections, and URL round trips", async t => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined});
  t.after(() => browser.close());
  const page = await browser.newPage({viewport:{width:1340,height:880}});
  page.setDefaultTimeout(4500);
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  const link = pathToFileURL(join(__dirname,"../cumulative/explorer.html"));
  link.search="?x=speed&y=memory&timing=resident&series=adjusted";
  await page.goto(link.href);
  const timed = await page.evaluate(()=>JSON.parse(document.getElementById("aoc-data").textContent).entries.filter(r=>r.ms));
  const button = v=>page.locator('[data-view="'+v+'"]');
  const axes = ()=>Promise.all(["#axis-x","#axis-y"].map(id=>page.inputValue(id)));
  const coords = locator=>page.locator(locator).evaluateAll(els=>els.map(e=>[e.dataset.key||e.dataset.inspect,+e.dataset.ratioX,+e.dataset.ratioY]));
  // Check the execution context even for graphical entries without text LOC.
  await settled(page);
  const annotated = timed.filter(r=>r.runNote);
  assert.ok(annotated.length);
  for(const row of annotated){
    await page.click('#languages [data-inspect="'+row.lang+'"]');
    await page.click('#details .item[data-key="'+row.key+'"]');
    assert.ok((await page.innerText("#details")).includes(row.runNote));
    await page.click("#close");
  }
  assert.equal(await button("scatter").innerText(),"Scatter");
  assert.deepEqual(await axes(),["speed","memory"]);
  assert.equal(await page.inputValue("#timing"),"resident");
  for(const mode of ["launch","resident"]){
    const rows=timed.filter(r=>mode==="launch"||r.windows?.[mode]);
    const samples=rows.filter(r=>r.loc);
    await page.selectOption("#timing",mode);
    assert.equal(await page.locator("#coverage").isVisible(),mode!=="launch");
    await settled(page);
    assert.equal(await page.locator(".mark").count(),rows.length);
    const original=await coords(".mark"), medians=await coords(".median-dot");
    assert.ok(original.length&&medians.length);
    const best=new Map();
    for(const r of rows)if(mode!=="launch")best.set(r.day,Math.min(best.get(r.day)??Infinity,r.windows[mode].ms));
    const values=new Map(rows.map(r=>[r.key,[mode==="launch"?r.speed:r.windows[mode].ms/best.get(r.day),r.memory]]));
    for(const [k,x,y] of original)assert.deepEqual([x,y],values.get(k));
    await page.click("#swap");
    assert.deepEqual(await axes(),["memory","speed"]);
    const transpose=items=>items.map(([k,x,y])=>[k,y,x]);
    await settled(page);
    assert.deepEqual(await coords(".mark"),transpose(original));
    assert.deepEqual(await coords(".median-dot"),transpose(medians));
    await page.selectOption("#axis-x","loc");
    await settled(page);
    assert.equal(await page.locator(".mark").count(),samples.length);
    await page.selectOption("#axis-x","speed");
    assert.deepEqual(await axes(),["speed","loc"]);
    await settled(page);
    assert.equal(await page.locator(".mark").count(),samples.length);
    await page.selectOption("#axis-x","memory");
    assert.equal(await page.locator("#timing").isVisible(),false);
    await settled(page);
    assert.equal(await page.locator(".mark").count(),timed.filter(r=>r.loc).length);
    await page.click("#swap");
    assert.deepEqual(await axes(),["loc","memory"]);
    await page.selectOption("#axis-x","speed");
    assert.equal(await page.inputValue("#timing"),mode);
    await button("speed").click();
    assert.equal(await page.locator("#axis-tools").isVisible(),false);
    assert.equal(await page.inputValue("#timing"),mode);
    assert.equal(await page.innerText("#summary b:first-child"),rows.length.toLocaleString('en-US'));
    if(mode==="resident"){
      const [download]=await Promise.all([page.waitForEvent("download"),page.click("#export")]);
      const csv=require("node:fs").readFileSync(await download.path(),"utf8").split("\r\n");
      assert.equal(csv.length,rows.length+1);
      const byKey=new Map(rows.map(r=>[r.key,r]));
      const headers = csv[0].split(",");
      assert.ok(headers.every(name=>!name.startsWith("compute_")));
      for(const line of csv.slice(1)){
        const fields=line.slice(1,-1).split('","');
        const r=byKey.get(fields[0]);
        const field=name=>fields[headers.indexOf(name)];
        assert.equal(+field("ms"),r.windows.resident.ms);
        assert.equal(field("timing_window"),"resident");
        assert.equal(+field("timing_samples"),r.windows.resident.runs);
        assert.equal(field("resident_timer"),"waiting-reader-v1");
        assert.equal(field("resident_input"),r.windows.resident.transport||"pipe");
        assert.equal(field("binary_bytes"),String(r.bytes??""));
        assert.equal(field("binary_build"),r.build??"");
        assert.equal(field("compile_ms"),String(r.compileMs??""));
        assert.equal(field("compile_target"),r.compileTarget??"");
      }
    }
    await button("scatter").click();
    assert.deepEqual(await axes(),["speed","memory"]);
  }
  assert.deepEqual(await axes(),["speed","memory"]);
  await page.reload();
  assert.deepEqual(await page.locator("#timing option").evaluateAll(opts=>opts.map(o=>o.value)),["launch","resident"]);
  assert.equal(await page.inputValue("#timing"),"resident");
  await settled(page);
  await page.locator(".mark").first().dispatchEvent("click");
  await page.locator("#overview-table .selected-submission button").click();
  assert.match(await page.innerText("#details"),/Launch to exit[\s\S]+Resident execution/);
  assert.doesNotMatch(await page.innerText("#details"),/Computation only/);
  await page.click("#close");
  await page.click("#overview-back");
  for(const width of [768,390,320]){
    await page.setViewportSize({width,height:840});
    if(width===768)await page.click('#settings-toggle[aria-expanded=false]');
    assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    assert.ok(await page.locator("#swap").isVisible());
  }
  await page.setViewportSize({width:1340,height:880});
  await page.click("#reset");
  assert.equal(await page.inputValue("#timing"),"launch");
  assert.deepEqual(await axes(),["loc","speed"]);
  assert.deepEqual(errors,[]);
});

async function checkBuildRatios(page, field) {
  // Compute denominators from raw values, independently of the chart model.
  const entries=await page.evaluate(()=>JSON.parse(document.getElementById("aoc-data").textContent).entries);
  const targets=field==='bytes'?['native']:['native','JVM','.NET','RV64','JavaScript'];
  const raw=entries.filter(r=>r[field]>0&&targets.includes(r.compileTarget)),mins=new Map();
  for(const r of raw)mins.set(r.day,Math.min(mins.get(r.day)??Infinity,r[field]));
  const ratios=raw.filter(r=>r.lang==="Mech").map(r=>r[field]/mins.get(r.day)).sort((a,b)=>a-b);
  assert.equal(ratios.length,12);
  const mid=(ratios[5]+ratios[6])/2;
  assert.equal(await page.evaluate(()=>rankSummary.get("Mech").mid),mid);
  assert.match(await page.textContent(".rank-row.highlight > span:last-child"),/×$/);
  const ticks=await page.locator(".rank-head svg text").allTextContents();
  assert.equal(ticks[0],"1×");
  assert.ok(ticks.length>1&&ticks.every(t=>t.endsWith("×")));
  assert.match(await page.textContent("#caption"),/×/);
}

test("binary chart, source drawer and scatter with measured bytes only", async t => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  t.after(() => browser.close());
  const page = await browser.newPage({viewport:{width:1440,height:940}});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  const link = pathToFileURL(join(__dirname, "../cumulative/explorer.html"));
  link.search = "?view=binary&series=raw";
  await page.goto(link.href);
  const sizes = await page.evaluate(()=>JSON.parse(document.getElementById("aoc-data").textContent).entries.filter(r=>r.bytes&&r.compileTarget==='native'));
  assert.equal(await page.locator(".rank-row").count(),new Set(sizes.map(r=>r.lang)).size);
  await checkBuildRatios(page,"bytes");
  for(const format of ['JVM','.NET','all']){
    await page.selectOption("#compile-target",format);
    const result=await page.evaluate(()=>({count:model.rows.length,raw:entries.filter(r=>r.bytes&&(model.target==='all'||r.compileTarget===model.target)).length,
      ratios:model.rows.every(r=>r.binary===r.bytes/Math.min(...model.rows.filter(v=>v.day===r.day).map(v=>v.bytes)))}));
    assert.ok(result.count>0&&result.count===result.raw&&result.ratios,format);
  }
  await page.selectOption("#compile-target","default");
  assert.doesNotMatch(await page.innerHTML("#chart-wrap"), /NaN|Infinity/);
  await page.click(".rank-row.highlight");
  assert.equal(await page.locator("#overview-table tr").count(),12);
  await page.locator("#overview-table [data-overview-entry]").first().click();
  assert.ok(await page.getByText("Exact bytes").isVisible());
  link.search="?x=binary&y=memory&series=raw";
  await page.goto(link.href);
  assert.equal(await page.inputValue("#axis-x"),"binary");
  assert.equal(await page.evaluate(()=>model.rows.length),sizes.length);
  assert.equal(await page.evaluate(()=>Math.min(...model.rows.map(r=>r.x))),1);
  assert.deepEqual(errors,[]);
});

test("compile times and target filter work in distributions and Scatter", async t => {
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1340,height:940}});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  const link=pathToFileURL(join(__dirname,"../cumulative/explorer.html"));
  link.search="?view=compile&series=raw";
  await page.goto(link.href);
  assert.ok(await page.locator("#compile-target").isVisible());
  await checkBuildRatios(page,"compileMs");
  const menu=await page.locator('#compile-target option').evaluateAll(options=>options.map(o=>o.value));
  assert.ok(menu.includes('native')&&menu.includes('JVM')&&menu.includes('.NET'));
  for(const singleton of ['RV64','CPython','Julia image','MoarVM','Uiua assembly'])assert.ok(!menu.includes(singleton),singleton);
  await page.selectOption('#compile-target','all');
  assert.ok(await page.evaluate(()=>model.rows.some(r=>r.compileTarget==='RV64')&&model.rows.some(r=>r.compileTarget==='Julia image')));
  await page.selectOption("#compile-target","JVM");
  assert.ok(await page.evaluate(()=>model.rows.length>0&&model.rows.every(r=>r.compileTarget==="JVM")));
  await page.selectOption("#compile-target","native");
  await page.click(".rank-row.highlight");
  assert.equal(await page.locator("#overview-table tr").count(),12);
  await page.locator("#overview-table [data-overview-entry]").first().click();
  assert.ok(await page.getByText("Build / fastest").isVisible());
  link.search="?x=compile&y=binary&target=native&series=raw";
  await page.goto(link.href);
  assert.equal(await page.inputValue("#compile-target"),"native");
  assert.ok(await page.evaluate(()=>model.rows.length>0&&model.rows.every(r=>r.compileMs>0&&r.bytes>0)));
  assert.doesNotMatch(await page.innerHTML("#chart-wrap"),/NaN|Infinity/);
  await page.click("#reset");
  assert.equal(await page.inputValue("#compile-target"),"default");
  assert.deepEqual(errors,[]);
});

test("Code golf switches populations across views, deep links, days and CSV", async t => {
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1280,height:850}});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  const url=pathToFileURL(join(__dirname,"../cumulative/explorer.html"));
  await page.goto(url.href+"?golf=exclude&series=raw");
  assert.equal(await page.isChecked("#exclude-golf"),true);
  await page.getByRole("radio",{name:"Golfed only"}).check();
  assert.equal(new URL(page.url()).searchParams.get("golf"),"only");
  await page.reload();
  assert.equal(await page.isChecked("#only-golf"),true);
  const all=await page.evaluate(()=>JSON.parse(document.getElementById("aoc-data").textContent).entries);
  const flagged=all.filter(r=>r.eligible&&r.golf);
  const timed=flagged.filter(r=>r.ms);
  assert.ok(timed.length>0);
  for(const [view,group] of [
    ["scatter",timed.filter(r=>r.loc)],["memory",timed],["speed",timed],
    ["binary",timed.filter(r=>r.bytes&&r.compileTarget==='native')],["compile",timed.filter(r=>r.compileMs&&['native','JVM','.NET','RV64','JavaScript'].includes(r.compileTarget))],
    ["loc",timed.filter(r=>r.loc)],["histogram",flagged.filter(r=>r.eligible)],["pie",flagged.filter(r=>r.eligible)]
  ]){
    await page.click('[data-view="'+view+'"]');
    const keys=await page.evaluate(()=>model.rows.map(r=>r.key).sort());
    assert.deepEqual(keys,group.map(r=>r.key).sort(),view);
    assert.equal(await page.innerText("#summary b:last-child"),String(new Set(group.map(r=>r.day)).size));
    const subtitle=await page.innerText('#subtitle');
    if(['scatter','histogram','pie'].includes(view))assert.match(subtitle,/^Golfed only · /);
    else assert.equal(subtitle,'Golfed only');
    assert.equal(await page.innerText("#golf-count"),String(group.length),view);
    assert.doesNotMatch(await page.innerHTML("#chart-wrap"),/NaN|Infinity/);
  }
  await page.selectOption("#scope","eligible");
  const [download]=await Promise.all([page.waitForEvent("download"),page.click("#export")]);
  const csv=require("node:fs").readFileSync(await download.path(),"utf8").split("\r\n");
  assert.deepEqual(csv.slice(1).map(line=>line.split('"')[1]).sort(),flagged.map(r=>r.key).sort());
  await page.click('[data-day="1"]',{modifiers:["Shift"]});
  assert.deepEqual(await page.evaluate(()=>model.rows.map(r=>r.key).sort()),flagged.filter(r=>r.day===1).map(r=>r.key).sort());
  await page.click("#golf-count");
  assert.equal(await page.locator("#details a.item").count(),flagged.filter(r=>r.day===1).length);
  await page.click("#close");
  await page.click("#reset");
  assert.equal(await page.isChecked("#all-golf"),true);
  assert.equal(new URL(page.url()).searchParams.has("golf"),false);
  assert.deepEqual(errors,[]);
});

test("scatter motion follows submissions and medians through interruptions", async t => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined});
  t.after(()=>browser.close());
  const page = await browser.newPage({viewport:{width:1200,height:840},reducedMotion:"no-preference"});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("pageerror",e=>errors.push(e.message));
  await page.goto(pathToFileURL(join(__dirname,"../cumulative/explorer.html")).href+"?series=raw");
  const moved = await page.evaluate(async()=>{
    const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
    await frame();await frame();
    const change=()=>document.getElementById("swap").click();
    const chosen=motionSample(scatterState.entries);
    if(chosen.length>120||new Set(chosen).size!==chosen.length)throw Error('bad sample');
    const keys=[chosen.find(k=>k.endsWith('/cmontella/mech')),'median:Mech'];
    const pos=()=>keys.map(key=>{
      const {x,y}=scatterState.points.get(key);
      return [x,y];
    });
    const before=pos();
    change();const start=pos();
    if(document.querySelector("#chart .mark"))throw Error("sample preparation blocked the first frame");
    await frame();await frame();
    const middle=pos();
    const layer=document.querySelector('canvas.moving-samples');
    const context=layer.getContext('2d');
    const [x,y]=middle[0].map((n,i)=>(n-(i?layer.offsetTop:layer.offsetLeft))*devicePixelRatio);
    const painted=context.getImageData(x-1,y-1,3,3).data.some(n=>n>0);
    change();const resumed=pos();
    while(document.querySelector("#chart[data-moving]"))await frame();
    return {before,start,middle,resumed,end:pos(),painted,finished:!layer.isConnected};
  });
  assert.ok(moved.painted&&moved.finished);
  const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  for(const i of [0,1]){
    assert.ok(distance(moved.before[i],moved.start[i])<.5);
    assert.ok(distance(moved.start[i],moved.middle[i])>1);
    assert.ok(distance(moved.middle[i],moved.resumed[i])<.5);
    assert.ok(distance(moved.before[i],moved.end[i])<.5);
  }
  await page.selectOption("#timing","resident");
  await page.waitForSelector("#chart[data-moving]",{state:"detached"});
  assert.equal(await page.locator("#chart .mark[transform]").count(),0);
  const zoom=await page.evaluate(async()=>{
    const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
    const span=(domain,axis)=>domain[axis+'Max']-domain[axis+'Min'];
    const findZoomAxis=()=>{
      const focused=domainFor(model.rows,true,model.summaries);
      return ['x','y'].find(axis=>span(scatterState.domain,axis)>span(focused,axis)+1e-8);
    };
    let axis=findZoomAxis();
    if(!axis){
      // The hard bounds can make a median frame equal to the full field
      // when an extreme language has only one observation. Choose a field
      // with a genuine median zoom so that we still test axis interpolation.
      const candidate=model.summaries.find(s=>{
        const full=domainFor(s.points,false),focused=domainFor(s.points,true,[s]);
        return ['x','y'].some(axis=>span(full,axis)>span(focused,axis)+1e-8);
      });
      if(!candidate)throw Error('No language with a smaller median frame');
      state.langs=new Set([candidate.lang]);render();
      while(document.querySelector("#chart[data-moving]"))await frame();
      axis=findZoomAxis();
    }
    if(!axis)throw Error('Expected a narrower median frame');
    const snapshot=()=>Math.abs(scatterState.axes[axis].step);
    const before=snapshot(),total=scatterState.marks.length;
    const select=document.getElementById("chart-axes");
    select.value="means";select.dispatchEvent(new Event("change",{bubbles:true}));
    let middle=before;
    while(document.querySelector("#chart[data-moving]")){
      await frame();
      const value=snapshot();
      if(middle===before&&value!==before&&document.querySelector("#chart[data-moving]"))middle=value;
    }
    const end=snapshot();
    return {before,middle,end,total,restored:document.querySelectorAll("#chart .mark").length};
  });
  assert.ok(zoom.end>zoom.middle&&zoom.middle>zoom.before,JSON.stringify(zoom));
  assert.equal(zoom.total,zoom.restored);
  await page.emulateMedia({reducedMotion:"reduce"});
  assert.equal(await page.evaluate(()=>{
    document.getElementById("swap").click();
    return !!document.querySelector("#chart[data-moving], #chart .mark[transform], #chart .median-dot[transform]");
  }),false);
  assert.deepEqual(errors,[]);
});

test("minimum, language list and n agree across measures and distributions", async t=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:930}});
  await page.goto(pathToFileURL(join(__dirname,"../cumulative/explorer.html")).href+'?view=speed&timing=resident');
  await page.fill('#min-value','6');
  await page.press('#min-value','Enter');
  for(const view of ['speed','memory','loc','compile','binary']){
    await page.click('[data-view="'+view+'"]');
    for(const mode of ['day','submission']){
      await page.selectOption('#aggregation',mode);
      const {actual,expected,rail}=await page.evaluate(mode=>{
        const observed=new Map();
        for(const r of model.selectedDays){
          if(!observed.has(r.lang))observed.set(r.lang,new Set());
          observed.get(r.lang).add(mode==='day'?r.day:r.key);
        }
        const expected=[...observed].map(([lang,s])=>[lang,s.size]).filter(([,n])=>n>=6).sort();
        const actual=[...document.querySelectorAll('.rank-row')].map(el=>[el.dataset.inspect,+el.children[1].textContent]).sort();
        const rail=[...document.querySelectorAll('[data-rail]')].map(el=>[el.dataset.rail,+el.querySelector('.count').textContent]).sort();
        return {actual,expected,rail};
      },mode);
      assert.ok(expected.length);
      assert.deepEqual(actual,expected,view+' '+mode);
      assert.deepEqual(rail,expected,view+' '+mode);
    }
  }
});

test("available measurements drive thresholds, including both scatter axes and optional outputs", async t=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:930}});
  const url=pathToFileURL(join(__dirname,"../cumulative/explorer.html")).href;
  await page.goto(url+'?x=compile&y=speed&timing=resident&target=all&series=raw');
  await page.fill('#min-value','6');
  await page.press('#min-value','Enter');
  const counts=await page.evaluate(()=>{
    const data=JSON.parse(document.getElementById('aoc-data').textContent).entries;
    const eligible=data.filter(r=>r.ms&&r.compileMs&&r.windows?.resident);
    const byLang=new Map();
    for(const r of eligible)byLang.set(r.lang,(byLang.get(r.lang)||0)+1);
    const expected=[...byLang].filter(([,n])=>n>=6).sort();
    const actual=[...document.querySelectorAll('[data-rail]')].map(el=>[el.dataset.rail,+el.querySelector('.count').textContent]).sort();
    return {expected,actual};
  });
  assert.ok(counts.expected.length);
  assert.deepEqual(counts.actual,counts.expected);
  for(const name of ['JavaScript']){
    await page.click('[data-view="compile"]');
    await page.selectOption('#compile-target',name);
    await page.click('[data-view="binary"]');
    assert.equal(await page.inputValue('#compile-target'),'default');
    assert.ok(await page.locator('.rank-row').count());
  }
});


test("fastest per language/day comparison works across timing windows and metric views", async t => {
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:950}});
  const failures=[];page.on('pageerror',e=>failures.push(e.message));
  await page.goto(pathToFileURL(join(__dirname,"../cumulative/explorer.html")).href);
  await settled(page);
  const coverage=await page.innerText('#coverage');
  const full=await page.evaluate(()=>model.rows.length);
  await page.selectOption('#comparison','fastest');
  await settled(page);
  assert.equal(new URL(page.url()).searchParams.get('comparison'),'fastest');
  assert.equal(await page.innerText('#coverage'),coverage);
  assert.equal(await page.inputValue('#minimum'),'1');
  assert.equal(await page.locator('#minimum').getAttribute('max'),'12');
  async function winners(window){
    return await page.evaluate(window=>{
      const data=JSON.parse(document.getElementById('aoc-data').textContent).retiming;
      const measured=data.filter(r=>r.eligible&&(window==='launch'?r.ms>0:r.windows?.resident?.ms>0));
      const expected=new Map();
      for(const item of measured){
        const key=item.lang+'/'+item.day;
        const value=window==='launch'?item.ms:item.windows.resident.ms;
        const old=expected.get(key);
        if(!old||value<old.value||(value===old.value&&item.key<old.key))expected.set(key,{key:item.key,value});
      }
      const keys=model.rows.map(r=>r.key);
      return {keys,expected:[...expected.values()].map(r=>r.key),valid:model.rows.every(r=>expected.get(baseLanguage(r.lang)+'/'+r.day)?.key===r.key),counts:[...model.all.values()].map(v=>v.length),unique:new Set(model.rows.map(r=>baseLanguage(r.lang)+'/'+r.day)).size};
    },window);
  }
  const launch=await winners('launch');
  assert.ok(launch.valid&&launch.keys.length<full);
  assert.equal(launch.unique,launch.keys.length);
  assert.ok(launch.counts.every(n=>n<=12));
  await page.selectOption('#timing','resident');
  await settled(page);
  const resident=await winners('resident');
  assert.ok(resident.valid&&resident.counts.every(n=>n<=12));
  assert.equal(resident.unique,resident.keys.length);
  await page.locator('#tabs [data-view="memory"]').click();
  assert.ok(await page.locator('#timing').isVisible());
  assert.equal(await page.inputValue('#timing'),'resident');
  assert.ok((await winners('resident')).valid);
  assert.equal(await page.locator('#aggregation').isVisible(),false);
  await page.locator('#tabs [data-view="speed"]').click();
  assert.ok((await winners('resident')).valid);
  assert.ok(await page.locator('.rank-row').evaluateAll(els=>els.every(el=>+el.children[1].textContent<=12)));
  await page.locator('#tabs [data-view="histogram"]').click();
  const histogramTotal=await page.evaluate(()=>model.rows.length);
  assert.equal(await page.locator('#comparison').isVisible(),false);
  assert.equal(await page.evaluate(()=>model.fastest),false);
  assert.ok(histogramTotal>resident.keys.length);
  await page.locator('#tabs [data-view="scatter"]').click();
  await settled(page);
  await page.reload();
  await settled(page);
  assert.equal(await page.inputValue('#comparison'),'fastest');
  assert.equal(await page.inputValue('#timing'),'resident');
  assert.ok((await winners('resident')).valid);
  assert.deepEqual(failures,[]);
});

test("percentile scale and shareable language overview", async t=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1340,height:880}});
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(pathToFileURL(join(__dirname,"../cumulative/explorer.html")).href);
  await settled(page);
  const ratios=()=>page.locator("#chart .mark").evaluateAll(els=>els.map(e=>[e.dataset.key,e.dataset.ratioX,e.dataset.ratioY]).sort());
  const original=await ratios();
  await page.selectOption("#scatter-scale","percentile");
  await settled(page);
  assert.deepEqual(await ratios(),original);
  assert.match(await page.locator("#chart").getAttribute("aria-label"),/percentile/);
  await page.click('#languages [data-language-overview="Mech"]');
  assert.equal(await page.locator("#overview-table tr").count(),12);
  assert.equal(await page.locator("#overview-chart .overview-point").count(),12);
  const overviewStats=await page.evaluate(()=>{
    const values=overviewRows.map(r=>r.ms).filter(v=>v>0);
    const mean=values.reduce((a,b)=>a+b,0)/values.length;
    const expectedDeviation=Math.sqrt(values.reduce((a,b)=>a+(b-mean)**2,0)/(values.length-1));
    return {text:overviewStat('ms',time,'0 ms'),expectedDeviation,
      actual:overviewStatistics(observations(overviewRows,'ms')),empty:overviewStatistics([]),
      singleton:overviewStatistics([2]),constant:overviewStatistics([2,2]),example:overviewStatistics([2,4,6])};
  });
  assert.equal(overviewStats.actual.sd,overviewStats.expectedDeviation);
  assert.deepEqual(overviewStats.empty,{median:null,sd:null});
  assert.deepEqual(overviewStats.singleton,{median:2,sd:null});
  assert.deepEqual(overviewStats.constant,{median:2,sd:0});
  assert.deepEqual(overviewStats.example,{median:4,sd:2});
  assert.match(await page.innerText('#overview-summary'),/Median ± sample standard deviation/);
  assert.ok((await page.innerText('#overview-summary')).includes(overviewStats.text));
  assert.equal(new URL(page.url()).searchParams.get("language"),"Mech");
  await page.reload();
  assert.ok(await page.locator("#language-overview").isVisible());
  await page.selectOption("#overview-scale","log");
  await page.locator("#overview-chart .overview-point").first().dispatchEvent("click");
  assert.match(await page.innerText("#details"),/Launch to exit[\s\S]+Resident execution/);
  await page.click("#close");
  await page.click("#overview-back");
  assert.ok(await page.locator("#explorer-home").isVisible());
  assert.equal(await page.inputValue("#scatter-scale"),"percentile");
  assert.deepEqual(errors,[]);
});

test("scatter camera supports trackpad pinch, mouse drag, touch pinch and reset", async t => {
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:950}});
  const failures=[];page.on('pageerror',e=>failures.push(e.message));
  await page.goto(pathToFileURL(join(__dirname,"../cumulative/explorer.html")).href);
  await settled(page);
  const originalCount=await page.locator('.mark').count();
  const originalDomain=await page.evaluate(()=>scatterState.domain);
  const limits=await page.evaluate(()=>scatterState.limits);
  assert.deepEqual(originalDomain,limits);
  assert.equal(limits.xMin,0);assert.equal(limits.yMin,0);
  const maxima=await page.evaluate(()=>[Math.max(...model.rows.map(r=>Math.log2(r.x))),Math.max(...model.rows.map(r=>Math.log2(r.y)))]);
  assert.deepEqual([limits.xMax,limits.yMax],maxima);
  const span=d=>d.xMax-d.xMin;
  const plot=await page.locator('#chart').boundingBox();
  const cx=plot.x+plot.width*.54,cy=plot.y+plot.height*.45;
  await page.mouse.move(cx,cy);
  await page.keyboard.down('Control');
  await page.mouse.wheel(0,-140);
  await page.keyboard.up('Control');
  await page.waitForFunction(()=>scatterViewport!==null&&!scatterState.gesturing);
  const zoomed=await page.evaluate(()=>scatterState.domain);
  assert.ok(span(zoomed)<span(originalDomain));
  await page.mouse.move(cx,cy);
  await page.mouse.down();
  await page.mouse.move(cx+55,cy+25,{steps:4});
  await page.mouse.up();
  await page.waitForFunction(()=>!scatterState.gesturing);
  const panned=await page.evaluate(()=>scatterState.domain);
  assert.notEqual(panned.xMin,zoomed.xMin);
  assert.ok(Math.abs(span(panned)-span(zoomed))<1e-7);
  assert.equal(await page.locator('.mark').count(),originalCount);
  await page.selectOption('#color-mode','execution');
  await settled(page);
  assert.deepEqual(await page.evaluate(()=>scatterState.domain),panned);
  await page.selectOption('#color-mode','language');
  await settled(page);
  await page.mouse.move(cx,cy);
  await page.mouse.wheel(-100000,100000);
  await page.waitForFunction(()=>scatterState.domain.xMin===0&&scatterState.domain.yMin===0&&!scatterState.gesturing);
  await page.mouse.wheel(100000,-100000);
  await page.waitForFunction(()=>scatterState.domain.xMax===scatterState.limits.xMax&&scatterState.domain.yMax===scatterState.limits.yMax&&!scatterState.gesturing);
  await page.click('#zoom-reset');
  assert.deepEqual(await page.evaluate(()=>scatterState.domain),originalDomain);
  await page.click('#zoom-in');
  assert.ok(span(await page.evaluate(()=>scatterState.domain))<span(originalDomain));
  await page.click('#zoom-reset');


  const cdp=await page.context().newCDPSession(page);
  await cdp.send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:2});
  const points=distance=>[{x:cx-distance,y:cy,id:1},{x:cx+distance,y:cy,id:2}];
  await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:points(30)});
  await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:points(70)});
  await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  await page.waitForFunction(()=>scatterViewport!==null&&!scatterState.gesturing);
  assert.ok(span(await page.evaluate(()=>scatterState.domain))<span(originalDomain));
  await cdp.send('Emulation.setTouchEmulationEnabled',{enabled:false});
  await page.click('#zoom-reset');
  await page.selectOption('#scatter-scale','percentile');
  await settled(page);
  const percentile=await page.evaluate(()=>scatterState.domain);
  assert.deepEqual(percentile,{xMin:0,xMax:100,yMin:0,yMax:100});
  await page.click('#zoom-in');
  assert.ok(span(await page.evaluate(()=>scatterState.domain))<span(percentile));
  assert.doesNotMatch(await page.innerHTML('#chart-wrap'),/NaN|Infinity/);
  await page.click('#zoom-reset');
  assert.deepEqual(await page.evaluate(()=>scatterState.domain),percentile);
  assert.deepEqual(failures,[]);
});

test("chart sharing restores selected state and renders a real cross-origin iframe", async t => {
  const http=require('node:http'),fs=require('node:fs');
  const html=fs.readFileSync(join(__dirname,"../cumulative/explorer.html"));
  const server=http.createServer((req,res)=>{res.setHeader('Content-Type','text/html; charset=utf-8');res.end(html)});
  const parent=http.createServer((req,res)=>{res.setHeader('Content-Type','text/html; charset=utf-8');res.end('<!doctype html><title>External chart embed</title>')});
  for(const s of [server,parent]){
    await new Promise(resolve=>s.listen(0,'127.0.0.1',resolve));t.after(()=>s.close());
  }
  const base='http://127.0.0.1:'+server.address().port+'/';
  const external='http://127.0.0.1:'+parent.address().port+'/';
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:950}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base);
  await settled(page);
  const initial=await page.evaluate(()=>scatterState.domain);
  await page.click('#no-lang');await settled(page);
  assert.deepEqual(await page.evaluate(()=>scatterState.domain),initial);
  assert.ok(await page.locator('#chart [data-axis="x"]').count()>0);
  assert.ok(await page.locator('#empty').isVisible());
  await page.click('#all-lang');await settled(page);
  await page.click('#no-days');await settled(page);
  assert.deepEqual(await page.evaluate(()=>scatterState.domain),initial);
  await page.click('#all-days');await settled(page);
  await page.click('[data-day="1"]',{modifiers:['Shift']});
  await page.click('[data-day="2"]');
  await page.click('#mech-only');
  await page.check('[data-runtime-parent="Python"]');
  await page.selectOption('#axis-x','memory');
  await page.selectOption('#timing','resident');
  await page.selectOption('#color-mode','execution');
  await page.selectOption('#show-samples','highlight');
  await page.uncheck('#labels');
  await settled(page);
  await page.click('#zoom-in');
  const current=await page.evaluate(()=>({keys:model.rows.map(r=>r.key).sort(),domain:scatterState.domain}));
  assert.ok(current.keys.length>2);
  await page.click('#share-chart');
  const url=await page.inputValue('#chart-link'),iframe=await page.inputValue('#chart-iframe');
  const shared=new URL(url);
  assert.equal(shared.searchParams.get('embed'),'1');
  assert.equal(shared.searchParams.get('x'),'memory');
  assert.equal(shared.searchParams.get('timing'),'resident');
  assert.equal(shared.searchParams.get('days'),'1,2');
  assert.deepEqual(new Set(shared.searchParams.get('languages').split(',')),new Set(['Mech','Python','Python · CPython','Python · PyPy']));
  assert.equal(shared.searchParams.get('color'),'execution');
  assert.equal(shared.searchParams.get('labels'),'0');
  assert.equal(shared.searchParams.get('points'),'highlight');
  assert.ok(shared.searchParams.has('zoom'));
  assert.equal(await page.evaluate(html=>new DOMParser().parseFromString(html,'text/html').querySelector('iframe').src,iframe),url);
  await page.click('#close');
  const embedded=await browser.newPage({viewport:{width:1000,height:700}});
  embedded.on('pageerror',e=>errors.push(e.message));
  await embedded.goto(url);
  await settled(embedded);
  assert.equal(await embedded.locator('body').evaluate(b=>b.classList.contains('chart-only')),true);
  for(const selector of ['#filters','#tabs','.index','header','#measure-tools'])assert.equal(await embedded.locator(selector).isVisible(),false);
  assert.ok(await embedded.locator('#chart').isVisible());
  assert.ok(await embedded.locator('#group-legend').isVisible());
  const restored=await embedded.evaluate(()=>({keys:model.rows.map(r=>r.key).sort(),domain:scatterState.domain}));
  assert.deepEqual(restored.keys,current.keys);
  for(const k of Object.keys(current.domain))assert.ok(Math.abs(restored.domain[k]-current.domain[k])<1e-8);
  assert.equal(new URL(await embedded.locator('#chart-open-explorer').getAttribute('href')).searchParams.has('embed'),false);
  await embedded.goto(external);await embedded.setContent(iframe);
  const frame=embedded.frameLocator('iframe');
  await frame.locator('#chart').waitFor({state:'visible'});
  await frame.locator('#chart .mark').nth(current.keys.length-1).waitFor({state:'attached'});
  assert.equal(await frame.locator('#filters').isVisible(),false);
  assert.equal(await frame.locator('#chart .mark').count(),current.keys.length);
  // Every main chart type can be loaded on its own.
  for(const view of ['speed','memory','compile','binary','loc','histogram','pie','rankings']){
    await embedded.goto(base+'?embed=1&view='+view);
    assert.ok(await embedded.locator('#chart-wrap').isVisible(),view);
    assert.equal(await embedded.locator('.index').isVisible(),false,view);
    const selector=view==='pie'?'.slice-row':view==='rankings'?'.ranking-card':'.rank-row';
    assert.ok(await embedded.locator(selector).count()>0,view);
  }
  await page.click('#languages [data-language-overview="Mech"]');
  await page.click('#overview-share-chart');
  const overviewUrl=await page.inputValue('#chart-link');
  assert.equal(new URL(overviewUrl).searchParams.get('language'),'Mech');
  await embedded.goto(overviewUrl);
  assert.ok(await embedded.locator('#overview-chart .overview-point').count()>0);
  assert.equal(await embedded.locator('#overview-submissions-panel').isVisible(),false);
  assert.ok(await embedded.locator('#overview-open-explorer').isVisible());
  assert.deepEqual(errors,[]);
});


test("strategy medians, ellipses and verified runtime variants",async t=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1440,height:950}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(join(__dirname,'../cumulative/explorer.html')).href);await settled(page);
  const original=await page.evaluate(()=>model.rows.map(r=>r.key).sort());
  const family=page.locator('[data-runtime-group="Clojure"]');
  assert.equal(await family.locator('.runtime-parent .language-name').innerText(),'Clojure');
  assert.deepEqual((await family.locator('.runtime-child .language-name').allTextContents()).map(s=>s.trim()).sort(),['Babashka','JVM']);
  await family.locator('[data-runtime-disclosure]').click();
  assert.equal(await family.locator('.runtime-children').isVisible(),false);
  await family.locator('[data-runtime-disclosure]').click();
  assert.equal(await family.locator('.runtime-children').isVisible(),true);
  await page.selectOption('#color-mode','execution');await settled(page);
  assert.deepEqual(await page.evaluate(()=>model.rows.map(r=>r.key).sort()),original);
  assert.ok(await page.locator('[data-lang="Python · CPython"]').count());
  assert.ok(await page.locator('[data-lang="Python · PyPy"]').count());
  assert.ok(await page.locator('[data-runtime-group="Assembly"] [data-lang="Assembly · libriscv RV64"]').count());
  assert.equal(await page.evaluate(()=>languageGroup('Assembly · libriscv RV64','execution')),'vm');
  assert.equal(await page.evaluate(()=>languageGroup('Assembly · Native binary','execution')),'native');
  const clojure=page.locator('[data-runtime-group="Clojure"]');
  assert.equal(await clojure.locator('.runtime-parent .language-name').innerText(),'Clojure');
  assert.deepEqual((await clojure.locator('.runtime-child .language-name').allTextContents()).map(s=>s.trim()).sort(),['Babashka','JVM']);
  await clojure.locator('[data-runtime-parent]').uncheck();await settled(page);
  assert.equal(await page.evaluate(()=>model.rows.filter(r=>baseLanguage(r.lang)==='Clojure').length),0);
  await clojure.locator('[data-lang="Clojure · JVM"]').check();await settled(page);
  assert.equal(await clojure.locator('[data-runtime-parent]').evaluate(el=>el.indeterminate),true);
  assert.ok(await page.evaluate(()=>model.rows.some(r=>r.lang==='Clojure · JVM')));
  assert.equal(await page.evaluate(()=>model.rows.some(r=>r.lang==='Clojure · Babashka')),false);
  await clojure.locator('[data-runtime-parent]').check();await settled(page);
  assert.deepEqual(await page.evaluate(()=>model.rows.map(r=>r.key).sort()),original);
  assert.ok(await page.locator('#chart .strategy-median').count()>=3);
  assert.ok(await page.locator('#strategy-controls').isVisible());
  await page.selectOption('#show-medians','dim');await settled(page);
  assert.ok(+await page.locator('.strategy-median[data-strategy="native"]').evaluate(el=>el.parentElement.getAttribute('opacity'))<1);
  await page.selectOption('#show-medians','highlight');await settled(page);
  assert.equal(await page.locator('#chart [data-strategy-ellipse]').count(),0);
  const nativeMarker=page.locator('#chart .strategy-median[data-strategy="native"] circle').last();
  await nativeMarker.scrollIntoViewIfNeeded();await settled(page);
  await nativeMarker.hover();
  await page.waitForSelector('#chart [data-strategy-ellipse="native"][data-sigma="2"]');
  assert.equal(await page.locator('#chart [data-strategy-ellipse="native"]').count(),2);
  await page.locator('#plot-title').hover();
  assert.equal(await page.locator('#chart [data-strategy-ellipse]').count(),0);
  await page.locator('#strategy-list [data-strategy="native"]').hover();
  assert.ok(await page.locator('#chart [data-strategy-ellipse="native"][data-sigma="1"]').count());
  assert.ok(await page.locator('#chart [data-strategy-ellipse="native"][data-sigma="2"]').count());
  assert.equal(await page.locator('#chart [data-strategy-ellipse="vm"]').count(),0);
  assert.match(await page.innerText('#readout'),/AOT.*median of runtime medians/);
  await page.locator('#plot-title').hover();
  assert.equal(await page.locator('#chart [data-strategy-ellipse]').count(),0);
  await page.click('[data-strategy-pin="native"]');await settled(page);
  await page.locator('#plot-title').hover();
  assert.equal(await page.locator('#chart [data-strategy-ellipse="native"]').count(),2);
  await page.uncheck('[data-strategy-visible="native"]');await settled(page);
  assert.equal(await page.locator('#chart .strategy-median[data-strategy="native"]').count(),0);
  assert.equal(await page.locator('#chart [data-strategy-ellipse="native"]').count(),0);
  assert.deepEqual(await page.evaluate(()=>model.rows.map(r=>r.key).sort()),original);
  await page.reload();await settled(page);
  assert.equal(await page.locator('#chart .strategy-median[data-strategy="native"]').count(),0);
  await page.check('[data-strategy-visible="native"]');await settled(page);
  assert.equal(await page.locator('#chart .strategy-median[data-strategy="native"]').count(),1);
  assert.equal(await page.locator('#chart [data-strategy-ellipse="native"]').count(),2);
  const ordinary=await page.locator('#chart-wrap').boundingBox();
  await page.click('#enlarge');await settled(page);
  assert.ok(await page.getByRole('button',{name:'Exit fullscreen'}).isVisible());
  assert.equal(await page.locator('#filters').isVisible(),false);
  assert.equal(await page.locator('header').isVisible(),false);
  assert.equal(await page.locator('#tabs').isVisible(),false);
  assert.equal(await page.locator('.index').isVisible(),false);
  assert.equal(await page.locator('#measure-tools').isVisible(),false);
  assert.equal(await page.locator('#scatter-scale').isVisible(),false);
  const full=await page.locator('#chart-wrap').boundingBox();
  assert.ok(full.width>ordinary.width&&full.height>ordinary.height);
  await page.click('#fullscreen-controls');await settled(page);
  assert.equal(await page.getAttribute('#fullscreen-controls','aria-expanded'),'true');
  for(const id of ['axis-x','axis-y','show-samples','show-medians','show-density','scatter-scale','color-mode','enlarge']){
    assert.ok(await page.locator('#'+id).isVisible(),id);
  }
  for(const selector of ['#filters','#strategy-controls','#tabs','#study-note','#series','#comparison','#caption','.index']){
    assert.equal(await page.locator(selector).isVisible(),false,selector);
  }
  assert.ok(await page.locator('#filters').evaluate(el=>el.inert));
  assert.equal((await page.locator('#chart-wrap').boundingBox()).width,full.width);
  await page.selectOption('#show-samples','off');await settled(page);
  await page.click('#fullscreen-controls');await settled(page);
  assert.equal(await page.locator('#chart-settings').isVisible(),false);
  assert.equal(await page.locator('#filters').isVisible(),false);
  assert.equal(await page.inputValue('#show-samples'),'off');
  await page.keyboard.press('Escape');await settled(page);
  assert.ok(await page.getByRole('button',{name:'Fullscreen chart'}).isVisible());
  assert.ok(await page.locator('#filters').isVisible());
  assert.ok(await page.locator('#measure-tools').isVisible());
  assert.equal(await page.inputValue('#show-samples'),'off');
  await page.selectOption('#show-samples','dim');await settled(page);
  const points=await page.evaluate(()=>model.rows.filter(r=>r.lang==='Python · PyPy').length);assert.ok(points>0);
  await page.click('[data-language-overview="Python · PyPy"]');
  assert.ok(await page.locator('#overview-table tr').count()>0);
  assert.ok(await page.evaluate(()=>overviewRows.every(r=>r.lang==='Python'&&r.runtime==='PyPy')));
  await page.click('#overview-back');
  await page.click('[data-runtime-group="Clojure"] .runtime-parent [data-language-overview="Clojure"]');
  assert.ok(await page.evaluate(()=>new Set(overviewRows.map(r=>r.runtime)).size===2));
  assert.match(await page.innerText('#overview-classification'),/Babashka \(Interpreted\)/);
  assert.match(await page.innerText('#overview-classification'),/JVM \(JIT \/ VM\)/);
  assert.deepEqual(errors,[]);
});

test('submission tables sort raw values, retain sticky headings and separate source links',async t=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  t.after(()=>browser.close());
  const page=await browser.newPage({viewport:{width:1240,height:720}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(5000);
  await page.goto(pathToFileURL(join(__dirname,'../cumulative/explorer.html')).href);await settled(page);
  const sql=page.locator('[data-runtime-group="SQL"]');
  assert.deepEqual((await sql.locator('.runtime-child .language-name').allTextContents()).map(s=>s.trim()).sort(),['DuckDB','SQLite']);
  assert.deepEqual(await page.evaluate(()=>retimeSurvey.filter(r=>r.lang==='SQL'&&r.runs)
    .map(r=>r.runtime+'/'+r.strategy).reduce((counts,v)=>{counts[v]=(counts[v]||0)+1;return counts},{})),
    {'DuckDB/interpreted':22,'SQLite/vm':5});
  for(const [id,body,metric] of [['table-head','table-body','ms'],['overview-head','overview-table','residentMs']]){
    const overview=id==='overview-head';
    if(overview)await page.evaluate(()=>openLanguageOverview('Python'));
    const head=page.locator('#'+id),rows=page.locator('#'+body+' tr');
    const button=head.locator('[data-order="'+metric+'"]');
    assert.equal(await head.locator('th').count(),await rows.first().locator('td').count());
    assert.equal(await head.locator('th:not(.row-number) button').count(),await rows.first().locator('td:not(.row-number)').count());
    if(!overview){
      const firstPageSize=await rows.count();
      await page.click('#next');
      await numbered(page,'#table-body',firstPageSize+1);
      await page.click('#prev');
    }
    for(const [column,kind] of [['url','post'],['source','code']]){
      assert.equal(await head.locator('[data-order="'+column+'"]').count(),1);
      const link=page.locator('#'+body+' a[aria-label^="Open '+kind+' "]').first();
      assert.equal(await link.getAttribute('target'),'_blank');
      assert.match(await link.getAttribute('href'),/^https?:\/\//);
      assert.equal(await link.locator('svg').count(),1);
      assert.equal(await link.innerText(),'');
    }
    await button.click();
    for(const dir of ['ascending','descending']){
      assert.equal(await head.locator('th[aria-sort]').getAttribute('aria-sort'),dir);
      await numbered(page,'#'+body);
      assert.ok(await page.evaluate(({overview,metric,dir,body})=>{
        const rows=overview?overviewMatches():filtered();
        const values=rows.map(r=>r[metric]).filter(v=>v>0);
        const actual=Array.from(document.querySelectorAll('#'+body+' tr'),tr=>tr.querySelector(overview?'[data-overview-entry]':'[data-key]').getAttribute(overview?'data-overview-entry':'data-key'));
        return values.length>1&&values.every((v,i)=>i===0||(dir==='ascending'?values[i-1]<=v:values[i-1]>=v))&&
          actual.every((key,i)=>key===rows[i].key);
      },{overview,metric,dir,body}));
      if(dir==='ascending')await button.press('Enter');
    }
    const sticky=await head.evaluate(head=>{
      const scroller=head.closest('.table-scroll');
      scroller.scrollTop=230;
      return scroller.scrollTop>0&&Math.abs(head.querySelector('th').getBoundingClientRect().top-scroller.getBoundingClientRect().top)<2;
    });
    assert.ok(sticky);
    await head.locator('[data-order="author"]').click();
    assert.equal(await head.evaluate(h=>h.closest('.table-scroll').scrollTop),0);
  }
  assert.deepEqual(await page.evaluate(()=>[true,false].map(asc=>sortSubmissions(
    [{ms:1.2},{ms:null},{ms:0.9}],{order:'ms',asc}).map(r=>r.ms))),[[0.9,1.2,null],[1.2,0.9,null]]);
  assert.deepEqual(errors,[]);
});
