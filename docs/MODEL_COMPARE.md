# Side-by-side model comparison

The authenticated /compare workspace sends one identical prompt to two, three or four selected text models in parallel.

## Workflow

1. Select 2–4 different configured text models.
2. Enter one prompt.
3. Review the no-provider-call cost estimate and confirm the run.
4. AI HUB sends the same prompt independently to each selected model.
5. Results appear side by side with model/provider names, response time and actual token cost when the provider returns usage.

## Safeguards

- A no-cost estimate endpoint runs before any model calls.
- Missing or invalid per-model prices fail closed.
- The run endpoint independently checks the budget before sending requests.
- Provider failures are isolated; successful answers are still returned with a partial status.
- API keys and provider base URLs are never returned.
- Responses are not automatically saved to chat history or a database.
- Actual provider billing may differ from the estimate. The budget is an estimate, not a provider-enforced hard cap.

The first release compares text models only and adds no database tables, migrations, secrets or background jobs.
