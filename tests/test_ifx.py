import unittest
from ifx.director import direct
from ifx.brief import plan_brief,validate_shots
from ifx.prepare import unpack,portable


def story():
    lines=[
        ('candles','How much can you lose before a trade even starts?', 'Before you trade','ask one question','RISK'),
        ('type','Imagine a ten thousand dollar account.', 'Example','account size','$10,000'),
        ('dial','One percent of that account is one hundred dollars.', 'One percent','of your account','$100'),
        ('tiles','Divide that budget by the risk per unit to estimate position size.', 'Risk budget','divided by unit risk','SIZE'),
        ('brand','Explore the risk calculators at I F X Trades.', 'Explore our','risk calculators','IFX')]
    return {'title':'Risk per trade','shots':[dict(visual=v,line=line,first=a,second=b,hero=h,
            voice='am_michael' if i else 'af_bella') for i,(v,line,a,b,h) in enumerate(lines)]}


class FilmTest(unittest.TestCase):
    def test_owner_hook(self):
        plan=direct('silver hook=challenge')
        self.assertEqual(plan['hook'],'challenge')
        self.assertEqual(plan['palette'],'silver')
        self.assertEqual(unpack(portable(plan))['cues'],plan['cues'])

    def test_recovery_is_calculated(self):
        for loss,after,recovery in [(10,'$99','11.11%'),(20,'$96','25%')]:
            plan=plan_brief(f'22 second film {loss} percent loss and recovery')
            self.assertEqual(plan['cues'][3]['hero'],after)
            self.assertEqual(plan['cues'][4]['hero'],recovery)
            self.assertEqual(unpack(portable(plan))['cues'][4]['speed'],1.08)

    def test_editorial_revision(self):
        answers=iter([{'subject':'risk'},story(),{'approved':False,'corrections':['fix']},story(),{'approved':True}])
        p=plan_brief('25 second risk reel',lambda *args:next(answers))
        self.assertEqual(p['target'],25)
        self.assertEqual(unpack(portable(p))['cues'],p['cues'])

    def test_reject_invalid_instruction(self):
        for field,value in [('voice','other'),('visual','shell'),('line','guaranteed returns'),('hero','a'*55)]:
            data=story()
            data['shots'][0][field]=value
            with self.assertRaises(ValueError):
                validate_shots(data)

    def test_refuse_unapproved(self):
        with self.assertRaises(RuntimeError):
            plan_brief('risk',lambda *args:story())

    def test_gold_only_for_the_requested_lesson(self):
        plan=direct('/film how to trade in gold Day 1')
        self.assertEqual(plan['method'],'gold_lesson')
        self.assertEqual(unpack(portable(plan))['cues'],plan['cues'])
        from ifx.gold import foundations
        for text in ('how to trade in gold Day 2','gold Day 1 in silver, discuss fees','10% loss in gold'):
            self.assertIsNone(foundations(text))

    def test_delivery_requires_a_video_receipt(self):
        from ifx.deliver import upload
        from unittest.mock import Mock,patch
        import io
        def reply(code,body):
            response=Mock(status_code=code,ok=code==200)
            response.json.return_value=body
            return response
        rate=reply(429,{'ok':False,'parameters':{'retry_after':2}})
        wrong=reply(200,{'ok':True,'result':{'message_id':1}})
        valid=reply(200,{'ok':True,'result':{'message_id':1,'video':{'file_id':'v'},'chat':{'id':123}}})
        with patch('ifx.deliver.requests.post',side_effect=[rate,valid,wrong]) as post, patch('ifx.deliver.time.sleep') as delay:
            upload('https://example.invalid/',{'chat_id':'123'},io.BytesIO(b'example'))
            delay.assert_called_once_with(2)
            with self.assertRaises(RuntimeError):
                upload('https://example.invalid/',{'chat_id':'123'},io.BytesIO(b'example'))
            self.assertEqual(post.call_count,3)

    def test_gold_spread_calculation_and_constraints(self):
        from ifx.gold import spread_lesson
        p=direct('/film Gold trading Day 2. Explain the bid ask spread in 25 seconds with a hypothetical gold price. No live quotes.')
        self.assertEqual(p['target'],25)
        self.assertEqual([c['hero'] for c in p['cues'][2:5]],['$2,400.50','$2,400.00','$0.50'])
        self.assertEqual(unpack(portable(p))['cues'],p['cues'])
        for other in ('gold trading day 2','gold spread at $3000','gold spread for day 3','gold spread and margin','oil spread','gold spread use a red theme'):
            self.assertIsNone(spread_lesson(other,25))
        self.assertIsNone(spread_lesson('gold spread',45))

    def test_slow_desktop_draft_still_gets_reviewed(self):
        from unittest.mock import patch
        answers=iter([{'idea':'risk'},story(),{'approved':True}])
        with patch.dict('os.environ',IFX_LOCAL_ONLY='1'),patch('ifx.brief.time.monotonic',side_effect=[0,1500]):
            self.assertTrue(plan_brief('risk',lambda *a:next(answers))['review']['approved'])

    def test_model_punctuation_and_repeat_visuals(self):
        draft=story()
        draft['shots'][1].update(visual='candles',first='Trader’s entry')
        answers=iter([{},draft,dict(approved=True)])
        plan=plan_brief('entry',lambda *a:next(answers))
        self.assertEqual(plan['cues'][1]['visual'],'ticket')
        self.assertEqual(plan['cues'][1]['first'],"Trader's entry")

    def test_flash_detector_allows_motion(self):
        from ifx.continuity import check_frame
        check_frame(11,18,16,25)
        check_frame(12,3,2,0)
        with self.assertRaisesRegex(ValueError,'at 13'):
            check_frame(13,36,35,1)

    def test_pit_plan_respects_custom_scripts(self):
        from ifx.pit import plan
        p=direct('/film F1 pit stop in 32 seconds')
        self.assertEqual(p['method'],'pit_lane')
        self.assertEqual(unpack(portable(p))['cues'],p['cues'])
        self.assertIsNone(plan('F1 pit stop SCRIPT: preserve every line',32))
        self.assertIsNone(plan('F1 pit stop',52))
        self.assertIsNone(plan('F1 engine',32))

    def test_no_production_slates(self):
        for value in ('Part one','Scene 02','00:13','HOOK: gold'):
            draft=story()
            draft['shots'][0]['first']=value
            with self.assertRaises(ValueError):
                validate_shots(draft)

    def test_page_director(self):
        from ifx.editor import edit
        from ifx.sources import Page
        from unittest.mock import patch
        page=Page('https://example.org/item')
        page.feed('<title>Gold</title><script>fake</script><meta property="og:image" content="/gold.png"><img src="/logo.png"><video src="/balance.mp4"></video>')
        answers=iter([{},story(),dict(approved=True)])
        with patch('ifx.editor.inspect_page',return_value=page):
            p=edit('https://example.org/item voice=female tone=energy',lambda *a:next(answers))
        self.assertEqual(p['media']['0'],['https://example.org/gold.png',False])
        self.assertEqual(unpack(portable(p))['performance'],'female')
        self.assertNotIn('fake',page.copy)
        self.assertEqual(len(page.media),2)

    def test_private_urls(self):
        from ifx.sources import address
        for url in ('file:///tmp/a','http://example.org','https://127.0.0.1','https://[::1]','https://user@localhost','https://169.254.169.254'):
            with self.assertRaises(ValueError):
                address(url)
