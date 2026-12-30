# Counts the heap objects a statement makes, by the innermost function of the server (SELF), by the runtime function that
# made them (KIND) and by every function on the stack (INCL: calls a register still points to are counted too).
#   MAP=<map: "decimal-address name" per line, sorted> PSQL=<psql> PORT=<port> Q=<file.sql> [TOP=40] [REP=1] \
#       gdb -batch -p <server pid> -x tools/leakcheck/alloc_by_function.py
# A session makes many objects of its own when it starts: run a file with the statement once and one with it 21 times;
# the difference divided by 20 is the statement's. The server stands still at each object: some 20,000 a minute.
import gdb,os,bisect,collections,subprocess,time,threading,struct
E=os.environ; MAP=E['MAP']
M=[l.rstrip('\n').split(' ',1) for l in open(MAP)]; A=[int(a) for a,_ in M]; N=[x for _,x in M]
lo,hi=A[0],A[-1]
def nm(a):
    k=bisect.bisect_right(A,a)-1
    return N[k].replace('loup.','') if 0<=k<len(N)-1 else '?'
inf=gdb.selected_inferior()
def rd(a,n): return bytes(inf.read_memory(a,n))
calls={}
def iscall(a):
    if a in calls: return calls[a]
    try: r=rd(a-5,1)[0]==0xe8 or rd(a-2,1)[0]==0xff or rd(a-3,1)[0]==0xff
    except Exception: r=False
    calls[a]=r; return r
cnt=collections.Counter(); inc=collections.Counter(); kinds=collections.Counter(); tot=0
class Ent(gdb.Breakpoint):
    def stop(self):
        global tot
        sp=int(gdb.parse_and_eval('$rsp')); ws=struct.unpack('<400Q',rd(sp,3200)); tot+=1
        ch=[]
        for w in ws:
            if lo<w<hi and iscall(w):
                n=nm(w)
                ch.append(n)
        us=[n for n in ch if not n.startswith('__loup') and not n.startswith('loup_')]
        if us: cnt[us[0]]+=1
        kinds[ch[0] if ch else '?']+=1
        for n in set(us): inc[n]+=1
        return False
gdb.execute('set pagination off')
for f in ('__loup_runtime_alloc','__loup_runtime_alloc_persist','__loup_runtime_alloc_u'):
    if f in N: Ent('*%d'%A[N.index(f)],internal=True)
def run():
    time.sleep(0.5)
    subprocess.run([E['PSQL'],'-X','-h','127.0.0.1','-U','postgres','-p',E['PORT'],'-f',E['Q'],'-o','/dev/null','postgres'],capture_output=True,text=True)
    time.sleep(0.2); os.kill(inf.pid,2)
threading.Thread(target=run,daemon=True).start()
gdb.execute('handle SIGINT stop nopass'); gdb.execute('continue')
R=int(E.get('REP','1'))
print('total',tot,'per statement',tot/R)
for t,c in (('SELF',cnt),('KIND',kinds),('INCL',inc)):
    print(t)
    for n,k in c.most_common(int(E.get("TOP","40")) if t!="INCL" else 400): print('  %7.1f %s'%(k/R,n))
