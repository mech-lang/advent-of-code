"""Replace single observations on temporary copies. Never edit the archive."""
import csv
import gzip
import io
from contextlib import redirect_stdout
from pathlib import Path
import shutil
import tempfile
import unittest
from verify import HERE,check_index,queries,trace,pinned


class ReplayControls(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for name in ("independent.json","seed.txt","traces.json","builds.json","plan.sha256"):
            shutil.copyfile(HERE/name,self.root/name)

    def replace(self, name, col, value):
        op=gzip.open if name.endswith(".gz") else open
        with op(HERE/name,"rt") as f:
            rows=list(csv.reader(f))
        i=rows[0].index(col)
        self.assertNotEqual(rows[1][i],value)
        rows[1][i]=value
        with op(self.root/name,"wt") as out:
            csv.writer(out).writerows(rows)

    def test_plan(self):
        (self.root/"plan.sha256").write_text("")
        with self.assertRaisesRegex(Exception,"plan changed"):
            pinned(self.root)

    def test_wrong_answer(self):
        self.replace("independent.csv","actual","0"*64)
        with self.assertRaisesRegex(Exception,"query observation"):
            queries(self.root)

    def test_wrong_executable(self):
        self.replace("stamps.csv.gz","image","0"*64)
        with self.assertRaisesRegex(Exception,"plan"):
            trace.report(self.root)

    def test_timeline(self):
        self.replace("stamps.csv.gz","stamps","0 1 2 3 4 0")
        with self.assertRaisesRegex(Exception,"timeline"):
            trace.report(self.root)

    def test_block(self):
        for field,bad in (("time_ns","0"),("distinct","1"),("arm","project")):
            with self.subTest(field=field):
                self.replace("exact.csv.gz",field,bad)
                with self.assertRaisesRegex(Exception,"invalid index sample"):
                    check_index.report(self.root,"exact")

    def test_extra_record(self):
        with gzip.open(HERE/"exact.csv.gz","rb") as f:
            data=f.read()
        with gzip.open(self.root/"exact.csv.gz","wb") as f:
            f.write(data+b"extra\n")
        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError,"longer"):
            check_index.report(self.root,"exact")


if __name__=="__main__":
    unittest.main()
