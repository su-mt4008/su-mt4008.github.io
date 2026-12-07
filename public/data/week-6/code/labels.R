library(jsonlite)
library(readr)
library(dplyr)

schema <- fromJSON("prompts/books-schema.json", simplifyVector = FALSE)

check <- function(r) {    # the answer as a list if it finished and fits the schema, otherwise NULL
  choice <- r$choices[[1]]
  if (!identical(choice$finish_reason, "stop")) return(NULL)  # cut off, refused or filtered
  a <- tryCatch(fromJSON(choice$message$content, simplifyVector = FALSE), error = \(e) NULL)
  props <- schema$properties
  if (!is.list(a) || !setequal(names(a), names(props))) return(NULL)
  for (f in names(props)) {
    v <- a[[f]]
    types <- unlist(props[[f]]$type)
    allowed <- unlist(props[[f]]$enum)
    ok <- if (is.null(v)) "null" %in% types
      else if (is.logical(v)) "boolean" %in% types
      else if (is.character(v)) "string" %in% types && (is.null(allowed) || v %in% allowed)
      else if (is.numeric(v)) any(c("number", "integer") %in% types)
      else if (is.list(v)) "array" %in% types && all(unlist(v) %in% unlist(props[[f]]$items$enum))
      else FALSE
    if (!isTRUE(ok)) return(NULL)
  }
  a
}

files <- list.files(commandArgs(trailingOnly = TRUE)[1], pattern = "\\.json$", full.names = TRUE)
labels <- bind_rows(lapply(files, function(f) {
  r <- fromJSON(f, simplifyVector = FALSE)
  a <- check(r)
  row <- tibble(book_id = sub("\\.json$", "", basename(f)), model = r$model, valid = !is.null(a))
  if (!is.null(a)) row <- bind_cols(row, as_tibble(lapply(a, \(v) if (is.null(v)) NA else v)))
  row
}))
write_csv(labels, "data/llm-labels.csv")
cat(sum(labels$valid), "of", nrow(labels), "answers valid\n")
