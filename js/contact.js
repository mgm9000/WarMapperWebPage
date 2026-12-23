/* Contact page: shows the "Other" subject box, checks the form, and sends it to the Cloudflare Worker at /api/contact.
   Works without this script too (the form posts normally). */
(function () {
  /* Cloudflare Turnstile site key (public). Leave empty until the widget exists; the Worker then relies on the hidden spam trap alone. */
  const TURNSTILE_SITE_KEY = "0x4AAAAAAG-q0JWo9AbIreRO"; /* public site key, widget "WarMapper contact form"; the secret lives on the Worker */

  const form = document.getElementById("cform"); if (!form) return;
  const subject = document.getElementById("c-subject"), wrap = document.getElementById("c-other-wrap"), other = document.getElementById("c-other");
  const status = document.getElementById("c-status"), send = document.getElementById("c-send");

  function syncOther() {
    const on = subject.value === "Other";
    wrap.hidden = !on; other.required = on; other.setAttribute("aria-required", String(on));
  }
  subject.addEventListener("change", syncOther); syncOther();

  if (TURNSTILE_SITE_KEY) {
    const s = document.createElement("script");
    s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js"; s.async = true; s.defer = true;
    document.head.append(s);
    const d = document.getElementById("c-turnstile");
    d.className = "cf-turnstile"; d.setAttribute("data-sitekey", TURNSTILE_SITE_KEY); d.setAttribute("data-theme", "dark");
  }

  function say(kind, text) { status.className = "cstatus " + kind; status.textContent = text; status.scrollIntoView({ block: "nearest" }); }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    status.className = "cstatus"; status.textContent = "";
    const email = form.email.value.trim(), msg = form.message.value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { say("err", "Please enter a valid email address."); form.email.focus(); return; }
    if (subject.value === "Other" && !other.value.trim()) { say("err", "Please type a subject."); other.focus(); return; }
    if (!msg) { say("err", "Please write a message."); form.message.focus(); return; }
    send.disabled = true; send.textContent = "Sending…";
    try {
      const res = await fetch(form.action, { method: "POST", body: new FormData(form) });
      if (res.ok) {
        say("ok", "Thanks, your message is on its way. We will reply to " + email + ".");
        form.reset(); syncOther();
        if (window.turnstile) try { window.turnstile.reset(); } catch (_) {}
      } else {
        let t = ""; try { t = (await res.text()).trim(); } catch (_) {}
        say("err", t && t.length < 240 && t[0] !== "<" ? t : "Sorry, your message could not be sent. Please email info@war-mapper.com directly.");
      }
    } catch (_) {
      say("err", "Sorry, your message could not be sent. Please check your connection or email info@war-mapper.com directly.");
    }
    send.disabled = false; send.textContent = "Send message";
  });
})();
