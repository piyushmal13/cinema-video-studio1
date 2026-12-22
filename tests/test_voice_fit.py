import unittest
from scripts.voice_fit import edit_for_runtime,tempo


class VoiceFitTests(unittest.TestCase):
    def test_protect_open_close_and_amounts(self):
        line='Here is the tension. Each trade has a different path. Each trade has a different path. The loss was $20. Review the journal.'
        result=edit_for_runtime(line,72.5,50)
        self.assertEqual(result,'Here is the tension. Each trade has a different path. The loss was $20. Review the journal.')

    def test_do_not_cut_facts_or_overdrive_voice(self):
        line='Why? First mark 5%. Never risk more. Then check the facts.'
        self.assertEqual(edit_for_runtime(line,70,50),line)
        self.assertEqual(tempo(72.5,50),1.13)
        self.assertEqual(tempo(33.7,45),.88)
        self.assertEqual(tempo(52,50),1)
