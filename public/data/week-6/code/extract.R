library(httr2)
library(jsonlite)
library(readr)
library(dplyr)
source("llm.R")

prompt <- read_file("prompts/books.txt")
schema <- fromJSON("prompts/books-schema.json", simplifyVector = FALSE)
# a new prompt, schema or LLM gets a new folder
version <- substr(rlang::hash(list(prompt, schema, model)), 1, 8)
raw <- file.path("data/raw/llm", version)
dir.create(raw, recursive = TRUE, showWarnings = FALSE)

books <- read_csv("data/books.csv") |> filter(!is.na(description))
for (i in seq_len(nrow(books))) {
  path <- file.path(raw, paste0(books$book_id[i], ".json"))
  if (file.exists(path)) next                 # already asked: don't ask again
  r <- chat(messages = list(list(role = "system", content = prompt),
                            list(role = "user", content = books$description[i])),
            temperature = 0, seed = 4008,     # the most likely answer, as far as the service allows
            response_format = list(type = "json_schema",
              json_schema = list(name = "book", strict = TRUE, schema = schema)))
  writeBin(resp_body_raw(r), path)            # exactly as received
}
cat("answers in", raw, "\n")
