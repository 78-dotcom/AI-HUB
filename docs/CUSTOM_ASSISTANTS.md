# Custom assistants

The main AI HUB composer supports up to 20 custom assistants per browser.

## What an assistant contains

- A name (2–60 characters).
- System instructions (5–4,000 characters).

Select an assistant in the composer before sending a message. The instructions are sent as a system message to the selected AI model. The provider key remains server-side. The system prompt is not included in the persisted conversation messages or returned to the browser as a server-generated field.

## Storage and privacy

- Assistant profiles are stored in browser local storage on the current device/browser.
- They are not synced between devices or accounts and are not backed up by AI HUB servers.
- When you use an assistant, its instructions are transmitted to the selected AI provider as part of the model request.
- Do not put passwords, API keys, private credentials or other secrets in assistant instructions.
- The user can edit or delete profiles at any time.

This first release adds no database tables, migrations, secrets, or new provider integrations.
