library(httr2)

readRenviron(".env")
llm_url <- Sys.getenv("LLM_URL")
api_key <- Sys.getenv("LLM_API_KEY")                # empty for Pollinations and Ollama
model <- Sys.getenv("LLM_MODEL")

chat <- function(...) {
  req <- request(llm_url) |>
    req_user_agent("MT4008 course example (Stockholm University)") |>
    req_body_json(list(model = model, ...)) |>
    req_timeout(180) |>
    req_retry(max_tries = 10,                         # too many requests (402 on Pollinations)
              is_transient = \(resp) resp_status(resp) %in% c(402, 429),
              after = \(resp) as.numeric(resp_header(resp, "retry-after", default = "60")))
  if (api_key != "") req <- req_auth_bearer_token(req, api_key)
  req_perform(req)
}
