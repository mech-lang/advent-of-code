"""Negative controls run only on temporary copies of the host study."""
import csv
import gzip
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from verify import HERE,checks,pinned,screen


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp=Path(tmp.name)
        for f in ("plan.json","pin","images.json","checks.csv","plan.sha256"):
            shutil.copyfile(HERE/f,self.tmp/f)

    def test_plan(self):
        (self.tmp/"plan.sha256").write_text("")
        with self.assertRaisesRegex(Exception,"schedule"):
            pinned(self.tmp)

    def test_error(self):
        with (HERE/"checks.csv").open() as f:
            rows=list(csv.reader(f))
        for field in ("input","status","stderr","output","exe"):
            with self.subTest(field=field):
                values=[list(r) for r in rows]
                target=next(x for x in values if x[3]=="no-reader")
                target[rows[0].index(field)]="mismatch"
                with (self.tmp/"checks.csv").open("w") as out:
                    csv.writer(out).writerows(values)
                with self.assertRaisesRegex(Exception,"changed check"):
                    checks.verify(self.tmp)

    def test_image(self):
        p=self.tmp/"images.json"
        data=json.loads(p.read_bytes())
        data["direct"]["01-short"]["exe"]=data["base"]["01-short"]["exe"]
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(Exception,"trial changed"):
            screen.report(self.tmp)

    def test_samples(self):
        with gzip.open(HERE/"samples.ndjson.gz","rb") as f:
            rows=f.readlines()
        for i,value in ((0,[]),(1,"different"),(2,0),(3,"wrong answer"),(4,"wrong seal")):
            with self.subTest(index=i):
                row=json.loads(rows[0])
                row[i]=value
                with gzip.open(self.tmp/"samples.ndjson.gz","wb",compresslevel=1) as out:
                    out.write(json.dumps(row).encode()+b"\n")
                    out.writelines(rows[1:])
                with redirect_stdout(io.StringIO()), self.assertRaises((AssertionError,ValueError,RuntimeError)):
                    screen.report(self.tmp)

if __name__=="__main__":
    unittest.main()
