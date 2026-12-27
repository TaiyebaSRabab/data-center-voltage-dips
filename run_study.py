"""Rebuild the fixed experiment and run consistency checks with one command."""
import argparse
from pathlib import Path
import subprocess
import sys

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ngspice',help='Executable name or path. Omit to use archived SPICE reference values.')
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    def run(script,*params):
        print('Running',script,flush=True)
        subprocess.run([sys.executable,script,*params],cwd=root,check=True)
    for name in ['simulate','extensions','build_circuits','phase_audit','compare_spacing','refine','boundary']:
        run(name+'.py')
    if args.ngspice:
        run('check_spice.py','--ngspice',args.ngspice)
    else:
        print('Using the supplied ngspice CSV for reference. No SPICE run requested.')
    run('verify_results.py')
    run('create_report.py')

if __name__=='__main__':
    main()
