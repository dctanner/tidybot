"""Run the project's unchanged 13-rule STEP checker on the study folder."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'tools'))
import check_step as project
from service_params import ROOT

if __name__=='__main__':
    project.ROOT=ROOT
    project.OUT=ROOT/'cad/generated/print-check'
    project.FINDINGS=ROOT/'Print-findings.md'
    sys.exit(project.main())
