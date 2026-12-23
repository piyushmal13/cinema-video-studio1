"""Local prompt editor. The renderer is a child process with a fixed argument list."""
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk, filedialog
from pathlib import Path
from .assets import ROOT
from . import login
from .device import renderer_python,cpu_threads


def main():
    app=tk.Tk()
    app.title('IFX Trades   /   Film Studio')
    app.geometry('900x755')
    app.minsize(730,675)
    bg='#101218'
    ink='#f9f9fa'
    gold='#ffcd6e'
    app.configure(bg=bg)
    def text(line,size,color=ink):
        w=tk.Label(app,text=line,bg=bg,fg=color,font=('Segoe UI',size),anchor='w')
        w.pack(fill='x',padx=35,pady=4)
        return w
    text('IFX TRADES     /     LOCAL STUDIO',11,gold).pack_configure(pady=(28,2))
    text('Direct your next reel',24)
    text('Paste a brief from ChatGPT. The finished video stays on this computer.',11,'#bbc2d0')
    mode=tk.StringVar(value='film')
    choices=tk.Frame(app,bg=bg)
    choices.pack(fill='x',padx=30,pady=8)
    for title,value in [('New explainer','film'),('Tradebook Pro comparison','ifx')]:
        tk.Radiobutton(choices,text=title,value=value,variable=mode,bg=bg,fg=ink,selectcolor='#2a2e39',
                       activebackground=bg,activeforeground=gold,font=('Segoe UI',11)).pack(side='left',padx=6)
    brief=tk.Text(app,height=5,wrap='word',font=('Segoe UI',13),bg='#1c2029',fg=ink,
                  insertbackground=gold,relief='flat',padx=18,pady=16)
    brief.pack(fill='both',expand=True,padx=36)
    brief.insert('1.0','Explain how a 10% loss takes an 11.11% gain to recover. Use $100 as the example. Make it 25 seconds.')
    text('English voice  •  1080 × 1920  •  60 fps  •  First new story downloads 2.5 GB',10,'#bbc2d0')
    actions=tk.Frame(app,bg=bg)
    actions.pack(fill='x',padx=36,pady=11)
    status=text('Ready',10,gold)
    bar=ttk.Progressbar(app,mode='indeterminate')
    bar.pack(fill='x',padx=36,pady=(4,28))
    state={}
    worker_row=tk.Frame(app,bg=bg)
    worker_row.pack(fill='x',padx=36,pady=4)
    worker_message=tk.Label(worker_row,bg=bg,fg=ink,anchor='w',font=('Segoe UI',10))
    def start_worker():
        if not (ROOT/'device.dat').is_file():
            status.config(text='Run Install.cmd. Pair only if requested.')
            return
        try:
            if login.running():
                return
            (ROOT/'worker-paused').unlink(missing_ok=True)
            subprocess.Popen([str(Path(sys.executable).with_name('pythonw.exe')),'-m','ifx.login'],
                             cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            status.config(text='Start requested. Automatic sign-in enabled.')
        except OSError:
            status.config(text='Unable to start. Check the Studio installation.')
    def stop_worker():
        try:
            (ROOT/'worker-paused').touch()
            status.config(text='Stops after the current job. Stays stopped until you choose Start.')
        except OSError:
            status.config(text='Unable to save the stop request.')
    start=tk.Button(worker_row,text='Start',command=start_worker)
    stop=tk.Button(worker_row,text='Stop after job',command=stop_worker)
    for b in (stop,start):
        b.config(bg='#373b46',fg=ink,relief='flat',font=('Segoe UI',10))
        b.pack(side='right',padx=5)
    worker_message.pack(side='left',fill='x',expand=True)
    def poll_worker():
        try:
            value,active=login.describe()
            worker_message.config(text='Telegram  •  '+value)
            start.config(state='disabled' if active else 'normal')
            stop.config(state='disabled' if (ROOT/'worker-paused').exists() else 'normal')
        except Exception:
            worker_message.config(text='Telegram worker status unavailable')
            start.config(state='disabled')
        app.after(1500,poll_worker)
    poll_worker()
    def pick():
        files=filedialog.askopenfilenames(title='One approved still or video per shot, in filename order',
                                        filetypes=[('Approved media','*.png *.jpg *.jpeg *.webp *.mp4 *.mov *.webm')])
        state['plates']=sorted(files)[:15]
        status.config(text=f"{len(state['plates'])} files for the next custom film, sorted by filename. Cancel selection to clear.")
    def example():
        mode.set('film')
        state.pop('plates',None)
        brief.delete('1.0','end')
        brief.insert('1.0','next click voice=female research=off')
        status.config(text='The Next Click ready. First render downloads verified footage.')
    def library():
        folder=ROOT/'out'/'windows'
        folder.mkdir(parents=True,exist_ok=True)
        os.startfile(folder)
    row=tk.Frame(app,bg=bg)
    row.pack(fill='x',padx=36,pady=6)
    for name,fn in [('Telegram renders',library),('Photos + video',pick),('The Next Click',example)]:
        tk.Button(row,text=name,command=fn,bg='#373b46',fg=ink,relief='flat',font=('Segoe UI',11)).pack(side='left',padx=5)
    def tick():
        proc=state['proc']
        folder=state['folder']
        lines=(folder/'studio.log').read_text(encoding='utf8',errors='ignore').splitlines()
        if proc.poll() is None:
            line=lines[-1] if lines else ''
            status.config(text=('Rendering frame '+line if ' / ' in line else
                        'Preparing voice and graphics' if (folder/'direction.json').exists() else
                        'Planning and checking your story…'))
            app.after(1200,tick)
            return
        bar.stop()
        run.config(state='normal')
        passed=proc.returncode==0 and (folder/'final.mp4').exists()
        status.config(text='Finished • Open the folder to play final.mp4' if passed else 'Stopped • See studio.log in the output folder')
    def launch():
        prompt=brief.get('1.0','end').strip()
        if not 1<=len(prompt)<=1750:
            status.config(text='Enter between 1 and 1,750 characters.')
            return
        folder=ROOT/'out'/'desktop'/(time.strftime('%Y%m%d-%H%M%S')+'-'+str(time.time_ns()))
        folder.mkdir(parents=True,exist_ok=False)
        if mode.get()=='film':
            prompt='/film '+prompt.removeprefix('/film ')
        else:
            prompt='Tradebook '+prompt
        if mode.get()=='film' and state.get('plates'):
            import json
            (folder/'plates.json').write_text(json.dumps(state.pop('plates')),encoding='utf8')
        with (folder/'studio.log').open('w',encoding='utf8') as log:
            state['proc']=subprocess.Popen([renderer_python(),'-u','-m','ifx.render','--master','--output',str(folder)],
                env={**os.environ,'PROMPT':prompt,'IFX_CPU_THREADS':cpu_threads(),'IFX_SELECTED_MEDIA':str(int((folder/'plates.json').exists())),'IFX_CPU_PLAN':'1','IFX_LOCAL_ONLY':'1','IFX_PLAN_AI':'0'},
                cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        state['folder']=folder
        run.config(state='disabled')
        show.config(state='normal')
        bar.start()
        tick()
    run=tk.Button(actions,text='  Render on this PC  ',command=launch,bg=gold,fg=bg,relief='flat',font=('Segoe UI',12,'bold'))
    run.pack(side='left')
    show=tk.Button(actions,text='  Open output folder  ',state='disabled',command=lambda:os.startfile(state['folder']),
                   bg='#343844',fg=ink,relief='flat',font=('Segoe UI',12))
    show.pack(side='right')
    app.mainloop()


if __name__=='__main__':
    main()
