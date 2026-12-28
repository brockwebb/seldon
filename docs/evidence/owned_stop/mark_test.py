import os, subprocess, sys, time
for cmd in (["/bin/sleep","20"],["/bin/sh","-c","/bin/sleep 20; true"],[sys.executable,"-c","import time;time.sleep(20)"],["/usr/bin/perl","-e","sleep 20"]):
    p=subprocess.Popen(cmd,env={**os.environ,"SELDON_TREE_TEST":"mark"},start_new_session=True); time.sleep(.3)
    out=subprocess.run(["ps","-Eww","-o","command=","-p",str(p.pid)],capture_output=True,text=True,errors="replace").stdout
    print(cmd[0].ljust(40),"mark seen:", "SELDON_TREE_TEST=mark" in out)
    os.killpg(p.pid,15); p.wait()
