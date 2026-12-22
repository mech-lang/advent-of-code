"""Join the independent retiming checkpoint and the eligible submission roster."""
import csv
import hashlib
import json
import re
from statistics import median
from urllib.parse import urlsplit
from .runtime_variants import RUNTIMES


def https(url):
    return url if url and urlsplit(url).scheme == 'https' else None


def valid_digest(value):
    return isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value)


def checksum(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def measured_window(value,key,window,cohorts):
    ns=value['samples_ns']
    if len(ns) not in (1,4,6,10,256) or any(type(n) is not int or n<=0 for n in ns):
        raise ValueError('Invalid retiming vector')
    if median(ns)!=value['median_ns'] or not valid_digest(value['identity']) or not valid_digest(value['plan']):
        raise ValueError('Retiming sample identity or median mismatch')
    if len(value['output_sha256'])!=len(ns) or any(not all(valid_digest(h) for h in outputs) or not outputs for outputs in value['output_sha256']):
        raise ValueError('Retiming output identity mismatch')
    cohort=cohorts.get(value['plan'],{})
    public_plan=cohort.get('public_plan')
    long_single=public_plan and public_plan.get('sampling_policy')=='long-single-v1'
    if len(ns)==1:
        if (not long_single or public_plan.get('warmups')!=0 or value.get('warmup_ns')!=[]
                or public_plan.get('minimum_window_ns')!=60_000_000_000 or ns[0]<public_plan['minimum_window_ns']):
            raise ValueError('Single observations require the sealed long-running protocol')
    elif long_single:
        raise ValueError('Long-running protocol requires exactly one observation')
    if len(ns)==256 and not public_plan:
        raise ValueError('Extended vectors require a sealed plan')
    if public_plan:
        case=next((c for c in public_plan['cases'] if c['key']==key),None)
        if (not case or key in public_plan['controls'] or case['identity']!=value['identity'] or case['rounds']!=len(ns)
                or window not in case['windows'] or public_plan['input_sha256']!=value['input_sha256']):
            raise ValueError('Retiming observation does not belong to its frozen roster')
    if public_plan or 'sample_seals' in value:
        rss=value.get('peak_rss_bytes',[None]*len(ns)) if window=='launch' else [None]*len(ns)
        seals=[checksum(dict(key=key,window=window,round=i,ns=n,identity=value['identity'],plan=value['plan'],input_sha256=value['input_sha256'],
                             stdout=value['output_sha256'][i],peak_rss_bytes=rss[i])) for i,n in enumerate(ns)]
        if seals!=value.get('sample_seals'):raise ValueError('Measurement seal mismatch')
    return dict(ms=median(ns)/1_000_000,runs=len(ns),timer='survey-v1',transport='file' if 'file' in value['transport'] else 'pipe')


def verified_isolated_build(launch, key):
    build=launch.get('compile_build') or {}
    if 'runtime_identity' not in build:return None
    steps=build['steps']
    artifacts=build['artifacts']
    originals=sorted(f['sha256'] for f in launch.get('artifacts',[]))
    provenance='fresh isolated build matching artifact' if build['matching_artifact'] else 'fresh isolated build of verified source variant'
    if (build['seal']!=checksum({k:v for k,v in build.items() if k!='seal'}) or build['key']!=key or
            build['runtime_identity']!=launch['identity'] or build['input_sha256']!=launch['input_sha256'] or
            build['alternate_input_sha256']!=launch['alternate_input_sha256'] or
            not build['source_sha256'] or not all(valid_digest(h) for h in build['source_sha256']) or
            not steps or any(type(step['ns']) is not int or step['ns']<=0 or not valid_digest(step['compiler_sha256']) for step in steps) or
            build['ns']!=sum(step['ns'] for step in steps) or launch['compile_ns']!=build['ns'] or
            not artifacts or any(type(f['bytes']) is not int or f['bytes']<=0 or not valid_digest(f['sha256']) for f in artifacts) or
            sorted(f['original_sha256'] for f in artifacts)!=originals or
            build['matching_artifact']!=all(f['sha256']==f['original_sha256'] for f in artifacts) or
            launch['compile_provenance']!=provenance):
        raise ValueError('Invalid isolated build observation')
    return build


def retiming_rows(root, entries, current=None):
    directory=root/'retiming/survey-v1'
    if not (directory/'measurements.json').exists():
        return []
    base={r['key']:{k:r[k] for k in ('key','day','author','lang','url','source','eligible','scope','golf','loc') if k in r} for r in entries if r['eligible']}
    build_fields=('compileMs','compileSteps','compileTarget','bytes','executables','build')
    for original in entries:
        row=base.get(original['key'])
        if row and original['lang']!='Mech':
            row.update({k:original[k] for k in build_fields if k in original})
            if 'compileMs' in row or 'bytes' in row:
                row['notes']=['Earlier independent build for this submission variant']
    if current:
        for sample in current['inputs']['original']:
            if sample.get('profile')=='short-standard' and sample['key'] in base:
                base[sample['key']]['loc']=sample['loc']
    with (root/'refresh-2026-12-20/new-submissions.csv').open() as stream:
        intake=list(csv.DictReader(stream))
    for r in intake:
        if r['status']!='pending validation':continue
        if r['key'] not in base:
            base[r['key']]=dict(key=r['key'],day=int(r['day']),author=r['author'],lang=r['language'],url=https(r['post_url']),
                source=next((https(u) for u in r['source_urls'].split(' | ') if https(u) and u!=r['post_url']),None),eligible=True,scope='pending validation')
            if r.get('golf_reason', '').strip():
                base[r['key']]['golf']=r['golf_reason'].strip()
    data=json.loads((directory/'measurements.json').read_text())
    variants_path=directory/'runtime-variants.json'
    variants={}
    if variants_path.exists():
        for item in json.loads(variants_path.read_text())['rows']:
            if item['key'] in variants:raise ValueError('Duplicate runtime variant')
            variants[item['key']]=item
    cohorts=data.get('cohorts',{})
    for record in cohorts.values():
        if record.get('public_plan') and checksum(record['public_plan'])!=record['public_plan_sha256']:
            raise ValueError('Public retiming plan checksum mismatch')
    for metric in data.get('source_metrics',[]):
        if metric['key'] not in base or type(metric['loc']) is not int or metric['loc']<=0 or not all(valid_digest(x) for x in metric['source_sha256']):
            raise ValueError('Invalid archived source metric')
        if base[metric['key']]['lang']!='Mech':
            base[metric['key']]['loc']=metric['loc']
            if metric.get('provenance'):base[metric['key']].setdefault('notes',[]).append(metric['provenance'])
    seen=set()
    for r in data['rows']:

        key=r['key']
        if key in seen or key not in base:raise ValueError('Unexpected retimed submission '+key)
        seen.add(key)
        row=base[key]
        if (row['day'],row['author'].casefold(),row['lang'])!=(r['day'],r['author'].casefold(),r['language']):raise ValueError('Retimed submission metadata mismatch '+key)
        # A freshly measured variant may use different build artifacts.
        for field in build_fields:row.pop(field,None)
        row['scope']='retimed'
        row['notes']=['Fresh survey · validated puzzle and alternate input']
        if r.get('source_revision'):
            row['notes'].append(r['source_revision']['status'])
            if row['lang']=='Mech':
                source,=r['source_revision']['files']
                if not valid_digest(r.get('source_sha256')) or source['source_sha256']!=r['source_sha256']:
                    raise ValueError('Mismatched Mech source revision')
                row['source']=https(source['provenance'])
        if r.get('adapter_provenance'):
            adapter_kind=r['adapter_provenance'].get('kind','recovered original adapter')
            labels={'recovered original adapter':'Recovered original submission adapter',
                    'logic repair':'Logic repair to submitted source',
                    'performance adaptation':'Performance adaptation to submitted source',
                    'source completion':'Completed omitted code in submitted source',
                    'toolchain configuration':'Toolchain configuration change',
                    'runtime compatibility repair':'Runtime compatibility repair',
                    'performance and memory repair':'Performance and memory repair to submitted source',
                    'logic repair and performance adaptation':'Logic repair and performance adaptation to submitted source'}
            if adapter_kind not in labels:
                raise ValueError('Invalid adapter kind for '+key)
            row['notes'].append(labels[adapter_kind])
            descriptions=r['adapter_provenance'].get('descriptions',[])
            if not isinstance(descriptions,list) or any(not isinstance(v,str) or not 0<len(v)<=600 for v in descriptions):
                raise ValueError('Invalid adapter provenance for '+key)
            row['notes'].extend(descriptions)
        if r.get('source_files'):
            sources=r['source_files']
            if any(not valid_digest(f.get('sha256')) or type(f.get('loc')) is not int or f['loc']<0 for f in sources):
                raise ValueError('Invalid submitted source digest for '+key)
            if any('archived_file_loc' in f and (type(f['archived_file_loc']) is not int or f['archived_file_loc']<f['loc']) for f in sources):
                raise ValueError('Invalid submitted source excerpt count for '+key)
            if row['lang']!='Mech' and sum(f['loc'] for f in sources)!=r.get('loc'):
                raise ValueError('Inconsistent submitted source count for '+key)
        if r.get('historical_variant_adaptation'):row['notes'].append('Historical variant adaptation: '+r['historical_variant_adaptation'])
        launch=r['measurements'].get('launch')
        if launch:
            window=measured_window(launch,key,'launch',cohorts)
            row.update(ms=window['ms'],runs=window['runs'],runtimeIdentity=launch['identity'])
            if window['runs']==1:
                row['notes'].append('Long-running submission: one measured execution per window; no warmups or estimate of run-to-run variation. Both puzzle and alternate inputs passed exact validation.')
            if key in variants:
                variant=variants.pop(key)
                if variant['identity']!=launch['identity'] or RUNTIMES.get(row['lang'],{}).get(variant['runtime'])!=variant['strategy']:
                    raise ValueError('Runtime metadata does not match measured identity for '+key)
                row.update(runtime=variant['runtime'],strategy=variant['strategy'])
            elif variants_path.exists() and row['lang'] in RUNTIMES:
                raise ValueError('Missing runtime metadata for '+key)
            rss=launch.get('peak_rss_bytes')
            if rss:
                if len(rss)!=window['runs'] or any(type(n) is not int or n<=0 for n in rss) or median(rss)!=launch['median_peak_rss_bytes']:
                    raise ValueError('Invalid peak RSS samples')
                row.update(rss=median(rss),peaks=len(rss))
        resident=r['measurements'].get('resident')
        if resident:
            if launch and (resident['identity']!=launch['identity'] or resident.get('input_sha256')!=launch.get('input_sha256')):
                raise ValueError('Mixed launch and resident program or input')
            row['windows']={'resident':measured_window(resident,key,'resident',cohorts)|dict(identity=resident['identity'])}
        if r.get('loc') is not None:
            if type(r['loc']) is not int or r['loc']<=0:raise ValueError('Invalid source length')
            row['loc']=r['loc']
        retained=r.get('retained_build_metrics',{})
        isolated=verified_isolated_build(launch,key) if launch else None
        matched_compile=launch and launch.get('compile_provenance') in ('historical matching artifact','fresh isolated build matching artifact')
        compile=retained.get('compile')
        binary=retained.get('binary')
        if compile and not (isolated or matched_compile):
            if type(compile['ns']) is not int or compile['ns']<=0:raise ValueError('Invalid retained compile time')
            row.update(compileMs=compile['ns']/1_000_000,compileSteps=compile['steps'],compileTarget=compile['target'])
            row['notes'].append('Compile time from separately measured historical build')
        if launch and launch.get('artifacts'):
            files=launch['artifacts']
            if any(type(f['bytes']) is not int or f['bytes']<=0 or not valid_digest(f['sha256']) for f in files):raise ValueError('Invalid measured build output')
            row.update(bytes=sum(f['bytes'] for f in files),executables=len(files),build='rebuilt')
            row.setdefault('compileTarget',files[0]['target'])
            row['notes'].append('Binary size of the timed executable build')
        elif binary:
            files=binary['files']
            if not files or any(type(f['bytes']) is not int or f['bytes']<=0 or not valid_digest(f['sha256']) for f in files):raise ValueError('Invalid retained build output')
            row.update(bytes=sum(f['bytes'] for f in files),executables=len(files),build='separate')
            row.setdefault('compileTarget',binary.get('target','native'))
            row['notes'].append('Binary size from separately measured historical build')
        # A concurrent preparation time is not comparable with a separate build measurement.
        if isolated:
            row.update(compileMs=isolated['ns']/1_000_000,compileSteps=len(isolated['steps']),compileTarget=isolated['artifacts'][0]['target'])
            row['notes'].append('Compile time from isolated build of the same verified source · '+launch['compile_provenance'])
        elif matched_compile:
            row.update(compileMs=launch['compile_ns']/1_000_000,compileSteps=1,compileTarget=launch['artifacts'][0]['target'])
            row['notes'].append('Compile time with matching artifact digest · '+launch['compile_provenance'])
    if variants:raise ValueError('Unexpected runtime metadata keys')
    result=list(base.values())
    for day in range(1,13):
        rows=[r for r in result if r['day']==day]
        minimum=min((r['ms'] for r in rows if r.get('ms',0)>0),default=None)
        smallest=min((r['rss'] for r in rows if r.get('rss',0)>0),default=None)
        for r in rows:
            if r.get('ms'):r['speed']=r['ms']/minimum
            if r.get('rss'):r['memory']=r['rss']/smallest
    return result
