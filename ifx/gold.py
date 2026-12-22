"""Gold foundations. Keep the example's geometry, numbers and narration together."""
import re

# Every ounce shown represents one troy ounce of exposure, not one broker lot.
LESSON = [
    ('ingot','Gold drops five dollars.', 'Gold drops', 'five dollars.', '-$5'),
    ('exposure','Wait. Did you lose five dollars, or fifty?', 'Did you lose', '$5 or $50?', 'SIZE'),
    ('quote','Day one. Read the quote. X A U means gold.', 'Reading gold', 'Day 01', 'XAU'),
    ('tape','The price is in U.S. dollars per troy ounce.', 'Dollars per ounce', 'An example', 'USD'),
    ('fall','Imagine buying at twenty-four hundred. Now it’s twenty-three ninety-five.', 'One price move', 'Down five dollars', '-$5'),
    ('single','With one ounce of exposure, you’re down five dollars.', 'One ounce', 'of exposure', '-$5'),
    ('ten','With ten ounces? The same move costs fifty.', 'Ten ounces', 'of exposure', '-$50'),
    ('size','So check how many ounces one lot represents with your broker.', 'Check your broker’s', 'contract size', 'OZ / LOT'),
    ('brand','Save this before your first practice trade.', 'Gold trading', 'Day 01', 'IFX'),
]


def foundations(brief):
    # Route only a basic day-one lesson. Other gold briefs need their own script.
    text=brief.strip().lower().strip(' .?!')
    if not re.fullmatch(r'(?:how (?:to|do i) trade (?:in )?gold|gold trading|trading gold|xau/?usd|gold)(?:[ ,:–-]+)(?:day|part|lesson)\s*0?1',text):
        return None
    cues=[]
    for i,(visual,line,first,second,hero) in enumerate(LESSON):
        cues.append(dict(shot='scene'+str(i),visual=visual,line=line.replace('’',"'"),
                         first=first.replace('’',"'"),second=second,hero=hero,
                         minimum=1.65,speed=1.04,voice='af_bella' if i in (1,6,8) else 'am_michael'))
    return dict(kind='custom',method='gold_lesson',title='Gold Trading • Day 01',
                target=32,palette='gold',cues=cues)
