"""Tk dashboard; runs on Python 3 with Tk, no pip packages."""
import tkinter as tk
from tkinter import ttk, messagebox
import time
from dataclasses import fields
from ram64 import RAM,Config,CPU,execute

def launch(r):
    root=tk.Tk();root.title('RAM64 | Charge-domain laboratory');root.geometry('1200x780');root.minsize(950,650)
    state={'ram':r,'cpu':None,'wall':time.monotonic(),'running':True,'next_cpu':0,'cpu_run':False}
    root.columnconfigure(1,weight=1);root.rowconfigure(0,weight=1)
    left=ttk.Frame(root,padding=12);left.grid(row=0,column=0,sticky='ns');right=ttk.Frame(root,padding=12);right.grid(row=0,column=1,sticky='nsew');right.columnconfigure(0,weight=1);right.rowconfigure(2,weight=1);right.rowconfigure(5,weight=1)
    ttk.Label(left,text='RAM64 / LAB',font=('TkDefaultFont',17,'bold')).grid(row=0,columnspan=2,sticky='w',pady=(0,10))
    vars={};labels={'bits':'Bits/celda','supply':'V alimentación','low':'V mínimo','high':'V máximo','cap_uf':'Capacitancia µF','leakage_na':'Fuga nA','insulation_gohm':'Aislamiento GΩ','noise_mv':'Ruido σ mV','offset_mv':'Offset mV','adc_bits':'Resolución ADC','dac_bits':'Resolución DAC','resistance_ohm':'R escritura Ω','write_ms':'Escritura ms','read_ms':'Lectura ms','bus_pf':'Bus pF','injection_pc':'Inyección pC','refresh_s':'Refresco s (0=off)','seed':'Semilla'}
    for row,f in enumerate(fields(Config),1):
        ttk.Label(left,text=labels[f.name]).grid(row=row,column=0,sticky='w',pady=2);v=tk.StringVar(value=str(getattr(r.c,f.name)));vars[f.name]=v;ttk.Entry(left,textvariable=v,width=10).grid(row=row,column=1,sticky='e')
    def log(s):
        output.configure(state='normal');output.insert('end',str(s)+'\n');output.see('end');output.configure(state='disabled')
    def apply():
        try:
            c=Config(**{f.name:type(getattr(Config(),f.name))(vars[f.name].get()) for f in fields(Config)}).validate();state.update(ram=RAM(c),cpu=None,cpu_run=False,wall=time.monotonic());log(f'RESET: {c.count} capacitores, {c.levels} niveles, ΔV={c.step*1000:.3f} mV')
        except Exception as e:messagebox.showerror('Configuración',str(e))
    ttk.Button(left,text='Aplicar / reiniciar RAM',command=apply).grid(row=20,columnspan=2,sticky='ew',pady=8)
    def profile(bits,adc,dac):
        for k,v in [('bits',bits),('adc_bits',adc),('dac_bits',dac)]:vars[k].set(str(v))
        apply()
    ttk.Button(left,text='16 celdas / 4 bits',command=lambda:profile(4,10,12)).grid(row=21,columnspan=2,sticky='ew')
    ttk.Button(left,text='8 celdas / 8 bits (experimental)',command=lambda:profile(8,12,12)).grid(row=22,columnspan=2,sticky='ew',pady=3)
    ttk.Button(left,text='7 celdas / 10 bits (experimental)',command=lambda:profile(10,16,16)).grid(row=23,columnspan=2,sticky='ew')
    runvar=tk.BooleanVar(value=True)
    ttk.Checkbutton(left,text='Tiempo real / refresco',variable=runvar).grid(row=24,columnspan=2,sticky='w',pady=7)
    speed=tk.DoubleVar(value=1.0);ttk.Label(left,text='Velocidad de simulación ×').grid(row=25,columnspan=2,sticky='w');ttk.Scale(left,from_=.1,to=10,variable=speed).grid(row=26,columnspan=2,sticky='ew')
    status=tk.StringVar();ttk.Label(right,textvariable=status,font=('TkDefaultFont',13,'bold')).grid(row=0,column=0,sticky='w');word=tk.StringVar();ttk.Label(right,textvariable=word,font=('TkFixedFont',16,'bold')).grid(row=1,column=0,sticky='w',pady=8)
    cv=tk.Canvas(right,bg='#101824',highlightthickness=0,height=300);cv.grid(row=2,column=0,sticky='nsew')
    ctrl=ttk.Frame(right);ctrl.grid(row=3,column=0,sticky='ew',pady=8);ctrl.columnconfigure(1,weight=1)
    cmd=tk.StringVar(value='WORD 0x0123456789ABCDEF');ttk.Label(ctrl,text='Comando').grid(row=0,column=0);entry=ttk.Entry(ctrl,textvariable=cmd);entry.grid(row=0,column=1,sticky='ew',padx=8)
    def command():
        try:
            state['cpu_run']=False;line=cmd.get();log('> '+line);result=execute(state['ram'],line);log(result if result is not None else '')
        except Exception as e:log('ERROR: '+str(e))
    ttk.Button(ctrl,text='Ejecutar',command=command).grid(row=0,column=2);entry.bind('<Return>',lambda _:command())
    def cpu_load():
        try:state['cpu']=CPU(state['ram']);state['cpu'].load();state['cpu_run']=False;log('CPU: programa cargado en las 8 posiciones de RAM')
        except Exception as e:log('ERROR: '+str(e))
    def cpu_step():
        try:
            if state['cpu'] is None:cpu_load()
            cpu=state['cpu'];log(cpu.step());
            if cpu.halted:state['cpu_run']=False;log('RAM[7] = '+str(cpu.ram.read_bits(56,8)))
        except Exception as e:state['cpu_run']=False;log('ERROR: '+str(e))
    def cpu_run():cpu_load();state['cpu_run']=True;state['next_cpu']=time.monotonic()
    buttons=ttk.Frame(right);buttons.grid(row=4,column=0,sticky='ew');
    for title,fn in [('Cargar CPU',cpu_load),('Paso',cpu_step),('Ejecutar CPU',cpu_run),('Refresco',lambda:quick('REFRESH')),('PUSH A5',lambda:quick('PUSH 0xA5')),('POP',lambda:quick('POP')),('Ayuda',lambda:quick('HELP'))]:ttk.Button(buttons,text=title,command=fn).pack(side='left',padx=2)
    def quick(line):cmd.set(line);command()
    output=tk.Text(right,height=9,wrap='word',font=('TkFixedFont',10),state='disabled');output.grid(row=5,column=0,sticky='nsew',pady=(8,0))
    mapframe=ttk.Frame(right);mapframe.grid(row=6,column=0,sticky='ew',pady=6);b=tk.StringVar(value='0');cell=tk.StringVar(value='0');slot=tk.StringVar(value='0')
    for title,var in [('Bit lógico 0–63',b),('Celda (base 0)',cell),('Slot (base 0)',slot)]:ttk.Label(mapframe,text=title).pack(side='left',padx=3);ttk.Entry(mapframe,textvariable=var,width=4).pack(side='left')
    ttk.Button(mapframe,text='Reasignar',command=lambda:quick(f'MAP {b.get()} {cell.get()} {slot.get()}')).pack(side='left',padx=5)
    def draw():
        rr=state['ram'];c=rr.c;w=max(100,cv.winfo_width());h=max(100,cv.winfo_height());cv.delete('all');cols=min(16,c.count);rows=(c.count+cols-1)//cols;cw=w/cols;rh=h/rows
        for i,v in enumerate(rr.v):
            row,col=divmod(i,cols);x=col*cw+4;y=row*rh+4;bh=max(10,rh-57);bw=max(5,cw-8);bot=y+bh+14;d=rr.decode(v);margin=c.step/2-abs(v-rr.target(d));color='#43d4aa' if margin>c.step*.15 else '#ffae55';cv.create_text(x+bw/2,y+7,text=f'C{i+1:02}',fill='#c5d4e7',font=('TkDefaultFont',9));cv.create_rectangle(x+2,y+14,x+bw-2,bot,outline='#43526a');cv.create_rectangle(x+3,bot-bh*v/c.supply,x+bw-3,bot,fill=color,outline='');cv.create_text(x+bw/2,bot+11,text=f'{v:.3f} V',fill='white',font=('TkFixedFont',8));cv.create_text(x+bw/2,bot+25,text=f'{d:X}',fill='#c5d4e7',font=('TkFixedFont',9))
        status.set(f'{c.count} C  |  {c.bits} bits/C  |  Δ {c.step*1000:.2f} mV  |  t={rr.t:.2f} s  |  refresh {rr.refresh_count}  |  FIFO {rr.queued}/8  |  stack {rr.stack}/64')
        word.set(f'RAM (sonda ideal)  0x{rr.peek_word():016X}');
    def tick():
        now=time.monotonic();elapsed=now-state['wall'];state['wall']=now
        try:
            if runvar.get():state['ram'].advance(min(elapsed,.25)*speed.get())
            if state['cpu_run'] and now>=state['next_cpu']:cpu_step();state['next_cpu']=now+.45
            draw()
        except Exception as e:log('ERROR: '+str(e));runvar.set(False)
        root.after(80,tick)
    log('Comandos: WORD, READ, WRITE, BIT, GET, MAP, PUSH, POP, ENQ, DEQ, WAIT, REFRESH, DUMP, CPU, ASSERT. La gráfica no lee el ADC; los comandos sí.');tick();root.mainloop()
