"""Local prompt editor. The renderer is a child process with a fixed argument list."""
import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk, filedialog
from .assets import ROOT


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
    def start_worker():
        if not (ROOT/'device.dat').is_file():
            status.config(text='Run Install.cmd. Pair only if requested.')
            return
        subprocess.Popen([sys.executable.replace('pythonw.exe','python.exe'),'-m','ifx.login'],
                         cwd=ROOT,creationflags=subprocess.CREATE_NEW_CONSOLE)
        status.config(text='Worker launch requested. Check the renderer console for idle or sent.')
    def pick():
        files=filedialog.askopenfilenames(title='One approved still or video per shot, in filename order',
                                        filetypes=[('Approved media','*.png *.jpg *.jpeg *.webp *.mp4 *.mov *.webm')])
        state['plates']=sorted(files)[:15]
        status.config(text=f"{len(state['plates'])} files for the next custom film, sorted by filename. Cancel selection to clear.")
    def example():
        mode.set('film')
        state.pop('plates',None)
        brief.delete('1.0','end')
        brief.insert('1.0','journal test voice=female cut=friction research=off')
        status.config(text='Seven wins example ready. Render to hear the narration.')
    def library():
        folder=ROOT/'out'/'windows'
        folder.mkdir(parents=True,exist_ok=True)
        os.startfile(folder)
    row=tk.Frame(app,bg=bg)
    row.pack(fill='x',padx=36,pady=6)
    for name,fn in [('Start Telegram worker',start_worker),('Telegram renders',library),('Photos + video',pick),('Seven wins',example)]:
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
        folder=ROOT/'out'/'desktop'/time.strftime('%Y%m%d-%H%M%S')
        folder.mkdir(parents=True,exist_ok=True)
        if mode.get()=='film':
            prompt='/film '+prompt.removeprefix('/film ')
        else:
            prompt='Tradebook '+prompt
        if mode.get()=='film' and state.get('plates'):
            import json
            (folder/'plates.json').write_text(json.dumps(state.pop('plates')),encoding='utf8')
        with (folder/'studio.log').open('w',encoding='utf8') as log:
            state['proc']=subprocess.Popen([sys.executable,'-u','-m','ifx.render','--master','--output',str(folder)],
                env={**os.environ,'PROMPT':prompt,'IFX_SELECTED_MEDIA':str(int((folder/'plates.json').exists())),'IFX_CPU_PLAN':'1','IFX_LOCAL_ONLY':'1','IFX_PLAN_AI':'0'},
                cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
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
