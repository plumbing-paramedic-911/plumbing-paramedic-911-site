const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('path');

const root=path.join(__dirname,'..');
const catalog=JSON.parse(fs.readFileSync(path.join(root,'shop/catalog.json'),'utf8'));
const VERIFIED=new Set([
  'https://www.amazon.com/dp/B0987FCQQW?tag=plumbparamedi-20',
  'https://www.amazon.com/dp/B07P1XFYJP?tag=plumbparamedi-20'
]);
const DISCLOSURE='As an Amazon Associate, Plumbing Paramedic 911 earns from qualifying purchases.';

test('catalog lists the six Waterdrop products without invented prices or ASINs',()=>{
  assert.equal(catalog.affiliateTag,'plumbparamedi-20');
  assert.equal(catalog.disclosure, DISCLOSURE);
  assert.deepEqual(catalog.categories.map(item=>item.id), ['ro-systems','replacement-filters']);
  assert.deepEqual(catalog.products.map(item=>item.id), [
    'waterdrop-g3p800','waterdrop-g3p600','waterdrop-g3-n1cf',
    'waterdrop-g3-n3cb','waterdrop-g3-combo','waterdrop-mnr35'
  ]);
  assert.equal(catalog.products[0].featured, true);
  assert.equal(catalog.products[0].url, 'https://www.amazon.com/dp/B0987FCQQW?tag=plumbparamedi-20');
  assert.equal(catalog.products[1].url, 'https://www.amazon.com/dp/B07P1XFYJP?tag=plumbparamedi-20');
  for(const product of catalog.products){
    assert.equal(JSON.stringify(product).includes('$'), false, product.id);
    assert.equal('price' in product, false, product.id);
    assert.equal(product.url.includes('tag=plumbparamedi-20'), true, product.id);
    if(product.url.includes('/dp/')) assert.equal(VERIFIED.has(product.url), true, product.id);
    else assert.equal(product.url.startsWith('https://www.amazon.com/s?'), true, product.id);
  }
});

test('shop page is generated from the catalog and keeps the affiliate disclosure',()=>{
  const page=fs.readFileSync(path.join(root,'shop/index.html'),'utf8');
  assert.equal(page.includes(DISCLOSURE), true);
  assert.match(page, /<link rel="canonical" href="https:\/\/plumbingparamedic911\.com\/shop\/">/);
  assert.match(page, /<h1[^>]*>Master Plumber-Recommended Equipment<\/h1>/);
  assert.match(page, /href="\/contact\/"/);
  assert.match(page, /href="tel:\+18644468911"/);
  assert.match(page, /\/js\/insights\.js\?v=20261211-shop1/);
  assert.match(page, /\/js\/shop\.js\?v=20261211-shop1/);
  assert.equal((page.match(/<h1[\s>]/g)||[]).length, 1);
  assert.equal(page.includes('$'), false);
  for(const product of catalog.products){
    assert.equal(page.includes(product.name), true, product.name);
    assert.equal(page.includes(product.url.replace(/&/g,'&amp;')), true, product.id);
  }
  assert.equal((page.match(/Check Price on Amazon/g)||[]).length, catalog.products.length);
  assert.equal((page.match(/rel="sponsored noopener noreferrer"/g)||[]).length, catalog.products.length);
  // Only the six Amazon catalog links are affiliate links; the separate Kind link
  // is a clearly labeled direct manufacturer purchase.
  assert.equal((page.match(/target="_blank"/g)||[]).length, catalog.products.length + 1);
  assert.match(page, /id="kind-e2000"/);
  assert.match(page, /href="https:\/\/kindwater\.com\/collections\/water-softener-system\/products\/whole-house-salt-free-water-softener" target="_blank" rel="noopener noreferrer"/);
  assert.match(page, /href="\/guides\/salt-free-water-conditioners\/"/);
  const guide=fs.readFileSync(path.join(root,'guides/salt-free-water-conditioners/index.html'),'utf8');
  assert.match(guide, /href="\/shop\/#kind-e2000"/);
  assert.match(guide, /href="tel:\+18644468911"/);
  assert.match(fs.readFileSync(path.join(root,'guides/index.html'),'utf8'), /href="\/guides\/salt-free-water-conditioners\/"/);
  assert.match(fs.readFileSync(path.join(root,'services/water-filtration-softener-systems/index.html'),'utf8'), /href="\/guides\/salt-free-water-conditioners\/"/);
  assert.match(fs.readFileSync(path.join(root,'sitemap.xml'),'utf8'), /https:\/\/plumbingparamedic911\.com\/guides\/salt-free-water-conditioners\//);
  const blocks=[...page.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map(match=>JSON.parse(match[1]));
  assert.equal(blocks.length, 1);
  const graph=blocks[0]['@graph'];
  assert.equal(graph.some(node=>node['@type']==='CollectionPage'), true);
  assert.equal(graph.some(node=>node['@type']==='FAQPage'), true);
  assert.equal(graph.filter(node=>node['@type']==='Product').length, catalog.products.length);
  assert.equal(JSON.stringify(graph).includes('"$'), false);
  const htaccess=fs.readFileSync(path.join(root,'.htaccess'),'utf8');
  assert.equal(/RewriteRule \^\(\?:cart\|checkout\|my-account\|shop\|basket\)/.test(htaccess), false);
  assert.match(htaccess, /RewriteRule \^shop\/\.\+ \/shop\//);
  assert.match(fs.readFileSync(path.join(root,'sitemap.xml'),'utf8'), /https:\/\/plumbingparamedic911\.com\/shop\//);
  assert.match(fs.readFileSync(path.join(root,'index.html'),'utf8'), /href="\/shop\/"/);
});

test('guide catalog AI reference, prelaunch pricing and public pages agree',()=>{
  const references=['llms-full.txt','tools/ai_reference.py'].map(f=>fs.readFileSync(path.join(root,f),'utf8'));
  for(const reference of references){
    assert.match(reference,/Homeowner’s Essential Plumbing Guide \(27 pages, Eric Callaway\) — \$9/);
    assert.match(reference,/Owner's Manual \(planned\) — \$8/);
    assert.match(reference,/SC Homes \(planned\) — \$7/);
    assert.match(reference,/Drain Maintenance Playbook \(planned\) — \$5/);
    assert.match(reference,/four-guide bundle \(planned\) — \$22/);
    assert.match(reference,/none of the paid guides or bundle are available for checkout yet/);
    assert.doesNotMatch(reference,/13 Callaway Dr/);
  }
  const mainGuide=fs.readFileSync(path.join(root,'guides/sc-homeowner-plumbing-survival-guide/index.html'),'utf8');
  assert.match(mainGuide,/Digital PDF · 27 pages/);
  const planned=fs.readFileSync(path.join(root,'guides/well-pump-owners-manual-upstate-sc/index.html'),'utf8');
  assert.match(planned,/Planned digital guide/);
  assert.doesNotMatch(planned,/Digital PDF · Planned guide/);
});
