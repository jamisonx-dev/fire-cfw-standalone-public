"""(PC, from the sandbox folder: py -B pattern_in_live_check.py <nm -S listing of the running build>) v0.52's host command 17 on the REAL Fire. Uses only empty patterns, empties them again. Presses through host command 20."""
import mido, time, sys, json, base64, random
H=[0x7D,0x4F,0x52,0x43]; pick=lambda L: next(n for n in L if n.rsplit(' ',1)[0]=='FLAME')
nm={l.split()[-1]:int(l.split()[0],16) for l in open(sys.argv[1]) if len(l.split())>=3}
o=mido.open_output(pick(mido.get_output_names())); i=mido.open_input(pick(mido.get_input_names())); heard=[]; bad=0
def ck(c,t,x=''):
    global bad; bad+=not c; print(('ok    ' if c else 'FAIL  ')+t+(f'  [{x}]' if x!='' else ''),flush=True)
def pump(want=None,t=1.0):
    e=time.time()+t
    while time.time()<e:
        for m in i.iter_pending():
            if m.type=='sysex':
                if want is not None and list(m.data[:5])==H+[want]: return list(m.data[5:])
            elif m.type in('note_on','note_off'): heard.append((time.time(),m))
        time.sleep(.0003)
def snd(d): o.send(mido.Message('sysex',data=H+d))
def ask(d,t=1.0): snd(d); return pump(d[0],t)
def words(a,n):
    r=bytearray()
    for k in range(a&~3,a+n,4):
        q=ask([9]+[(k>>7*j)&127 for j in range(5)]); r+=(sum(q[5+j]<<7*j for j in range(5))&0xFFFFFFFF).to_bytes(4,'little')
    return bytes(r[a&3:(a&3)+n])
b=lambda n:words(nm[n],1)[0]
u=lambda r,k:sum(r[k+j]<<7*j for j in range(5))
r=ask([0x17]); OFF,POOL,LEN=u(r,1),u(r,6),u(r,11); ck((OFF,POOL,LEN)==(nm['off'],nm['pool'],nm['steps_len']),'17 alone gives the three addresses')
def rec(p):       # as the record stores it: header, lengths, maps, entries
    of=words(OFF+p*64,66); of=[of[2*k]|of[2*k+1]<<8 for k in range(33)]; L=words(LEN+p*32,32); d=words(POOL+of[0],of[32]-of[0]) if of[32]>of[0] else b''; m=bytearray(512); e=b''
    for t in range(32):
        c=d[of[t]-of[0]:of[t+1]-of[0]]
        if c: m[t*16:t*16+16]=c[:16]; e+=c[16:]
    return bytes([3,5,11,32])+L+bytes(m)+e
def pieces(x): 
    out=[]
    for k in range(0,len(x),14):
        d=[0x17,k>>7,k&127]
        for v in x[k:k+14]: d+=[v>>7,v&127]
        out.append(ask(d)[0])
    return all(out)
load=lambda p,n: ask([0x17,p,n>>7,n&127])[0]
def send(p,x): return int(pieces(x) and load(p,len(x)))
def press(k,ms=70): snd([0x20,1,k,1]); pump(t=ms/1000); snd([0x20,1,k,0]); pump(t=.12)
PLAY,STOP,REC,SHIFT=66,67,68,79
def undo(): snd([0x20,0,1]); pump(t=.05); snd([0x20,1,SHIFT,1]); pump(t=.08); press(REC); snd([0x20,1,SHIFT,0]); pump(t=.1); snd([0x20,3]); snd([0x20,0,0]); pump(t=.05)
lib={int(k):base64.b64decode(v['rec']) for k,v in json.load(open('flame-emulator/fireworks/my-fire-patterns-20261230.json'))['slots'].items()}
off=words(OFF,2050); at=lambda k: off[2*k]|off[2*k+1]<<8; free=[p for p in range(32) if at(p*32)==at(p*32+32)]; print('empty patterns:',[p+1 for p in free])
big=max(lib.values(),key=len); others=[p for p in range(32) if p not in free][:2]; keep={p:rec(p) for p in others}
E1=rec(free[0]); t=time.time(); ok=send(free[0],big); dt=time.time()-t; ck(ok==1 and rec(free[0])==big,'his largest pattern arrives byte for byte',f'{len(big)} bytes in {dt:.2f} s')
undo(); ck(rec(free[0])==E1,'SHIFT + REC takes it back'); undo(); ck(rec(free[0])==big,'again brings it back')
random.seed(5); n=0; S=random.sample(list(lib.values()),6)
for k,x in enumerate(S): n+=send(free[k%len(free)],x)==1 and rec(free[k%len(free)])==x
ck(n==6,'6 more of his patterns, exact',n)
x0=rec(free[0]); x=S[0]; R=[]
R.append(load(free[0],len(x))); pieces(bytes([9])+x[1:]); R.append(load(free[0],len(x))); pieces(x); R.append(load(free[0],len(x)-5)); pieces(x); R.append(load(free[0],1537)); pieces(x); R.append(load(free[0],0))
ck(R==[0]*5 and rec(free[0])==x0,'nothing sent / wrong format / cut short / too long / empty: refused, nothing changed',R)
ck(all(rec(p)==keep[p] for p in others),'his own patterns untouched so far')
# into the pattern that plays
cur=words(nm["G"]+2,1)[0]; ask([0x0D,free[1]],.3); send(free[1],big); snd([0x20,0,1]); press(PLAY); pump(t=1.5); ask([7,1]); heard.clear(); n=0
for k in range(10): snd([0x20,0,1]); x=S[k%6] if k%2 else big; n+=send(free[1],x)==1; pump(t=.25)
st=ask([7]); ck(n==10 and b('playing')==1,'10 patterns into the one that is playing, it plays on',f'{n}, {len(heard)} notes; status {st}')
press(STOP); snd([0x20,3]); snd([0x20,0,0]); pump(t=.6); on={}
for _,m in heard:
    k=(m.channel,m.note); (on.__setitem__(k,1) if m.type=='note_on' and m.velocity else on.pop(k,None))
ck(not on and not b('playing'),'stopped, no note left hanging',list(on))
ask([0x0D,cur],.3)
for p in free: 
    if rec(p)!=E1: send(p,E1)
print('put back;',bad,'failed'); sys.exit(bad)
