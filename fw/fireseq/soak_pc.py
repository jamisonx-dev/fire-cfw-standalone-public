"""v0.52a's active soak from the PC: the last soak's hands (hands.txt), every command over port 3; port 1 only listened to, like a DAW. Each cycle also a
host mode round while it plays (pictures + commands in turn), and the health: restart, longest loop, supply, crash record. A line with BAD = look at it.
    py -B soak_pc.py <sizes.nm> <seconds>       stop early: make a file "stop" here (it leaves the Fire stopped, itself, nothing held)"""
import collections, mido, os, random, re, sys, time
HERE=os.path.dirname(os.path.abspath(__file__)); END=time.time()+float(sys.argv[2]); H=[0x7D,0x4F,0x52,0x43]; STOPF=os.path.join(HERE,'stop')
S={l.split()[-1]:int(l.split()[0],16) for l in open(sys.argv[1]) if len(l.split())>=3}
N={m[1]:int(m[2]) for m in re.finditer(r'\bIN_([A-Z0-9_]+)\s*=\s*(\d+)',open(os.path.join(HERE,'fire_map.h'),encoding='utf-8').read())}
for r in range(4):
    for c in range(16): n=r*16+c; N[f'P{r}.{c}']=(7-n//8)*8+n%8
T={'K1':0,'K2':1,'K3':2,'K4':3,'SELECT':4}
log=lambda *a: print(time.strftime('%T'),*a,flush=True)
one=lambda L: next(n for n in L if n.rsplit(' ',1)[0]=='FLAME'); three=lambda L: next(n for n in L if '3 (FLAME)' in n)
i1=mido.open_input(one(mido.get_input_names())); i3=mido.open_input(three(mido.get_input_names())); o3=mido.open_output(three(mido.get_output_names()))
cnt=collections.Counter(); on={}; ans=collections.deque(maxlen=200); armed=0; bad=0
def BAD(*a): global bad; bad+=1; log('BAD',*a)
def pump(t):
    e=time.time()+t
    while True:
        for m in i1.iter_pending():
            cnt['1 '+m.type]+=1
            if m.type in('note_on','note_off'):
                k=(m.channel,m.note)
                if m.type=='note_on' and m.velocity: on[k]=1
                else: on.pop(k,None)
        for m in i3.iter_pending():
            if m.type=='sysex' and list(m.data[:4])==H: ans.append(list(m.data[4:]))
            else: cnt['3 '+m.type]+=1
        if time.time()>=e: return
        time.sleep(.001)
def snd(d): o3.send(mido.Message('sysex',data=H+d))
def ask(d,ok=lambda a:True,t=1.0):
    for _ in range(3):
        ans.clear(); snd(d); e=time.time()+t
        while time.time()<e:
            pump(.002)
            for a in ans:
                if a[0]==d[0] and ok(a): return a
        cnt['retry']+=1
    BAD('no answer to',bytes(d).hex()); return None
def peek(a):
    A=[(a>>7*k)&127 for k in range(5)]; r=ask([9]+A,lambda x:x[1:6]==A); return sum((r[6+k]&127)<<7*k for k in range(5))&0xFFFFFFFF if r else 0
b=lambda n: peek(S[n]&~3)>>8*(S[n]&3)&255
def arm():
    global armed
    if time.time()-armed>.9: snd([0x20,0,1]); armed=time.time()
def rest(t):                                        # wait, staying armed
    e=time.time()+t
    while time.time()<e: arm(); pump(min(.5,max(0,e-time.time())))
def key(k,dn): arm(); snd([0x20,1,N[k],int(dn)]); pump(.02)
def tap(k,ms=80): key(k,1); rest(ms/1000); key(k,0); pump(.05)
def turn(k,n):
    for _ in range(abs(n)//30+1):
        s=min(abs(n),30); arm(); snd([0x20,2,T[k],1 if n>0 else 0,s]) if s else None; n-=s if n>0 else -s; pump(.02)
def script(lines):
    k=0
    while k<len(lines):
        w=lines[k].split('#')[0].split(); k+=1
        if not w: continue
        if os.path.exists(STOPF): raise KeyboardInterrupt
        c,a=w[0],w[1:]
        if c=='loop':
            d,j=1,k
            while d: d+={'loop':1,'end':-1}.get((lines[j].split() or [''])[0],0); j+=1
            for _ in range(int(a[0])): script(lines[k:j-1])
            k=j
        elif c=='tap': tap(a[0],int(a[1]) if len(a)>1 else 80)
        elif c=='hold': tap(a[0],float(a[1]))
        elif c=='press': key(a[0],1)
        elif c=='release': key(a[0],0)
        elif c=='wait': rest(int(a[0])/1000)
        elif c=='turn': turn(a[0],int(a[1]))
        elif c=='combo':
            for x in a[:-1]: key(x,1); rest(.06)
            tap(a[-1])
            for x in a[-2::-1]: key(x,0)
        else: sys.exit('what is '+c)
def guard():                                        # the hands assume these views were the last
    for btn,var,first in(('NOTE','note_last',1),('DRUM','drum_last',2),('PERFORM','perf_last',7)):
        if b(var)!=first: tap(btn); rest(.4); tap(btn); rest(.4); log('guard:',var,'now',b(var))
    tap('STEP'); rest(.3)
    if b('trkvol'): tap('STEP'); rest(.3)
def host():                                         # in by a tap, 7 s of pictures and commands in turn, out by a tap; it plays on underneath
    snd([0x0E,1]); pump(.05); tap('PATSONG'); rest(.3); x=b('hostm'); c0=cnt.copy(); e=time.time()+7; n=k=0; last=0
    while time.time()<e:
        if time.time()-last>1: snd([0x0E,1]); snd([0x21,2]); last=time.time()
        px=[v for p in range(16) for v in((k+p)%64,random.randrange(128),random.randrange(128),random.randrange(128))]; o3.send(mido.Message('sysex',data=[0x47,0x7F,0x43,0x65,len(px)>>7,len(px)&127]+px))
        px=[k%8,k%8,0,127]+[random.randrange(128) for _ in range(152)]; o3.send(mido.Message('sysex',data=[0x47,0x7F,0x43,0x0E,len(px)>>7,len(px)&127]+px))
        n+=ask([0],t=.5) is not None; k+=1
        if k%20==0: tap(random.choice(['P1.3','STEP','NOTE','ROW2','P3.9'])); turn('K1',1); turn('K1',-1)
        pump(.02)
    d={q:cnt[q]-c0[q] for q in cnt}; tap('PATSONG'); rest(.4); y=b('hostm'); snd([0x0E,0]); notes=d.get('1 note_on',0); pr=d.get('3 note_on',0)
    (log if (x,y)==(1,0) and n==k and notes and pr else BAD)(f'host round: in {x} out {y}, {n}/{k} answers between pictures, {pr} presses on port 3, {notes} notes on port 1')
def settings():
    r=ask([0x16]); at=sum(r[1+j]<<7*j for j in range(5)); v=peek(at+616)>>24; new=77 if v!=77 else 78
    w=lambda x: ask([0x16,619>>7,619&127,x>>7,x&127]); w(new); g=peek(at+616)>>24; w(v); z=peek(at+616)>>24
    (log if (g,z)==(new,v) else BAD)(f'setting {v} > {g} > {z}')
crash0=ask([6]); last=None
def health():
    global last
    ms,lp,w0,w1,seq=peek(S['ms_ticks']),peek(S['loop_max_us']),peek(S['vdd_stat']),peek(S['vdd_stat']+4),peek(S['max_seq']); now=time.time(); snd([7,1]); pump(.1); V=lambda r:1.21*4095/r if r else 0
    if last and (ms<last[1] or abs((ms-last[1])-(now-last[0])*1000)>3000): BAD('RESTARTED')
    clean=last and seq<last[2]
    if last and lp>=8000 and not clean: BAD('unexplained stall',lp)
    c=ask([6]); 
    if c!=crash0: BAD('crash record changed',bytes(c or []).hex())
    log(f'up {ms//60000} min, longest loop {lp} us{" (store tidied)" if clean else ""}, supply {V(w0&0xFFFF):.3f} V ({V(w0>>16):.3f}-{V(w1&0xFFFF):.3f}), seq {seq}, playing {b("playing")}, retries {cnt["retry"]}, clock {cnt["1 clock"]}, notes {cnt["1 note_on"]}'); last=(now,ms,seq)
hands=open(os.path.join(HERE,'soak_hands.txt')).read().splitlines(); k=0
if os.path.exists(STOPF): os.remove(STOPF)
log('soak start, hello',ask([0]),'crash record',bytes(crash0).hex()[:40]); cur=peek(S['G']&~3)
try:
    rest(.1); tap('STOP'); rest(.3); guard(); tap('PLAY'); rest(1)
    if not b('playing'): BAD('not playing')
    while time.time()<END:
        k+=1; log('--- cycle',k); script(hands); guard(); host(); settings(); health()
        if not b('playing'): BAD('it stopped playing'); tap('PLAY')
except KeyboardInterrupt: log('stopped by hand')
except Exception as e: BAD('PORT GONE?',type(e).__name__,e)
snd([0x0E,0]); tap('STOP'); rest(.5); snd([0x20,3]); snd([0x20,0,0]); pump(.5)
if on: BAD('notes left hanging',list(on))
log(f'soak end after {k} cycles, {bad} BAD, retries {cnt["retry"]}'); sys.exit(bad>0)
