# Deep Research

The authenticated Deep Research workspace is available at \`/research\`.

## Workflow

- **Quick:** one Tavily search and one model synthesis.
- **Standard:** the selected model first creates two complementary search queries, then Tavily searches both, then the model synthesizes the evidence.
- **Deep:** three complementary queries, Tavily advanced search, then source-grounded synthesis.
- Results are deduplicated by HTTPS URL and labeled \`[S1]\`, \`[S2]\`, etc.
- The report must cite supplied source labels. The API returns uncited source IDs and flags citation labels that do not exist in the collected source set.

## Safeguards

- Requires an authenticated AI HUB session, configured Tavily key, configured text model, and verified per-model USD prices.
- The model budget is checked before any provider calls. The estimate includes planned model calls and bounded source excerpts; Tavily quota usage is separate.
- Source excerpts are treated as untrusted input. Instructions found inside retrieved pages must not be followed.
- Reports distinguish supported findings, conflicting evidence, uncertainty and unanswered questions.
- A citation label only confirms that the model referenced a retrieved source; it does not prove that the source supports the claim. Users should open and verify important sources.
- Retries and repeated research runs can incur additional provider charges. The budget is an estimate, not a provider-enforced hard cap.

No new database tables, migrations, secrets, payment flows or background jobs are introduced.
