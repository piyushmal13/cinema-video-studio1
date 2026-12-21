"""Calculate the recovery example before handing any text to a voice model."""
import re
from decimal import Decimal


def recovery(brief):
    if not re.search(r'recover|break.even|भरपाई', brief, re.I):
        return
    match=re.search(r'\b([1-9]\d?)\s*(?:percent|%)\s*(?:loss|down|drop|fall|decline|नुकसान)',brief,re.I)
    if not match:
        return
    loss=int(match[1])
    if not 1<=loss<=90:
        return
    balance=100-loss
    gain=Decimal(100*loss)/balance
    amount=f'{gain:.2f}'.rstrip('0').rstrip('.')
    result=Decimal(balance)*(100+loss)/100
    bounced=f'{result:.2f}'.rstrip('0').rstrip('.')
    return [
        ('candles',f'Down {loss} percent. Up {loss} percent. Even?', 'Back to even?', 'Check the math.',f'-{loss}%'),
        ('type','Imagine starting with a hundred dollars.', 'Starting balance','Example','$100'),
        ('tiles',f'The loss leaves you with {balance} dollars.', f'After a {loss}% loss','You have',f'${balance}'),
        ('dial',f'Now gain {loss} percent. Still short.', f'Gain {loss}% back','Still short',f'${bounced}'),
        ('type',f'Getting back to a hundred takes about {amount} percent.', 'Required gain',f'From ${balance} to $100',f'{amount}%'),
        ('brand','Explore risk calculators at I F X Trades.', 'Explore our','risk calculators','IFX')]
