(() => {
  "use strict";
  const root = document.getElementById("jax-diagnostic-app");
  const engine = window.PP911Diagnostic;
  if (!root || !engine) return;

  const LEAD_ENDPOINT = "https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/website-lead-capture";
  const DEPOSIT = window.PP911_STRIPE_DEPOSIT || {
    enabled: false,
    checkoutUrl: "",
    depositAmount: 79,
    label: "Pay service-call deposit",
  };

  const state = {
    step: 1,
    symptomId: "",
    answers: {},
    questionIndex: 0,
    photos: [],
    packageId: "",
    addonIds: [],
    planBilling: "monthly",
    timing: "weekday",
    submitted: false,
  };

  const $ = (sel, el = root) => el.querySelector(sel);
  const money = engine.money;

  function startingCards() {
    return engine.SYMPTOMS.map((s) => `
      <button type="button" class="jax-symptom${state.symptomId === s.id ? " selected" : ""}" data-symptom="${s.id}">
        <span class="jax-symptom-icon" aria-hidden="true">${s.icon}</span>
        <span class="jax-symptom-name">${s.label}</span>
        <span class="jax-symptom-start">Starting at ${money(s.startingAt)}</span>
        <span class="jax-symptom-blurb">${s.blurb}</span>
      </button>`).join("");
  }

  function progress() {
    const labels = ["Symptom", "Questions", "Photos", "Packages", "Book"];
    return `<ol class="jax-progress">${labels.map((label, i) => `<li class="${state.step === i + 1 ? "active" : state.step > i + 1 ? "done" : ""}"><span>${i + 1}</span>${label}</li>`).join("")}</ol>`;
  }

  function jaxAside(line) {
    return `<aside class="jax-guide">
      <picture>
        <source srcset="/images/jax-and-primer.webp" type="image/webp">
        <img src="/images/jax-and-primer.jpg" alt="Cutter Jax with Primer the Snake" width="280" height="420" loading="lazy">
      </picture>
      <div class="jax-bubble">
        <strong>Cutter Jax</strong>
        <p>${line}</p>
        <p class="jax-primer-note">Primer's right here with me. He don't talk, but he knows a clog when he sees one.</p>
      </div>
    </aside>`;
  }

  function renderStep1() {
    return `${progress()}
      <div class="jax-layout">
        ${jaxAside("Hey y'all. Tell me what's goin' on and I'll walk you through it. We'll show starting-at prices now, and the exact flat-rate packages after a few straight questions.")}
        <div>
          <h2>What's the trouble?</h2>
          <p class="jax-lead">Pick a symptom. Exact totals unlock after Cutter's questions so we don't guess a price we can't stand behind.</p>
          <div class="jax-symptom-grid">${startingCards()}</div>
          <div class="jax-nav-row"><button type="button" class="btn btn-green" data-next ${state.symptomId ? "" : "disabled"}>Continue</button></div>
        </div>
      </div>`;
  }

  function renderStep2() {
    const qs = engine.questionsFor(state.symptomId);
    const q = qs[state.questionIndex];
    const selected = state.answers[q.id];
    return `${progress()}
      <div class="jax-layout">
        ${jaxAside(q.help)}
        <div>
          <p class="jax-kicker">Question ${state.questionIndex + 1} of ${qs.length}</p>
          <h2>${q.prompt}</h2>
          <div class="jax-option-list">${q.options.map((opt) => `
            <button type="button" class="jax-option${selected === opt.id ? " selected" : ""}" data-answer="${opt.id}">${opt.label}</button>`).join("")}</div>
          <div class="jax-nav-row">
            <button type="button" class="btn btn-blue" data-back>Back</button>
            <button type="button" class="btn btn-green" data-next ${selected ? "" : "disabled"}>${state.questionIndex === qs.length - 1 ? "See photo step" : "Next question"}</button>
          </div>
        </div>
      </div>`;
  }

  function renderStep3() {
    const thumbs = state.photos.map((p, i) => `
      <figure class="jax-thumb">
        <img src="${p.preview}" alt="Uploaded photo ${i + 1}">
        <button type="button" data-remove-photo="${i}" aria-label="Remove photo ${i + 1}">×</button>
      </figure>`).join("");
    return `${progress()}
      <div class="jax-layout">
        ${jaxAside("If you can, snap the rating plate, the leak, or the drain. One to three photos helps. If you ain't got pictures, we'll still take care of you.")}
        <div>
          <h2>Optional photos</h2>
          <p class="jax-lead">Add 1–3 photos from your camera or files. This step is optional.</p>
          <label class="jax-drop" id="jaxDrop">
            <input id="jaxPhotoInput" type="file" accept="image/*" capture="environment" multiple>
            <strong>Drop photos here or tap to use the camera</strong>
            <span>JPG, PNG, or HEIC. Photos stay on this device. We'll note how many you added, and the office may ask you to send them.</span>
          </label>
          <div class="jax-thumbs">${thumbs}</div>
          <div class="jax-nav-row">
            <button type="button" class="btn btn-blue" data-back>Back</button>
            <button type="button" class="btn btn-green" data-next>${state.photos.length ? "See packages" : "Skip photos"}</button>
          </div>
        </div>
      </div>`;
  }

  function renderStep4() {
    const rec = engine.recommend(state.symptomId, state.answers);
    if (!state.packageId || !rec.packages.some((p) => p.id === state.packageId)) {
      state.packageId = rec.recommended || "better";
    }
    const tot = engine.totals(state.symptomId, state.answers, state.packageId, state.addonIds, state.timing, state.planBilling);
    const packs = rec.packages.map((p) => `
      <button type="button" class="jax-pack${state.packageId === p.id ? " selected" : ""}${rec.recommended === p.id ? " recommended" : ""}" data-pack="${p.id}">
        <span class="jax-pack-tier">${p.tier}${rec.recommended === p.id ? " · Cutter's pick" : ""}</span>
        <strong>${p.name}</strong>
        <span class="jax-pack-price">${engine.packagePriceLabel(p)}</span>
        <span class="jax-pack-detail">${p.detail}</span>
      </button>`).join("");
    const addons = (tot.availableAddons || rec.addons).map((a) => `
      <label class="jax-addon">
        <input type="checkbox" data-addon="${a.id}" ${state.addonIds.includes(a.id) ? "checked" : ""}>
        <span><strong>${a.name}</strong><small>${a.membership ? "$" + a.monthly + "/mo or $" + engine.PROTECTION_PLAN.annual + "/yr · " + engine.PROTECTION_PLAN.summary + ' Full details on <a href="/membership/">the membership page</a>.' : money(a.price)}</small></span>
      </label>${a.membership && state.addonIds.includes(a.id) ? `
      <fieldset class="jax-plan-billing">
        <legend>How would you like to pay for the plan?</legend>
        <label><input type="radio" name="jax-plan-billing" value="monthly" ${state.planBilling !== "annual" ? "checked" : ""}> Monthly · $${engine.PROTECTION_PLAN.monthly}/mo</label>
        <label><input type="radio" name="jax-plan-billing" value="annual" ${state.planBilling === "annual" ? "checked" : ""}> Yearly · $${engine.PROTECTION_PLAN.annual}/yr</label>
      </fieldset>` : ""}`).join("");
    return `${progress()}
      <div class="jax-layout">
        ${jaxAside(rec.path === "replace" ? "From what you told me, replacement is the honest path. Pick Good, Better, or Best — I'll still verify it on site." : "Here's the straight numbers. Service call is separate, and we'll confirm everything when we get there.")}
        <div>
          <h2>Good / Better / Best</h2>
          ${rec.verify ? `<p class="jax-verify">Some answers need a look on site. We'll confirm before any work starts.</p>` : ""}
          ${rec.callFirst ? `<p class="jax-verify">If water is still moving, call <a href="tel:+18644468911">(864) 446-8911</a> now. This wizard does not dispatch a truck by itself.</p>` : ""}
          <div class="jax-pack-grid">${packs}</div>
          <h3>Optional add-ons</h3>
          <div class="jax-addon-list">${addons}</div>
          <fieldset class="jax-timing">
            <legend>When should we come?</legend>
            <label><input type="radio" name="jax-timing" value="weekday" ${state.timing === "weekday" ? "checked" : ""}> Weekday 9–5 · $79 service call</label>
            <label><input type="radio" name="jax-timing" value="after" ${state.timing === "after" ? "checked" : ""}> After hours / weekend · $99</label>
            <label><input type="radio" name="jax-timing" value="midnight" ${state.timing === "midnight" ? "checked" : ""}> After midnight · $158</label>
            <label><input type="radio" name="jax-timing" value="holiday" ${state.timing === "holiday" ? "checked" : ""}> Holiday · $158</label>
          </fieldset>
          <div class="jax-total">
            <div><span>Selected package</span><strong>${engine.packagePriceLabel(tot.package)}</strong></div>
            <div><span>Add-ons</span><strong>${money(tot.addonTotal)}</strong></div>
            <div><span>Service / diagnostic call</span><strong>${money(tot.serviceCall)}</strong></div>
            <div class="jax-total-main"><span>Estimated visit total</span><strong>${tot.quoted ? money(tot.estimatedVisitTotal) + " + repair quoted on site" : money(tot.estimatedVisitTotal)}</strong></div>
            ${tot.annual ? `<p>VIP Diamond Plan add-on: $${tot.annual}/yr, billed separately.</p>` : tot.monthly ? `<p>VIP Diamond Plan add-on: $${tot.monthly}/mo, billed separately.</p>` : ""}
          </div>
          <p class="jax-disclaimer">${engine.DISCLAIMER} ${engine.SERVICE_CALL_COPY}</p>
          <div class="jax-nav-row">
            <button type="button" class="btn btn-blue" data-back>Back</button>
            <button type="button" class="btn btn-green" data-next>Book this option</button>
          </div>
        </div>
      </div>`;
  }

  function renderStep5() {
    if (state.submitted) {
      const depositReady = DEPOSIT.enabled && DEPOSIT.checkoutUrl;
      return `${progress()}
        <div class="jax-confirm">
          <h2>We got it. Thank you.</h2>
          <p>The office will confirm availability. No appointment is booked until we call you back. For urgent service, call <a href="tel:+18644468911">(864) 446-8911</a>.</p>
          ${depositReady
            ? `<p><a class="btn btn-green" href="${DEPOSIT.checkoutUrl}">${DEPOSIT.label} (${money(DEPOSIT.depositAmount)})</a></p>`
            : `<p class="jax-lead">A Stripe deposit button can be turned on here once a checkout link is added. You do not need to pay online to send this request.</p>`}
        </div>`;
    }
    const tot = engine.totals(state.symptomId, state.answers, state.packageId, state.addonIds, state.timing, state.planBilling);
    return `${progress()}
      <div class="jax-layout">
        ${jaxAside("Leave your name and number. We'll call to confirm the visit. I don't take card numbers on this form.")}
        <div>
          <h2>Send this diagnostic to the office</h2>
          <p class="jax-lead">${engine.bookingSummary(tot)}</p>
          <form class="jax-lead-form" id="jaxDiagnosticForm">
            <div class="form-success" role="status">Request received.</div>
            <input type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">
            <label>Full name<input name="name" required maxlength="120" autocomplete="name"></label>
            <label>Phone<input name="phone" type="tel" required autocomplete="tel"></label>
            <label>Email (optional)<input name="email" type="email" autocomplete="email"></label>
            <label>City<input name="city" required maxlength="120" autocomplete="address-level2"></label>
            <label>Service street address<input name="address" maxlength="200" autocomplete="street-address"></label>
            <label>Anything else we should know?<textarea name="notes" maxlength="800"></textarea></label>
            <button type="submit" class="btn btn-green">Send diagnostic request</button>
          </form>
          <div class="jax-nav-row"><button type="button" class="btn btn-blue" data-back>Back</button></div>
        </div>
      </div>`;
  }

  function render() {
    const html = [renderStep1, renderStep2, renderStep3, renderStep4, renderStep5][state.step - 1]();
    root.innerHTML = html;
    bind();
  }

  function bind() {
    root.querySelectorAll("[data-symptom]").forEach((btn) => btn.addEventListener("click", () => {
      if (state.symptomId !== btn.dataset.symptom) {
        state.photos.forEach((photo) => { if (photo.preview) URL.revokeObjectURL(photo.preview); });
        state.photos = [];
        state.addonIds = [];
        state.packageId = "";
        state.timing = "weekday";
        state.submitted = false;
      }
      state.symptomId = btn.dataset.symptom;
      state.answers = {};
      state.questionIndex = 0;
      render();
    }));
    root.querySelectorAll("[data-answer]").forEach((btn) => btn.addEventListener("click", () => {
      const q = engine.questionsFor(state.symptomId)[state.questionIndex];
      state.answers[q.id] = btn.dataset.answer;
      if (q.id === "when" && ["weekday", "after", "midnight", "holiday"].includes(btn.dataset.answer)) {
        state.timing = btn.dataset.answer;
      }
      render();
    }));
    root.querySelectorAll("[data-pack]").forEach((btn) => btn.addEventListener("click", () => {
      state.packageId = btn.dataset.pack;
      const rec = engine.recommend(state.symptomId, state.answers);
      const pack = (rec.packages || []).find((p) => p.id === state.packageId);
      const included = new Set((pack && pack.includes) || []);
      state.addonIds = state.addonIds.filter((id) => !included.has(id));
      render();
    }));
    root.querySelectorAll("[data-addon]").forEach((box) => box.addEventListener("change", () => {
      const id = box.dataset.addon;
      state.addonIds = box.checked ? [...new Set([...state.addonIds, id])] : state.addonIds.filter((x) => x !== id);
      render();
    }));
    root.querySelectorAll("[name='jax-plan-billing']").forEach((radio) => radio.addEventListener("change", () => {
      state.planBilling = radio.value === "annual" ? "annual" : "monthly";
      render();
    }));
    root.querySelectorAll("[name='jax-timing']").forEach((radio) => radio.addEventListener("change", () => {
      state.timing = radio.value;
      render();
    }));
    const next = $("[data-next]");
    if (next) next.addEventListener("click", goNext);
    const back = $("[data-back]");
    if (back) back.addEventListener("click", goBack);
    const input = $("#jaxPhotoInput");
    const drop = $("#jaxDrop");
    if (input) input.addEventListener("change", () => addFiles(input.files));
    if (drop) {
      drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("drag"); });
      drop.addEventListener("dragleave", () => drop.classList.remove("drag"));
      drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("drag"); addFiles(e.dataTransfer.files); });
    }
    root.querySelectorAll("[data-remove-photo]").forEach((btn) => btn.addEventListener("click", () => {
      const i = Number(btn.dataset.removePhoto);
      const photo = state.photos[i];
      if (photo && photo.preview) URL.revokeObjectURL(photo.preview);
      state.photos.splice(i, 1);
      render();
    }));
    const form = $("#jaxDiagnosticForm");
    if (form) form.addEventListener("submit", submitLead);
  }

  function goNext() {
    if (state.step === 1 && !state.symptomId) return;
    if (state.step === 2) {
      const qs = engine.questionsFor(state.symptomId);
      if (!state.answers[qs[state.questionIndex].id]) return;
      if (state.questionIndex < qs.length - 1) {
        state.questionIndex += 1;
        render();
        return;
      }
    }
    state.step = Math.min(5, state.step + 1);
    render();
    document.getElementById("jax-diagnostic")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function goBack() {
    if (state.step === 2 && state.questionIndex > 0) {
      state.questionIndex -= 1;
      render();
      return;
    }
    state.step = Math.max(1, state.step - 1);
    render();
  }

  async function compressPhoto(file) {
    const bitmap = await createImageBitmap(file).catch(() => null);
    if (!bitmap) {
      return { name: file.name, bytes: file.size, width: 0, height: 0, preview: URL.createObjectURL(file) };
    }
    const max = 1280;
    const scale = Math.min(1, max / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.72));
    bitmap.close();
    return {
      name: file.name.replace(/\.[^.]+$/, "") + ".jpg",
      bytes: blob ? blob.size : file.size,
      width: canvas.width,
      height: canvas.height,
      preview: URL.createObjectURL(blob || file),
    };
  }

  async function addFiles(fileList) {
    const incoming = [...fileList].filter((f) => f.type.startsWith("image/") || /\.(heic|heif)$/i.test(f.name));
    for (const file of incoming) {
      if (state.photos.length >= 3) break;
      state.photos.push(await compressPhoto(file));
    }
    render();
  }

  async function submitLead(event) {
    event.preventDefault();
    const form = event.currentTarget;
    if (form.dataset.submitting === "true") return;
    const data = new FormData(form);
    const rec = engine.recommend(state.symptomId, state.answers);
    const tot = engine.totals(state.symptomId, state.answers, state.packageId, state.addonIds, state.timing, state.planBilling);
    const notes = String(data.get("notes") || "").trim();
    const message = engine.leadMessage({
      symptom: rec.symptom,
      symptomId: state.symptomId,
      answers: state.answers,
      recommendation: rec,
      totals: tot,
      photos: state.photos,
      timing: state.timing,
      notes,
    });
    const payload = {
      name: String(data.get("name") || ""),
      phone: String(data.get("phone") || ""),
      email: String(data.get("email") || ""),
      city: String(data.get("city") || ""),
      address: String(data.get("address") || ""),
      service: "Cutter Jax diagnostic: " + (engine.crmSymptomLabel(rec.symptom, state.answers) || state.symptomId),
      message,
      website: String(data.get("website") || ""),
      source_page: "/pricing/",
      form_id: "jax_diagnostic",
      analytics_visitor_id: window.PP911Insights && window.PP911Insights.visitorId() || "",
      analytics_session_id: window.PP911Insights && window.PP911Insights.sessionId() || "",
    };
    window.PP911_WIZARD_ESTIMATE = {
      source: "cutter-jax-diagnostic",
      symptom: state.symptomId,
      package: tot.package,
      addons: tot.addons,
      repairTotal: tot.repairTotal,
      serviceCall: tot.serviceCall,
      estimatedVisitTotal: tot.estimatedVisitTotal,
    };
    const button = form.querySelector('button[type="submit"]');
    form.dataset.submitting = "true";
    if (button) { button.disabled = true; button.textContent = "Sending…"; }
    try {
      const response = await fetch(LEAD_ENDPOINT, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      let result = {};
      try { result = await response.json(); } catch (_e) {}
      if (!response.ok || !result.ok) throw new Error(result.error || "Request could not be sent");
      state.submitted = true;
      if (typeof gtag === "function") gtag("event", "generate_lead", { form_id: "jax_diagnostic", lead_source: "supabase_crm" });
      render();
    } catch (error) {
      form.dataset.submitting = "false";
      if (button) { button.disabled = false; button.textContent = "Send diagnostic request"; }
      let err = form.querySelector(".form-error");
      if (!err) {
        err = document.createElement("div");
        err.className = "form-error";
        err.setAttribute("role", "alert");
        form.prepend(err);
      }
      err.textContent = "We couldn't send your request. Please call (864) 446-8911 so we don't miss you.";
    }
  }

  render();
})();
