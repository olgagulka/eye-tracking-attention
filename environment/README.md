# Environment

The verification run used Python 3.13.9 and R 4.4.3 on macOS with lme4 2.0-1, marginaleffects 0.32.0 and Matrix 1.7-5. See R_sessionInfo.txt for the packages that were loaded. The Python and R processes communicate by CSV. No rpy2, R kernel or Jupyter server is needed for the command line.

From the extracted package directory, with Python 3.13 and R installed, run the following in a terminal on macOS or Linux. Installing missing dependencies requires package repository access. The analysis itself runs offline.

```sh
python3 -m venv ../gaze-env
source ../gaze-env/bin/activate
python -m pip install -r environment/requirements.txt
Rscript --vanilla -e 'install.packages(c("lme4", "marginaleffects"), repos="https://cloud.r-project.org")'
Rscript --vanilla environment/check.R
python run_all.py --verify-files
```

The install command retrieves available R packages. If the reported versions differ, use an isolated R library and request the tested package versions with the following R commands. R packages may need build tools, a compatible Matrix version and compilers. The recorded environment describes the tested machine. It is not a complete operating system image.

```r
install.packages("remotes", repos = "https://cloud.r-project.org")
options(repos = c(CRAN = "https://cloud.r-project.org"))
remotes::install_version("Matrix", version = "1.7-5", upgrade = "never")
remotes::install_version("lme4", version = "2.0-1", upgrade = "never")
remotes::install_version("marginaleffects", version = "0.32.0", upgrade = "never")
```

For the optional study notebooks install JupyterLab and ipykernel in the Python environment. Open JupyterLab from the extracted folder. The kernel must find Rscript on PATH. Keep the folder structure intact. Arial, Helvetica and DejaVu Sans are tried in that order. Font availability can change text widths.

The numerical checks in code/validate.py are independent of font choice. The modelling code records the installed R packages for each run. Current marginaleffects prints a warning about uncertainty in mixed models. As in the historical calls, the default conditional predictions include fitted participant intercepts and the delta-method intervals propagate fixed-effect uncertainty only.
