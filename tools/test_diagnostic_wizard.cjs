const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const engine = require("../js/diagnostic-engine.js");

const root = path.join(__dirname, "..");

test("starting-at prices stay locked until every guided question is answered", () => {
  const locked = engine.recommend("water_heater", {issue: "no_hot"});
  assert.equal(locked.locked, true);
  assert.equal(locked.startingAt, 149);
  const answers = {
    issue: "no_hot", fuel: "electric", age: "under8", leak_spot: "none", household: "small", location: "garage",
  };
  const open = engine.recommend("water_heater", answers);
  assert.equal(open.locked, false);
  assert.equal(open.path, "repair");
  assert.equal(open.packages.length, 3);
});

test("a leaking tank body recommends replacement packages from the price book", () => {
  const answers = {
    issue: "leaking", fuel: "electric", age: "8to12", leak_spot: "tank", household: "medium", location: "garage",
  };
  const rec = engine.recommend("water_heater", answers);
  assert.equal(rec.path, "replace");
  assert.equal(rec.packages[0].price, 1800);
  assert.equal(rec.packages[1].price, 2065);
  const gas = engine.recommend("water_heater", {...answers, fuel: "gas"});
  assert.equal(gas.packages[0].price, 1945);
  assert.equal(gas.packages[1].price, 2095);
});

test("clog packages follow the published drain price book", () => {
  const fixture = engine.recommend("clogs", {
    fixture: "sink", severity: "slow", repeat: "first", chemicals: "no", access: "yes",
  });
  assert.equal(fixture.packages[0].price, 245);
  const main = engine.recommend("clogs", {
    fixture: "main", severity: "backup", repeat: "repeat", chemicals: "no", access: "yes",
  });
  assert.equal(main.packages[0].price, 485);
  assert.equal(main.packages[1].price, 595);
});

test("service call stays separate from the repair total", () => {
  const answers = {
    issue: "no_hot", fuel: "electric", age: "under8", leak_spot: "none", household: "small", location: "garage",
  };
  const tot = engine.totals("water_heater", answers, "good", ["expansion"], "after");
  assert.equal(tot.serviceCall, 99);
  assert.equal(tot.repairTotal, tot.package.price + 295);
  assert.equal(tot.estimatedVisitTotal, tot.repairTotal + 99);
  assert.match(tot.serviceCallCopy, /\$79/);
  assert.match(tot.disclaimer, /verified on site/);
});

test("lead message includes symptom, package, photos metadata, and stays under the intake limit", () => {
  const answers = {
    fixture: "toilet", problem: "running", supply: "repair", count: "one",
  };
  const rec = engine.recommend("fixtures", answers);
  const tot = engine.totals("fixtures", answers, "good", ["plan"], "weekday");
  const message = engine.leadMessage({
    symptom: rec.symptom, symptomId: "fixtures", answers, recommendation: rec, totals: tot,
    photos: [{name: "toilet.jpg", width: 800, height: 600, bytes: 120000}], timing: "weekday",
  });
  assert.match(message, /Cutter Jax diagnostic/);
  assert.match(message, /VIP Diamond Plan/);
  assert.match(message, /toilet\.jpg/);
  assert.ok(message.length < 3000);
});

test("fixture repair stays a repair even if the supply question is answered", () => {
  const rec = engine.recommend("fixtures", {
    fixture: "faucet", problem: "running", supply: "need", count: "one",
  });
  assert.equal(rec.path, "repair");
  assert.equal(rec.packages[0].name, "Faucet or shower repair");
});

test("a disposal repair request is not priced as a replacement", () => {
  const rec = engine.recommend("fixtures", {
    fixture: "disposal", problem: "running", supply: "repair", count: "one",
  });
  assert.equal(rec.path, "repair");
  assert.equal(rec.packages[0].price, 149);
  assert.match(rec.packages[0].name, /repair/i);
});

test("a customer-supplied toilet recommends the customer-supplied install", () => {
  const rec = engine.recommend("fixtures", {
    fixture: "toilet", problem: "replace", supply: "have", count: "one",
  });
  assert.equal(rec.recommended, "good");
  assert.match(rec.packages[0].name, /you supply/);
});

test("included package work is not charged again as an add-on", () => {
  const answers = {
    issue: "no_hot", fuel: "electric", age: "under8", leak_spot: "none", household: "small", location: "garage",
  };
  const tot = engine.totals("water_heater", answers, "better", ["flush", "expansion"], "weekday");
  assert.equal(tot.addons.some((item) => item.id === "flush"), false);
  assert.equal(tot.addonTotal, 295);
});

test("emergency Good package is quoted on site instead of showing a zero repair price", () => {
  const answers = {kind: "other", danger: "contained", when: "midnight", occupancy: "yes"};
  const rec = engine.recommend("emergency", answers);
  assert.equal(rec.packages[0].quoted, true);
  assert.equal(engine.packagePriceLabel(rec.packages[0]), "Quoted after we see it");
  const tot = engine.totals("emergency", answers, "good", [], "midnight");
  assert.equal(tot.quoted, true);
  assert.equal(tot.serviceCall, 158);
});

test("routine leak leads do not use emergency keywords", () => {
  const answers = {where: "fixture", active: "drip", shutoff: "yes", visible: "yes", property: "home"};
  const rec = engine.recommend("leaks", answers);
  const tot = engine.totals("leaks", answers, "good", [], "weekday");
  const label = engine.crmSymptomLabel(rec.symptom, answers);
  const message = engine.leadMessage({
    symptom: rec.symptom, symptomId: "leaks", answers, recommendation: rec, totals: tot, timing: "weekday",
    notes: "Please call after 3",
  });
  assert.equal(label, "Leaks and pipes");
  assert.doesNotMatch(label + " " + message, /burst|gushing|flood|emergency/i);
  assert.match(message, /Please call after 3/);
});

test("the generated pricing page and homepage use Primer and current service-call copy", () => {
  const pricing = fs.readFileSync(path.join(root, "pricing", "index.html"), "utf8");
  const home = fs.readFileSync(path.join(root, "index.html"), "utf8");
  assert.match(pricing, /id="jax-diagnostic"/);
  assert.match(pricing, /diagnostic-wizard\.js/);
  assert.match(pricing, /PP911_STRIPE_DEPOSIT/);
  assert.doesNotMatch(pricing, /service call fee is waived/i);
  assert.match(home, /Primer/);
  assert.doesNotMatch(home, /&amp; Prime,/);
  assert.doesNotMatch(home, /<strong>Prime<\/strong>/);
  assert.match(home, /\/pricing\/#jax-diagnostic/);
});

test("quoted booking summary still lists selected add-ons", () => {
  const answers = {kind: "other", danger: "contained", when: "midnight", occupancy: "yes"};
  const tot = engine.totals("emergency", answers, "good", ["camera"], "midnight");
  assert.equal(tot.quoted, true);
  const summary = engine.bookingSummary(tot);
  assert.match(summary, /Camera inspection/);
  assert.match(summary, /\$395/);
  assert.match(summary, /\$158 service call/);
});

test("calculator plan matches the published VIP Diamond Plan", () => {
  assert.equal(engine.PROTECTION_PLAN.name, "VIP Diamond Plan");
  assert.equal(engine.PROTECTION_PLAN.monthly, 17.99);
  assert.equal(engine.PROTECTION_PLAN.annual, 179);
  const fs = require("fs");
  const path = require("path");
  const page = fs.readFileSync(path.join(__dirname, "..", "membership", "index.html"), "utf8");
  assert.match(page, /\$17\.99\/month/);
  assert.match(page, /\$179\/year/);
});

test("yearly plan choice carries into totals, summary and the office lead", () => {
  const answers = {kind: "other", danger: "contained", when: "midnight", occupancy: "yes"};
  const yearly = engine.totals("emergency", answers, "good", ["plan"], "midnight", "annual");
  assert.equal(yearly.planBilling, "annual");
  assert.equal(yearly.annual, 179);
  assert.equal(yearly.monthly, 0);
  assert.match(engine.bookingSummary(yearly), /\$179\/yr/);
  const rec = engine.recommend("emergency", answers);
  const lead = engine.leadMessage({symptom: rec.symptom, symptomId: "emergency", answers, recommendation: rec, totals: yearly, timing: "midnight"});
  assert.match(lead, /\$179\/yr, billed yearly/);
  assert.doesNotMatch(lead, /17\.99\/mo/);
  const monthly = engine.totals("emergency", answers, "good", ["plan"], "midnight");
  assert.equal(monthly.planBilling, "monthly");
  assert.equal(monthly.monthly, 17.99);
  assert.match(engine.leadMessage({symptom: rec.symptom, symptomId: "emergency", answers, recommendation: rec, totals: monthly, timing: "midnight"}), /\$17\.99\/mo, billed monthly/);
});
