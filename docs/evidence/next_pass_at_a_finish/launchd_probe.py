import os,subprocess,time
d=f"gui/{os.getuid()}"; T=d+"/local.sel296-probe"
def lc(*a):
    t=time.time(); r=subprocess.run(["launchctl",*a],capture_output=True,text=True,env={**os.environ,"S296_MARK":"yes"})
    print(f"{int(t)} launchctl {' '.join(a)} -> rc={r.returncode} took={time.time()-t:.2f}s {(r.stdout+r.stderr).strip()[:160] if a[0]!='print' else ''}",flush=True); return r
def state():
    r=subprocess.run(["launchctl","print",T],capture_output=True,text=True)
    print("   ",r.returncode,[l.strip() for l in r.stdout.splitlines() if l.strip().startswith(("state =","pid =","runs =","minimum runtime"))],flush=True)
lc("bootstrap",d,"/tmp/s296/probe/job.plist")
try:
    state()
    lc("kickstart",T); time.sleep(.5); state()
    lc("kickstart",T)            # while running
    time.sleep(3); state()       # ended; did the second one queue?
    lc("kickstart",T); time.sleep(1); state()   # right after an exit: throttled?
    time.sleep(12); state()
    time.sleep(70); state()      # does StartInterval still fire?
finally:
    lc("bootout",T)
lc("kickstart",T)
