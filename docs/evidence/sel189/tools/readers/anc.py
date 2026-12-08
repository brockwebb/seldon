import subprocess
R='/Users/brock/GitHub/squiddy'
for c in ['32b818d0','d79c04fc','82e752da','57c596b3']:
    r=subprocess.run(['git','-C',R,'merge-base','--is-ancestor','288b61a7',c])
    print(c,'contains DN-062 code' if r.returncode==0 else 'not')
print(subprocess.run(['git','-C',R,'log','-1','--format=%h %ci %s','82e752da'],capture_output=True,text=True).stdout)
