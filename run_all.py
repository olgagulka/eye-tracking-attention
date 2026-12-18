"""From this directory run python run_all.py. See README.md for options."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys
from datetime import datetime
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "code"))
sys.dont_write_bytecode = True
from preprocess import process, TRIAL
from validate import verify_files, compare_trials, compare_models, check_supplement

STUDIES = {"main":"YN_2AFC_study", "control":"2AFC_only_study"}


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study",choices=["both",*STUDIES],default="both")
    parser.add_argument("--from-ready",action="store_true",help="Skip preprocessing and fit archived trial tables.")
    parser.add_argument("--preprocess-only",action="store_true",help="Stop before R and plotting.")
    parser.add_argument("--verify-files",action="store_true",help="Check the release manifest before analysis.")
    parser.add_argument("--out",type=Path,help="New or empty output directory, relative to current directory.")
    args = parser.parse_args()
    if args.from_ready and args.preprocess_only:
        parser.error("Select only one of --from-ready and --preprocess-only.")
    if args.verify_files:
        verify_files(ROOT)
    if not args.preprocess_only and not shutil.which("Rscript"):
        parser.error("Rscript is missing from PATH. See environment/README.md.")
    out = (args.out or (ROOT/"outputs"/datetime.now().strftime("%Y%m%d-%H%M%S-%f"))).resolve()
    if out.exists() and any(out.iterdir()):
        parser.error("The output directory is not empty. Use a fresh directory.")
    out.mkdir(parents=True,exist_ok=True)
    print("Output directory",out,flush=True)
    (out/"mode.txt").write_text("archived trial tables\n" if args.from_ready else "primary measurements\n")
    if not args.preprocess_only:
        from figures import draw
    for name, dirname in STUDIES.items():
        if args.study not in ["both",name]:
            continue
        base = ROOT / dirname
        dest = out / dirname
        dest.mkdir()
        main = name=="main"
        if args.from_ready:
            key = "*signal_absent*.csv" if main else "*synchrony.csv"
            # The signal-absent snapshot includes both conditional and both unconditional covariates.
            data = pd.read_csv(next((base/"data/analysis_ready").glob(key))).sort_values(TRIAL)
            data.to_csv(dest/"trials.csv",index=False)
        else:
            data = process(base,dest)
        compare_trials(base,data,dest)
        if args.preprocess_only:
            continue
        subprocess.run(["Rscript","--vanilla",str(ROOT/"code/models.R"),str(dest/"trials.csv"),
                        str(dest),dirname],check=True)
        draw(data,dest,main)
        compare_models(base,dest)
        if main:
            check_supplement(base,dest)
    print("Finished. Results are in",out)


if __name__ == "__main__":
    run()

