# %% [markdown]
# # Dubai tolls and parking: starter
#
# Salik toll gates, tariffs since 2007 and public parking fees, collected with their official sources by
# [Taza](https://taza.ae/). Libraries and a calculator:
# [taza-ae/dubai-salik-parkin](https://github.com/taza-ae/dubai-salik-parkin).

# %%
import glob
import json

import pandas as pd

RELEASE = "https://raw.githubusercontent.com/taza-ae/dubai-salik-parkin/v1.0.0/data/"


def path(name):
    """Find a file of the dataset on Kaggle; elsewhere read it from the GitHub release."""
    hits = glob.glob(f"/kaggle/input/**/{name}", recursive=True)
    return hits[0] if hits else RELEASE + name


gates = pd.read_csv(path("salik_gates.csv"), parse_dates=["opened"])
gates[["gate", "road", "opened"]]

# %% [markdown]
# ## Gates in service, year by year

# %%
gates.groupby(gates.opened.dt.year).size().cumsum().rename("gates in service")

# %% [markdown]
# ## What parking costs by zone and length

# %%
fees = pd.read_csv(path("parkin_tariffs.csv"))
fees.pivot(index="hours", columns="zone", values="peak_aed")

# %% [markdown]
# ## What the peak adds

# %%
fees.assign(extra=fees.peak_aed - fees.off_peak_aed).query("extra > 0").pivot(index="hours", columns="zone", values="extra")

# %% [markdown]
# Credit: Taza (https://taza.ae), dubai-salik-parkin. CC BY 4.0.
