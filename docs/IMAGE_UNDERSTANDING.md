# Image understanding

The chat composer supports up to two image attachments for configured vision-capable models.

## Accepted images

- JPEG, PNG and WebP.
- Original file size: at most 8 MB each.
- The browser resizes the longest edge to at most 1,280 pixels and converts the image to JPEG.
- Processed image size: at most 1 MB each.
- The server validates the data URL, decoded size and image signature.
- AI HUB Auto filters model choices to models that declare image/vision input support. A manually selected text-only model is rejected before the provider call.

## Data handling

- Image bytes are sent to the selected AI provider as part of the chat request.
- Image bytes are not stored in AI HUB conversation history or browser thread storage.
- The conversation stores only a text placeholder such as [Image attached: photo.jpg]; after a page reload, the image itself must be attached again.
- Do not attach confidential images unless you are comfortable sending them to the selected provider.

No new database tables, migrations, secrets or file-storage services are introduced.
