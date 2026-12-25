import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch,Mock
from datetime import datetime,timezone
from ifx import direction as d
from ifx import device
from ifx.editor import edit


class WindowsDirection(TestCase):
    def test_cooldown_override_no_network(self):
        with TemporaryDirectory() as directory,patch.object(d,'research') as network:
            root=Path(directory)
            for cut in ['clock','handoff']:
                choice,text,history=d.choose('test research=off cut='+cut,root)
                self.assertEqual(choice['cut'],cut)
                d.remember(choice,dict(cues=[dict(line='Private client')]),root)
            choice,text,history=d.choose('market open research=off',root)
            self.assertNotIn(choice['cut'],('clock','handoff'))
            self.assertNotIn('Private',str(history))
            network.assert_not_called()

    def test_feed_window_and_insights(self):
        now=datetime(2026,1,2,tzinfo=timezone.utc)
        data=[dict(timestamp=f'2026-01-0{i}T00:00:00Z',headline=str(i)) for i in (1,2,3)]
        self.assertEqual(list(d.current(json.dumps({'news':data}),d.WIRE,now)),['1','2'])
        with TemporaryDirectory() as directory:
            f=Path(directory)/'insights.csv'
            f.write_text('cut,reach,avg_watch_s,length_s,shares,saves\nclock,10,30,30,2,2\n'
                         'macro,300,15,30,7,8\nmacro,300,15,30,7,8\nclock,500,nan,30,5,7\n')
            self.assertEqual(d.scores(f),{'macro':.5})

    def test_topic_worlds_change_the_direction_contract(self):
        with patch.object(d,'research',return_value={'sources':{}}):
            code=d.choose('Build a Python API for VSCode',Path('/tmp'))[0]
            bitcoin=d.choose('Explain Bitcoin wallet risk',Path('/tmp'))[0]
            product=d.choose('Show the mobile app feature',Path('/tmp'))[0]
        self.assertEqual(code['world'],'code')
        self.assertEqual(bitcoin['world'],'crypto')
        self.assertEqual(product['world'],'product')
        self.assertNotEqual(code['bpm'],bitcoin['bpm'])
        self.assertNotEqual(code['world_color'],bitcoin['world_color'])

    def test_cloud_editor_keeps_topic_world_without_local_history(self):
        from ifx.editor import edit
        stub=dict(kind='custom',title='topic',target=24,palette='silver',
                  cues=[dict(shot='scene0',line='A concrete proof.',voice='am_michael',
                             speed=1.04,minimum=1.65,visual='focus',hero='proof',first='Proof',second='Now'),
                        dict(shot='scene1',line='Check the result.',voice='af_bella',
                             speed=1.04,minimum=1.65,visual='brand',hero='IFX',first='Check',second='IFX')])
        with patch.dict('os.environ',{'IFX_LOCAL_ONLY':'0','IFX_CLOUD':'0'}),patch('ifx.editor.plan_brief',return_value=stub):
            plan=edit('/film Explain a Bitcoin wallet risk')
        self.assertEqual(plan['world'],'crypto')
        self.assertEqual(plan['bpm'],128)

    def test_device_never_accepts_a_path_or_cloud_plan(self):
        with patch.object(device,'request') as request:
            request.return_value=Mock(status_code=200,content=b'{}')
            for job in [dict(id='..',brief='example'),dict(id='4',plan={})]:
                request.return_value.json.return_value=job
                with self.assertRaises(ValueError):
                    device.once('url','key')

    def test_retry_reuses_audited_video(self):
        with TemporaryDirectory() as directory,patch('subprocess.run') as launch:
            root=Path(directory)
            (root/'final.mp4').write_bytes(b'v')
            (root/'audit.json').write_text('{"passed":true}')
            for _ in range(2):
                device.produce(root,'a & b')
            launch.assert_called_once()
            opts=launch.call_args.kwargs
            self.assertEqual(opts['env']['PROMPT'],'/film a & b')
            self.assertEqual(opts['env']['IFX_LOCAL_ONLY'],'1')
            self.assertNotIn('IFX_DEVICE',opts['env'])
            self.assertNotIn('shell',opts)

    def test_review_rejects_duplicate_opening(self):
        from ifx.brief import plan_brief
        lines=['What did you risk?', 'Look at your entry.', 'Find the stop.', 'Measure the gap.']
        shots=[dict(visual=v,first='Risk',second='At entry',hero='Risk',line=lines[i],voice='af_bella')
               for i,v in enumerate(('type','focus','type','brand'))]
        revision=[dict(x) for x in shots]
        revision[0]['line']='How much is on the line?'
        answers=iter([{},dict(shots=shots),dict(approved=True),dict(shots=revision),dict(approved=True)])
        plan=plan_brief('risk',lambda *a:next(answers),avoid=[d.hook_key('What did you risk!')])
        self.assertEqual(plan['cues'][0]['line'],revision[0]['line'])

    def test_local_brief_and_job_receipt(self):
        with patch.dict('os.environ',IFX_LOCAL_ONLY='1'),patch('ifx.direction.remember'),\
             patch('ifx.direction.choose',return_value=({'angle':'test','cut':'clock'},'risk',[])),\
             patch('ifx.editor.plan_brief',return_value=dict(cues=[{} for _ in range(4)])):
            p=edit('risk voice=duet',ask=Mock())
            self.assertEqual(p['tone'],'energy')
            self.assertEqual([c['role'] for c in p['cues']],['hook','proof','payoff','close'])
        with TemporaryDirectory() as directory,patch.object(device,'ROOT',Path(directory)),\
             patch.object(device,'request') as req,patch.object(device,'produce') as produce,\
             patch.object(device.sys,'platform','win32'):
            req.return_value=Mock(status_code=200,content=b'{}')
            req.return_value.json.return_value=dict(id='22',brief='risk')
            produce.return_value=Path(directory)/'final.mp4'
            produce.return_value.write_bytes(b'v')
            self.assertEqual(device.once('url','key'),'sent')
            self.assertEqual([c.args[2] for c in req.call_args_list],['next','progress','progress','result'])

    def test_registration_matches_deploy_verifier(self):
        import re
        workflow=(Path(__file__).resolve().parents[1]/'.github/workflows/deploy-worker.yml').read_text()
        registered=json.loads(re.search(r"allowed_updates=(\[.*?\])",workflow)[1])
        self.assertEqual(registered,['message'])
        self.assertIn('expected_updates = {"message"}',workflow)
        self.assertIn('WINDOWS_ONLY:true',workflow)
