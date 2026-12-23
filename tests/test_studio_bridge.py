"""Exercise production queue code with no real messages or device secrets."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from ifx import device


class Bridge(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'),'Node needed for the Worker')
    def test_receipt_and_retry(self):
        configured=os.environ.get('IFX_TEST_MASTER')
        payload=Path(configured).read_bytes() if configured else b'0000ftyp'+bytes(100000)
        with tempfile.TemporaryDirectory() as tmp,subprocess.Popen(
                ['node','tests/bridge_probe.mjs'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as node:
            self.addCleanup(node.kill)
            def request(**data):
                node.stdin.write(json.dumps(data)+'\n')
                node.stdin.flush()
                return json.loads(node.stdout.readline())
            def post(url,headers,data=None,**kwargs):
                body=base64.b64encode(data.read()).decode() if data else ''
                r=request(url=url,headers=headers,data=body)
                response=device.requests.Response()
                response.status_code=r['status']
                response._content=r['text'].encode()
                return response
            try:
                greeting=json.loads(node.stdout.readline())
                self.assertEqual(greeting['queued'],1)
                args=('https://worker.invalid',greeting['key'])
                def render(cmd,**kwargs):
                    self.assertEqual(kwargs['env']['PROMPT'],'/film next click')
                    folder=Path(cmd[-1])
                    (folder/'final.mp4').write_bytes(payload)
                    (folder/'audit.json').write_text('{"passed":true}')
                with patch.object(device,'ROOT',Path(tmp)),patch.object(device.sys,'platform','win32'), \
                     patch.object(device.requests,'post',post),patch.object(subprocess,'run',side_effect=render) as run:
                    with self.assertRaisesRegex(RuntimeError,'Delivery pending'):
                        device.once(*args)
                    self.assertEqual(device.once(*args),'sent')
                    self.assertEqual(device.once(*args),'idle')
                    run.assert_called_once()
                    last=request(url='status')
                    self.assertIn('2 delivered',last['message'])
                    self.assertEqual(last['uploads'],2)
                    self.assertEqual(last['hash'],hashlib.sha256(payload).hexdigest())
            finally:
                node.stdin.close()
                node.wait(timeout=10)
