"""Use the real verifier and schedule with synthetic events and deliberate faults."""
import copy, unittest
from focused_pair import HERE, NS, timeline, pt, score

class Checks(unittest.TestCase):
    def setUp(self):
        self.plan=timeline(HERE)[0][1]
        self.pin=pt.seal(self.plan)
        self.rows=[]
        for event in NS['schedule'](self.plan):
            c=self.plan['cases'][event[-1]]
            self.rows.append(NS['record'](self.pin,event,pt.seal(c),900,c['stdout']))

    def verify(self):
        return NS['verify_samples'](self.plan,self.rows,self.pin)

    def test_control(self):
        data=self.verify()
        self.assertEqual(len(data),16)
        self.assertEqual(set(len(t) for t in data.values()),{256})
        for v,verdict in [(8,'faster'),(9,'open'),(10,'slower')]:
            self.assertEqual(score([v]*1024,[9]*1024)[-1],verdict)

    def test_bad_output(self):
        expected=b'123\n456\n'
        self.assertEqual(NS['validate'](expected,b'',0,expected),pt.digest(expected))
        for data in [b'',b'123\n',b'-123\n-456\n',b'456\n123\n',expected+b'0\n0\n',b'log\n'+expected]:
            with self.assertRaises(ValueError):
                NS['validate'](data,b'',0,expected)

    def test_changed_workload(self):
        for k in ['input','stdout','exe','source']:
            for name,c in self.plan['cases'].items():
                bad=copy.deepcopy(self.plan)
                bad['cases'][name][k]='0'*64
                with self.assertRaises(ValueError):
                    NS['verify_samples'](bad,self.rows,self.pin)

    def test_changed_row(self):
        event,case,elapsed,answer,_=self.rows[0]
        newrow=NS['record']
        for row in (newrow(self.pin,event,case,0,answer),
                    newrow(self.pin,event,case,True,answer),
                    newrow(self.pin,event,case,elapsed,'0'*64),
                    newrow(self.pin,event,self.rows[1][1],elapsed,answer),
                    self.rows[1]):
            self.rows[0]=row
            with self.assertRaises(ValueError):
                self.verify()

    def test_dropped_and_extra(self):
        self.rows.append(self.rows[-1])
        with self.assertRaises(ValueError):self.verify()
        self.rows=self.rows[:-2]
        with self.assertRaises(ValueError):self.verify()

if __name__=='__main__':unittest.main()
