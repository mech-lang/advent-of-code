from statistics import median
import csv,sys
def summary(filename):
    bins={}
    for row in csv.DictReader(open(filename)):
        if int(row['round'])>=0: bins.setdefault(row['arm'],{})[row['round']]=row
    table=csv.writer(sys.stdout,lineterminator='\n')
    keys=['spawn','enter','main','after','total']
    table.writerow(['arm','n']+[k+'_us' for k in keys]+[k+'_delta_us' for k in keys])
    for a,d in sorted(bins.items()):
        assert len(d)==512
        table.writerow([a,len(d)]+[round(median(int(v[k]) for v in d.values())/1000,3) for k in keys]+
             [round(median(int(v[k])-int(bins['base'][i][k]) for i,v in d.items())/1000,3) for k in keys])
if __name__=='__main__':summary(sys.argv[1])
