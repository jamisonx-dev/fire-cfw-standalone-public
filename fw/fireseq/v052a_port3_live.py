"""v0.52a on the real Fire: every command over port 3, while port 1 is a DAW's: what comes out of each."""
import mido, time, sys
H=[0x7D,0x4F,0x52,0x43]; sysx=lambda d: mido.Message('sysex',data=H+d); bad=0
def ck(c,t,x=''):
    global bad; bad+=not c; print(('ok    ' if c else 'FAIL  ')+t+(f'  [{x}]' if x!='' else ''),flush=True)
one=lambda L: next(n for n in L if n.rsplit(' ',1)[0]=='FLAME'); three=lambda L: next(n for n in L if '3 (FLAME)' in n)
i1=mido.open_input(one(mido.get_input_names())); i3=mido.open_input(three(mido.get_input_names())); o3=mido.open_output(three(mido.get_output_names())); o1=mido.open_output(one(mido.get_output_names()))
def got(p,t):
    r=[]; e=time.time()+t
    while time.time()<e: r+=list(p.iter_pending()); time.sleep(.001)
    return r
def ask(d,t=.15): o3.send(sysx(d)); return [list(m.data[4:]) for m in got(i3,t) if m.type=='sysex' and list(m.data[:4])==H]
def press(k): ask([0x20,1,k,1],.07); ask([0x20,1,k,0],.12)
PATSONG,PLAY,STOP,PAD=65,66,67,5
got(i1,.1); ck(ask([0])==[[0,14]],'hello on port 3'); ck(not got(i1,.05),'nothing of it on port 1')
a=[len(ask([9]+[(0x20000000>>7*k)&127 for k in range(5)],.03)) for _ in range(60)]; ck(sum(a)==60,'60 peeks, 60 answers',sum(a)); ck(len(ask([0x17]))==1,'17 answers')
ask([0x20,0,1]); ask([0x0E,1]); r=ask([0x21,1]); ck([0x21,1] in r,'host mode on',r); got(i1,.05)
got(i3,.05); o3.send(sysx([0x20,1,PAD,1])); t=got(i3,.1); o3.send(sysx([0x20,1,PAD,0])); t+=got(i3,.1); ck(any(m.type=='note_on' for m in t),'a pad press on port 3'); ck(not got(i1,.05),'and nothing of it on port 1')
t0=time.time(); n=0; k=0
while time.time()-t0<8:
    k+=1; o3.send(mido.Message('sysex',data=[0x47,0x7F,0x43,0x65,0,4,k%64,k%128,20,40])); n+=len(ask([0x21,2],.02))
ck(n==k,'8 s of colours and commands in turn, every one answered',f'{n}/{k}')
r=ask([0x21,0]); ck([0x21,0] in r,'host mode off'); got(i1,.05); got(i3,.05)
ask([0x20,0,1]); press(PLAY); m1=got(i1,3); m3=got(i3,.05); press(STOP); m1+=got(i1,.2); types={m.type for m in m1}
ck(any(m.type=='note_on' for m in m1),'its sequencer plays out of port 1 meanwhile',f"{sum(m.type=='note_on' for m in m1)} notes, {types}"); ck(not any(m.type in('note_on','clock') for m in m3),'nothing of that on port 3')
on={}
for m in m1:
    if m.type in('note_on','note_off'): key=(m.channel,m.note); (on.__setitem__(key,1) if m.type=='note_on' and m.velocity else on.pop(key,None))
ck(not on,'no note left hanging',list(on)); ask([0x20,3]); ask([0x20,0,0]); ask([0x0E,0]); print(bad,'failed'); sys.exit(bad)
