import csv,sys,collections,statistics
for file in sys.argv[1:]:
 r=collections.defaultdict(lambda: [[],[]])
 for x in csv.DictReader(open(file)):
  r[x['op'],int(x['n'])][int(x['arm'])].append(int(x['ns'])/int(x['reps']))
 print(file)
 for o in '012':
    for n in (4,32,128,512,4096,16384,65536,1048576):
      a,b=r[o,n]
      print(o,n,round(statistics.median(a),2),round(statistics.median(b),2),round(statistics.median(y/x for x,y in zip(a,b)),2))
