# AI HUB Video Studio — free-first prototype

A mobile-first, installable PWA. All image processing and video assembly happen in the browser; no API key, account, upload, or payment is used.

## Current working scope
- Break a short idea into editable storyboard cards (simple sentence splitting, not AI scriptwriting).
- Add one image per scene from the device.
- Render a slow pan/zoom slideshow into WebM with MediaRecorder.
- Offline shell caching after first visit.

## Experimental free AI generation\n\nThe UI also tries the public Lightricks LTX-Video Distilled Hugging Face Space through its Gradio queue API, directly from the browser. It requires no paid API or user token in this prototype. This is a shared community endpoint, not a service-level guarantee: it may be queued, throttled, paused, changed, or blocked by browser/network policy. The exact API signature is based on the public integration in [umer-un/prompt-to-video](https://github.com/umer-un/prompt-to-video); credit the upstream project when reusing its implementation. The prototype must be tested on-device before claiming the AI path works reliably.\n\n## Important limitation
This version does **not** synthesize new AI video frames from text. A browser app cannot create high-quality generative video by itself. A real text-to-video engine requires model inference on a GPU somewhere. This project intentionally has no paid API integration and no hidden paid calls. A future adapter may only be enabled after verifying a genuinely free endpoint, its quotas, terms, and availability.

## Run
Serve this folder over HTTPS or localhost (service workers and MediaRecorder require a secure context). Open `index.html` through a static host. On Android, use Chrome's menu → Add to Home screen.

## Privacy
Selected images are read locally by the browser and are not uploaded by this application.