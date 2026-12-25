"""Exercise the manual diagnostic with in-memory transport only."""
import json
from unittest import TestCase
from unittest.mock import patch
from scripts import windows_delivery_probe as probe


class ManualDiagnostic(TestCase):
    def setUp(self):
        self.enterContext(patch.dict(probe.os.environ,TELEGRAM_CHAT_ID='100',
            CINEMA_WORKER_URL='https://example.invalid',TELEGRAM_WEBHOOK_SECRET='test',GITHUB_RUN_ID='123'))
        self.conn=self.enterContext(patch.object(probe.http.client,'HTTPSConnection'))
        self.response=self.conn.return_value.getresponse.return_value
        self.response.status=200
        self.response.read.return_value=b'OK'

    def test_fixed_private_example(self):
        probe.run()
        calls=self.conn.return_value.request.call_args_list
        payloads=[json.loads(c.args[2]) for c in calls]
        self.assertEqual([p['message']['text'] for p in payloads],['/status','/film next click'])
        self.assertEqual(payloads[1]['update_id'],9123)
        for p in payloads:
            self.assertEqual(p['message']['chat'],{'type':'private','id':100})
            self.assertEqual(p['message']['from']['id'],100)

    def test_only_one_cloud_request(self):
        with patch.dict(probe.os.environ, IFX_CLOUD_TEST='true'):
            probe.run()
        request=self.conn.return_value.request
        request.assert_called_once()
        self.assertEqual(json.loads(request.call_args.args[2])['message']['text'],'/reel tradebook promo')

    def test_no_retry_or_redirect(self):
        self.response.status=302
        with self.assertRaises(RuntimeError):
            probe.run()
        self.conn.return_value.request.assert_called_once()

    def test_no_groups_or_plain_http(self):
        for bad in [dict(TELEGRAM_CHAT_ID='-123'),dict(CINEMA_WORKER_URL='http://example.invalid')]:
            with patch.dict(probe.os.environ,**bad),self.assertRaises(ValueError):
                probe.run()
        self.conn.assert_not_called()
