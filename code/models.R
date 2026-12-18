# Fit each model from the trial table passed in by run_all.py.
suppressPackageStartupMessages({
  library(lme4)
  library(marginaleffects)
})
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3)
df <- read.csv(args[1], na.strings = c("", "NA"))
out <- args[2]
main <- args[3] == "YN_2AFC_study"
df$participant_id <- factor(df$participant_id)
# Scale the input correlations across all eligible trials before splitting by signal.
df$pilot_z <- as.numeric(scale(df$pilot_mean))
df$group_z <- as.numeric(scale(df$group_mean))
df$Z1 <- (df$pilot_z + df$group_z) / 2
df$Z2 <- (df$pilot_z - df$group_z) / 2

run_fit <- function(id, data, outcome, difficulty, predictors = c("Z1", "Z2")) {
  vars <- c(predictors, difficulty)
  data <- droplevels(data[complete.cases(data[,c(outcome, vars, "participant_id")]), ])
  # Equivalent parameterization improves numerical conditioning. Report effects
  # per original unit below. Leave synchrony in the original analysis units.
  center <- mean(data[[difficulty]])
  unit <- sd(data[[difficulty]])
  if (Sys.getenv("GULKA_ORIGINAL_SCALE") == "1") {
    center <- 0
    unit <- 1
  }
  data[[difficulty]] <- (data[[difficulty]] - center) / unit
  form <- reformulate(c(vars, "(1 | participant_id)"), response=outcome)
  m <- glmer(form, data=data, family=binomial(link="logit"),
             control=glmerControl(optimizer="bobyqa"))
  a <- as.data.frame(avg_slopes(m, variables=vars, type="response"))
  ame <- data.frame(Predictor=a$term, AME=a$estimate, CI_low=a$conf.low,
                    CI_high=a$conf.high, SE=a$std.error, p_value=a$p.value)
  cols <- c("AME","CI_low","CI_high","SE")
  ix <- ame$Predictor == difficulty
  ame[ix, cols] <- ame[ix, cols] / unit
  write.csv(ame, file.path(out, paste0(id, ".csv")), row.names=FALSE)
  # Transform the intercept, difficulty coefficient and covariance matrix together.
  beta <- fixef(m)
  Tmat <- diag(length(beta))
  dimnames(Tmat) <- list(names(beta), names(beta))
  Tmat["(Intercept)", difficulty] <- -center/unit
  Tmat[difficulty, difficulty] <- 1/unit
  beta <- drop(Tmat %*% beta)
  se <- sqrt(diag(Tmat %*% as.matrix(vcov(m)) %*% t(Tmat)))
  write.csv(data.frame(term=names(beta), estimate=beta, SE=se, z=beta/se,
                       p=2*pnorm(-abs(beta/se))), file.path(out, paste0(id, "_coefficients.csv")), row.names=FALSE)
  summary_file <- file.path(out, paste0(id, "_summary.txt"))
  writeLines(c(sprintf("Internal difficulty = (original - %.12g) / %.12g.", center, unit),
               "Coefficient and AME CSV files use original difficulty percentage points.",
               "AME intervals propagate fixed-effect uncertainty only.", ""),
             summary_file)
  capture.output(summary(m), file=summary_file, append=TRUE)
  message(id, "   n = ", nobs(m), "   participants = ", nlevels(data$participant_id))
  data.frame(model=id, n=nobs(m), participants=nlevels(data$participant_id),
             difficulty_center=center, difficulty_sd=unit, singular=isSingular(m), optimizer_code=m@optinfo$conv$opt,
             messages=paste(m@optinfo$conv$lme4$messages, collapse=" | "),
             logLik=as.numeric(logLik(m)), AIC=AIC(m),
             participant_sd=unname(attr(VarCorr(m)$participant_id, "stddev")[1]))
}

yn <- "correct_response_occlusion"
afc <- "correct_response"
difficultyYN <- "mean_correct_YN_LOO"
difficultyAFC <- "mean_correct_2AFC_LOO"
raw <- c("pilot_mean", "group_mean")
if (main) {
  fits <- rbind(
    run_fit("fig3_yn", df, yn, difficultyYN),
    run_fit("fig3_2afc", df, afc, difficultyAFC),
    run_fit("fig4_present", subset(df, !is.na(signal_present)), yn, "mean_correct_YN_LOO_signal_present"),
    run_fit("fig4_absent", subset(df, !is.na(signal_absent)), yn, "mean_correct_YN_LOO_signal_absent"),
    run_fit("figS2_yn", df, yn, difficultyYN, raw),
    run_fit("figS2_2afc", df, afc, difficultyAFC, raw)
  )
} else {
  fits <- run_fit("fig5_2afc", df, "accuracy", difficultyAFC)
}
write.csv(fits, file.path(out, "model_checks.csv"), row.names=FALSE)
capture.output(sessionInfo(), file=file.path(out, "R_sessionInfo.txt"))
