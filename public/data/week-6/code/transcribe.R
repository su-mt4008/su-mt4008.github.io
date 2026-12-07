# Through an API (Groq's free Whisper):  renv::install("av")
library(av)
library(httr2)
library(jsonlite)
readRenviron(".env")

# 73 MB of video become 3 MB of sound: the API takes at most 25 MB
av_audio_convert("data/raw/plants.webm", "data/raw/plants.mp3", channels = 1, sample_rate = 16000)
resp <- request("https://api.groq.com/openai/v1/audio/transcriptions") |>
  req_auth_bearer_token(Sys.getenv("LLM_API_KEY")) |>
  req_body_multipart(file = curl::form_file("data/raw/plants.mp3"),
                     model = "whisper-large-v3-turbo", language = "en",
                     response_format = "verbose_json") |>       # with the segments and their times
  req_perform()
writeBin(resp_body_raw(resp), "data/raw/transcript-response.json")  # exactly as received
segments <- resp_body_json(resp, simplifyVector = TRUE)$segments[, c("start", "end", "text")]
write_json(segments, "data/transcript.json", pretty = TRUE)
