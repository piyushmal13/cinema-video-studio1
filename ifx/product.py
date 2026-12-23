"""Original IFX product studies. The chart illustrates a hypothetical trade path."""
from .night import schedule

APPROACHES={
    'workflow':'Start with a frustrating task. Accelerate through the failed attempts, then hold on one uninterrupted product demonstration and its result.',
    'device':'Reveal a single device or product in close-up. Keep it anchored while each headline explains a different visible control. End on the complete product.',
    'comparison':'Interrupt an everyday question with two competing choices. Highlight the exact difference on a common example, then resolve the question quietly.'
}


def approach(recent):
    import secrets
    used=[row['product_style'] for row in recent if row.get('product_style') in APPROACHES]
    return secrets.choice([key for key in APPROACHES if key not in used[-2:]])

# Opening, product action, measured proof, resolution. No reference media is required.
CUTS=[
 [('eyes','Two winners. Which one nearly stopped out?', 'Two winners.', 'One close call.'),
  ('keys','Imagine both closed a hundred dollars up.', 'Same result', '+$100 each'),
  ('hands','Open the trades side by side in Tradebook Pro.', 'Look inside', 'the trade.'),
  ('clock','The first trade dipped just twenty-four dollars.', 'Trade A', 'A shallow dip'),
  ('note','The second fell a hundred and ninety-two.', 'Trade B', 'A deeper fall'),
  ('coffee','With a two hundred dollar stop, that left eight dollars.', 'Room to stop', 'Just $8'),
  ('city','Review the journey behind your next winner.', 'Tradebook Pro', 'Review your trades')],
 [('clock','Eight dollars. That was all the room left.', 'Only $8', 'from the stop.'),
  ('eyes','Imagine two trades, each with a two hundred dollar stop.', 'Two trades', 'Same stop'),
  ('note','Tradebook Pro shows how far each went against you.', 'Measure', 'the dip.'),
  ('hands','One dipped twenty-four dollars before recovering.', 'First dip', 'Down $24'),
  ('keys','The other sank a hundred and ninety-two dollars.', 'Second dip', 'Down $192'),
  ('city','Both ended a hundred dollars up. Would you call them equal?', 'Same profit.', 'Different paths.'),
  ('coffee','Compare two winners in your own journal.', 'Tradebook Pro', 'Compare your trades')]
]


def plan(recent,voice):
    last=next((x['product_cut'] for x in reversed(recent) if x.get('product_cut') in (0,1)),1)
    index=1-last
    cues=[]
    for i,(subject,line,a,b) in enumerate(CUTS[index]):
        cues.append(dict(shot='product'+str(i),subject=subject,line=line,first=a,second=b,
                         style=['question','aside','overview','pathA','pathB','compare','sign'][i],
                         role='hook' if i==0 else 'close' if i==6 else 'payoff' if i==5 else 'proof',
                         visual='brand' if i==6 else 'ticket',hero='IFX',voice='af_heart',speed=1.,minimum=1.75))
    return schedule(dict(kind='custom',method='tradebook_demo',cinema=True,cues=cues,
        title='Two winners',target=32,tight=True,performance=voice,tone='natural',
        cut=['friction','clock'][index],bpm=[112,124][index],palette='silver',product_cut=index))


def panel(im,c,t):
    from PIL import ImageDraw
    from .lens import smooth,ease,INK,MINT,CORAL,GOLD
    from .art import label
    d=ImageDraw.Draw(im)
    mode=c['style']
    # Keep the shared baseline and stop in the same place across cuts.
    dy=round(340*(1-ease(t*3))) if mode=='overview' else 0
    def text(x,y,s,size,color=INK,weight=580,width=800):
        label(d,(x,y+dy),s,size,color,weight,'lm',width)
    d.rounded_rectangle((72,482+dy,990,1420+dy),52,fill='#09131df5',outline='#627079',width=2)
    text(121,576,'Tradebook Pro',48)
    text(657,577,'EXAMPLE',29,GOLD,650)
    text(120,694,c['second'],83,INK,720)
    for v in (100,0,-100,-200):
        y=round(967-1.35*v)+dy
        d.line((138,y,916,y),fill='#753b46' if v==-200 else '#2b3b48',width=3)
    text(134,1272,'STOP   −$200',28,CORAL)
    text(121,1350,'A    −$24',41,MINT)
    text(482,1350,'B    −$192',41,CORAL)
    for letter,low,color in [('A',-24,MINT),('B',-192,CORAL)]:
        values=[0,13,5,21,low*.5,low*.37,low,low*.75,low*.82,3,28,15,61,55,100]
        pts=[(144+54*i,round(967-v*1.35)+dy) for i,v in enumerate(values)]
        active=mode=='path'+letter
        if mode=='pathA' and letter=='B':continue
        if active or mode=='overview':
            u=smooth(t*1.35)*(len(pts)-1)
            k=int(u)
            x,y=pts[k]
            if k<len(pts)-1:
                x1,y1=pts[k+1]
                x,y=round(x+(x1-x)*(u-k)),round(y+(y1-y)*(u-k))
            pts=pts[:k+1]+[(x,y)]
        else:x,y=pts[-1]
        if letter=='A' and mode=='pathB':color='#426564'
        d.line(pts,color,9,joint='curve')
        d.ellipse((x-11,y-11,x+11,y+11),fill=INK)
        if (active and t>.35) or mode=='compare':
            x,y=pts[6]
            d.ellipse((x-14,y-14,x+14,y+14),fill=color,outline=INK,width=3)
    if mode=='compare':
        radius=round(35+28*smooth(t*2))
        d.ellipse((468-radius,1232-radius,468+radius,1232+radius),outline=GOLD,width=4)
    text(112,341,c['first'],54,GOLD,630)
