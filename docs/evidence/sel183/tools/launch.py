"""SEL-183: run a command detached (own session), output to a file that ends with EXIT=<rc>.

Usage: python launch.py <outfile> <cwd> -- <argv...>
"""
import subprocess
import sys

out, cwd = sys.argv[1], sys.argv[2]
argv = sys.argv[sys.argv.index("--") + 1:]
wrapper = (
    "import subprocess,sys\n"
    "f=open(sys.argv[1],'w')\n"
    "rc=subprocess.call(sys.argv[3:],cwd=sys.argv[2],stdout=f,stderr=subprocess.STDOUT)\n"
    "f.write(f'\\nEXIT={rc}\\n');f.close()\n"
)
p = subprocess.Popen([sys.executable, "-c", wrapper, out, cwd, *argv], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"launched pid={p.pid} out={out}")
