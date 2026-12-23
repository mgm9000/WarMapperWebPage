/* war-mapper-contact: receives the Contact form at /api/contact and emails it to info@war-mapper.com.
   Deployed on Cloudflare Workers. Copy kept here so it is backed up in git. */
/* Where the mail goes is the Worker variable RECIPIENT (set on Cloudflare, not stored in this public repo).
   On the Free plan Cloudflare only delivers to a verified destination address, so this is the verified inbox that
   info@war-mapper.com forwards to. The fallback below is only used if the variable is missing. */
const FALLBACK_RECIPIENT = "info@war-mapper.com";
const PUBLIC_ADDRESS = "info@war-mapper.com";
const SUBJECTS = ["Request a battle map", "Incorporate into a class", "Integrate with Book", "Other"];

const THANKS = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Message sent</title>
<style>body{font-family:system-ui,sans-serif;max-width:32rem;margin:4rem auto;padding:0 1rem;line-height:1.5}</style>
</head><body>
<h1>Thanks — your message is on its way.</h1>
<p>We will reply to the address you gave us.</p>
<p><a href="https://www.war-mapper.com/">Back to war-mapper.com</a></p>
</body></html>`;

async function turnstileOk(token, secret, ip) {
  const body = new FormData();
  body.append("secret", secret);
  body.append("response", token);
  if (ip) body.append("remoteip", ip);
  const res = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body });
  if (!res.ok) return false;
  const data = await res.json();
  return data.success === true;
}

/* One line only: stops a visitor from adding extra email headers through the subject or name. */
const oneLine = (s, max) => String(s || "").replace(/[\r\n\t]+/g, " ").trim().slice(0, max);

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      return new Response("Method not allowed", { status: 405, headers: { allow: "POST" } });
    }

    let form;
    try {
      form = await request.formData();
    } catch {
      return new Response("Bad request", { status: 400 });
    }

    // Spam trap: real visitors never fill this in.
    if (form.get("company")) {
      return new Response(THANKS, { headers: { "content-type": "text/html; charset=utf-8" } });
    }

    // Turnstile is enforced only once the secret is configured.
    if (env.TURNSTILE_SECRET) {
      const token = String(form.get("cf-turnstile-response") || "");
      const ip = request.headers.get("cf-connecting-ip") || undefined;
      const ok = token ? await turnstileOk(token, env.TURNSTILE_SECRET, ip) : false;
      if (!ok) {
        return new Response("Verification failed. Please reload the page and try again.", { status: 403 });
      }
    }

    const name = oneLine(form.get("name"), 100);
    const email = oneLine(form.get("email"), 200);
    const message = String(form.get("message") || "").trim().slice(0, 5000);

    let subject = oneLine(form.get("subject"), 60);
    if (!SUBJECTS.includes(subject)) subject = "Other";
    if (subject === "Other") subject = oneLine(form.get("subject_other"), 120) || "Other";

    if (!email || !message || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
      return new Response("Please provide a valid email address and a message.", { status: 400 });
    }

    try {
      await env.EMAIL.send({
        to: env.RECIPIENT || FALLBACK_RECIPIENT,
        from: "forms@war-mapper.com",
        replyTo: email,
        subject: "WarMapper contact: " + subject + " (" + (name || email) + ")",
        text: "Subject: " + subject + "\nFrom: " + (name || "(no name)") + " <" + email + ">\n\n" + message,
      });
    } catch (err) {
      const code = err && err.code ? " (code " + String(err.code).slice(0, 40) + ")" : "";
      console.error("send failed", err && err.code, err && err.message);
      return new Response("Sorry, your message could not be sent" + code + ". Please email " + PUBLIC_ADDRESS + " directly.", { status: 502 });
    }

    return new Response(THANKS, { headers: { "content-type": "text/html; charset=utf-8" } });
  },
};
