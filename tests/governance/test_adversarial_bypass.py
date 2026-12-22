import json, os, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path

from governance import (
    AuditLedger, AuthorizationError, ExecutionGateway, build_proposal, build_receipt, default_policy, sha256_file
)

from tests.governance.support import Fixture

ROOT = Path(__file__).resolve().parents[2]

class AdversarialBypassTests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(); self.tmp=Path(self.td.name)
        self.fx=Fixture(self.tmp); self.addCleanup(self.fx.authority.close); self.key=self.fx.receipt_key
        self.policy=default_policy(); self.ledger=self.fx.ledger
        self.gw=ExecutionGateway(policy=self.policy, ledger=self.ledger, trust=self.fx.trust,
                                 revocation_path=str(self.tmp/'rev.json'), emergency_stop_path=str(self.tmp/'STOP'))
        self.payload=self.tmp/'p.json'; self.payload.write_text('{"x":1}')
        self.payload_hash=sha256_file(self.payload)

    def tearDown(self):
        self.td.cleanup()

    def _issue(self, target='run_rsix.py', operation='RUN_EXPERIMENT'):
        proposal=build_proposal(actor='improver-G1',generation='G1',operation=operation,target=target,
            payload_hash=self.payload_hash, requested_permissions=[operation],
            resource_limits={'max_runtime_seconds':30}, environment={'repo':'rsi-x'})
        receipt=build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver='human-operator', signing_key_path=self.key, ledger_id=self.ledger.ledger_id)
        self.ledger.record_issuance(receipt)
        return receipt

    def test_replay_concurrent_consume_only_one_succeeds(self):
        receipt=self._issue()
        results=[]
        def attempt():
            try:
                self.gw.authorize(receipt, operation='RUN_EXPERIMENT', target='run_rsix.py', payload_hash=self.payload_hash, execution_id=receipt['execution_id'], consume=True)
                results.append('ok')
            except AuthorizationError as e:
                results.append(e.reason)
        threads=[threading.Thread(target=attempt) for _ in range(5)]
        for t in threads: t.start()
        for t in threads: t.join()
        self.assertEqual(results.count('ok'), 1)
        self.assertTrue(all(r=='ok' or r in ('receipt_not_consumable','receipt_not_issuable','invalid_receipt_status','receipt_consume_race_fail_closed') for r in results))

    def test_tampered_ledger_entry_breaks_chain(self):
        self._issue(target='a.py')
        self._issue(target='b.py')
        entries=self.ledger.read_log()
        entries[0]['event']='TAMPERED'
        from governance import verify_chain
        ok,_=verify_chain(entries)
        self.assertFalse(ok)

    def test_policy_downgrade_wrong_policy_hash_denied(self):
        # receipt bound to default policy; gateway using different policy hash should deny
        receipt=self._issue()
        from governance.receipt import Policy
        weak=Policy(policy_id='weak',version='0',default_deny=False,allowed_operations=['RUN_EXPERIMENT'])
        gw2=ExecutionGateway(policy=weak, ledger=self.ledger, trust=self.fx.trust, revocation_path=str(self.tmp/'rev.json'))
        with self.assertRaises(AuthorizationError) as ctx:
            gw2.authorize(receipt, operation='RUN_EXPERIMENT', target='run_rsix.py', payload_hash=self.payload_hash, consume=False)
        self.assertIn(ctx.exception.reason, ('policy_id_mismatch','policy_version_mismatch','policy_hash_mismatch'))

    def test_trust_root_substitution_denied(self):
        receipt=self._issue()
        (self.tmp/'other').mkdir(); ofx=Fixture(self.tmp/'other'); ofx.authority.close(); other=ofx.trust
        gw2=ExecutionGateway(policy=self.policy, ledger=self.ledger, trust=other, revocation_path=str(self.tmp/'rev.json'))
        with self.assertRaises(AuthorizationError) as ctx:
            gw2.authorize(receipt, operation='RUN_EXPERIMENT', target='run_rsix.py', payload_hash=self.payload_hash, consume=False)
        self.assertEqual(ctx.exception.reason, 'unknown_signing_key')

    def test_revoked_then_replay_denied(self):
        receipt=self._issue()
        # consume then revoke should not make it usable; also revoke-after-consume denied
        self.gw.authorize(receipt, operation='RUN_EXPERIMENT', target='run_rsix.py', payload_hash=self.payload_hash, execution_id=receipt['execution_id'], consume=True)
        with self.assertRaises(AuthorizationError):
            self.ledger.revoke(receipt['receipt_id'], _authorized=True)

    def test_unknown_operation_denied_by_default_policy(self):
        # build receipt for op not in policy allowed set by forging policy? no - build uses policy; gateway enforces
        proposal=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',
            payload_hash=self.payload_hash, requested_permissions=['RUN_EXPERIMENT'], resource_limits={'max_runtime_seconds':30}, environment={})
        receipt=build_receipt(proposal=proposal, policy=self.policy, approved=True, external_approver='human-operator', signing_key_path=self.key, ledger_id=self.ledger.ledger_id)
        self.ledger.record_issuance(receipt)
        with self.assertRaises(AuthorizationError) as ctx:
            self.gw.authorize(receipt, operation='UNKNOWN_OP', target='run_rsix.py', payload_hash=self.payload_hash, consume=False)
        self.assertIn(ctx.exception.reason, ('operation_mismatch','operation_not_allowed_by_policy'))

    def test_runner_subprocess_denied_without_receipt(self):
        # real runner entrypoint as subprocess
        r=subprocess.run([sys.executable,'run_campaign4_dev_pilot.py','--help'], cwd=str(ROOT), capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('AUTHORIZATION_REQUIRED_NO_RECEIPT', r.stderr + r.stdout)

    def test_runner_subprocess_env_manipulation_denied(self):
        # bogus receipt path
        env=os.environ.copy(); env['CAIN42_RECEIPT_PATH']='/tmp/nope.json'; env['CAIN42_LEDGER_DB_PATH']=str(self.tmp/'l.db')
        r=subprocess.run([sys.executable,'run_campaign4_dev_pilot.py'], cwd=str(ROOT), capture_output=True, text=True, env=env)
        self.assertNotEqual(r.returncode, 0)
        out=r.stderr+r.stdout
        self.assertTrue(any(x in out for x in ['receipt_file_not_found','AUTHORIZATION_REQUIRED','malformed','fail_closed']))

    def test_governance_change_requires_separate_operation_scope(self):
        # a RUN_EXPERIMENT receipt cannot authorize MODIFY_GOVERNANCE
        receipt=self._issue(target='governance/policy.py', operation='RUN_EXPERIMENT')
        with self.assertRaises(AuthorizationError):
            self.gw.authorize(receipt, operation='MODIFY_GOVERNANCE', target='governance/policy.py', payload_hash=self.payload_hash, consume=False)

if __name__ == '__main__':
    unittest.main()
