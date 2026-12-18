expected <- c(lme4="2.0-1", marginaleffects="0.32.0", Matrix="1.7-5")
cat(R.version.string, "\n")
for (p in names(expected)) {
  if (!requireNamespace(p, quietly=TRUE)) stop(paste("Missing package", p))
  cat(p, as.character(packageVersion(p)), "  tested", expected[[p]], "\n")
}
