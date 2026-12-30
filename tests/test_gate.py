import unittest
from kaizen.cli import validate

class GateTests(unittest.TestCase):
    def setUp(self):
        self.valid = dict(scope='feature', authorization=True, base_sha='abc', head_sha='def', tests={'status':'passed'}, regression={'status':'passed'}, rollback='revert', evidence=['test-log'])
    def test_pass(self):
        self.assertEqual(validate(self.valid), [])
    def test_missing_evidence_blocks(self):
        self.valid['evidence'] = []
        self.assertIn('evidence:empty', validate(self.valid))
    def test_critical_requires_review(self):
        self.valid['risk'] = 'critical'
        self.assertIn('critical:independent-review-required', validate(self.valid))
    def test_release_requires_approval(self):
        self.valid['release'] = True
        self.assertIn('release:approval-required', validate(self.valid))
    def test_na_requires_reason(self):
        self.valid['tests'] = {'status':'not_applicable'}
        self.assertIn('tests:missing-na-reason', validate(self.valid))
    def test_rejected_authorization(self):
        self.valid['authorization'] = False
        self.assertIn('authorization:not-approved', validate(self.valid))

if __name__ == '__main__': unittest.main()
