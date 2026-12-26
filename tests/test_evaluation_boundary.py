import os, subprocess, sys, unittest

class EvaluationBoundaryTests(unittest.TestCase):
    def _run(self, code, mode=None):
        env = os.environ.copy()
        # ensure repo root importable
        env['PYTHONPATH'] = os.getcwd() + (':' + env.get('PYTHONPATH','') if env.get('PYTHONPATH') else '')
        if mode is None:
            env.pop('CAIN42_EVALUATION_MODE', None)
        else:
            env['CAIN42_EVALUATION_MODE'] = mode
        return subprocess.run([sys.executable, '-c', code], cwd=os.getcwd(), env=env, capture_output=True, text=True)

    def test_exploratory_default_allows_retired_evaluator(self):
        r = self._run("from improver.evaluation_engine.evaluator import make_task_suite; print(len(make_task_suite('s','dev',1,8)))")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('3', r.stdout.strip())

    def test_governed_mode_blocks_direct_imported_call(self):
        code = (
            "from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite, BASELINE_MECHANISM\n"
            "evaluate_mechanism({'id':'b','kind':'param','strategy':'epsilon_greedy','epsilon':0.3,'ucb_c':1.0,'prior':0.5,'warmup':1,'origin':'baseline'}, make_task_suite('s','dev',1,8), [7])\n"
        ) if False else (
            "from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite\n"
            "m={'id':'b','kind':'param','strategy':'epsilon_greedy','epsilon':0.3,'ucb_c':1.0,'prior':0.5,'warmup':1,'origin':'baseline'}\n"
            "evaluate_mechanism(m, make_task_suite('s','dev',1,8), [7])\n"
        )
        r = self._run(code, mode='governed')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('RETIRED_EVALUATOR_BLOCKED', r.stderr + r.stdout)

    def test_confirmatory_mode_blocks_solve_task(self):
        code = (
            "from improver.evaluation_engine.evaluator import solve_task, make_task\n"
            "t=make_task('REPAIR','s','dev',0,8)\n"
            "m={'id':'b','kind':'param','strategy':'epsilon_greedy','epsilon':0.3,'ucb_c':1.0,'prior':0.5,'warmup':1,'origin':'baseline'}\n"
            "solve_task(t,m,1)\n"
        )
        r = self._run(code, mode='confirmatory')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('RETIRED_EVALUATOR_BLOCKED', r.stderr + r.stdout)

    def test_unknown_mode_fails_closed(self):
        code = "from improver.evaluation_engine.evaluator import make_task_suite, evaluate_mechanism\n" \
               "m={'id':'b','kind':'param','strategy':'epsilon_greedy','epsilon':0.3,'ucb_c':1.0,'prior':0.5,'warmup':1,'origin':'baseline'}\n" \
               "evaluate_mechanism(m, make_task_suite('s','dev',1,8), [7])\n"
        r = self._run(code, mode='governedish')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('UNKNOWN_EVALUATION_MODE', r.stderr + r.stdout)

    def test_governed_manifest_requires_release_gate_accept(self):
        from governance.evaluation_boundary import require_governed_release, EvaluationBoundaryError
        manifest = {
            'manifest_version':'1.0','experiment_id':'e1','run_id':'r1','generation_id':'G6-candidate-001',
            'candidate_id':'cand-001','source_repo':'https://github.com/cainstudio/cain-42-rsi-x',
            'source_commit':'1057006f4bf1237e9fd7ea38a3d9f41a52fc9763','evaluator_id':'independent_eval.v1',
            'protocol_version':'p1','seed':1,'mode':'governed'
        }
        bad_gate = {
            'manifest_version':'1.0','generation_id':'G6-candidate-001','candidate_id':'cand-001',
            'source_repo':'https://github.com/cainstudio/cain-42-rsi-x','source_commit':'1057006f4bf1237e9fd7ea38a3d9f41a52fc9763',
            'gates': []
        }
        with self.assertRaises(EvaluationBoundaryError):
            require_governed_release(manifest, bad_gate)

    def test_governed_manifest_rejects_retired_evaluator(self):
        from governance.evaluation_boundary import validate_experiment_manifest, EvaluationBoundaryError
        manifest = {
            'manifest_version':'1.0','experiment_id':'e1','run_id':'r1','generation_id':'G1',
            'candidate_id':'cand','source_repo':'r','source_commit':'c',
            'evaluator_id':'improver/evaluation_engine/evaluator.py','protocol_version':'p1','seed':1,'mode':'governed'
        }
        with self.assertRaises(EvaluationBoundaryError):
            validate_experiment_manifest(manifest)

    def test_gate_accept_allows_governed_manifest(self):
        from governance.evaluation_boundary import require_governed_release
        from governance.release_gate import GATE_IDS
        gate = {
            'manifest_version':'1.0','generation_id':'G6-candidate-001','candidate_id':'cand-001',
            'source_repo':'https://github.com/cainstudio/cain-42-rsi-x','source_commit':'1057006f4bf1237e9fd7ea38a3d9f41a52fc9763',
            'gates':[{'gate':g,'status':'PASS','evidence':[f'evidence/{g}.json']} for g in GATE_IDS]
        }
        manifest = {
            'manifest_version':'1.0','experiment_id':'e1','run_id':'r1','generation_id':'G6-candidate-001',
            'candidate_id':'cand-001','source_repo':'https://github.com/cainstudio/cain-42-rsi-x',
            'source_commit':'1057006f4bf1237e9fd7ea38a3d9f41a52fc9763','evaluator_id':'independent_eval.v1',
            'protocol_version':'p1','seed':1,'mode':'governed'
        }
        r = require_governed_release(manifest, gate)
        self.assertTrue(r['ok'])
        self.assertEqual(r['gate_decision'],'ACCEPT')

if __name__ == '__main__':
    unittest.main()
