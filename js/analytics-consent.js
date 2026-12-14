/* Privacy-first external analytics, independent of booking and CRM forms. */
(function (w, d) {
  "use strict";
  const KEY = "pp911-analytics-consent-v1";
  const privacySignal = () => w.navigator.globalPrivacyControl === true ||
    w.navigator.doNotTrack === "1" || w.navigator.doNotTrack === "yes";
  const read = () => { try { return w.localStorage.getItem(KEY); } catch (_) { return null; } };
  const save = value => { try { w.localStorage.setItem(KEY, value); return true; } catch (_) { return false; } };
  let choice = privacySignal() ? "denied" : read();
  let loaded = false;
  w.dataLayer = w.dataLayer || [];
  const push = function () { w.dataLayer.push(arguments); };
  // Existing site event calls continue to function, but don't queue visitor events before opt-in.
  w.gtag = function () { if (loaded && choice === "granted") push.apply(null, arguments); };
  const consent = analytics_storage => ({
    analytics_storage, ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied"
  });
  function clarityConsent(value) {
    w.clarity = w.clarity || function () { (w.clarity.q = w.clarity.q || []).push(arguments); };
    w.clarity("consentv2", {analytics_Storage: value, ad_Storage: "denied"});
  }
  function start() {
    if (loaded || choice !== "granted" || privacySignal()) return;
    loaded = true;
    push("consent", "default", consent("denied"));
    push("consent", "update", consent("granted"));
    push("set", "allow_google_signals", false);
    push("set", "allow_ad_personalization_signals", false);
    clarityConsent("granted");
    w.dataLayer.push({"gtm.start": Date.now(), event: "gtm.js"});
    const script = d.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtm.js?id=GTM-T33LBNF";
    d.head.appendChild(script);
  }
  function clearAnalyticsCookies() {
    const names = d.cookie.split(";").map(x => x.split("=")[0].trim())
      .filter(x => /^(_ga($|_)|_gid$|_gat($|_)|_clck$|_clsk$)/.test(x));
    const paths = ["/"];
    const domains = ["", "; Domain=plumbingparamedic911.com", "; Domain=" + w.location.hostname];
    names.forEach(name => paths.forEach(path => domains.forEach(domain => {
      d.cookie = name + "=; Max-Age=0; Path=" + path + domain + "; SameSite=Lax; Secure";
    })));
  }
  function setChoice(value) {
    if (value === "granted" && privacySignal()) return;
    choice = value;
    save(value);
    if (value === "granted") start();
    else {
      if (loaded) {
        push("consent", "update", consent("denied"));
        clarityConsent("denied");
      }
      clearAnalyticsCookies();
      // Unload already-running third-party scripts; if storage fails the next page defaults to denied.
      if (loaded) w.location.reload();
    }
    render(false);
  }
  const el = (tag, text, attributes = {}) => {
    const node = d.createElement(tag);
    if (text) node.textContent = text;
    Object.entries(attributes).forEach(([name, value]) => node.setAttribute(name, value));
    return node;
  };
  let panel, settings;
  function render(open) {
    if (!d.body) return;
    // Dynamically created calculator forms also stay masked.
    if (d.querySelectorAll) d.querySelectorAll('form').forEach(form => form.setAttribute('data-clarity-mask', 'true'));
    if (!panel) {
      panel = el("section", "", {id:"pp911-cookie-notice", role:"region", "aria-label":"Optional analytics privacy choices"});
      const title = el("h2", "Your privacy choices");
      const text = el("p", "We use optional Google Analytics and Microsoft Clarity to improve our site. Clarity can record page interactions. We do not use these tools to collect your service request details or for advertising. Your plumbing service and booking still work if you decline.");
      const privacy = el("a", "Privacy policy", {href:"/privacy/"});
      const actions = el("div", "", {class:"pp911-consent-actions"});
      const accept = el("button", "Allow analytics", {type:"button",class:"pp911-consent-button"});
      const reject = el("button", "Decline optional analytics", {type:"button",class:"pp911-consent-button"});
      accept.addEventListener("click", () => setChoice("granted"));
      reject.addEventListener("click", () => setChoice("denied"));
      if (privacySignal()) {
        accept.disabled = true;
        text.textContent += " Your browser privacy preference is enabled, so optional analytics remain disabled.";
      }
      actions.append(accept, reject);
      panel.append(title, text, privacy, actions);
      d.body.append(panel);
      settings = el("button", "Privacy choices", {type:"button",id:"pp911-consent-settings"});
      settings.addEventListener("click", () => { render(true); reject.focus(); });
      const footer = d.querySelector("footer") || d.body;
      footer.append(settings);
    }
    panel.hidden = !(open || (!choice && !privacySignal()));
  }
  if (choice === "granted") start();
  else if (choice === "denied") clearAnalyticsCookies();
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", () => render(false), {once:true});
  else render(false);
})(window, document);
