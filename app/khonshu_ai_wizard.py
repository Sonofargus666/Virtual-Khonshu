"""User-approved setup dialog. UI work stays on the main thread."""
import queue
import threading
from khonshu_local_ai import recommended, ram_gib, supported

def open_setup(manager):
    import tkinter as tk
    from tkinter import ttk
    root=tk.Tk(); root.title('Argus | Awakening of the Moon'); root.configure(bg='#17121e'); root.resizable(False,False)
    root.attributes('-topmost',True)
    ram=ram_gib(); cancel=threading.Event(); events=queue.Queue(maxsize=8); worker=None
    selected=tk.StringVar(value=manager.choice() or recommended(ram)); status=tk.StringVar(value='Choose how Khonshu should speak. No download starts until you confirm.')
    def label(text, size=11):
        tk.Label(root,text=text,fg='#e4c995',bg='#17121e',font=('Segoe UI',size),wraplength=520,justify='left').pack(anchor='w',padx=22,pady=4)
    label('☾  AWAKENING OF THE MOON',19); label(f'Local AI • {ram:.1f} GB RAM detected' if ram else 'Local AI • RAM not detected')
    label('Light: ~2.6 GB total download. Balanced: ~3.5 GB. Keep 12 GB free. The model runs locally after setup. No account or API key.')
    for value,title in [('light','Light  —  Qwen 2.5 1.5B'),('balanced','Balanced  —  Qwen 2.5 3B'),('existing','Use my existing Ollama + installed model'),('offline','Offline dialogue only — no download')]:
        tk.Radiobutton(root,text=title,variable=selected,value=value,bg='#17121e',fg='#e4c995',selectcolor='#34283e',activebackground='#17121e',activeforeground='white',state='disabled' if value in ('light','balanced') and not supported() else 'normal').pack(anchor='w',padx=22,pady=3)
    if not supported() and selected.get() in ('light','balanced'): selected.set('offline')
    label('Your chat and game progress stay in your local Windows profile. AI responses can be inaccurate.')
    bar=ttk.Progressbar(root,length=520,mode='determinate');bar.pack(padx=22,pady=8)
    tk.Label(root,textvariable=status,bg='#17121e',fg='#e4c995',wraplength=520,justify='left').pack(padx=22,pady=5)
    buttons=tk.Frame(root,bg='#17121e');buttons.pack(pady=14)
    def progress(message,n,total):
        try: events.put_nowait(('progress',message,n,total))
        except queue.Full: pass
    def run(mode):
        try: manager.install(mode,cancel,progress); events.put(('done',))
        except Exception as exc: events.put(('error',str(exc)))
    def finish():
        if worker and worker.is_alive(): cancel.set();status.set('Cancelling setup safely…');return
        root.destroy()
    def begin():
        nonlocal worker
        if worker and worker.is_alive():return
        mode=selected.get()
        if mode in ('offline','existing'):
            try: manager.stop();manager.save(mode);root.destroy()
            except OSError as e:status.set(str(e))
            return
        cancel.clear();confirm.configure(state='disabled'); status.set('Preparing download…')
        worker=threading.Thread(target=run,args=(mode,),daemon=True);worker.start()
    def poll():
        try:
            while True:
                event=events.get_nowait()
                if event[0]=='progress':
                    _,message,n,total=event;status.set(message+(f' — {n*100/total:.0f}%' if total else ''));bar['value']=min(100,n*100/total) if total else 0
                elif event[0]=='done':root.destroy();return
                else:status.set(event[1]+' Choose Offline or retry.');confirm.configure(state='normal');bar['value']=0
        except queue.Empty:pass
        root.after(100,poll)
    confirm=tk.Button(buttons,text='Confirm / Download',command=begin);confirm.pack(side='left',padx=5)
    tk.Button(buttons,text='Cancel / Close',command=finish).pack(side='left',padx=5)
    root.protocol('WM_DELETE_WINDOW',finish);root.after(100,poll);root.mainloop()
    if manager.choice() is None:manager.save('offline')
