"""Create figures, display tables and supplementary statistics from rebuilt data."""
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt

mpl.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": 10, "pdf.fonttype": 42, "axes.spines.right": False,
                     "axes.spines.top": False, "axes.titleweight": "bold"})
LABELS = ["Other-Viewer Synchrony", "Individual-to-Group Synchrony"]
OUTCOMES = ["Hit", "Correct rejection", "Miss", "False alarm"]


def save(fig, dest, name):
    fig.savefig(dest / (name + ".pdf"), bbox_inches="tight", pad_inches=.1)
    fig.savefig(dest / (name + ".png"), dpi=300, bbox_inches="tight", pad_inches=.1)
    plt.close(fig)


def forest(dest, name, models, raw=False):
    fig, axes = plt.subplots(1, len(models), figsize=(7.2 if len(models)==2 else 5.7, 2.55),
                             sharey=True, squeeze=False)
    rows, endpoints = [], []
    terms = ["group_mean", "pilot_mean"] if raw else ["Z1", "Z2"]
    for i, (title, source) in enumerate(models):
        ax = axes[0, i]
        tab = pd.read_csv(dest / (source+".csv")).set_index("Predictor")
        difficulty = next(k for k in tab.index if k not in terms)
        for k, label in zip(terms+[difficulty], LABELS+["Other participants’ mean accuracy"]):
            r = tab.loc[k]
            p = "< .001" if r.p_value < .001 else f"{r.p_value:.3f}".lstrip("0")
            rows.append([title, label, f"{r.AME*100:.3f}",
                         f"[{r.CI_low*100:.3f}, {r.CI_high*100:.3f}]", f"{r.SE*100:.3f}", p])
        v = tab.loc[terms, ["AME", "CI_low", "CI_high"]].to_numpy()*100
        mid, lo, hi = v.T
        endpoints.extend([*lo,*hi])
        ax.axvline(0, ls="--", color=".55", lw=1, zorder=0)
        ax.errorbar(mid, [0,1], xerr=[mid-lo,hi-mid], fmt="o", ms=5, capsize=4,
                    elinewidth=1.3, color="black")
        ax.set_title(title, fontsize=12, pad=11)
        if len(models)>1:
            ax.set_title("ab"[i], loc="left", fontsize=15, pad=11)
        ax.tick_params(labelsize=9)
    axes[0,0].set_yticks([0,1], LABELS, fontweight="bold")
    axes[0,0].set_ylim(1.5,-.5)
    step = 10 if raw else 5
    lo = min(-5, step*np.floor((min(endpoints)-.2)/step))
    hi = max(10, step*np.ceil((max(endpoints)+.2)/step))
    for ax in axes.ravel():
        ax.set_xticks(np.arange(lo,hi+.1,step))
        ax.set_xlim(lo,hi)
    fig.tight_layout(rect=(0,.14,1,1), w_pad=1.5)
    center = (axes[0,0].get_position().x0 + axes[0,-1].get_position().x1)/2
    fig.supxlabel("Change in predicted accuracy (percentage points, 95% CI)",
                  fontsize=9.5, x=center, y=.04)
    save(fig,dest,name)
    pd.DataFrame(rows, columns=["Panel","Predictor","AME (pp)","95% CI (pp)","SE (pp)","p"]).to_csv(
        dest / (name+"_table.csv"), index=False)


def task_performance(df, dest, main):
    """Participant accuracy over answered trials. Nonresponses are counted separately."""
    tasks = [("2AFC","correct_response" if main else "accuracy","final_choice")]
    if main:
        tasks.insert(0,("YN","correct_response_occlusion","response_occlusion"))
    rows, scores = [], {}
    for task, outcome, response in tasks:
        ok = df[response].isin(["left","right"])
        acc = 100*df[ok].groupby("participant_id")[outcome].mean()
        scores[task] = acc
        rows.append(dict(task=task, participants=len(acc), trials=len(df), answered=int(ok.sum()),
                         nonresponses=int((~ok).sum()), nonresponse_pct=100*(~ok).mean(),
                         mean_accuracy=acc.mean(), sd_accuracy=acc.std()))
    pd.DataFrame(rows).to_csv(dest/"task_performance.csv",index=False)
    if main:
        t = stats.ttest_rel(scores["2AFC"], scores["YN"])
        pd.DataFrame([dict(test="2AFC minus YN", t=t.statistic, df=len(scores["YN"])-1,
                           p=t.pvalue)]).to_csv(dest/"task_performance_ttest.csv",index=False)


def yn_trials(df):
    a = df.loc[df.response_occlusion.isin(["left","right"]) &
               df.correct_response_occlusion.isin([0,1])].copy()
    yes = a.response_occlusion.eq("left")
    ok = a.correct_response_occlusion.eq(1)
    a["outcome"] = np.select([yes & ok, ~yes & ok, ~yes & ~ok, yes & ~ok], OUTCOMES, default="")
    return a


def switches(df, dest):
    a = yn_trials(df)
    a = a[a.final_choice.isin(["left","right"]) & a.correct_response.isin([0,1])].copy()
    a["switch"] = a.correct_response_occlusion.ne(a.correct_response)
    tab = a.groupby("outcome").switch.agg(["sum","size","mean"]).loc[OUTCOMES]
    tab.columns = ["changed","total","proportion"]
    tab["percent"] = 100*tab.proportion
    tab.to_csv(dest/"FigureS1_table.csv")
    rates = a.groupby("correct_response_occlusion").switch.mean()
    pd.DataFrame([dict(n=len(a), after_incorrect=rates[0], after_correct=rates[1],
                       risk_ratio=rates[0]/rates[1])]).to_csv(dest/"switch_rates.csv",index=False)
    fig, ax = plt.subplots(figsize=(6.8,3.8))
    x = [0,1,2.7,3.7]
    bars = ax.bar(x,tab.percent,.62,color="#2677a8")
    ax.bar_label(bars, labels=[f"{v:.0f}%" for v in tab.percent],padding=4)
    ax.set_xticks(x,OUTCOMES)
    ax.set_ylim(0,100)
    ax.set_ylabel("Trials with a different choice\nin YN and 2AFC (%)")
    for pos, desc in [(0.5,"Correct YN response"),(3.2,"Incorrect YN response")]:
        ax.text(pos,-.16,desc,transform=ax.get_xaxis_transform(),ha="center",va="top",weight="bold")
    fig.subplots_adjust(bottom=.23)
    save(fig,dest,"FigureS1")


def criterion(df,dest,ties_high):
    a = yn_trials(df).dropna(subset=["pilot_mean","group_mean"])
    levels = ["Low","High"]
    for label, col in [("IGS","pilot_mean"),("OVS","group_mean")]:
        med = a.groupby("participant_id")[col].transform("median")
        high = a[col].ge(med) if ties_high else a[col].gt(med)
        a[label] = np.where(high, "High", "Low")
    idx = pd.MultiIndex.from_product([sorted(a.participant_id.unique()),levels,levels],
                                     names=["participant_id","IGS","OVS"])
    counts = a.groupby(["participant_id","IGS","OVS","outcome"]).size().unstack(fill_value=0)
    counts = counts.reindex(index=idx,columns=OUTCOMES,fill_value=0)
    h, cr, miss, fa = counts.to_numpy().T
    c = -.5*(stats.norm.ppf((h+.5)/(h+miss+1))+stats.norm.ppf((fa+.5)/(fa+cr+1)))
    counts["criterion"] = np.where(((h+miss)>0)&((fa+cr)>0),c,np.nan)
    counts["n_trials"] = h+miss+fa+cr
    counts["n_correct"] = h+cr
    counts["pct_correct"] = 100*counts.n_correct/counts.n_trials
    counts["hit_rate"] = (h+.5)/(h+miss+1)
    counts["fa_rate"] = (fa+.5)/(fa+cr+1)
    counts.to_csv(dest/"criterion_by_participant.csv")
    order = pd.MultiIndex.from_product([levels,levels],names=["IGS","OVS"])
    wide = counts.criterion.unstack(["IGS","OVS"]).reindex(columns=order).dropna()
    if len(wide)<2:
        raise ValueError("Fewer than two complete participants for criterion.")
    tab = pd.DataFrame(dict(mean_C=wide.mean(),SEM=wide.sem(),n=len(wide)))
    tab.to_csv(dest/"FigureS3_table.csv")

    # Orthogonal, unit-length within-subject contrasts for a balanced 2 x 2.
    # With 1 numerator df, each univariate repeated-measures F is paired t squared.
    vals = wide.to_numpy()
    accuracy = counts.pct_correct.unstack(["IGS","OVS"]).reindex(columns=order).dropna()
    repeated_measures(accuracy.to_numpy(), dest/"accuracy_anova.csv")
    repeated_measures(vals, dest/"criterion_anova.csv")
    simple_effects(vals,dest)
    plot_criterion(tab,dest)


def repeated_measures(vals, filename):
    ss_subject = 4*((vals.mean(axis=1)-vals.mean())**2).sum()
    error = vals - vals.mean(axis=0) - vals.mean(axis=1, keepdims=True) + vals.mean()
    ss_error = (error**2).sum()
    tests = []
    for effect, weights in [("IGS",[-1,-1,1,1]), ("OVS",[-1,1,-1,1]), ("IGS x OVS",[1,-1,-1,1])]:
        contrast = vals @ np.asarray(weights)/2
        test = stats.ttest_1samp(contrast,0)
        ss = len(vals)*contrast.mean()**2
        tests.append([effect,1,len(vals)-1,test.statistic**2,test.pvalue,ss/(ss+ss_subject+ss_error)])
    pd.DataFrame(tests,columns=["effect","df1","df2","F","p","eta_squared_generalized"]).to_csv(
        filename, index=False)


def simple_effects(vals,dest):
    contrasts = []
    # Ordered cells are Low/Low, Low/High, High/Low, High/High (IGS then OVS).
    for label,i,j in [("IGS at low OVS",0,2), ("IGS at high OVS",1,3),
                      ("OVS at low IGS",0,1), ("OVS at high IGS",2,3)]:
        test = stats.ttest_rel(vals[:,i],vals[:,j])
        contrasts.append([label,(vals[:,j]-vals[:,i]).mean(),test.statistic,len(vals)-1,test.pvalue])
    pairs = pd.DataFrame(contrasts,columns=["test","mean_high_minus_low","t_low_minus_high","df","p"])
    sorted_p = pairs.p.sort_values()
    pairs["p_holm"] = (sorted_p*np.arange(len(pairs),0,-1)).cummax().clip(upper=1)
    pairs.to_csv(dest/"criterion_paired_tests.csv",index=False)
    delta = vals @ np.array([1,-1,-1,1])
    t = stats.ttest_1samp(delta,0)
    pd.DataFrame([dict(mean_contrast=delta.mean(),t=t.statistic,df=len(vals)-1,
                       p=t.pvalue)]).to_csv(dest/"criterion_interaction.csv",index=False)


def plot_criterion(tab,dest):
    levels = ["Low","High"]
    fig, ax = plt.subplots(figsize=(6.6,4.3))
    for i, level in enumerate(levels):
        t = tab.xs(level,level="OVS").loc[levels]
        ax.bar(np.arange(2)+.35*(i-.5), t.mean_C, .35, yerr=t.SEM, color=["lightgray","black"][i],
               edgecolor="black", error_kw=dict(ecolor=".3",elinewidth=1.1,capsize=4),label=level+" OVS")
    ax.set_xticks([0,1],["Low IGS","High IGS"],fontweight="bold")
    ax.set_ylabel("Response criterion (C)")
    ax.axhline(0,color="black",ls="--",lw=.9)
    ax.set_ylim(min(0,(tab.mean_C-tab.SEM).min()*1.1),max(0,(tab.mean_C+tab.SEM).max()*1.1))
    ax.legend(frameon=False,loc="upper center",bbox_to_anchor=(.5,1.14),ncol=2)
    save(fig,dest,"FigureS3")


def synchrony_example(trials,dest):
    # Recreate the data panel using the Witness example in the supplied figure.
    data = trials.query("movie == 'witness' and participant_id == 10").sort_values("segment_num")
    fig, ax = plt.subplots(figsize=(7.2,3.8))
    ax.plot(data.segment_num, data.pilot_mean, "o-", color="#51b4e8", markersize=3.6,
            linewidth=1, label="Individual-to-group synchrony (one participant)")
    ax.plot(data.segment_num, data.group_mean, linewidth=2, color="#d97406",
            label="Other-viewer synchrony")
    ax.set_xlabel("Segment number (3 s each)")
    ax.set_ylabel("Synchrony (r)")
    ax.legend(frameon=False,loc="lower center",bbox_to_anchor=(.5,1.01))
    save(fig,dest,"Witness_example")


def draw(trials, dest, main):
    task_performance(trials,dest,main)
    if main:
        forest(dest,"Figure3",[("YN","fig3_yn"),("2AFC","fig3_2afc")])
        forest(dest,"Figure4",[("Signal present","fig4_present"),("Signal absent","fig4_absent")])
        forest(dest,"FigureS2",[("YN","figS2_yn"),("2AFC","figS2_2afc")],raw=True)
        synchrony_example(trials,dest)
        switches(trials,dest)
        criterion(trials,dest,ties_high=True)
        alt = dest / "S3_notebook_ties_low"
        alt.mkdir(exist_ok=True)
        criterion(trials,alt,ties_high=False)
    else:
        forest(dest,"Figure5",[("2AFC","fig5_2afc")])

