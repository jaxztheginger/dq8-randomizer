#!/usr/bin/env python3
"""Window for the Dragon Quest VIII randomizer (Windows and Linux). Also holds the Linux setup and uninstall windows."""
import json, os, random, shutil, subprocess, sys, threading, time
import tkinter as tk, tkinter.font as tkfont
from tkinter import ttk, filedialog, messagebox
import dq8rando as R

NAME='DQ8 Randomizer'; TITLE='Dragon Quest VIII Randomizer'; VERSION='1.4'; WIN=os.name=='nt'; FROZEN=getattr(sys,'frozen',False)
BASE=os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__)); GAMES='Randomized Games'; SPOILERS='Spoiler Lists'; PARTS='randomizer_files'
FILES=getattr(sys,'_MEIPASS',os.path.join(BASE,'packaging'))
BG,PANEL,LINE,FG,DIM,GOLD,INK,BAD,GOOD='#101a33','#1a2747','#3a4a78','#f2f4fb','#aab5d3','#f5c542','#1c1600','#ff9d8a','#8fe0a0'

CARDS=[('balance','Full Balance','Everything is swapped for something of similar worth. Close to the normal difficulty.'),
       ('peak','Peak Randomization','Anything can be anywhere, with enemies scaled to where you meet them. Fun and challenging.'),
       ('chaos','Utter Chaos','Full send. New loot, wild monsters, a strange new cast, and doors that lead who knows where. The story can still be finished.'),
       ('luck','Good Luck','No gear, no scaling, no mercy. Every road, key, price, and hero is up to the dice. It can be finished. Nobody said by you.')]
C=lambda key,label,*choices:(key,label,choices)
PAGES=[('Heroes',[
          C('gear','Starting gear',('off','Original'),('balanced','Random, about as strong as the original'),('random','Fully random'),('none','None at all')),
          C('gear_cursed','Cursed gear can appear'),C('gear_fill','Also fill empty equipment slots'),C('gear_resale','Limit resale price, so lucky gear is not free money'),
          C('skills','Skill trees',('off','Original'),('order','Same skills in a new order'),('mixed','Any skill in any of the hero\'s trees')),
          C('spells','Spells from leveling up',('off','Original'),('levels','Learned at different levels'),('swap','Hero, Jessica and Angelo trade spells')),
          C('party','Heroes trade weapon types, the skills that go with them, and what armor they can wear'),C('growth','Heroes trade how their stats grow')]),
       ('Loot',[C('loot','Chests, pots, and field items',('off','Original'),('similar','Trade places with something of similar worth'),('shuffle','Trade places with anything'),('chaos','Brand new items from the whole game')),
          C('keys','Key items hide in treasure chests')]),
       ('Shops and prizes',[C('shops','What shops sell',('off','Original'),('similar','Similar items for the price'),('random','Any gear or item'),('chaos','Anything, gear and items mixed')),C('shops_cursed','Cursed gear can appear'),C('shop_basics','Healing and Holy Water always stay on sale where they normally are'),
          C('prizes','Casino and mini medal prizes',('off','Original'),('similar','Something of similar worth'),('shuffle','Prizes trade places'),('random','Anything from the whole game')),
          C('alchemy','Alchemy pot results',('off','Original'),('similar','Something of similar worth'),('shuffle','Results trade places'),('random','Anything from the whole game')),
          C('prices','Random shop prices'),C('inns','Random inn prices')]),
       ('Enemies and drops',[
          C('monsters','Monsters',('off','Original'),('similar','Trade places with monsters of similar level'),('random','Trade places with any monster')),
          C('strength','Monster strength',('area','Fits the area'),('wild','Swings from half to double the area\'s level'),('original','No scaling (you may get stuck!)')),
          C('difficulty','Difficulty'),
          C('drops','Monster drops',('off','Original'),('similar','Trade places with items of similar worth'),('shuffle','Trade places with anything'),('chaos','Brand new items from the whole game')),
          C('infamous','Infamous monsters',('off','Original'),('asis','Trade places, at their own strength'),('fitted','Trade places, strength fits the new place')),
          C('tricks','Monsters learn each other\'s spells and moves'),
          C('metals','Metal slimes trade places too'),C('mimics','Mimics trade places too'),
          C('danger','Danger monsters (rare)'),C('rewards','Random experience and gold')]),
       ('Bosses',[
          C('bosses','Bosses',('off','Original'),('similar','Trade places with bosses from nearby in the story'),('random','Trade places with any boss')),
          C('boss_strength','Boss strength',('story','Fits the point in the story'),('wild','A bit stronger or weaker by chance'),('original','No scaling (you may get stuck!)')),
          C('finale','The final battle',('off','Original'),('bosses','Another story boss, as strong as the final boss'),('anyone','Anyone at all, as strong as the final boss')),
          C('twins','Some bosses bring a twin (each is half as strong)'),
          C('arena','New rival teams in the monster arena')]),
       ('World',[
          C('folk','Townsfolk',('off','Original'),('people','Look like other people'),('anyone','Look like anyone, even monsters')),
          C('doors','Doors of houses and shops',('off','Original'),('similar','Lead to a similar place somewhere else'),('random','Lead anywhere')),
          C('sizes','Giants and dwarves',('off','Off'),('monsters','Monsters'),('people','People'),('both','Everyone but the heroes')),
          C('colours','New colours',('off','Off'),('monsters','Monsters (they lose HD textures)')),
          C('music','Songs trade places'),C('zones','Roads, gates, and dungeon entrances lead anywhere')])]
NEEDS={'gear_cursed':'gear','gear_fill':'gear','gear_resale':'gear','shops_cursed':'shops','strength':'monsters','metals':'monsters','danger':'monsters','mimics':'monsters','shop_basics':'shops','boss_strength':'bosses','twins':'bosses'}
NOTES={'World':'People keep their words and their shops. Rooms the story needs never move, and every way leads back to where you came from. With mixed roads, you may have to cross a dungeon to reach a town. The spoiler list has a map of it.','Loot':'Orbs and most story items always stay where they belong. Hidden keys are always in reach before you need them, but people still talk as if they had handed you the original.','Shops and prizes':'Prices belong to the shelf, not the item. Random prices run from pocket change to a fortune, so an inn can cost more than a sword.',
       'Bosses':'Key items still drop, and the story goes on as normal. The tutorial fight never changes, and the ending stays the ending. With somebody else in the final battle, forget about praying to the sceptre: just hit them.'}

def clean_env():
    """Other programs must not pick up the libraries bundled with this one."""
    e=dict(os.environ)
    if FROZEN and not WIN:
        for k in ('LD_LIBRARY_PATH','TCL_LIBRARY','TK_LIBRARY'):
            old=e.pop(k+'_ORIG',None); e.pop(k,None)
            if old: e[k]=old
    return e
def open_path(p):
    try: os.startfile(p) if WIN else subprocess.Popen(['xdg-open',p],env=clean_env(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except OSError as e: messagebox.showerror(TITLE,f'Could not open {p}\n\n{e}')

class Base(tk.Tk):
    """Shared looks: the same dark blue window on both systems."""
    def __init__(s,title):
        if WIN:
            import ctypes
            try: ctypes.windll.shcore.SetProcessDpiAwareness(1); ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('DQ8Randomizer')
            except (OSError,AttributeError): pass
        super().__init__(className=NAME.replace(' ','')); s.withdraw(); s.title(title); s.configure(bg=BG); s.k=max(1.0,s.winfo_fpixels('1i')/96)
        room=max(.75,(s.winfo_screenheight()-90)/912)                 # the main window is about 912 high at normal size
        if room<s.k: s.k=room; s.tk.call('tk','scaling',room*96/72)    # small screen or large text: shrink to fit
        fam=tkfont.nametofont('TkDefaultFont').actual('family') if not WIN else 'Segoe UI'
        for n in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont'): tkfont.nametofont(n).configure(family=fam,size=10)
        s.bold=(fam,11,'bold'); s.big=(fam,17,'bold'); s.small=(fam,9)
        try: s.icon=tk.PhotoImage(file=os.path.join(FILES,'icon.png')); s.iconphoto(True,s.icon)
        except tk.TclError: pass
        p=s.px; t=ttk.Style(s); t.theme_use('clam')
        t.configure('.',background=BG,foreground=FG,bordercolor=LINE,lightcolor=PANEL,darkcolor=PANEL,troughcolor=PANEL,fieldbackground=PANEL,insertcolor=FG,selectbackground=LINE,selectforeground=FG,focuscolor=GOLD)
        t.map('.',foreground=[('disabled','#66739a')])
        t.configure('P.TFrame',background=PANEL)
        for n,bg,fg in (('TLabel',BG,FG),('Dim.TLabel',BG,DIM),('P.TLabel',PANEL,FG),('PDim.TLabel',PANEL,DIM)): t.configure(n,background=bg,foreground=fg)
        t.configure('TButton',background='#2b3b68',foreground=FG,padding=(p(12),p(5)),borderwidth=1); t.map('TButton',background=[('disabled',PANEL),('pressed',LINE),('active','#374a80')],bordercolor=[('focus',GOLD)])
        t.configure('Go.TButton',background=GOLD,foreground=INK,font=s.bold,padding=(p(12),p(9))); t.map('Go.TButton',background=[('disabled','#5b5432'),('pressed','#d9a92a'),('active','#ffd768')],foreground=[('disabled','#b0a87e')],bordercolor=[('focus',FG)])
        t.configure('Horizontal.TScale',background='#2b3b68',troughcolor='#223158',bordercolor=LINE,sliderlength=p(16)); t.map('Horizontal.TScale',background=[('disabled',PANEL),('active',GOLD),('focus',GOLD)])
        t.configure('TEntry',padding=p(5)); t.map('TEntry',fieldbackground=[('readonly',PANEL)],bordercolor=[('focus',GOLD)])
        t.configure('TCombobox',padding=p(4),arrowcolor=FG,arrowsize=p(15),background='#2b3b68'); t.map('TCombobox',fieldbackground=[('readonly','#223158')],foreground=[('disabled','#66739a'),('readonly',FG)],selectbackground=[('readonly','#223158')],selectforeground=[('disabled','#66739a'),('readonly',FG)],bordercolor=[('focus',GOLD)],background=[('active','#374a80')])
        for a,b in (('background','#223158'),('foreground',FG),('selectBackground',GOLD),('selectForeground',INK),('font','TkDefaultFont')): s.option_add('*TCombobox*Listbox.'+a,b)
        t.configure('TNotebook',background=BG,borderwidth=1,tabmargins=0); t.configure('TNotebook.Tab',background=BG,foreground=DIM,padding=(p(13),p(6)),borderwidth=1,lightcolor=BG,bordercolor=LINE)
        t.map('TNotebook.Tab',background=[('selected',PANEL),('active','#223158')],foreground=[('selected',FG)],padding=[('selected',(p(13),p(6)))],expand=[('selected',(0,0,0,0))],lightcolor=[('selected',PANEL)],bordercolor=[('selected',LINE)])
        t.configure('Horizontal.TProgressbar',background=GOLD,troughcolor=PANEL,thickness=p(14))
        s.ticks=[s.tick(on,off) for on,off in ((0,0),(1,0),(0,1),(1,1))]; a,b,c,d=s.ticks
        t.element_create('Tick.indicator','image',a,('disabled','selected',d),('disabled',c),('selected',b),sticky='w',width=p(25))
        t.layout('TCheckbutton',[('Checkbutton.focus',{'sticky':'nswe','children':[('Checkbutton.padding',{'sticky':'nswe','children':[('Tick.indicator',{'side':'left','sticky':''}),('Checkbutton.label',{'side':'left','sticky':'nswe'})]})]})])
        t.configure('TCheckbutton',background=PANEL,padding=p(2)); t.map('TCheckbutton',background=[('active',PANEL)]); t.configure('Plain.TCheckbutton',background=BG); t.map('Plain.TCheckbutton',background=[('active',BG)])
        s.unbind_class('TCombobox','<MouseWheel>'); s.unbind_class('TCombobox','<Button-4>'); s.unbind_class('TCombobox','<Button-5>')   # scrolling must not change a setting
        s.bind_class('TEntry','<Control-a>',lambda e:(e.widget.select_range(0,'end'),e.widget.icursor('end'),'break')[2])
    def px(s,n): return round(n*s.k)
    def tick(s,on,off):
        n=s.px(16); im=tk.PhotoImage(width=n+s.px(8),height=n); edge='#4a5678' if off else DIM; fill=('#5b5432' if off else GOLD) if on else PANEL
        im.put(edge,to=(0,0,n,n)); im.put(fill,to=(1,1,n-1,n-1))
        if on:
            for i in range(n):
                x=i/(n-1); y=.5+(x-.2)*1.05 if x<.42 else .73-(x-.42)*1.15
                if .2<=x<=.82: im.put(INK,to=(i,max(1,round((y-.09)*n)),i+1,round((y+.09)*n)+1))
        return im
    def show(s):
        s.update_idletasks(); w,h=s.winfo_reqwidth(),s.winfo_reqheight(); s.geometry(f'+{max(0,(s.winfo_screenwidth()-w)//2)}+{max(0,(s.winfo_screenheight()-h)//2-s.px(20))}'); s.resizable(False,False); s.least=(w,h); s.deiconify(); s.update()
    def ask(s,kind,start,title):
        """File or folder dialog; on Linux the desktop's own one where there is one."""
        start=start if start and os.path.exists(start) else os.path.expanduser('~'); d=start if os.path.isdir(start) else os.path.dirname(start)
        tool=None if WIN else shutil.which('kdialog') if 'KDE' in os.environ.get('XDG_CURRENT_DESKTOP','') and shutil.which('kdialog') else shutil.which('zenity')
        if tool:
            if tool.endswith('zenity'): c=[tool,'--file-selection','--title='+title,'--filename='+d+'/']+(['--directory'] if kind=='dir' else ['--file-filter=PS2 game (*.iso) | *.iso *.ISO','--file-filter=All files | *'])
            else: c=[tool,'--title',title]+(['--getexistingdirectory',d] if kind=='dir' else ['--getopenfilename',d,'*.iso *.ISO|PS2 game (*.iso)'])
            try:
                p=subprocess.Popen(c,env=clean_env(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
                while p.poll() is None: s.update(); time.sleep(.02)
                if p.returncode in (0,1): return p.stdout.read().decode('utf-8','surrogateescape').rstrip('\n')
            except OSError: pass
        r=filedialog.askdirectory(parent=s,initialdir=d,title=title) if kind=='dir' else filedialog.askopenfilename(parent=s,initialdir=d,title=title,filetypes=[('PS2 game','*.iso *.ISO'),('All files','*')])
        return os.path.normpath(r) if r else ''

class Card(tk.Frame):
    def __init__(s,parent,app,key,title,text):
        p=app.px; super().__init__(parent,bg=PANEL,highlightthickness=p(2),highlightbackground=LINE,highlightcolor=FG,takefocus=1,cursor='hand2'); s.app,s.key=app,key
        s.t=tk.Label(s,text=title,font=app.bold,bg=PANEL,fg=FG); s.t.pack(anchor='w',padx=p(12),pady=(p(9),p(3)))
        s.d=tk.Label(s,text=text,bg=PANEL,fg=DIM,wraplength=p(220),justify='left',font=app.small); s.d.pack(anchor='w',padx=p(12),pady=(0,p(10)))
        for w in (s,s.t,s.d): w.bind('<Button-1>',lambda e:app.pick(key))
        for k in ('<space>','<Return>'): s.bind(k,lambda e:app.pick(key))
    def mark(s,on):
        c='#2c3b63' if on else PANEL
        for w in (s,s.t,s.d): w.configure(bg=c)
        s.configure(highlightbackground=GOLD if on else LINE,highlightcolor='#ffe08a' if on else FG); s.t.configure(fg=GOLD if on else FG); s.d.configure(fg=FG if on else DIM)

class Tip:
    """A short explanation that shows while the mouse rests on something."""
    def __init__(s,app,text,*on):
        s.app,s.text,s.box,s.due=app,text,None,None
        for w in on:
            w.bind('<Enter>',s.soon,add='+')
            for e in ('<Leave>','<ButtonPress>','<Destroy>'): w.bind(e,s.hide,add='+')
    def soon(s,e): s.hide(); s.due=s.app.after(450,s.show,e.widget)
    def show(s,w):
        s.due=None; p=s.app.px; b=s.box=tk.Toplevel(s.app,bg=GOLD); b.withdraw(); b.overrideredirect(True)
        tk.Label(b,text=s.text,bg=PANEL,fg=FG,font=s.app.small,justify='left',wraplength=p(380),padx=p(10),pady=p(8)).pack(padx=1,pady=1)
        b.update_idletasks(); x=min(w.winfo_rootx(),b.winfo_screenwidth()-b.winfo_reqwidth()-p(8)); y=w.winfo_rooty()-b.winfo_reqheight()-p(6)
        if y<0: y=w.winfo_rooty()+w.winfo_height()+p(6)
        b.geometry(f'+{max(0,x)}+{y}'); b.deiconify(); b.lift()
    def hide(s,e=None):
        if s.due: s.app.after_cancel(s.due); s.due=None
        if s.box: s.box.destroy(); s.box=None
HARD_TIP=('How strongly monsters and bosses answer the gear and shops this seed gives you. A lucky start means tougher monsters, a poor one means weaker monsters.\n\n'
          '0 ignores your gear: a lucky start makes the early game very easy. On Normal, early fights cost about as much HP as in the original game, and good gear still makes you stronger later.\n\n'
          'The start can feel a little off, depending on your gear: regular monsters may seem too easy, with the odd critical hit that really hurts. It catches up as you play, and bosses and infamous monsters are the real challenge.')
DANGER_TIP=('In some areas after the first one, a monster keeps its own, much higher strength and rewards. It always comes alone, in about 1 of 30 fights where it lives. Run, or try your luck!\n\n'
          'Needs "Trade places with any monster" and a monster strength other than "No scaling". The spoiler list shows who and at what level.')
SKIP_TIP=('Skips the long opening cutscene. After you name your Hero, the game goes straight to the tutorial clearing with you in control.\n\n'
          'Note: the screen may stay black for several seconds while the clearing loads. This is normal.')

def upgrade(o):
    """Options saved by an older version: a style stays that style, and what is new stays Original in custom settings."""
    if any(k not in R.SETTINGS or v not in R.SETTINGS[k] for k,v in o.items()): return dict(R.PRESETS['peak'])
    if set(o)==set(R.SETTINGS): return o
    for n,p in R.PRESETS.items():
        old={**p,'gear_cursed':True,'shops_cursed':True} if n=='peak' else p         # up to 1.2 Peak came with cursed gear
        if any(all(x[k]==v or k=='difficulty' for k,v in o.items()) for x in (p,old)): return dict(p)
    return {**{k:'off' if 'off' in c else c[0] for k,c in R.SETTINGS.items()},**o}
class Cancelled(Exception): pass

class Window(Base):
    def __init__(s,base=BASE):
        super().__init__(TITLE); s.base=base; s.cfg=os.path.join(base,'settings.json'); p=s.px; s.busy=False; s.stop=False; s.good=False; s.asking=False; s.frac=0; s.result=None; s.game=s.spoiler=None
        s.source=''; s.out=os.path.join(base,GAMES); s.opt=dict(R.PRESETS['peak']); s.v_old=tk.BooleanVar(value=False); s.v_skip=tk.BooleanVar(value=False); s.load()
        f=ttk.Frame(s,padding=(p(20),p(14),p(20),p(16))); f.pack(fill='both',expand=True); f.columnconfigure(1,weight=1); s.locked=[]
        ttk.Label(f,text=TITLE,font=s.big,foreground=GOLD).grid(row=0,column=0,columnspan=3,sticky='w',pady=(0,p(10)))
        s.v_src=tk.StringVar(); s.v_out=tk.StringVar(value=s.out); s.v_seed=tk.StringVar()
        for r,lab,var,cmd in ((1,'Your game (.iso)',s.v_src,s.choose_iso),(3,'Save games in',s.v_out,s.choose_out)):
            ttk.Label(f,text=lab).grid(row=r,column=0,sticky='w',padx=(0,p(12)),pady=p(3)); e=ttk.Entry(f,textvariable=var,state='readonly'); e.grid(row=r,column=1,sticky='ew',pady=p(3)); var.trace_add('write',lambda *_,e=e:s.after_idle(e.xview_moveto,1)); s.after(300,e.xview_moveto,1)   # show the end of a long path
            b=ttk.Button(f,text='Choose...',command=cmd); b.grid(row=r,column=2,sticky='e',padx=(p(8),0),pady=p(3)); s.locked.append(b)
            if r==1: s.first=b
        s.check=ttk.Label(f,text='',style='Dim.TLabel',font=s.small,wraplength=p(600)); s.check.grid(row=2,column=1,columnspan=2,sticky='w',pady=(0,p(5)))
        c=ttk.Frame(f); c.grid(row=4,column=0,columnspan=3,sticky='ew',pady=(p(12),p(10))); s.cards={}
        for i,(k,t,d) in enumerate(CARDS): c.columnconfigure(i,weight=1,uniform='c'); w=s.cards[k]=Card(c,s,k,t,d); w.grid(row=0,column=i,sticky='nsew',padx=(p(10) if i else 0,0))
        s.which=ttk.Label(f,style='Dim.TLabel'); s.which.grid(row=5,column=0,columnspan=3,sticky='w',pady=(0,p(5)))
        nb=ttk.Notebook(f); nb.grid(row=6,column=0,columnspan=3,sticky='ew'); s.w={}; s.v={}
        for name,rows in PAGES:
            g=ttk.Frame(nb,style='P.TFrame',padding=(p(14),p(10))); nb.add(g,text=name); g.columnconfigure(1,weight=1); y=0; side=0
            for key,label,choices in rows:
                v=s.v[key]=tk.StringVar() if choices else tk.IntVar() if key=='difficulty' else tk.BooleanVar()
                if key=='difficulty':
                    lab=ttk.Label(g,text=label,style='P.TLabel'); lab.grid(row=y,column=0,sticky='w',padx=(0,p(14)),pady=p(3)); r=ttk.Frame(g,style='P.TFrame'); r.grid(row=y,column=1,sticky='w',pady=p(3)); y+=1; s.hard=[]
                    w=ttk.Scale(r,from_=0,to=10,length=p(150),command=lambda x:s.slide(round(float(x)))); w.pack(side='left'); s.v_hard=tk.StringVar(); ttk.Label(r,textvariable=s.v_hard,style='P.TLabel',width=13).pack(side='left',padx=p(8))
                    w.bind('<Left>',lambda e:(s.slide(s.v['difficulty'].get()-1),'break')[1]); w.bind('<Right>',lambda e:(s.slide(s.v['difficulty'].get()+1),'break')[1])
                    for n in (3,5,7): b=ttk.Button(r,text=R.DIFFICULTY[n],width=8,command=lambda n=n:s.slide(n)); b.pack(side='left',padx=(0,p(4))); s.hard.append(b)
                    Tip(s,HARD_TIP,lab,w)
                elif choices:
                    ttk.Label(g,text=label,style='P.TLabel').grid(row=y,column=0,sticky='w',padx=(0,p(14)),pady=p(3)); names=[b for a,b in choices]
                    w=ttk.Combobox(g,textvariable=v,values=names,state='readonly',width=44); w.bind('<<ComboboxSelected>>',lambda e:(e.widget.selection_clear(),s.changed())); w.grid(row=y,column=1,sticky='w',pady=p(3)); y+=1
                elif key=='danger': w=ttk.Checkbutton(g,text=label,variable=v,command=s.changed); w.grid(row=y-1,column=1,sticky='w',padx=(p(270),0),pady=p(3)); Tip(s,DANGER_TIP,w)
                elif key=='mimics': w=ttk.Checkbutton(g,text=label,variable=v,command=s.changed); w.grid(row=y-1,column=1,sticky='w',padx=(p(90),0),pady=p(3))
                else:
                    w=ttk.Checkbutton(g,text=label,variable=v,command=s.changed); w.grid(row=y,column=0,columnspan=2,sticky='w',pady=p(3)); y+=1
                s.w[key]=w
            if name in NOTES: ttk.Label(g,text=NOTES[name],style='PDim.TLabel',font=s.small).grid(row=y,column=0,columnspan=2,sticky='w',pady=(p(6),0))
        r=ttk.Frame(f); r.grid(row=7,column=0,columnspan=3,sticky='ew',pady=(p(12),p(10))); ttk.Label(r,text='Seed').pack(side='left',padx=(0,p(8)))
        s.e_seed=ttk.Entry(r,textvariable=s.v_seed,width=20); s.e_seed.pack(side='left'); b=ttk.Button(r,text='New seed',command=s.dice); b.pack(side='left',padx=p(8)); s.locked+=[b,s.e_seed]
        ttk.Label(r,text='The same seed and settings always make the same game.',style='Dim.TLabel',font=s.small).pack(side='left')
        r=ttk.Frame(f); r.grid(row=8,column=0,columnspan=3,sticky='ew',pady=(0,p(4)))
        a=ttk.Checkbutton(r,text='Skip the opening cutscene',variable=s.v_skip,style='Plain.TCheckbutton',command=s.save); a.pack(side='left'); s.locked.append(a)
        b=ttk.Label(r,text='A new game starts in the clearing. Does not change what a seed gives you.',style='Dim.TLabel',font=s.small); b.pack(side='left',padx=p(8)); Tip(s,SKIP_TIP,a,b)
        r=ttk.Frame(f); r.grid(row=9,column=0,columnspan=3,sticky='ew',pady=(0,p(10)))
        a=ttk.Checkbutton(r,text='Delete my older randomized games when the new one is ready',variable=s.v_old,style='Plain.TCheckbutton',command=s.save); a.pack(side='left')
        b=ttk.Button(r,text='Delete all randomized games...',command=s.delete_all); b.pack(side='right'); s.locked+=[a,b]
        s.go=ttk.Button(f,text='Randomize!',style='Go.TButton',command=s.start); s.go.grid(row=10,column=0,columnspan=3,sticky='ew')
        s.foot=ttk.Frame(f); s.foot.grid(row=11,column=0,columnspan=3,sticky='new',pady=(p(8),0)); f.rowconfigure(11,weight=1)
        s.bar=ttk.Progressbar(s.foot,maximum=1.0); s.msg=ttk.Label(s.foot,wraplength=p(720),justify='left'); s.msg.pack(anchor='w'); s.links=ttk.Frame(s.foot)
        for t,fn in (('Open games folder',lambda:open_path(os.path.dirname(s.game))),('Open spoiler list',lambda:open_path(s.spoiler))): ttk.Button(s.links,text=t,command=fn).pack(side='left',padx=(0,p(8)))
        s.protocol('WM_DELETE_WINDOW',s.closing); s.dice(); s.show_opt(); s.set_source(s.source)
        s.update_idletasks(); f.rowconfigure(11,minsize=2*tkfont.nametofont('TkDefaultFont').metrics('linespace')+s.links.winfo_reqheight()+p(24))   # room for a two-line message and the buttons, at any text size
        s.show(); s.resizable(True,True); s.fit(); f.bind('<Configure>',s.fit); (s.go if s.good else s.first).focus_set()
    def fit(s,e=None):
        """Text follows the width of the window, and the window never gets too small for what is in it."""
        s.msg.configure(wraplength=max(s.px(300),s.foot.winfo_width()-s.px(4))); s.check.configure(wraplength=max(s.px(300),s.foot.winfo_width()-s.px(140)))
        for c in s.cards.values(): c.d.configure(wraplength=max(s.px(150),c.winfo_width()-s.px(32)))
        s.update_idletasks(); w,h=s.least; h=max(h,s.winfo_reqheight()); s.minsize(w,h)
        if s.winfo_height()<h and s.winfo_height()>1: s.geometry(f'{max(w,s.winfo_width())}x{h}')
    # settings that are remembered
    def load(s):
        try:
            with open(s.cfg,encoding='utf-8') as f: d=json.load(f)
            s.source=str(d.get('source') or ''); s.out=str(d.get('out') or s.out); o=d.get('options') or {}
            if o: s.opt=upgrade(o)
            s.v_old.set(d.get('delete_old') is True); s.v_skip.set(d.get('skip_intro') is True)
        except (OSError,ValueError,AttributeError,TypeError): pass
    def save(s):
        try:
            with open(s.cfg,'w',encoding='utf-8') as f: json.dump({'source':s.source,'out':'' if s.out==os.path.join(s.base,GAMES) else s.out,'options':s.opt,'delete_old':s.v_old.get(),'skip_intro':s.v_skip.get()},f,indent=1)
        except OSError: pass
    # choosing files
    def choose(s,*a):
        if s.busy or s.asking: return ''
        s.asking=True; [w.state(['disabled']) for w in s.locked+[s.go]]
        try: return s.ask(*a)
        finally:
            s.asking=False; [w.state(['!disabled']) for w in s.locked]; s.go.state(['!disabled' if s.good else 'disabled'])
    def choose_iso(s):
        p=s.choose('file',s.source,'Choose your Dragon Quest VIII .iso')
        if p: s.set_source(p); s.save()
    def choose_out(s):
        p=s.choose('dir',s.out,'Choose where to save randomized games')
        if p: s.out=p; s.v_out.set(p); s.save()
    def set_source(s,p):
        s.source=p; s.v_src.set(p); s.good=False
        if not p: text,c='Choose your own US copy of the game. It is only read, never changed.',DIM
        else:
            s.check.configure(text='Checking...',foreground=DIM); s.update_idletasks()
            try: R.open_game(p).f.close(); s.good=True; text,c='Original US version found. It is only read, never changed.',GOOD
            except SystemExit as e: text,c=str(e),BAD
            except OSError as e: text,c=f'That file could not be read: {e.strerror}',BAD
        s.check.configure(text=text,foreground=c); s.go.state(['!disabled' if s.good else 'disabled'])
    # options
    def dice(s): s.v_seed.set(str(random.SystemRandom().randrange(10**9)))
    def labels(s,key): return next(dict(c) for _,rows in PAGES for k,_,c in rows if k==key)
    def show_opt(s):
        s.v['difficulty'].set(s.opt['difficulty']); s.w['difficulty'].set(s.opt['difficulty'])
        for k,v in s.v.items(): v.set(s.labels(k)[s.opt[k]] if isinstance(v,tk.StringVar) else s.opt[k])
        s.refresh()
    def slide(s,n):
        n=max(0,min(10,n))
        if n!=s.v['difficulty'].get(): s.v['difficulty'].set(n); s.changed()
        if s.w['difficulty'].get()!=n: s.w['difficulty'].set(n)      # setting it calls this again
    def refresh(s):
        o=s.opt; unscaled=o['monsters']!='off' and o['strength']=='original'; n=o['difficulty']; s.v_hard.set(f'{n} of 10'+(f' {R.DIFFICULTY[n]}' if n in R.DIFFICULTY else ''))
        for k,on in NEEDS.items(): s.w[k].state(['disabled' if o[on]=='off' else '!disabled'])
        s.w['danger'].state(['disabled' if o['monsters']!='random' or unscaled else '!disabled'])
        for w in [s.w['difficulty']]+s.hard: w.state(['disabled' if unscaled else '!disabled'])
        name=R.preset_of(s.opt)
        for k,c in s.cards.items(): c.mark(k==name)
        s.which.configure(text='Fine-tune it, if you like:' if name!='custom' else 'Fine-tuned: using your own custom settings. Pick a style above to reset them.')
    def pick(s,k):
        if not s.busy: s.cards[k].focus_set(); s.opt=dict(R.PRESETS[k]); s.show_opt()
    def changed(s):
        s.opt={k:{b:a for a,b in s.labels(k).items()}[v.get()] if isinstance(v,tk.StringVar) else v.get() for k,v in s.v.items()}; s.refresh()
    # making a game
    def say(s,text,color=FG): s.msg.configure(text=text,foreground=color)
    def start(s):
        if s.busy: s.stop=True; s.go.state(['disabled']); s.say('Stopping...'); return
        s.links.pack_forget(); t=s.v_seed.get().strip()
        if not (t.isascii() and t.isdigit() and len(t)<19): s.say('The seed must be a whole number, up to 18 digits.',BAD); return
        skip=s.v_skip.get()
        if not skip and all(s.opt[k] in ('off',False) for k in ('gear','loot','shops','monsters','infamous','drops','bosses','finale','prizes','alchemy','inns','folk','doors','music','sizes','tricks','arena','colours','skills','spells')+R.NEW): s.say('Everything is set to Original, so there is nothing to randomize.',BAD); return
        name=R.game_name(int(t),s.opt,skip); out=os.path.join(s.out,name+'.iso'); n=2
        if os.path.exists(out) and R.preset_of(s.opt)!='custom': s.say('You already have this exact game. Press "New seed" to make a different one.',BAD); return
        while os.path.exists(out): out=os.path.join(s.out,f'{name} ({n}).iso'); n+=1
        s.save(); s.busy=True; s.stop=False; s.frac=0; s.result=None; s.hold(True); s.go.configure(text='Cancel'); s.bar['value']=0; s.bar.pack(fill='x',pady=(0,s.px(6)),before=s.msg); s.say('Making your game. This can take a few minutes on a slow drive.')
        threading.Thread(target=s.work,args=(s.source,int(t),dict(s.opt),out,s.v_old.get(),skip),daemon=True).start(); s.after(100,s.poll)
    def hold(s,on):
        for w in s.locked: w.state(['disabled' if on else '!disabled'])
        for w in list(s.w.values())+s.hard: w.state(['disabled' if on else '!disabled'])
        if not on: s.refresh()
    def progress(s,f):
        if s.stop and f<1: raise Cancelled
        s.frac=f
    # deleting games: only ones this program made, only in the default folder and the chosen one
    def folders(s): return [os.path.join(s.base,GAMES),s.out]
    def told(s,done,bad):
        t=f'Deleted {len(done)} randomized game{"s"*(len(done)!=1)}, freeing {len(done)*R.SIZE/1e9:.1f} GB.' if done else ''
        return (t+(f' Could not delete {len(bad)}: close anything that is using {"it" if len(bad)==1 else "them"} and try again.' if bad else '')).strip()
    def delete_all(s):
        if s.busy or s.asking: return
        g=R.made_games(s.folders(),s.source)
        if not g: s.links.pack_forget(); s.say('No randomized games found in your save folder or the default folder. Games you renamed or moved are not included.'); return
        names='\n'.join(os.path.basename(p)[:-4] for p in g[:10])+(f'\n...and {len(g)-10} more' if len(g)>10 else '')
        if messagebox.askyesno(TITLE,f'Permanently delete {"this randomized game" if len(g)==1 else f"these {len(g)} randomized games"} and free {len(g)*R.SIZE/1e9:.1f} GB?\n\n{names}\n\nGames you renamed or moved are not included. Your original game, other files, and spoiler lists are kept.',parent=s,icon='warning',default='no'):
            s.links.pack_forget(); done,bad=R.delete_games(g,s.source); s.say(s.told(done,bad),BAD if bad else GOOD)
    def work(s,src,seed,opt,out,clean,skip=False):                       # runs beside the window; only leaves its result behind
        try:
            os.makedirs(os.path.dirname(out),exist_ok=True); s.game,s.spoiler=R.create(src,seed,opt,out,s.progress,os.path.join(s.base,SPOILERS),skip); text=f'Done! "{os.path.basename(out)}" is ready to play. Start a New Game to get your new gear.'; more=''
            if clean:                                   # only now that the new game is safely finished
                try:
                    old=[p for p in R.made_games(s.folders(),src) if not os.path.samefile(p,out)]
                    if old: more=' '+s.told(*R.delete_games(old,src))
                except Exception as e: more=f' The older games could not be deleted: {e}'
            s.result=(text+more,GOOD)
        except Cancelled: s.result=('Cancelled. No game was made.',FG)
        except SystemExit as e: s.result=(str(e),BAD)
        except PermissionError: s.result=('No game was made: this program is not allowed to write to that folder. Please choose another one.',BAD)
        except OSError as e: s.result=(f'No game was made: {e.strerror or e}.',BAD)
        except Exception as e: s.result=(f'Something went wrong, and no game was made: {e!r}',BAD)
    def poll(s):
        s.bar['value']=s.frac
        if not s.result: s.after(100,s.poll); return
        s.busy=False; s.hold(False); s.go.configure(text='Randomize!'); s.go.state(['!disabled']); s.bar.pack_forget(); s.say(*s.result)
        if s.result[1]==GOOD: s.links.pack(anchor='w',pady=(s.px(8),0))
        s.fit()
    def closing(s):
        if s.asking: return
        if s.busy: s.say('Still making your game. Please wait, or press Cancel first.'); return
        s.save(); s.destroy()

# ---------------------------------------------------------------- Linux setup (Windows uses its own installer)
DESKTOP=NAME.lower().replace(' ','-')+'.desktop'
def data_home(): return os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
def installed(d): return os.path.isfile(os.path.join(d,NAME)) and os.path.isdir(os.path.join(d,PARTS))
def install(d):
    """Copies the program into d. Games, spoiler lists and settings already there are left alone."""
    d=os.path.abspath(d)
    if os.path.realpath(d)==os.path.realpath(BASE): raise OSError('That is the folder the setup is running from')
    for x in (GAMES,SPOILERS): os.makedirs(os.path.join(d,x),exist_ok=True)
    new=os.path.join(d,PARTS+'.new'); old=os.path.join(d,PARTS)
    if os.path.isdir(new): shutil.rmtree(new)
    shutil.copytree(os.path.join(BASE,PARTS),new,symlinks=True)
    if os.path.isdir(old): shutil.rmtree(old)
    os.rename(new,old); exe=os.path.join(d,NAME); shutil.copy2(os.path.join(BASE,NAME),exe+'.new'); os.replace(exe+'.new',exe); os.chmod(exe,0o755)
    shutil.copy2(os.path.join(old,'README.txt'),os.path.join(d,'README.txt')); q=lambda x:'"'+re_escape(x)+'"'
    text=f'[Desktop Entry]\nType=Application\nName={TITLE}\nComment=Make a randomized copy of Dragon Quest VIII\nExec={q(exe)}\nIcon={os.path.join(old,"icon.png")}\nTerminal=false\nCategories=Game;\nActions=uninstall;\n\n[Desktop Action uninstall]\nName=Uninstall\nExec={q(exe)} --uninstall\n'
    a=os.path.join(data_home(),'applications'); os.makedirs(a,exist_ok=True)
    with open(os.path.join(a,DESKTOP),'w',encoding='utf-8') as f: f.write(text)
    u=os.path.join(d,'Uninstall.sh')
    with open(u,'w') as f: f.write('#!/bin/sh\nexec "$(dirname "$(readlink -f "$0")")/'+NAME+'" --uninstall "$@"\n')
    os.chmod(u,0o755); return exe
def re_escape(x):
    for c in '\\"`$': x=x.replace(c,'\\'+c)
    return x.replace('\\','\\\\').replace('%','%%')
def uninstall(d):
    """Removes only what install() put there."""
    shutil.rmtree(os.path.join(d,PARTS),ignore_errors=True)
    for x in (NAME,'README.txt','Uninstall.sh','settings.json'):
        if os.path.isfile(os.path.join(d,x)): os.remove(os.path.join(d,x))
    m=os.path.join(data_home(),'applications',DESKTOP)
    if os.path.isfile(m): os.remove(m)
    for x in (GAMES,SPOILERS,''):
        try: os.rmdir(os.path.join(d,x))                 # only goes if it is empty
        except OSError: pass
class Setup(Base):
    def __init__(s):
        super().__init__(TITLE+' Setup'); p=s.px; f=ttk.Frame(s,padding=p(22)); f.pack(); f.columnconfigure(0,weight=1); s.dir=tk.StringVar(value=os.path.join(os.path.expanduser('~'),NAME))
        ttk.Label(f,text='Install '+TITLE,font=s.big,foreground=GOLD).grid(row=0,column=0,columnspan=2,sticky='w')
        ttk.Label(f,text='Everything goes into one folder, including the randomized games you make. Each game needs about 4.5 GB, so pick a drive with room.',wraplength=p(520),justify='left').grid(row=1,column=0,columnspan=2,sticky='w',pady=p(12))
        ttk.Entry(f,textvariable=s.dir,width=54).grid(row=2,column=0,sticky='ew'); ttk.Button(f,text='Choose...',command=s.choose).grid(row=2,column=1,padx=(p(8),0))
        s.msg=ttk.Label(f,text='A shortcut is added to your applications menu.',style='Dim.TLabel',wraplength=p(520),justify='left'); s.msg.grid(row=3,column=0,columnspan=2,sticky='w',pady=p(12))
        s.go=ttk.Button(f,text='Install',style='Go.TButton',command=s.run); s.go.grid(row=4,column=0,columnspan=2,sticky='ew'); s.show(); s.go.focus_set()
    def choose(s):
        p=s.ask('dir',os.path.expanduser('~'),'Choose where to install')
        if p: s.dir.set(p if os.path.basename(p)==NAME else os.path.join(p,NAME))
    def run(s):
        d=os.path.expanduser(s.dir.get().strip())
        if not os.path.isabs(d): s.msg.configure(text='Please choose a folder.',foreground=BAD); return
        try: s.exe=install(d)
        except (OSError,shutil.Error) as e: s.msg.configure(text=f'Could not install there: {getattr(e,"strerror",None) or e}',foreground=BAD); return
        s.msg.configure(text='Installed! You can find it in your applications menu, or in the folder above.',foreground=GOOD); s.go.configure(text='Open the randomizer',command=s.launch)
    def launch(s): subprocess.Popen([s.exe],env=clean_env(),cwd=os.path.dirname(s.exe),start_new_session=True); s.destroy()

def main():
    a=sys.argv[1:]
    if a[:1]==['--cli']: sys.argv[1:]=a[1:]; R.HERE=BASE; R.main(); return
    if not WIN and a[:1]==['--setup']:
        if len(a)>1: print('Installed',install(a[1]))
        else: Setup().mainloop()
        return
    if not WIN and a[:1]==['--uninstall'] and installed(BASE):
        if a[1:]!=['--yes']:
            r=Base(TITLE); r.update_idletasks()
            if not messagebox.askyesno(TITLE,'Remove the randomizer?\n\nYour randomized games and spoiler lists are kept.',parent=r): return
            r.destroy()
        uninstall(BASE); return
    Window().mainloop()
if __name__=='__main__': main()
