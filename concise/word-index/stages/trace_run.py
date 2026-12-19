"""M1 host diagnostic only. Raw events in ns on the uptime clock."""
from pathlib import Path
import csv, hashlib, json, os, random, signal, struct, subprocess, sys, time, ctypes as c
from statistics import median
from balanced_study import ROOT_DIR

FILES = {'collect.py': '35b16872f30e136b4ec487b2616bd8a1958352eca423a91bb9c78a7649405303',
         'protocol.py':'55ec034a41909539b528a0015199073d71443e5d07fbb0830dad9dfd301ca16e',
         'meter.dylib':'74128d429f3d2ad932e32331e265f64d40bd8ec52c3113e3d7b03d78dca90cf7'}
INPUTS = '3b532ff6627803c0d4aea9c62fc6dbb5fa0da23648bb4976407086e5caaf4861'
KEYS = ['01-short','02-short','08-short']
FIELDS = 'round slot key mode release image input stdout'.split()
TICKS = ('begin start receipt end entry first_start first_done body_done eof send wrote leave '
         'bytes reads writes instructions cycles birth').split()
N = 384

def sha(data):
    return hashlib.sha256(data).hexdigest()

def schedule():
    rng=random.Random(1976313)
    for i in range(-4,N):
        for slot,(key,mode) in enumerate(rng.sample([(k,w) for k in KEYS for w in ('launch','resident')],6)):
            yield i,slot,key,mode

def inputs():
    raw=(ROOT_DIR/'inputs.json').read_bytes()
    assert sha(raw)==INPUTS
    return json.loads(raw)['daily']['original']

def profile(trial, cases, root):
    for name, digest in FILES.items():
        assert sha((trial/name).read_bytes())==digest
    sys.path.insert(0,str(trial))
    import collect
    os.chdir(trial)
    meter=collect.start_meter()
    signal.signal(signal.SIGALRM,collect.timeout)
    saved={}
    ref=inputs()
    for key in KEYS:
        wd=root/'base'/key
        data=(cases/'input'/str(int(key[:2]))).read_bytes()
        output=(cases/'answers'/key).read_bytes()
        assert (sha(data),sha(output))==(ref[key]['input'],ref[key]['stdout'])
        saved[key]=wd,data,output,sha((wd/'solver').read_bytes()),sha((wd/'trace').read_bytes())
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(FIELDS+TICKS)
    for i,slot,key,mode in schedule():
        wd,data,oracle,base,image=saved[key]
        exe=wd/'trace'
        assert sha(exe.read_bytes())==image
        read,write=os.pipe()
        signal.setitimer(signal.ITIMER_REAL,12)
        p=None
        try:
            begin=time.perf_counter_ns()
            p=subprocess.Popen(['./trace'],cwd=wd,env=collect.ENV,stdin=read,
                               stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,start_new_session=True)
            assert collect.image(p.pid)==exe
            if mode=='resident':
                assert os.write(write,data[:1])==1
                while collect.available(read):
                    assert p.poll() is None
                    time.sleep(.00025)
                assert collect.image(p.pid)==exe and not collect.available(p.stdout)
                data=data[1:]
            os.close(read)
            read=None
            start=meter.meter_send(p.stdout.fileno(),write,data,len(data))
            write=None
            status=p.wait()
            end=time.perf_counter_ns()
            t=meter.meter_result().contents
            assert start>0 and start==t.started and t.count and t.ends[t.count-1]==t.length
            stdout=c.string_at(c.addressof(t)+collect.Trace.data.offset,t.length)
            details=p.stderr.read()
            assert status==0 and stdout==oracle and len(details)==112,(key,status,details[:30])
            stamps=struct.unpack('<14Q',details)
            assert stamps[8]==len(saved[key][1]) and sha(exe.read_bytes())==image
            out.writerow([i,slot,key,mode,base,image,ref[key]['input'],sha(stdout),
                          begin,start,t.done[t.count-1],end,*stamps])
        finally:
            signal.setitimer(signal.ITIMER_REAL,0)
            if p:
                if p.poll() is None:
                    p.kill()
                    p.wait()
                p.stdout.close()
                p.stderr.close()
            for fd in [read,write]:
                if fd is not None: os.close(fd)

def report(log,inventory):
    ref=inputs()
    builds=json.loads(inventory.read_bytes())['cases']
    samples={}
    images={}
    with log.open() as f:
        for expected,row in zip(schedule(),csv.DictReader(f),strict=True):
            i,slot,key,mode=expected
            assert (int(row['round']),int(row['slot']),row['key'],row['mode'])==expected
            assert row['release']==builds[key]['exe'] and row['release']!=row['image']
            assert images.setdefault(key,row['image'])==row['image']
            assert all(row[k]==ref[key][k] for k in ('input','stdout'))
            (begin,start,receipt,end,entry,first_start,first_done,body_done,eof,send,
             wrote,leave,n,reads,writes,instructions,cycles,birth)=(int(row[k]) for k in TICKS)
            assert begin<=birth<=entry<=first_start<=first_done<=body_done<=eof<=send<=wrote<=leave<=end
            assert begin<=start<=body_done<=send<=receipt<=end and writes==1 and instructions>0 and cycles>0
            if mode=='resident': assert reads>=3 and first_done<=start
            if i<0: continue
            samples.setdefault((key,mode),[]).append([
                n, (end-begin if mode=='launch' else receipt-start), entry-begin,
                first_start-entry,body_done-(start if mode=='resident' else first_start),eof-body_done,
                send-eof, wrote-send, receipt-send, end-leave, instructions,cycles])
    report=csv.writer(sys.stdout,lineterminator='\n')
    report.writerow('key mode bytes total_ns pre_main_ns setup_ns delivery_ns eof_ns work_ns write_ns receipt_from_send_ns exit_ns instructions cycles'.split())
    for k,a in sorted(samples.items()):
        assert len(a)==N
        report.writerow([*k,*[median(v) for v in zip(*a)]])

if __name__=='__main__':
    {'run': profile, 'report': report}[sys.argv[1]](*[Path(x).resolve() for x in sys.argv[2:]])
