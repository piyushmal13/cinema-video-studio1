from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from ifx.check_pc import check


class PCCheck(unittest.TestCase):
    def test_local_only(self):
        with TemporaryDirectory() as temp,patch('ifx.login.describe',return_value=('Offline',False)),patch('builtins.print') as output:
            root=Path(temp)
            job=root/'out'/'windows'/'246'
            job.mkdir(parents=True)
            (root/'device.dat').write_bytes(b'private key')
            (job/'studio.log').write_text('private brief, Local planner unavailable')
            self.assertFalse(check(root))
            self.assertIn('Run_Connect-Qwen',str(output.call_args_list))
            self.assertNotIn('private',str(output.call_args_list))
