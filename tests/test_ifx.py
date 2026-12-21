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
