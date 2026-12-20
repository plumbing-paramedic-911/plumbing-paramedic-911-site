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
  assert.match(message, /Protection Plan/);
  assert.match(message, /toilet\.jpg/);
  assert.ok(message.length < 3000);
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
