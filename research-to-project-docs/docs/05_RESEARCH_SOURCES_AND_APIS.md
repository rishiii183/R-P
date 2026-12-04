# 05 — Research Sources and API Integration

**Research checked:** 4 December 2026. Provider policies, fields, authentication and quotas can change; re-check official documentation before shipping.

## 1. Recommendation

Use multiple scholarly data providers behind adapters. Do not rely on a single API or make an LLM the source of paper metadata.

| Provider | Role in product | MVP priority | Key notes |
|---|---|---:|---|
| arXiv | Preprint discovery, especially computing, physics and mathematics | P0 | Atom/XML API; submission and update dates; not a comprehensive peer-reviewed index |
| Semantic Scholar | Broad academic discovery and graph metadata | P0 | Paper search, publication date filters, authors, citations and OA PDF field |
| OpenAlex | Broad cross-disciplinary works metadata and date filtering | P0 | Search/filter/sort/select; useful for broad coverage and OA metadata |
| Crossref | DOI and publisher-deposited bibliographic metadata | P1 | Useful for DOI, title, dates, venue and update/correction metadata |
| Unpaywall | DOI-based open-access status and best OA location | P1 | Use DOI lookup, not the retired search endpoint |

## 2. arXiv API

Official documentation:

- API basics: https://info.arxiv.org/help/api/basics.html
- User's manual: https://info.arxiv.org/help/api/user-manual.html
- Terms of use: https://info.arxiv.org/help/api/tou.html

### Useful capabilities

- Search by fields and categories.
- Return title, authors, abstract (`summary`), categories and arXiv identifier.
- Sort by `relevance`, `lastUpdatedDate` or `submittedDate` and specify `ascending` or `descending`.
- Atom 1.0 response format.

### Example request

```http
GET https://export.arxiv.org/api/query?search_query=all:%22prompt%20injection%22&sortBy=submittedDate&sortOrder=descending&max_results=50
```

Use URL encoding for query terms. Parse Atom XML with an XML parser; do not regex-parse the response.

### Important date semantics

- `<published>` is the date the **first version** was submitted and processed by arXiv.
- `<updated>` is the date the retrieved version was submitted and processed.
- These are arXiv repository dates, not proof of the final journal/conference publication date.
- Store them as `first_submitted_at` and `repository_updated_at`, not generic `published_at`.

### Rate and usage rules

- arXiv asks clients to include roughly a **3-second delay** between sequential API calls.
- The current manual describes a maximum `max_results` of 30,000, in slices of up to 2,000; normal application queries should be much smaller.
- Refine broad searches rather than repeatedly requesting huge result sets.
- Do not circumvent rate limits.
- arXiv states e-prints remain subject to copyright. Do not store and serve PDFs/source files from the platform unless the copyright holder's permission or the submission license permits it. Link to arXiv by default.

## 3. Semantic Scholar Academic Graph API

Official documentation: https://api.semanticscholar.org/api-docs/

### Useful capabilities

- Paper search and lookup.
- `publicationDateOrYear` date range filter (inclusive).
- `fields` parameter to request specific fields.
- `openAccessPdf` field and filter.
- Citation counts and publication type metadata.

### Example request

```http
GET https://api.semanticscholar.org/graph/v1/paper/search?query=large%20language%20model%20security&publicationDateOrYear=2024-12-04:2026-12-04&limit=100&fields=paperId,title,abstract,year,publicationDate,authors,externalIds,openAccessPdf,citationCount,url,publicationTypes
```

Validate the endpoint's current maximum page/limit and field support before production. Search results may be capped; use bulk search or provider-specific alternatives for larger discovery tasks.

### Authentication and throttling

- Most endpoints can be used without a key but are shared/throttled.
- Semantic Scholar recommends requesting and supplying an API key.
- Its API product documentation currently lists an introductory API-key rate of 1 request per second; higher quota may require coordination.
- Implement a provider-specific limiter. Do not assume the same quota applies to every key/account.

## 4. OpenAlex API

Official documentation:

- API reference: https://help.openalex.org/api/
- Filtering: https://help.openalex.org/api/filtering/
- Authentication: https://help.openalex.org/api/authentication/

### Useful capabilities

- Broad works graph and metadata search.
- Query filtering, sorting, paging and field selection.
- Publication date range filters using `from_publication_date` and `to_publication_date`.
- Open-access and best OA location metadata.
- Basic use is free to start without a key; a free API key increases the daily budget according to current docs.

### Example request

```http
GET https://api.openalex.org/works?search=large%20language%20model%20security&filter=from_publication_date:2024-12-04,to_publication_date:2026-12-04&per-page=25&select=id,doi,title,publication_date,publication_year,authorships,primary_location,biblio,open_access,ids,cited_by_count,type
```

Use only fields currently documented for `/works`; field names may evolve. The API provides a live property reference. Use an email/API key as required by current access guidance, and handle `429` responses.

## 5. Crossref REST API

Official documentation: https://www.crossref.org/documentation/retrieve-metadata/rest-api/

### Role

Use Crossref to enrich/verify DOI records and publisher-deposited metadata. Crossref metadata is supplied by members and trusted sources. It can include license information and post-publication update data. It is not a full-text paper API.

### Example request

```http
GET https://api.crossref.org/works?query.bibliographic=prompt%20injection%20large%20language%20models&filter=from-pub-date:2024-12-04,until-pub-date:2026-12-04&rows=20
User-Agent: ResearchToProject/0.1 (mailto:contact@example.com)
```

- Use the rate-limit headers in responses; Crossref limits can depend on pool and query type.
- Include a contact email / identifiable user agent as recommended by Crossref.
- Treat publisher metadata as authoritative for the publisher-deposited record, not necessarily complete or error-free.

## 6. Unpaywall REST API

Official documentation: https://unpaywall.org/api

### Role

Use Unpaywall for open-access status and best OA location **when a DOI is available**.

### Example request

```http
GET https://api.unpaywall.org/v2/10.0000/example-doi?email=contact@example.com
```

### Critical current change

Unpaywall's `/v2/search` endpoint was retired on **18 September 2026** and returns `410 Gone` according to the current API documentation. Use OpenAlex search for broad paper discovery. Do not build new search functionality around Unpaywall's retired endpoint.

The current documentation lists a limit of 100,000 requests/day. The API requires an email parameter. Re-check current policy before launch.

## 7. Date model and display rules

Do not collapse every provider's date into one field named `published_at`.

| Canonical field | Meaning |
|---|---|
| `publisher_publication_date` | Publication date reported by a publisher/deposited metadata provider |
| `first_submitted_at` | First repository submission/processing date, e.g. arXiv `<published>` |
| `repository_updated_at` | Repository version update date, e.g. arXiv `<updated>` |
| `indexed_at` | When our system retrieved/stored the provider record |
| `version_label` | Repository version such as v1/v2 when supplied |

UI examples:

- `Published in venue: 12 Mar 2025` — only when venue/publisher metadata supports it.
- `First submitted to arXiv: 12 Mar 2025` — for repository submission.
- `Updated on arXiv: 18 Jun 2025` — for repository update.
- `Publication date unavailable; year reported as 2025` — when only year is known.

Never infer a date from search ranking or an ID.

## 8. Canonical paper record

At minimum:

```json
{
  "canonical_id": "uuid",
  "title": "A paper title",
  "abstract": "Provider-sourced abstract text",
  "authors": ["Author A", "Author B"],
  "doi": "10.xxxx/example",
  "arxiv_id": null,
  "semantic_scholar_id": null,
  "openalex_id": null,
  "publisher_publication_date": null,
  "first_submitted_at": null,
  "repository_updated_at": null,
  "venue": null,
  "publication_type": null,
  "is_preprint": null,
  "open_access_status": "unknown",
  "landing_page_url": "https://...",
  "oa_pdf_url": null,
  "metadata_sources": [],
  "indexed_at": "2026-12-04T00:00:00Z"
}
```

`is_preprint` should support `true`, `false` and `unknown`; do not infer peer review from the presence of an arXiv ID or citation count.

## 9. Normalization and de-duplication

Apply in this order:

1. Exact DOI match after lowercasing and removing DOI URL prefixes/trailing punctuation.
2. Exact arXiv identifier match after normalizing version suffix.
3. Exact provider identifiers (Semantic Scholar, OpenAlex).
4. Conservative title + author + year similarity for unmatched records.
5. Human review / linked-version group for ambiguous preprint and publisher versions.

Do not merge two papers only because their titles are similar. Preserve all source records and source-specific dates even after creating a canonical work group.

## 10. Full-text and access policy

- Prefer the publisher or repository's own landing page.
- Show an OA PDF link only when a source supplies it and access status is clear.
- Do not assume a publicly reachable PDF may be re-hosted or redistributed.
- Check licence information and each source's terms before storing full text, extracted text or chunks.
- If permission/licence is unclear, use only metadata/abstract for analysis or require the user to access the source directly.
- Store the source URL and retrieval date with every imported text segment.

## 11. Provider failure policy

- Respect `Retry-After` and provider rate-limit headers when provided.
- Exponential backoff with jitter for transient 5xx, timeout and 429 responses.
- Do not retry 400/401/403 errors blindly.
- Cache successful results by query/provider/date window.
- Return partial results with `sources_used` and `sources_unavailable` metadata.
- Avoid cascading requests to every provider for every keystroke; search only on submit or deliberate filter change.

## 12. Source references

- arXiv API manual: https://info.arxiv.org/help/api/user-manual.html
- arXiv API terms: https://info.arxiv.org/help/api/tou.html
- Semantic Scholar API: https://api.semanticscholar.org/api-docs/
- Semantic Scholar API product details / key guidance: https://www.semanticscholar.org/product/api
- OpenAlex API: https://help.openalex.org/api/
- OpenAlex filter documentation: https://help.openalex.org/api/filtering/
- Crossref REST API: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Crossref access and authentication: https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/
- Unpaywall API: https://unpaywall.org/api
