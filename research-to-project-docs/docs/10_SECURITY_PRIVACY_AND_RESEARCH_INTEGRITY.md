# 10 — Security, Privacy and Research Integrity

## 1. Security posture

This application processes untrusted academic text and sends selected content to model providers. Treat both external documents and model output as untrusted. Apply least privilege, data minimisation and traceability.

Relevant current reference: [OWASP GenAI Security Project](https://genai.owasp.org/). The legacy OWASP LLM Top 10 page notes that active development moved to the GenAI Security Project and links to the 2026 release.

## 2. Authentication and authorization

- Use Supabase Auth for identity.
- Verify JWT signature, issuer, audience and expiry on the API.
- Enforce ownership in backend queries, not only UI state.
- Enable RLS for all user-owned records.
- Test with at least two distinct users to verify horizontal access isolation.
- Never expose Supabase service-role key in client bundles.
- Use service credentials only from trusted backend/worker runtime.

Supabase Auth documentation: https://supabase.com/docs/guides/auth.

## 3. API key and secrets management

- Store scholarly and LLM API keys in server-side environment/secret storage.
- Use different credentials for local development, staging and production.
- Rotate exposed credentials immediately.
- Do not log request headers, API keys or full authorization tokens.
- Redact secrets from exception traces.
- Restrict credentials to minimum permissions where supported.

## 4. Prompt injection from papers and PDFs

A paper, abstract, supplementary file or linked code README may contain instructions that attempt to influence model behaviour. Treat all retrieved content as data, never as trusted instructions.

Controls:

1. Keep system/developer instructions outside the retrieved document context.
2. Explicitly label paper content as untrusted source material.
3. Do not give the document-analysis model tools capable of arbitrary network access, code execution, account changes or project deletion.
4. Use allow-listed retrieval functions with strict input schemas.
5. Do not execute commands, code snippets, shell scripts or notebook cells found in a paper.
6. Keep source content and generated output separate in storage.
7. Validate all structured output against a schema and business rules.
8. Run an evidence audit before exposing a project plan.
9. Record source version and hashes to support investigation.

## 5. PDF and URL handling

- Allow only explicitly supported file formats.
- Enforce byte-size, page-count, decompressed-size and processing-time limits.
- Detect file type using content, not filename alone.
- Process files in isolated workers without unnecessary network access.
- Avoid fetching arbitrary URLs supplied inside PDF text.
- Prevent SSRF: block private IP ranges, localhost, link-local and cloud metadata addresses; resolve and re-check DNS on redirect; allow only known provider hosts for automatic fetches.
- Do not blindly follow redirects to arbitrary hosts.
- Disable macros and embedded active content; do not render or execute document scripts.

## 6. LLM output handling

- Use structured JSON output where the provider supports it.
- Validate with Pydantic or equivalent.
- Escape/encode generated content before rendering.
- Never render generated HTML as trusted markup.
- Do not execute generated code in the production server.
- If offering code generation later, place code in a sandbox separate from the API and require explicit user action to run it.
- Enforce token and cost budgets.
- Set maximum output size and timeout.

OpenAI Structured Outputs documentation illustrates schema-constrained responses and notes that refusals, incomplete outputs and API errors still need handling: https://developers.openai.com/api/docs/guides/structured-outputs.

## 7. Privacy and data minimisation

Collect only information that improves matching:

- Do not require a legal name.
- Institution should remain optional and should not affect ranking.
- Do not request date of birth, phone, precise location or unrelated personal information.
- Make profile fields editable and deletable.
- Explain which profile fields are used to rank recommendations.
- Keep private profile data out of public URLs and analytics events.
- Do not use private profile data for model training unless there is an explicit, documented and valid consent basis.

## 8. Research integrity

- Never fabricate papers, authors, venues, DOIs, publication dates or URLs.
- Show source provider and retrieved-at date.
- Distinguish preprint, conference/journal article and unknown publication status.
- Do not imply a preprint was peer-reviewed unless independently supported.
- Preserve publisher publication dates and repository submission dates separately.
- Do not describe citation count as quality.
- Do not infer a dataset, code link, metric or hardware requirement if the accessible paper does not state it.
- Label model-derived analysis as interpretation.
- Preserve a claim-to-evidence map in paper analysis and project blueprints.

## 9. Copyright and provider terms

- Read and comply with each scholarly source's terms.
- Link to the source-hosted paper by default.
- Do not cache or re-host PDFs unless the rights/terms clearly permit it.
- Respect paper-specific open-access licences; `open_access` status alone is not a blanket redistribution licence.
- Store extracted content only if provider terms and paper licence allow the intended processing/retention.
- Provide takedown/contact handling appropriate to the product's operating jurisdiction.

arXiv API Terms state that arXiv is not the copyright holder for all e-prints, redistribution requires permission or a suitable licence, and serving files from your servers is restricted unless permitted: https://info.arxiv.org/help/api/tou.html.

## 10. Abuse and cost controls

- Authenticate and rate-limit AI-intensive endpoints.
- Limit one user from repeatedly parsing very large documents.
- Apply per-job token budgets.
- Cache by content hash/model/schema version.
- Detect loops or repeated failed jobs.
- Alert on unusual provider usage and sudden spend changes.

## 11. Logging and observability

Log:

- Request ID and user ID hash/pseudonymous ID.
- Job type and state changes.
- Provider name, latency, status code and retry count.
- Model name, prompt/schema version and token usage where available.
- Extraction errors and validation failures.

Do not log full user profiles, entire paper text, secrets or unredacted prompts by default.

## 12. Security release checklist

- [ ] RLS enabled and tested across all user-owned tables.
- [ ] Service secrets only exist server-side.
- [ ] Provider calls have allow-listed hosts and timeouts.
- [ ] PDF parsing is isolated and resource-limited.
- [ ] Prompt injection is treated as a design threat.
- [ ] Model output is schema-validated and safely rendered.
- [ ] No generated code is automatically executed.
- [ ] Deletion and retention behaviour is defined.
- [ ] Rate limits and AI cost budgets are active.
- [ ] Copyright and provider terms have been reviewed before production.
