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

# Keep trials with a left or right response. Trials without a key press within 3 s
# are missing, not incorrect. Peer (leave-one-out) accuracy is recomputed from the
# answered trials so that nonresponses do not enter the difficulty covariate either.
answered <- function(data, outcome, difficulty, response) {
  data <- data[data[[response]] %in% c("left", "right"), ]
  trial <- paste(data$movie, data$segment_num)
  total <- ave(data[[outcome]], trial, FUN=sum)
  n <- ave(data[[outcome]], trial, FUN=length)
  data[[difficulty]] <- ifelse(n > 1, 100 * (total - data[[outcome]]) / (n - 1), NA)
  data
}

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

# Does the IGS effect differ between signal-present and signal-absent YN trials?
# One model over all answered YN trials, with the condition-specific peer accuracy
# used for Figure 4 as the difficulty covariate.
signal_interaction <- function(data, outcome) {
  present <- !is.na(data$signal_present)
  data <- data[present | !is.na(data$signal_absent), ]
  data$signal <- as.integer(!is.na(data$signal_present))
  data$difficulty <- ifelse(data$signal == 1, data$mean_correct_YN_LOO_signal_present,
                            data$mean_correct_YN_LOO_signal_absent)
  data <- droplevels(data[complete.cases(data[, c(outcome, "Z1", "Z2", "difficulty")]), ])
  data$difficulty <- as.numeric(scale(data$difficulty))
  m <- glmer(reformulate(c("Z1", "Z2 * signal", "difficulty", "(1 | participant_id)"), response=outcome),
             data=data, family=binomial(link="logit"), control=glmerControl(optimizer="bobyqa"))
  b <- summary(m)$coefficients
  write.csv(data.frame(term=rownames(b), estimate=b[,1], SE=b[,2], z=b[,3], p=b[,4], n=nobs(m)),
            file.path(out, "signal_interaction.csv"), row.names=FALSE)
  messages <- m@optinfo$conv$lme4$messages
  if (length(messages) || isSingular(m)) warning("Review signal interaction fit: ", paste(messages, collapse=" | "))
  message("signal_interaction   n = ", nobs(m), "   Z2 x signal p = ", signif(b["Z2:signal", 4], 4))
}

yn <- "correct_response_occlusion"
afc <- "correct_response"
difficultyYN <- "mean_correct_YN_LOO"
difficultyAFC <- "mean_correct_2AFC_LOO"
raw <- c("pilot_mean", "group_mean")
if (main) {
  signal_interaction(df, yn)
  dfYN <- answered(df, yn, difficultyYN, "response_occlusion")
  dfAFC <- answered(df, afc, difficultyAFC, "final_choice")
  fits <- rbind(
    run_fit("fig3_yn", dfYN, yn, difficultyYN),
    run_fit("fig3_2afc", dfAFC, afc, difficultyAFC),
    run_fit("fig4_present", subset(df, !is.na(signal_present)), yn, "mean_correct_YN_LOO_signal_present"),
    run_fit("fig4_absent", subset(df, !is.na(signal_absent)), yn, "mean_correct_YN_LOO_signal_absent"),
    run_fit("figS2_yn", dfYN, yn, difficultyYN, raw),
    run_fit("figS2_2afc", dfAFC, afc, difficultyAFC, raw)
  )
} else {
  dfAFC <- answered(df, "accuracy", difficultyAFC, "final_choice")
  fits <- run_fit("fig5_2afc", dfAFC, "accuracy", difficultyAFC)
}
write.csv(fits, file.path(out, "model_checks.csv"), row.names=FALSE)
capture.output(sessionInfo(), file=file.path(out, "R_sessionInfo.txt"))
