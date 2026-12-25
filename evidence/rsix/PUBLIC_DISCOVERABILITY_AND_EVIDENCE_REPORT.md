# Public discoverability and evidence report

Date: 25 December 2026. Site: <https://cainstudio.github.io/cain-42-rsi-x/>

The documentation site is public and can be crawled. **It is not known to be indexed by Google, and no search ranking is claimed.**

## Status

| Step | Status | Basis |
|---|---|---|
| Public website | **DONE** | All 16 pages answered with HTTP 200 on 25 December 2026 |
| Crawlable | **DONE** | No page blocks search engines, except the error page |
| Sitemap published | **DONE** | [sitemap.xml](https://cainstudio.github.io/cain-42-rsi-x/sitemap.xml), 16 addresses |
| Search Console ownership | **NOT DONE** | Needs the owner's Google account |
| Sitemap submitted to Google | **NOT DONE** | Needs the step above |
| Indexed by Google | **NOT CONFIRMED** | No evidence collected |
| Search ranking | **NOT OBSERVED** | Nothing can be claimed |

## What was published

- 16 pages in [`docs/`](../../docs), built by GitHub Pages from the branch `docs/rsix-public-site`. They start from the evidence release at `a512de9e8556d61c51aed69497db6e0cc108615b`.
- For each page: its own title and description, a canonical address, social preview data, structured data (JSON-LD), and a link to its source.
- Diagrams that mark each part as implemented, partial or not connected.
- Repository description, website link and 11 topics.

The audited `main` branch was not changed and stays at `e49e58dd`.

Earlier pages on the branch `stage20.29-public-docs-site` (`7ee676c`) cover the same subjects in shorter form. That branch is preserved and was not merged. Its `.html` addresses were never live.

## Update after Stage 20.31

On 25 December 2026, 13 pages were changed to describe Stage 20.31 (`f705ae6093588496b66907ed7602a4f9b06dc6b3`) and now link to that commit. They cover the adoption transaction, crash recovery, the routes that stay open, and the engine comparison, which did not show that the new engine ends better. The checks below describe the first publication.

## Checks

| Check | Result |
|---|---|
| Titles and descriptions | 16 different titles, 16 different descriptions |
| One main heading, canonical address, valid JSON-LD on each page | 16 of 16 |
| Internal links, including links to sections | 0 broken |
| Links to files at fixed commits | 52 found, 0 missing |
| Phone layout | Checked by screenshot at 500 pixels wide, on two pages |
| Secrets in the new files | None found by pattern search |
| Repository workflows on the site commit `97b32361d10fb05a5bba62519d4f161c1aaef9cb` | All 4 passed: [51720457939](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51720457939), [51720457954](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51720457954), [51720457823](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51720457823), [51720457920](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51720457920) |
| The commit that adds this report | See [all runs of this branch](https://github.com/cainstudio/cain-42-rsi-x/actions?query=branch%3Adocs%2Frsix-public-site); a file cannot name its own commit |

## Where the evidence is

| Subject | Location |
|---|---|
| Stage 20.24, preserved and not integrated | [Checkpoint](stage20/stage20.24-checkpoint/README.md) |
| Stage 20.25, receipts | [Record](stage20/stage20.25-receipt-provenance/README.md) |
| Stage 20.26, authorization, with ten known gaps | [Record](stage20/stage20.26-authorization-ledger/README.md) |
| Stage 20.27, evidence center | [Index](README.md) |
| Corrections | [Errata](stage20/ERRATA.md) |

## What the owner has to do for Google

1. Open [Google Search Console](https://search.google.com/search-console) and add a property of the type **URL prefix**: `https://cainstudio.github.io/cain-42-rsi-x/`
2. Choose **HTML file** as the verification method and download the file. It is not secret.
3. Put the file unchanged into `docs/` on the branch `docs/rsix-public-site`, wait for the site to update, and select **Verify**.
4. Under **Sitemaps**, submit `sitemap.xml`.
5. Under **URL inspection**, check the home page and select **Request indexing**.

Google decides whether and when to index a page. The **Pages** report in Search Console is the evidence for indexing.

## Known limits

- **robots.txt:** search engines read it only at the root of a domain. The file on this site therefore has no effect. No root file exists, which allows crawling. The sitemap has to be submitted in Search Console.
- **No license:** the repository grants no reuse rights yet, which may put off contributors.
- **Links from other sites** were not sought or measured.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0 · Independent security audit of the Stage 20 code: NOT PERFORMED
