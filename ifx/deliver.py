"""The recipient is a deployment secret, never input from a dispatch payload."""
import json
import os
from pathlib import Path
import sys
import time
import requests

CAPTION="""Two trades. Same $100 profit. One came within $8 of its stop.

Maximum adverse excursion measures the largest move against your position while it was open. Review yours in Tradebook Pro.

Try the five-ticket sandbox at https://www.ifxtrades.com/journal

Illustrative trades and interface. Not financial advice.
#IFXTrades #TradebookPro #TradingJournal #RiskManagement"""


def upload(url,data,video):
    # Retry only explicit rate limits. A timeout may already have delivered the file.
    for attempt in range(3):
        video.seek(0)
        response=requests.post(url+'sendVideo',data=data,
            files={'video':('IFX-Trades.mp4',video,'video/mp4')},timeout=(15,240))
        result=response.json()
        if response.status_code==429 and attempt<2:
            delay=result.get('parameters',{}).get('retry_after',5)
            if isinstance(delay,int) and 1<=delay<=120:
                time.sleep(delay)
                continue
        msg=result.get('result') or {}
        if (not response.ok or result.get('ok') is not True or not msg.get('message_id')
                or not msg.get('video',{}).get('file_id') or str(msg.get('chat',{}).get('id'))!=str(data['chat_id'])):
            raise RuntimeError(f'Telegram video receipt missing, HTTP {response.status_code}')
        print('Telegram confirmed video delivery to the configured chat.')
        return


def send(failure=False):
    root=Path('out/ifx')
    url='https://api.telegram.org/bot'+os.environ['BOT_TOKEN']+'/'
    data={'chat_id':os.environ['CHAT_ID']}
    try:
        if failure:
            data['text']='IFX render or delivery failed. Check GitHub Actions run '+os.environ.get('GITHUB_RUN_ID','')
            response=requests.post(url+'sendMessage',data=data,timeout=30)
        else:
            if json.loads((root/'audit.json').read_text()).get('passed') is not True:
                raise ValueError('Failed render audit')
            plan=json.loads((root/'direction.json').read_text(encoding='utf8'))
            caption=CAPTION if plan.get('kind')!='custom' else (
                'IFX Trades • '+plan['cues'][0]['first']+' '+plan['cues'][0]['second']+
                '\nEducational illustration. Not financial advice.\nhttps://www.ifxtrades.com')
            data.update(caption=caption,supports_streaming='true')
            if (root/'final.mp4').stat().st_size>48_500_000:
                raise RuntimeError('Video exceeds Telegram budget')
            with (root/'final.mp4').open('rb') as video:
                return upload(url,data,video)
        result=response.json()
        if not response.ok or not result.get('ok') or not result.get('result',{}).get('message_id'):
            raise RuntimeError(f'Telegram rejected delivery, HTTP {response.status_code}')
        print('Telegram confirmed delivery.')
    except requests.RequestException:
        raise RuntimeError('Telegram transport failed') from None


if __name__=='__main__':
    send('--failure' in sys.argv)
