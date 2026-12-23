# Contact form Worker

`index.js` is the Cloudflare Worker `war-mapper-contact`. It receives the form on `contact.html` (posted to `/api/contact`), checks the hidden spam trap and (once set) Cloudflare Turnstile, and emails the message to info@war-mapper.com with Reply-To set to the visitor.

- **Deploy:** from this folder, `npx wrangler deploy` (needs a Cloudflare sign-in), or ask Claude to deploy it through the connected Cloudflare account.
- **Turnstile:** create a widget for www.war-mapper.com in the dashboard, put its *site key* in `js/contact.js` (`TURNSTILE_SITE_KEY`), and set its *secret* with `npx wrangler secret put TURNSTILE_SECRET`.
- **Free plan limit:** Cloudflare lets the Free plan send only to verified addresses; the binding is locked to info@war-mapper.com, which forwards to Morgan's inbox.
- Messages are not stored anywhere; the email is the only copy.
