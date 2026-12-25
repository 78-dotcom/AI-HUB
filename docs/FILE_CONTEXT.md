# Text file context

AI HUB supports attaching one small text file to a chat message. The browser reads the file locally; the raw file is not uploaded as a separate object.

## Supported formats

`.txt`, `.md`, `.csv`, `.tsv`, `.json`, `.xml`, `.yaml`, `.yml`, `.log`.

- Maximum file size: 25 KB.
- Maximum extracted text: 7,000 characters.
- The combined chat message remains subject to the existing 12,000-character message limit.
- Empty and binary-like files are rejected.
- PDF, office documents, images and archives are not supported in this first release.

## Data handling

- File text is added to the user's chat message and sent to the selected AI provider when the user sends the message.
- In account mode, the resulting message text is stored as part of the conversation history, like other chat messages.
- The raw file is not stored separately by AI HUB.
- Do not attach passwords, API keys or confidential material unless you are comfortable sending its contents to the selected provider.
