"""Reject stale builds, substituted workloads, edited orders and scoring shortcuts."""
import copy
from pathlib import Path
import shutil
import tempfile
from unittest import TestCase, main
from unittest.mock import patch

import daily_panel as panel
from daily_panel import pt
import position


class Daily(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ('builds.json','checks.txt'):
            shutil.copyfile(panel.HERE/name, self.root/name)

    def test_only_run_id_can_change(self):
        fresh = panel.visits(self.root, staging=True)
        original = panel.visits(panel.HERE)
        self.assertEqual(len(fresh), 32)
        for (k, p), (q, r) in zip(fresh, original, strict=True):
            self.assertNotEqual(p['run_id'], r['run_id'])
            self.assertEqual((k, dict(p, run_id=r['run_id'])), (q, r))
        self.assertEqual(fresh, panel.visits(self.root))
        for name in ('plan.json','pin','schedule.json'):
            shutil.copyfile(panel.HERE/name, self.root/name)
        with self.assertRaisesRegex(ValueError, 'reserved publication'):
            panel.visits(self.root)

    def test_input_and_answer_changes_do_not_redefine_replay(self):
        original = panel.read(panel.ROOT_DIR/'inputs.json')
        count = 0
        for label, cases in original['daily'].items():
            for key in cases:
                for field in ('input','stdout'):
                    bad = copy.deepcopy(original)
                    bad['daily'][label][key][field] = 'f'*64
                    with patch.object(panel,'read',return_value=bad), self.subTest(label=label,key=key,field=field):
                        with self.assertRaisesRegex(ValueError, 'changed fixtures'):
                            panel.visits(self.root, staging=True)
                    count += 1
        self.assertEqual(count, 272)

    def test_new_pin_alone_cannot_approve_changes(self):
        panel.visits(self.root, staging=True)
        plan = panel.read(self.root/'plan.json')
        for field in ('exe','input','stdout','command','source','backend'):
            bad = copy.deepcopy(plan)
            bad['cases']['10-short'][field] = 'f'*64
            (self.root/'plan.json').write_bytes(pt.canonical(bad))
            (self.root/'pin').write_text(pt.seal(bad)+'\n')
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'changed plan'):
                panel.visits(self.root)
        (self.root/'plan.json').write_bytes(pt.canonical(plan))
        (self.root/'pin').write_text(pt.seal(plan)+'\n')
        schedule = panel.read(self.root/'schedule.json')
        (self.root/'schedule.json').write_bytes(pt.canonical(dict(reversed(schedule.items()))))
        with self.assertRaisesRegex(ValueError,'schedule drift'):
            panel.visits(self.root)
        shutil.copyfile(panel.HERE/'ascii/builds.json', self.root/'builds.json')
        with self.assertRaisesRegex(ValueError,'wrong compiler'):
            panel.visits(self.root)

    def test_cannot_turn_tie_or_single_loss_into_win(self):
        fast = dict(low=.82, high=.95)
        self.assertEqual(panel.status([fast, dict(low=.9, high=1)]), 'open')
        self.assertEqual(panel.status([fast, dict(low=1, high=1.1)]), 'open')
        self.assertEqual(panel.status([fast, dict(low=1.001, high=1.05)]), 'loss')
        self.assertEqual(panel.status([fast, fast]), 'win')

    def test_identical_control_bytes_and_timer_order(self):
        (self.root/'run_id').write_text('1'*32+'\n')
        programs = {}
        per_window = {}
        for _, p in position.visits(self.root):
            mode, arm = p['mode'], p['arm']
            if mode not in programs:
                programs[mode] = {}
                exec(position.protocol(mode), programs[mode])
            for day, peer in position.C_SLOTS.items():
                left, right = p['cases'][f'{day:02}-short'], p['cases'][peer]
                self.assertEqual(left['input'], right['input'])
                if arm == 'cross':
                    self.assertNotEqual(left['exe'],right['exe'])
                else:
                    self.assertEqual(dict(left,key=right['key']),right)
            for window in pt.WINDOWS:
                sequence = [event for event in programs[mode]['schedule'](p) if event[2] == window]
                other = per_window.setdefault((p['block'],window), sequence)
                self.assertEqual(sequence, other)
        self.assertEqual(len(per_window), 8)


if __name__ == '__main__':
    main()
