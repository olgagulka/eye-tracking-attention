"""Optional local export helper. The archive already contains its outputs.

Use this only with access to the original recordings and task exports. The caller
chooses the matching file, pseudonymous destination name and study. No directories
are scanned. This script never copies videos or arbitrary metadata.
"""
from pathlib import Path
import argparse
import pandas as pd


def gaze(source):
    names = ["TIMETICK(f=10000000)", "FPOGX", "FPOGY"]
    tab = pd.read_csv(source, usecols=names)[names]
    tab.columns = ["tick", "FPOGX", "FPOGY"]
    origin = int(tab.tick.iloc[0])
    tab.tick -= origin
    return tab


def behavior(source, main):
    raw = pd.read_csv(source)
    fields = ["trial","image1","correct_response","target_on_left","final_choice",
              "final_choice_abs","stim_onset_afc_abs"]
    if main:
        fields += ["correct_response_occlusion","response_occlusion","occluded_image",
                   "response_occlusion_time_abs","stim_onset_yn_abs"]
    tab = raw[fields].copy()
    tab["image1"] = tab.image1.str.replace("\\","/",regex=False).str.split("/").str[-1]
    for key in fields:
        if key.endswith("_abs"):
            tab[key[:-4]+"_s"] = pd.to_numeric(tab.pop(key),errors="coerce")-raw.first_trial_abs.iloc[0]
    return tab


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind",choices=["gaze","main-task","control-task"])
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    data = gaze(args.source) if args.kind=="gaze" else behavior(args.source,args.kind=="main-task")
    data.to_csv(args.destination,index=False,mode="x")

