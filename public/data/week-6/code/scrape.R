# Download the first two catalogue pages and the 40 book pages, once; build books.csv.
library(httr2)
library(rvest)
library(readr)
library(dplyr)

site <- "https://books.toscrape.com/"
dir.create("data/raw/html", recursive = TRUE, showWarnings = FALSE)

get <- function(url, name) {                  # download once; return the parsed page
  path <- file.path("data/raw/html", name)
  if (!file.exists(path)) {
    request(url) |>
      req_user_agent("MT4008 course example (Stockholm University)") |>
      req_perform(path = path)
    Sys.sleep(1)                              # be polite
  }
  read_html(path)
}

clean <- function(text) {   # the site repeats the start of each description, and ends it with "...more"
  text <- sub("\\s*\\.\\.\\.more$", "", text)
  k <- regexpr(substr(text, 1, 30), substr(text, 2, nchar(text)), fixed = TRUE)
  if (k > 0) substring(text, k + 1) else text
}

stars <- c(One = 1, Two = 2, Three = 3, Four = 4, Five = 5)
rows <- list()
for (page in 1:2) {
  url <- paste0(site, "catalogue/page-", page, ".html")
  catalogue <- get(url, paste0("catalogue-page-", page, ".html"))
  links <- catalogue |> html_elements("article.product_pod h3 a") |> html_attr("href")
  for (href in links) {
    book_url <- url_absolute(href, url)
    book_id <- basename(dirname(book_url))    # e.g. tipping-the-velvet_999
    b <- get(book_url, paste0(book_id, ".html"))
    desc <- b |> html_element("#product_description + p") |> html_text2()
    rows[[book_id]] <- tibble(
      book_id = book_id,
      title = b |> html_element("h1") |> html_text2(),
      category = b |> html_element("ul.breadcrumb li:nth-child(3) a") |> html_text2(),
      price_gbp = b |> html_element("p.price_color") |> html_text2() |>
        sub(pattern = "£", replacement = "") |> as.numeric(),
      stars = unname(stars[sub("star-rating ", "",
                               b |> html_element("p.star-rating") |> html_attr("class"))]),
      in_stock = b |> html_element("p.availability") |> html_text2() |>
        sub(pattern = ".*\\((\\d+) available\\).*", replacement = "\\1") |> as.integer(),
      description = clean(coalesce(desc, ""))
    )
  }
}
write_csv(bind_rows(rows), "data/books.csv")
