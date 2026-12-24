/**
 * Cutter Jax diagnostic pricing engine.
 * Browser: window.PP911Diagnostic
 * Node tests: module.exports
 *
 * Exact package totals stay locked until the guided questions are answered.
 * Service-call fees are always shown separately from repair/install packages.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PP911Diagnostic = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const SERVICE_CALL = { weekday: 79, after: 99, midnight: 158, holiday: 158 };
  const PROTECTION_PLAN = {
    id: "protection-plan",
    name: "VIP Diamond Plan",
    monthly: 17.99,
    annual: 179,
    summary: "Priority scheduling, no overtime charges, 15% off covered repairs, and an annual whole-home inspection.",
  };
  const DISCLAIMER =
    "Pricing is verified on site and may adjust if site conditions differ from answers provided.";
  const SERVICE_CALL_COPY =
    "The service / diagnostic call is charged separately: $79 Monday–Friday 9 AM–5 PM, $99 after hours and weekends, and $158 after midnight or on holidays.";

  const SYMPTOMS = [
    {
      id: "water_heater",
      label: "Water Heater / No Hot Water",
      icon: "🔥",
      startingAt: 149,
      blurb: "Repair vs. replace, sized to the house.",
    },
    {
      id: "leaks",
      label: "Leaks & Burst Pipes",
      crmLabel: "Leaks and pipes",
      icon: "💦",
      startingAt: 149,
      blurb: "Drips, hidden leaks, and active bursts.",
    },
    {
      id: "clogs",
      label: "Clogs & Drain Cleaning",
      icon: "🚿",
      startingAt: 199,
      blurb: "Sinks, tubs, toilets, and main-line backups.",
    },
    {
      id: "fixtures",
      label: "Toilets / Faucets / Fixtures",
      icon: "🚰",
      startingAt: 115,
      blurb: "Running toilets, drips, and fixture swaps.",
    },
    {
      id: "filtration",
      label: "Water Filtration & Reverse Osmosis",
      icon: "💧",
      startingAt: 349,
      blurb: "Softeners, well filtration, and Waterdrop tankless RO.",
    },
    {
      id: "emergency",
      label: "Emergency / Other",
      crmLabel: "Emergency plumbing",
      icon: "🚨",
      startingAt: 79,
      blurb: "Active flooding, sewage, or something that can't wait.",
    },
  ];

  const QUESTIONS = {
    water_heater: [
      {
        id: "issue",
        prompt: "What's the water heater doin'?",
        help: "Pick the closest match. Primer's already lookin' at the tank.",
        options: [
          { id: "no_hot", label: "No hot water at all" },
          { id: "not_enough", label: "Hot water runs out too fast" },
          { id: "leaking", label: "The tank or fittings are leaking" },
          { id: "rusty", label: "Rusty or smelly hot water" },
          { id: "noise", label: "Popping, rumbling, or error codes" },
        ],
      },
      {
        id: "fuel",
        prompt: "Is it electric, gas, or tankless?",
        help: "If you ain't sure, that's fine — we'll confirm on site.",
        options: [
          { id: "electric", label: "Electric tank" },
          { id: "gas", label: "Gas tank" },
          { id: "tankless", label: "Tankless" },
          { id: "unsure", label: "Not sure" },
        ],
      },
      {
        id: "age",
        prompt: "About how old is the heater?",
        help: "The rating plate usually has a year. A guess is still useful.",
        options: [
          { id: "under8", label: "Under 8 years" },
          { id: "8to12", label: "8–12 years" },
          { id: "over12", label: "12 years or older" },
          { id: "unsure", label: "Not sure" },
        ],
      },
      {
        id: "leak_spot",
        prompt: "If it's leaking, where's the water coming from?",
        help: "A tank that's leaking from the body usually means replace, not patch.",
        options: [
          { id: "none", label: "It ain't leaking" },
          { id: "fittings", label: "Valves, pipes, or the T&P line" },
          { id: "tank", label: "The tank itself, bottom or sides" },
          { id: "unsure", label: "Not sure" },
        ],
      },
      {
        id: "household",
        prompt: "How many people use hot water in the house?",
        help: "This helps us size a 40-gallon, 50-gallon, or high-efficiency replacement.",
        options: [
          { id: "small", label: "1–2 people" },
          { id: "medium", label: "3–4 people" },
          { id: "large", label: "5 or more" },
        ],
      },
      {
        id: "location",
        prompt: "Where does the heater sit?",
        help: "Attic and tight-closet installs can change access and code items.",
        options: [
          { id: "garage", label: "Garage or utility room" },
          { id: "closet", label: "Indoor closet" },
          { id: "attic", label: "Attic or crawlspace" },
          { id: "unsure", label: "Other / not sure" },
        ],
      },
    ],
    leaks: [
      {
        id: "where",
        prompt: "Where's the water showin' up?",
        help: "Tell us what you can see without tearing into a wall.",
        options: [
          { id: "fixture", label: "Faucet, toilet, or supply line" },
          { id: "heater", label: "Water heater" },
          { id: "ceiling", label: "Ceiling, wall, or floor stain" },
          { id: "yard", label: "Yard, slab, or crawlspace" },
          { id: "burst", label: "A pipe has burst" },
        ],
      },
      {
        id: "active",
        prompt: "Is water still running right now?",
        help: "If it's gushing, shut the main off if you can do it safely, then call us.",
        options: [
          { id: "drip", label: "Slow drip or damp spot" },
          { id: "steady", label: "Steady leak" },
          { id: "gushing", label: "Gushing or flooding" },
        ],
      },
      {
        id: "shutoff",
        prompt: "Can you shut the water off?",
        help: "A working shut-off keeps damage down while we roll.",
        options: [
          { id: "yes", label: "Yes, it's off or I can shut it" },
          { id: "partial", label: "Only at that fixture" },
          { id: "no", label: "No / I can't find the valve" },
        ],
      },
      {
        id: "visible",
        prompt: "Can you see the leaking pipe or fitting?",
        help: "Hidden leaks need detection before we quote a repair.",
        options: [
          { id: "yes", label: "Yes, I can see it" },
          { id: "no", label: "No, it's hidden" },
        ],
      },
      {
        id: "property",
        prompt: "Is this a house, or a business / rental?",
        help: "Access and after-hours needs can differ.",
        options: [
          { id: "home", label: "Home I live in" },
          { id: "rental", label: "Rental or vacant house" },
          { id: "business", label: "Business" },
        ],
      },
    ],
    clogs: [
      {
        id: "fixture",
        prompt: "Which drain is actin' up?",
        help: "One slow sink is a different job from a house-wide backup.",
        options: [
          { id: "sink", label: "Kitchen or bathroom sink" },
          { id: "tub", label: "Tub or shower" },
          { id: "toilet", label: "Toilet" },
          { id: "laundry", label: "Washer / laundry drain" },
          { id: "main", label: "Several fixtures, or the main line" },
        ],
      },
      {
        id: "severity",
        prompt: "How bad is it right now?",
        help: "Standing water and sewage need a faster plan.",
        options: [
          { id: "slow", label: "Slow, but still draining" },
          { id: "standing", label: "Standing water" },
          { id: "backup", label: "Backing up into other fixtures" },
        ],
      },
      {
        id: "repeat",
        prompt: "Has this drain clogged before?",
        help: "Repeat clogs often need a camera or jet, not just a snake.",
        options: [
          { id: "first", label: "First time" },
          { id: "repeat", label: "It's happened before" },
        ],
      },
      {
        id: "chemicals",
        prompt: "Did anybody pour drain cleaner in it?",
        help: "Chemicals change how we open the line. No judgment — just tell us straight.",
        options: [
          { id: "no", label: "No chemicals" },
          { id: "yes", label: "Yes, drain cleaner was used" },
        ],
      },
      {
        id: "access",
        prompt: "Is there a cleanout we can reach?",
        help: "A yard or crawlspace cleanout makes main-line work cleaner.",
        options: [
          { id: "yes", label: "Yes" },
          { id: "no", label: "No / not sure" },
        ],
      },
    ],
    fixtures: [
      {
        id: "fixture",
        prompt: "Which fixture needs help?",
        help: "We'll keep this to the fixture in front of you.",
        options: [
          { id: "toilet", label: "Toilet" },
          { id: "faucet", label: "Faucet" },
          { id: "disposal", label: "Garbage disposal" },
          { id: "shower", label: "Shower valve or head" },
        ],
      },
      {
        id: "problem",
        prompt: "What's it doing?",
        help: "Repair first if the fixture is worth saving.",
        options: [
          { id: "running", label: "Running, dripping, or won't shut off" },
          { id: "clogged", label: "Clogged or slow" },
          { id: "leak", label: "Leaking at the base or supply" },
          { id: "replace", label: "I want it replaced" },
        ],
      },
      {
        id: "supply",
        prompt: "Do you already have the new fixture?",
        help: "Customer-supplied installs and we-supply installs are priced different.",
        options: [
          { id: "have", label: "Yes, I already bought it" },
          { id: "need", label: "No, I need you to supply it" },
          { id: "repair", label: "I want a repair, not a replacement" },
        ],
      },
      {
        id: "count",
        prompt: "How many fixtures are we talking about?",
        help: "We'll quote the first one here and confirm extras on site.",
        options: [
          { id: "one", label: "Just one" },
          { id: "two", label: "Two" },
          { id: "more", label: "Three or more" },
        ],
      },
    ],
    filtration: [
      {
        id: "goal",
        prompt: "What are you tryin' to fix in the water?",
        help: "Taste, hardness, iron, and drinking water are different systems.",
        options: [
          { id: "taste", label: "Taste, odor, or chlorine" },
          { id: "hardness", label: "Hard water / scale" },
          { id: "well", label: "Well water: iron, sulfur, or sediment" },
          { id: "ro", label: "Drinking water at the kitchen sink" },
        ],
      },
      {
        id: "source",
        prompt: "City water or a private well?",
        help: "Well systems usually need more than a basic softener.",
        options: [
          { id: "city", label: "City water" },
          { id: "well", label: "Private well" },
          { id: "unsure", label: "Not sure" },
        ],
      },
      {
        id: "existing",
        prompt: "Is there already a filter, softener, or RO unit?",
        help: "Repair and replacement are different packages.",
        options: [
          { id: "none", label: "Nothing installed now" },
          { id: "repair", label: "Yes, and it needs repair or filters" },
          { id: "replace", label: "Yes, and I want it replaced" },
        ],
      },
      {
        id: "ro_model",
        prompt: "If you want reverse osmosis, which setup sounds right?",
        help: "Waterdrop tankless RO is what we feature in the shop. Install labor is quoted separately from Amazon equipment.",
        options: [
          { id: "g3p800", label: "Waterdrop G3P800 tankless RO" },
          { id: "g3p600", label: "Waterdrop G3P600 tankless RO" },
          { id: "have_unit", label: "I already have an RO unit to install" },
          { id: "not_ro", label: "I'm looking at whole-house filtration, not RO" },
        ],
      },
      {
        id: "space",
        prompt: "Where would the equipment go?",
        help: "Under-sink RO and a garage softener are different installs.",
        options: [
          { id: "sink", label: "Under the kitchen sink" },
          { id: "garage", label: "Garage or utility area" },
          { id: "unsure", label: "Not sure yet" },
        ],
      },
    ],
    emergency: [
      {
        id: "kind",
        prompt: "What's the emergency?",
        help: "If anyone is in danger, call 911 first. For gas odor, leave and call the gas utility.",
        options: [
          { id: "flood", label: "Active flooding or burst pipe" },
          { id: "sewage", label: "Sewage backup" },
          { id: "no_water", label: "No water to the house" },
          { id: "heater", label: "Water heater leaking or failed" },
          { id: "other", label: "Something else that can't wait" },
        ],
      },
      {
        id: "danger",
        prompt: "Is water still causing damage right now?",
        help: "If you can shut the main safely, do that, then call (864) 446-8911.",
        options: [
          { id: "yes", label: "Yes, it's still going" },
          { id: "contained", label: "It's shut off or contained" },
        ],
      },
      {
        id: "when",
        prompt: "When do you need us?",
        help: "The service call depends on the clock. Repair work is quoted after we see it.",
        options: [
          { id: "weekday", label: "Weekday, 9 AM–5 PM" },
          { id: "after", label: "After hours or weekend" },
          { id: "midnight", label: "After midnight" },
          { id: "holiday", label: "Holiday" },
        ],
      },
      {
        id: "occupancy",
        prompt: "Is somebody at the property?",
        help: "We'll note access for dispatch.",
        options: [
          { id: "yes", label: "Yes" },
          { id: "no", label: "No, it's vacant or a rental" },
        ],
      },
    ],
  };

  const ADDONS = {
    water_heater: [
      { id: "expansion", name: "Expansion tank", price: 295, sku: "23-49" },
      { id: "flush", name: "Flush heater and replace drain valve", price: 285, sku: "23-35" },
      { id: "tp", name: "T&P safety valve", price: 225, sku: "23-37" },
      { id: "plan", name: PROTECTION_PLAN.name, price: 0, monthly: PROTECTION_PLAN.monthly, membership: true },
    ],
    leaks: [
      { id: "shutoff", name: "Replace a shut-off valve", price: 135, sku: "05-12" },
      { id: "camera", name: "Drain / leak camera inspection", price: 395, sku: "01-22" },
      { id: "plan", name: PROTECTION_PLAN.name, price: 0, monthly: PROTECTION_PLAN.monthly, membership: true },
    ],
    clogs: [
      { id: "camera", name: "Video camera inspection", price: 395, sku: "01-22" },
      { id: "plan", name: PROTECTION_PLAN.name, price: 0, monthly: PROTECTION_PLAN.monthly, membership: true },
    ],
    fixtures: [
      { id: "supply", name: "Toilet supply connector", price: 115, sku: "05-13" },
      { id: "shutoff", name: "Toilet shut-off valve", price: 135, sku: "05-12" },
      { id: "plan", name: PROTECTION_PLAN.name, price: 0, monthly: PROTECTION_PLAN.monthly, membership: true },
    ],
    filtration: [
      { id: "water_test", name: "Water quality test", price: 99 },
      { id: "plan", name: PROTECTION_PLAN.name, price: 0, monthly: PROTECTION_PLAN.monthly, membership: true },
    ],
    emergency: [
      { id: "camera", name: "Camera inspection after the emergency is stable", price: 395, sku: "01-22" },
      { id: "plan", name: PROTECTION_PLAN.name, price: 0, monthly: PROTECTION_PLAN.monthly, membership: true },
    ],
  };

  function money(n) {
    return "$" + Math.round(Number(n) || 0).toLocaleString("en-US");
  }

  function symptomById(id) {
    return SYMPTOMS.find((s) => s.id === id) || null;
  }

  function questionsFor(symptomId) {
    return QUESTIONS[symptomId] || [];
  }

  function answersComplete(symptomId, answers) {
    const qs = questionsFor(symptomId);
    return qs.length > 0 && qs.every((q) => answers && answers[q.id]);
  }

  function waterHeaterPath(a) {
    const tankLeak = a.leak_spot === "tank" || a.issue === "leaking" && a.leak_spot === "tank";
    const old = a.age === "over12";
    const replace =
      tankLeak ||
      old ||
      (a.issue === "rusty" && (a.age === "8to12" || a.age === "over12")) ||
      (a.issue === "not_enough" && a.household === "large" && a.age !== "under8") ||
      a.fuel === "tankless" && a.issue !== "noise";
    const verify =
      a.fuel === "unsure" ||
      a.age === "unsure" ||
      a.leak_spot === "unsure" ||
      a.location === "attic" ||
      a.location === "unsure";
    return { path: replace ? "replace" : "repair", verify };
  }

  function heaterPrices(fuel) {
    const gas = fuel === "gas";
    return {
      forty: gas ? 1945 : 1800,
      fifty: gas ? 2095 : 2065,
      tankless: 4495,
      fortyLabel: gas ? "40-gallon natural gas heater installed" : "40-gallon electric heater installed",
      fiftyLabel: gas ? "50-gallon natural gas heater installed" : "50-gallon electric heater installed",
    };
  }

  function packagesFor(symptomId, answers) {
    const a = answers || {};
    if (symptomId === "water_heater") {
      const { path, verify } = waterHeaterPath(a);
      const p = heaterPrices(a.fuel);
      if (path === "repair") {
        const goodPrice = a.issue === "noise" ? 285 : a.fuel === "gas" ? 245 : 285;
        return {
          path,
          verify,
          recommended: "good",
          packages: [
            { id: "good", tier: "Good", name: "Repair the failed part", price: goodPrice, detail: "Thermostat, element, or similar repair from the published price book. Starting repairs are from $149; this package uses the common element/thermostat flat rate." },
            { id: "better", tier: "Better", name: "Repair plus flush", price: goodPrice + 285, includes: ["flush"], detail: "Repair the failed part, then flush the tank and replace the drain valve." },
            { id: "best", tier: "Best", name: p.fortyLabel, price: p.forty, detail: "If you'd rather not keep putting parts on this heater, a 6-year 40-gallon replacement." },
          ],
        };
      }
      const bestPrice = a.household === "large" || a.fuel === "tankless" ? p.tankless : p.fifty;
      const bestName = bestPrice === p.tankless ? "High-efficiency tankless replacement" : p.fiftyLabel;
      return {
        path,
        verify,
        recommended: a.household === "small" ? "good" : "better",
        packages: [
          { id: "good", tier: "Good", name: p.fortyLabel, price: p.forty, detail: "Standard 40-gallon replacement with haul-away of the old tank under normal access." },
          { id: "better", tier: "Better", name: p.fiftyLabel, price: p.fifty, detail: "50-gallon upgrade for a busier house." },
          { id: "best", tier: "Best", name: bestName, price: bestPrice, detail: bestPrice === p.tankless ? "Condensing high-efficiency tankless, published price-book install." : "50-gallon replacement with more stored hot water." },
        ],
      };
    }

    if (symptomId === "leaks") {
      const burst = a.where === "burst" || a.active === "gushing";
      const hidden = a.visible === "no" || a.where === "ceiling" || a.where === "yard";
      return {
        path: burst ? "emergency" : hidden ? "detect" : "repair",
        verify: hidden || a.shutoff === "no" || a.property === "business",
        recommended: burst ? "better" : "good",
        packages: burst
          ? [
              { id: "good", tier: "Good", name: "Stop the leak and make it safe", price: 349, detail: "Emergency isolation and a straightforward burst-pipe repair, published planning range starting at $349." },
              { id: "better", tier: "Better", name: "Burst pipe repair", price: 499, detail: "Typical burst repair when a short section of pipe and fittings need to be replaced." },
              { id: "best", tier: "Best", name: "Burst repair plus shut-off upgrade", price: 634, includes: ["shutoff"], detail: "Burst repair plus a new shut-off so the next leak is easier to control." },
            ]
          : hidden
            ? [
                { id: "good", tier: "Good", name: "Leak detection visit", price: 149, detail: "Find the leak before opening walls. Repair is quoted after detection." },
                { id: "better", tier: "Better", name: "Detection plus accessible repair", price: 298, detail: "Detection and a straightforward accessible repair if the leak is reachable." },
                { id: "best", tier: "Best", name: "Detection, camera, and repair planning", price: 544, includes: ["camera"], detail: "Detection plus camera inspection when the path of the leak is unclear." },
              ]
            : [
                { id: "good", tier: "Good", name: "Visible leak repair", price: 149, detail: "Published starting price for a straightforward pipe or fitting leak." },
                { id: "better", tier: "Better", name: "Leak repair with new shut-off", price: 284, includes: ["shutoff"], detail: "Repair the leak and replace a worn shut-off valve." },
                { id: "best", tier: "Best", name: "Leak repair, shut-off, and supply connector", price: 399, includes: ["shutoff"], detail: "Repair plus common connection parts, still inside the published $149–$399 leak range." },
              ],
      };
    }

    if (symptomId === "clogs") {
      const main = a.fixture === "main" || a.severity === "backup";
      const tough = a.repeat === "repeat" || a.chemicals === "yes" || a.fixture === "laundry";
      if (main) {
        return {
          path: "main",
          verify: a.access === "no",
          recommended: "better",
          packages: [
            { id: "good", tier: "Good", name: "Main drain clear with J-cable", price: 485, detail: "Price book 02-05, up to 25 ft, regular hours." },
            { id: "better", tier: "Better", name: "Main line hydro jet, up to 100 ft", price: 595, detail: "Price book 02-07 when grease, roots, or a full backup need jetting." },
            { id: "best", tier: "Best", name: "Jet the main and camera the line", price: 1090, includes: ["camera"], detail: "Hydro jet plus sewer camera inspection so we can see what's left in the pipe." },
          ],
        };
      }
      return {
        path: "fixture",
        verify: a.chemicals === "yes",
        recommended: tough ? "better" : "good",
        packages: [
          { id: "good", tier: "Good", name: a.fixture === "toilet" ? "Clear toilet with hand auger" : "Clear sink, tub, or shower with hand snake", price: a.fixture === "toilet" ? 225 : 245, detail: "Price book fixture clearing, regular hours." },
          { id: "better", tier: "Better", name: "Branch drain hydro jet", price: 325, detail: "Price book 01-10 when a hand snake is not enough." },
          { id: "best", tier: "Best", name: "Jet plus camera inspection", price: 720, includes: ["camera"], detail: "Clear the line and camera it so a repeat clog has a documented cause." },
        ],
      };
    }

    if (symptomId === "fixtures") {
      const replace = a.problem === "replace";
      if (a.fixture === "toilet") {
        return {
          path: replace ? "replace" : "repair",
          verify: a.count !== "one",
          recommended: replace ? (a.supply === "have" ? "good" : "better") : "good",
          packages: replace
            ? [
                { id: "good", tier: "Good", name: "Install a toilet you supply", price: 425, detail: "Price book 06-24, materials included." },
                { id: "better", tier: "Better", name: "Install elongated toilet, we supply", price: 495, detail: "Price book 06-33, 10–12 inch rough." },
                { id: "best", tier: "Best", name: "Toilet install plus shut-off and supply", price: 745, includes: ["shutoff", "supply"], detail: "We-supply toilet install plus shut-off valve and supply connector." },
              ]
            : [
                { id: "good", tier: "Good", name: "Rebuild toilet tank", price: 245, detail: "Price book 05-06, flapper and fill valve." },
                { id: "better", tier: "Better", name: "Reset, seal, and rebuild", price: 490, detail: "Reset a rocking toilet and rebuild the tank." },
                { id: "best", tier: "Best", name: "Replace with elongated toilet", price: 495, detail: "If the bowl is cracked or the repair won't last, install a new elongated toilet." },
              ],
        };
      }
      if (a.fixture === "disposal") {
        return {
          path: replace ? "replace" : "repair",
          verify: a.count !== "one",
          recommended: replace ? (a.supply === "have" ? "good" : "better") : "good",
          packages: replace
            ? [
                { id: "good", tier: "Good", name: "Install a disposal you supply", price: 285, detail: "Price book 03-04." },
                { id: "better", tier: "Better", name: "1/2 HP disposal installed", price: 485, detail: "Price book 03-05, parts included." },
                { id: "best", tier: "Best", name: "3/4 HP disposal installed", price: 595, detail: "Price book 03-06, parts included." },
              ]
            : [
                { id: "good", tier: "Good", name: "Disposal repair", price: 149, detail: "Published disposal repair starting price for a jam, leak, or failed unit that can still be saved." },
                { id: "better", tier: "Better", name: "Disposal repair, typical complete", price: 229, detail: "Repair with standard parts under normal access, inside the published $149–$299 range." },
                { id: "best", tier: "Best", name: "1/2 HP disposal installed", price: 485, detail: "If the repair will not last, install a new 1/2 HP disposal from the price book." },
              ],
        };
      }
      return {
        path: replace ? "replace" : "repair",
        verify: a.count !== "one",
          recommended: replace ? (a.supply === "have" ? "good" : "better") : "good",
        packages: replace
          ? [
              { id: "good", tier: "Good", name: "Faucet install, you supply", price: 249, detail: "Published faucet-install starting price." },
              { id: "better", tier: "Better", name: "Faucet install, typical complete", price: 349, detail: "Install with standard supplies under normal access." },
              { id: "best", tier: "Best", name: "Faucet install, upgraded valves", price: 429, detail: "Published faucet-install range top, including shut-off updates when needed." },
            ]
          : [
              { id: "good", tier: "Good", name: "Faucet or shower repair", price: 115, detail: "Starting fixture repair, aligned with published supply-connector work." },
              { id: "better", tier: "Better", name: "Repair plus new shut-offs", price: 250, includes: ["shutoff"], detail: "Repair the fixture and replace worn shut-off valves." },
              { id: "best", tier: "Best", name: "Replace the faucet", price: 349, detail: "When a repair won't hold, install a replacement faucet." },
            ],
      };
    }

    if (symptomId === "filtration") {
      const wantsRo = a.goal === "ro" || a.ro_model === "g3p800" || a.ro_model === "g3p600" || a.ro_model === "have_unit";
      if (wantsRo && a.ro_model !== "not_ro") {
        return {
          path: "ro",
          verify: a.space === "unsure",
          recommended: a.ro_model === "g3p600" ? "good" : "better",
          packages: [
            { id: "good", tier: "Good", name: "Install a tankless RO you supply", price: 349, detail: "Labor to install a customer-supplied under-sink RO, including a Waterdrop unit from our Shop." },
            { id: "better", tier: "Better", name: "Waterdrop G3P600 install labor", price: 349, detail: "Same install labor. Equipment is ordered from the Shop / Amazon; we install it." },
            { id: "best", tier: "Best", name: "Waterdrop G3P800 install plus dedicated faucet check", price: 449, detail: "G3P800 tankless install labor with extra time for faucet, drain saddle, and leak check." },
          ],
        };
      }
      const well = a.source === "well" || a.goal === "well";
      return {
        path: well ? "well" : "soften",
        verify: a.source === "unsure" || well,
        recommended: well ? "best" : "better",
        packages: well
          ? [
              { id: "good", tier: "Good", name: "Water test and treatment plan", price: 99, detail: "Published water-quality test starting price before equipment is chosen." },
              { id: "better", tier: "Better", name: "Whole-house filtration", price: 599, detail: "Published filtration starting price for sediment/carbon style treatment." },
              { id: "best", tier: "Best", name: "Softener + filtration combo", price: 1800, detail: "Published combo starting price for well or hard-water homes." },
            ]
          : [
              { id: "good", tier: "Good", name: "Filtration system", price: 599, detail: "Published filtration starting price." },
              { id: "better", tier: "Better", name: "Whole-house softener", price: 899, detail: "Published basic softener install starting price." },
              { id: "best", tier: "Best", name: "Softener + filtration combo", price: 1800, detail: "Published combo starting price." },
            ],
      };
    }

    // emergency / other
    return {
      path: "emergency",
      verify: true,
      recommended: "good",
      callFirst: a.danger === "yes" || a.kind === "flood" || a.kind === "sewage",
      packages: [
        { id: "good", tier: "Good", name: "Emergency diagnostic and stabilize", price: null, quoted: true, detail: "We dispatch, stop the damage, and quote the repair before work begins. Package price is the repair after diagnosis." },
        { id: "better", tier: "Better", name: "Stabilize plus common emergency repair", price: 349, detail: "Published emergency repair starting point after the service call." },
        { id: "best", tier: "Best", name: "Emergency repair plus camera or leak check", price: 744, includes: ["camera"], detail: "Emergency repair starting point plus camera inspection when the cause is unclear." },
      ],
    };
  }

  function recommend(symptomId, answers) {
    if (!answersComplete(symptomId, answers)) {
      return { locked: true, startingAt: (symptomById(symptomId) || {}).startingAt || 0 };
    }
    const result = packagesFor(symptomId, answers);
    return {
      locked: false,
      symptom: symptomById(symptomId),
      addons: ADDONS[symptomId] || [],
      disclaimer: DISCLAIMER,
      serviceCallCopy: SERVICE_CALL_COPY,
      protectionPlan: PROTECTION_PLAN,
      ...result,
    };
  }

  function includedAddonIds(pack) {
    return new Set((pack && pack.includes) || []);
  }

  function availableAddons(symptomId, pack) {
    const included = includedAddonIds(pack);
    return (ADDONS[symptomId] || []).filter((item) => !included.has(item.id));
  }

  function selectedAddons(symptomId, addonIds, pack) {
    const ids = new Set(addonIds || []);
    return availableAddons(symptomId, pack).filter((item) => ids.has(item.id));
  }

  function packagePriceLabel(pack) {
    if (!pack) return "";
    if (pack.quoted || pack.price == null) return "Quoted after we see it";
    return money(pack.price);
  }

  function totals(symptomId, answers, packageId, addonIds, timing, planBilling) {
    const rec = recommend(symptomId, answers);
    if (rec.locked) return rec;
    const pack = rec.packages.find((p) => p.id === packageId) || rec.packages[0];
    const billing = planBilling === "annual" ? "annual" : "monthly";
    const addons = selectedAddons(symptomId, addonIds, pack).map((item) => (item.membership
      ? Object.assign({}, item, { billing, annual: PROTECTION_PLAN.annual })
      : item));
    const addonTotal = addons.reduce((sum, item) => sum + (item.price || 0), 0);
    const monthly = addons.reduce((sum, item) => sum + (item.membership && billing === "annual" ? 0 : item.monthly || 0), 0);
    const annual = addons.reduce((sum, item) => sum + (item.membership && billing === "annual" ? item.annual : 0), 0);
    const serviceCall = SERVICE_CALL[timing] || SERVICE_CALL.weekday;
    const quoted = !!(pack.quoted || pack.price == null);
    const repairTotal = (quoted ? 0 : pack.price || 0) + addonTotal;
    return {
      locked: false,
      package: pack,
      addons,
      availableAddons: availableAddons(symptomId, pack),
      addonTotal,
      monthly,
      annual,
      planBilling: billing,
      quoted,
      repairTotal,
      serviceCall,
      estimatedVisitTotal: repairTotal + serviceCall,
      disclaimer: DISCLAIMER,
      serviceCallCopy: SERVICE_CALL_COPY,
    };
  }

  function addonLabel(item) {
    if (item.membership && item.billing === "annual") return item.name + " ($" + item.annual + "/yr, billed yearly)";
    if (item.membership) return item.name + " ($" + item.monthly + "/mo, billed monthly)";
    return item.name + (item.monthly ? " ($" + item.monthly + "/mo)" : " (" + money(item.price) + ")");
  }

  function bookingSummary(tot) {
    if (!tot || tot.locked || !tot.package) return "";
    const head = tot.package.tier + ": " + tot.package.name;
    const addons = (tot.addons || []).map(addonLabel);
    const addonText = addons.length ? " · add-ons: " + addons.join(", ") : "";
    if (tot.quoted) {
      const extra = tot.addonTotal ? ", plus " + money(tot.addonTotal) + " in add-ons" : "";
      return head + addonText + " · repair quoted on site after the " + money(tot.serviceCall) + " service call" + extra + ".";
    }
    return head + addonText + " · estimated visit total " + money(tot.estimatedVisitTotal) + " including the " + money(tot.serviceCall) + " service call.";
  }

  function crmSymptomLabel(symptom, answers) {
    const a = answers || {};
    if (symptom && symptom.id === "leaks") {
      if (a.where === "burst" || a.active === "gushing") return "Burst pipe leak";
      return symptom.crmLabel || "Leaks and pipes";
    }
    return (symptom && (symptom.crmLabel || symptom.label)) || "";
  }

  function leadMessage(payload) {
    const rec = payload.recommendation || {};
    const tot = payload.totals || {};
    const answers = payload.answers || {};
    const photos = payload.photos || [];
    const notes = String(payload.notes || "").trim();
    const symptom = payload.symptom || rec.symptom;
    const lines = [
      "Cutter Jax diagnostic wizard",
      "Symptom: " + (crmSymptomLabel(symptom, answers) || payload.symptomId || ""),
      "Path: " + (rec.path || ""),
      "Answers: " + Object.keys(answers).map((k) => k + "=" + answers[k]).join("; "),
      "Selected package: " + ((tot.package && tot.package.tier + " — " + tot.package.name) || ""),
      "Package price: " + packagePriceLabel(tot.package),
      "Add-ons: " + ((tot.addons || []).map(addonLabel).join(", ") || "none"),
      "Repair/install total: " + (tot.quoted ? "Quoted after we see it" : money(tot.repairTotal)),
      "Service call (" + (payload.timing || "weekday") + "): " + money(tot.serviceCall) + " charged separately",
      "Estimated visit total: " + (tot.quoted ? money(tot.estimatedVisitTotal) + " plus repair quoted on site" : money(tot.estimatedVisitTotal)),
      "Photos: " + (photos.length ? photos.map((p) => p.name + " (" + p.width + "x" + p.height + ", " + p.bytes + " bytes)").join(", ") + ". Image files were not uploaded; office may ask the customer to send them." : "none"),
      rec.verify ? "Needs on-site verification." : "Answers complete.",
      DISCLAIMER,
    ];
    const notesLine = notes ? "Customer notes: " + notes : "";
    const budget = 3000;
    const reserved = notesLine ? notesLine.length + 1 : 0;
    const body = lines.join("\n").slice(0, Math.max(0, budget - reserved));
    return (notesLine ? body + "\n" + notesLine : body).slice(0, budget);
  }

  return {
    SERVICE_CALL,
    PROTECTION_PLAN,
    bookingSummary,
    DISCLAIMER,
    SERVICE_CALL_COPY,
    SYMPTOMS,
    QUESTIONS,
    ADDONS,
    money,
    symptomById,
    questionsFor,
    answersComplete,
    recommend,
    selectedAddons,
    availableAddons,
    packagePriceLabel,
    crmSymptomLabel,
    totals,
    leadMessage,
  };
});
