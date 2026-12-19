"""Negative controls for receipt binding, file inventory and one-use challenges."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import warnings
from zipfile import ZipFile, ZipInfo

import host_return as review
from host_report import report
from host_study import pt


class Returned(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root/'evidence.zip'
        self.ledger = self.root/'accepted'
        self.challenge = '3'*32
        self.worker = '4'*64
        self.seal = '5'*64
        self.files = dict.fromkeys(review.FILES, b'1\n')
        self.files.update(run_id=(self.challenge+'\n').encode(),seal=(self.seal+'\n').encode())

    def pack(self, remove=None, extra=None):
        with warnings.catch_warnings(), ZipFile(self.archive,'w') as zipfile:
            warnings.filterwarnings('ignore', message='Duplicate name')
            for name,value in self.files.items():
                if name!=remove:
                    zipfile.writestr(name,value)
            if extra:
                zipfile.writestr(extra,b'unexpected')

    def verify(self, **changes):
        arguments = dict(worker_pin=self.worker,seal=self.seal,challenge=self.challenge,
                         zip_sha256=pt.file_digest(self.archive))
        arguments.update(changes)
        with redirect_stdout(StringIO()):
            review.verify(self.archive,self.ledger,**arguments)

    def test_inventory(self):
        for name in review.FILES:
            with self.subTest(missing=name),self.assertRaisesRegex(ValueError,'incomplete'):
                self.pack(remove=name)
                self.verify()
        link = ZipInfo('effects.csv')
        link.external_attr = 0o120777 << 16
        for name in ['../outside','visits.csv',link]:
            with self.subTest(extra=name),self.assertRaisesRegex(ValueError,'unexpected|invalid'):
                self.pack(remove='effects.csv' if name is link else None, extra=name)
                self.verify()
        self.assertFalse((self.root/'outside').exists())
        self.assertFalse(list(self.ledger.iterdir()))

    def test_receipt(self):
        self.pack()
        for changes in [dict(challenge=''),dict(challenge='6'*32),dict(worker_pin=''),
                        dict(seal='7'*64),dict(zip_sha256='8'*64)]:
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                self.verify(**changes)
        self.assertFalse(list(self.ledger.iterdir()))

    def test_recalculation_and_single_acceptance(self):
        self.pack()
        with patch.object(review,'report',return_value=('0'*64,())):
            with self.assertRaisesRegex(ValueError,'recomputed'):
                self.verify()
        with patch.object(review,'report',return_value=(self.seal,())) as checked:
            self.verify()
            self.assertEqual(checked.call_args.args[1:],(self.worker,self.challenge))
            with self.assertRaisesRegex(ValueError,'already accepted'):
                self.verify()
        self.assertEqual(len(list(self.ledger.iterdir())),1)

    def test_missing_tables_and_seal_are_only_raw(self):
        tables = dict.fromkeys(['controls.csv','comparisons.csv','effects.csv','visits.csv','contrasts.csv'],
                               [dict(outcome='open',decision='unqualified',bias='unresolved')])
        with patch('host_report.check', return_value=(self.seal,tables)), redirect_stdout(StringIO()):
            with self.assertRaisesRegex(ValueError,'missing controls'):
                report(self.root,self.worker,self.challenge)
            report(self.root,self.worker,self.challenge,raw=True)
            report(self.root,self.worker,self.challenge,save=True)
            with self.assertRaisesRegex(ValueError,'missing exported seal'):
                report(self.root,self.worker,self.challenge)
            (self.root/'seal').write_text(self.seal+'\n')
            report(self.root,self.worker,self.challenge)
            (self.root/'visits.csv').write_bytes(b'stale')
            with self.assertRaisesRegex(ValueError,'stale visits'):
                report(self.root,self.worker,self.challenge)


if __name__=='__main__':
    main()
