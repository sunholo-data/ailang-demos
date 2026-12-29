# /// script
# requires-python = "==3.13.*"
# dependencies = ["scikit-learn==1.10.0", "statsmodels==0.15.0", "lifelines==0.30.3", "pandas==2.3.3", "scipy==1.18.1", "numpy==2.3.5"]
# ///
"""Do the workbook's analysis again with scikit-learn, statsmodels and lifelines.

Reads data/penguins_raw.csv and OUT/plan.json (which rows went where, the chosen recipes and the
simulated people). It never sees AILANG's results. Writes OUT/python.json:
  same     each number, worked out with the convention AILANG uses
  default  the same number as the library gives it by default, where that differs
  random   intervals from random resamples, which cannot match exactly

Run from prediction_workbook/ :  uv run --no-project checks/python_side.py OUT
"""
import json, platform, sys
import lifelines, numpy as np, pandas as pd, scipy, sklearn, statsmodels, statsmodels.api as sm
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import logrank_test
from lifelines.utils import median_survival_times
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.compose import make_column_transformer
from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn import metrics as M
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

out = sys.argv[1] if len(sys.argv) > 1 else "out"
plan = json.load(open(f"{out}/plan.json"))
same, default, rand = {}, {}, {}

# ---- table
raw = pd.read_csv("data/penguins_raw.csv")
NAMES = {"Culmen Length (mm)": "bill length", "Culmen Depth (mm)": "bill depth", "Flipper Length (mm)": "flipper length", "Body Mass (g)": "body mass"}
raw = raw.rename(columns=NAMES)
FOUR = list(NAMES.values())
raw["species"] = raw["Species"].str.split().str[0]
raw["bird"] = raw["species"] + "/" + raw["Island"] + "/" + raw["Individual ID"]
raw["male"] = raw["Sex"].map({"MALE": 1.0, "FEMALE": 0.0})
sized = raw[FOUR].notna().all(axis=1)
used = raw[sized & raw["male"].notna()]
same |= {"data.rows": len(raw), "data.used": len(used), "data.noMeasurements": int((~sized).sum()), "data.noSex": int((sized & raw["male"].isna()).sum()), "data.birds": used["bird"].nunique()}

def pick(part):
    return raw.loc[part["train"]], raw.loc[part["test"]]

train, test = pick(plan["split"])
folds = [pick(f) for f in plan["folds"]]
assert set(train.index) | set(test.index) == set(used.index) and not set(train["bird"]) & set(test["bird"])

# ---- preparation and recipes, the scikit-learn way
def prepare(measures, pcs, species, sex):
    numeric = make_pipeline(StandardScaler(), PCA(pcs)) if pcs else StandardScaler()
    steps = [(numeric, measures)]
    if species: steps.append((OneHotEncoder(drop="first", sparse_output=False), ["species"]))
    if sex: steps.append(("passthrough", ["male"]))
    return make_column_transformer(*steps)

THREE = FOUR[:3]
SEX = {"mass": (["body mass"], 0, False, False), "pca": (FOUR, 2, False, False), "all": (FOUR, 0, False, False), "species": (FOUR, 0, True, False)}
MASS = {"flipper": (["flipper length"], 0, False, False), "pca": (THREE, 2, False, False), "species": (THREE, 0, True, False), "sex": (THREE, 0, True, True)}

def columns(recipe):
    measures, pcs, species, sex = recipe
    return ["intercept"] + ([f"PC{i + 1}" for i in range(pcs)] if pcs else measures) + (["Chinstrap", "Gentoo"] if species else []) + (["male"] if sex else [])

def logit():  # no penalty, solved tightly
    return LogisticRegression(alpha=0, solver="newton-cholesky", tol=1e-12, max_iter=1000)

sem = lambda xs: np.std(xs, ddof=1) / np.sqrt(len(xs))
for name, recipe in SEX.items():
    loss, auc = [], []
    for a, b in folds:
        p = make_pipeline(prepare(*recipe), logit()).fit(a, a["male"]).predict_proba(b)[:, 1]
        loss.append(M.log_loss(b["male"], p)); auc.append(M.roc_auc_score(b["male"], p))
    same |= {f"sex.cv.logLoss.{name}": np.mean(loss), f"sex.cv.se.{name}": sem(loss), f"sex.cv.auc.{name}": np.mean(auc)}
for name, recipe in MASS.items():
    err, r2 = [], []
    for a, b in folds:
        p = make_pipeline(prepare(*recipe), LinearRegression()).fit(a, a["body mass"]).predict(b)
        err.append(M.root_mean_squared_error(b["body mass"], p)); r2.append(M.r2_score(b["body mass"], p))
    same |= {f"mass.cv.rmse.{name}": np.mean(err), f"mass.cv.se.{name}": sem(err), f"mass.cv.r2.{name}": np.mean(r2)}

# ---- groups
scaler = StandardScaler().fit(train[FOUR])
z = scaler.transform(train[FOUR])
for name, m, s in zip(FOUR, scaler.mean_, scaler.scale_):
    same |= {f"scale.mean.{name}": m, f"scale.sd.{name}": s}
full = PCA().fit(z)
for i, share in enumerate(full.explained_variance_ratio_):
    same[f"pca.exact.share.{i + 1}"] = share
for i in range(2):
    same[f"pca.power.share.{i + 1}"] = full.explained_variance_ratio_[i]
    c = full.components_[i] * np.sign(full.components_[i][np.argmax(np.abs(full.components_[i]))])
    for j, w in enumerate(c):
        same[f"pca.power.weight{i + 1}.{j + 1}"] = w
pc = full.transform(z)[:, :2]
for k in range(2, 7):
    km = KMeans(k, n_init=200, tol=0, random_state=0).fit(pc)
    same |= {f"groups.k{k}.inertia": km.inertia_, f"groups.k{k}.silhouette": M.silhouette_score(pc, km.labels_), f"groups.k{k}.agreement": M.adjusted_rand_score(train["species"], km.labels_)}

# ---- the chosen classifier, with statsmodels
def matrix(recipe):
    prep = prepare(*recipe).fit(train)
    return sm.add_constant(prep.transform(train)), sm.add_constant(prep.transform(test), has_constant="add")

def coefs(tag, names, fit):
    for n, b, s, p in zip(names, fit.params, fit.bse, fit.pvalues):
        same.update({f"{tag}.coef.{n}": b, f"{tag}.se.{n}": s, f"{tag}.p.{n}": p})

recipe = SEX[plan["sexRecipe"]]
x, xt = matrix(recipe)
y, yt = train["male"].to_numpy(), test["male"].to_numpy()
fit = sm.Logit(y, x).fit(method="newton", tol=1e-14, maxiter=200, disp=0)
coefs("sex", columns(recipe), fit)
p = fit.predict(xt)
hard = p >= 0.5
share = y.mean()  # intercept-only model, by its formula
lr = 2 * (fit.llf - len(y) * (share * np.log(share) + (1 - share) * np.log(1 - share)))
precision, recall, _ = M.precision_recall_curve(yt, p)
same |= {"sex.lr.chi2": lr, "sex.lr.p": stats.chi2.sf(lr, x.shape[1] - 1), "sex.aic": fit.aic,
         "sex.test.accuracy": M.accuracy_score(yt, hard), "sex.test.precision": M.precision_score(yt, hard), "sex.test.recall": M.recall_score(yt, hard),
         "sex.test.f1": M.f1_score(yt, hard), "sex.test.mcc": M.matthews_corrcoef(yt, hard), "sex.test.auc": M.roc_auc_score(yt, p),
         "sex.test.prAuc": M.auc(recall, precision), "sex.test.logLoss": M.log_loss(yt, p), "sex.test.brier": M.brier_score_loss(yt, p)}
default |= {"sex.lr.chi2": fit.llr, "sex.lr.p": fit.llr_pvalue}
plain = make_pipeline(prepare(*recipe), LogisticRegression()).fit(train, y).predict_proba(test)[:, 1]
default |= {"sex.test.logLoss": M.log_loss(yt, plain), "sex.test.auc": M.roc_auc_score(yt, plain), "sex.test.prAuc": M.average_precision_score(yt, p)}

# ---- the chosen regression, with statsmodels
recipe = MASS[plan["massRecipe"]]
x, xt = matrix(recipe)
m, mt = train["body mass"].to_numpy(), test["body mass"].to_numpy()
fit = sm.OLS(m, x).fit()
coefs("mass", columns(recipe), fit)
pm = fit.predict(xt)
same |= {"mass.sigma": np.sqrt(fit.scale), "mass.condition": np.linalg.cond(x), "mass.r2": fit.rsquared, "mass.adjR2": fit.rsquared_adj,
         "mass.aic": fit.aic + 2, "mass.bic": fit.bic + np.log(len(m)),
         "mass.test.rmse": M.root_mean_squared_error(mt, pm), "mass.test.mae": M.mean_absolute_error(mt, pm), "mass.test.r2": M.r2_score(mt, pm)}
default |= {"mass.aic": fit.aic, "mass.bic": fit.bic}
for i, (lo, hi) in enumerate(fit.get_prediction(xt).conf_int(obs=True, alpha=0.05)):
    same |= {f"mass.interval.lo.{i}": lo, f"mass.interval.hi.{i}": hi}

# ---- resampled intervals: whole birds, other random numbers
rng = np.random.default_rng(plan["seed"])
rows = [np.flatnonzero(test["bird"].to_numpy() == b) for b in test["bird"].unique()]
draws = [np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))]) for _ in range(2000)]
for name, f in {"sex.test.accuracy": lambda d: M.accuracy_score(yt[d], hard[d]), "sex.test.auc": lambda d: M.roc_auc_score(yt[d], p[d]), "mass.test.rmse": lambda d: M.root_mean_squared_error(mt[d], pm[d])}.items():
    rand[f"{name}.lo"], rand[f"{name}.hi"] = np.quantile([f(d) for d in draws], [0.025, 0.975])

# ---- survival
arms = {k: pd.DataFrame(plan[k]) for k in ("control", "treated")}
for name, d in arms.items():
    km = KaplanMeierFitter().fit(d["time"], d["event"])
    ci = km.confidence_interval_survival_function_
    for day in (180.0, 365.0):
        tag = f"survival.{name}.day{day}"
        lo, hi = ci[ci.index <= day].iloc[-1]
        s = km.predict(day)
        steps = km.event_table[(km.event_table.index <= day) & (km.event_table["observed"] > 0)]
        green = (steps["observed"] / (steps["at_risk"] * (steps["at_risk"] - steps["observed"]))).sum()
        same |= {f"{tag}.survival": s, f"{tag}.lo": lo, f"{tag}.hi": hi, f"{tag}.se": s * np.sqrt(green)}
    med = median_survival_times(ci).iloc[0]
    same |= {f"survival.{name}.median": km.median_survival_time_, f"survival.{name}.median.lo": med.iloc[0], f"survival.{name}.median.hi": med.iloc[1]}
rank = logrank_test(arms["control"]["time"], arms["treated"]["time"], arms["control"]["event"], arms["treated"]["event"])
same |= {"survival.logRank.chi2": rank.test_statistic, "survival.logRank.p": rank.p_value}
both = pd.concat([arms["control"].assign(treated=0.0), arms["treated"].assign(treated=1.0)], ignore_index=True)
# At 1e-12 lifelines stops one step early, 1e-8 from the answer
efron = CoxPHFitter().fit(both, "time", "event", fit_options={"precision": 1e-15}).summary.loc["treated"]
same |= {"survival.cox.beta": efron["coef"], "survival.cox.se": efron["se(coef)"], "survival.cox.p": efron["p"]}
breslow = sm.PHReg(both["time"], both[["treated"]], status=both["event"], ties="breslow").fit(tol=1e-14)
default |= {"survival.cox.beta": breslow.params[0], "survival.cox.se": breslow.bse[0], "survival.cox.p": breslow.pvalues[0]}

clean = lambda d: {k: float(v) for k, v in d.items() if np.isfinite(v)}
versions = {"Python": platform.python_version(), "scikit-learn": sklearn.__version__, "statsmodels": statsmodels.__version__, "lifelines": lifelines.__version__, "scipy": scipy.__version__, "numpy": np.__version__, "pandas": pd.__version__}
json.dump({"versions": versions, "same": clean(same), "default": clean(default), "random": clean(rand)}, open(f"{out}/python.json", "w"), indent=1)
print(f"Python: {len(same)} numbers, " + ", ".join(f"{k} {v}" for k, v in versions.items()))
