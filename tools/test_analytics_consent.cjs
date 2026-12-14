const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(require('node:path').join(__dirname,'../js/analytics-consent.js'),'utf8');
function run(stored, gpc=false){
  const loads=[],events=[],store=new Map(stored?[['pp911-analytics-consent-v1',stored]]:[]);
  function node(){return {children:[],setAttribute(){},addEventListener(type,fn){this[type]=fn},append(...c){this.children.push(...c)},appendChild(c){this.children.push(c)},focus(){}}}
  const head=node(),body=node();head.appendChild=n=>loads.push(n.src);
  const document={head,body,readyState:'complete',cookie:'',createElement:node,querySelector:()=>null};
  const window={navigator:{globalPrivacyControl:gpc},localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},location:{hostname:'plumbingparamedic911.com',reload(){events.push('reload')}}};
  vm.runInNewContext(script,{window,document});return {window,document,loads,events,store};
}
test('no opt-in means no external loading or queued analytics events',()=>{let s=run();s.window.gtag('event','generate_lead');assert.equal(s.loads.length,0);assert.equal(s.window.dataLayer.length,0)});
test('saved rejection and global privacy control disable all external tracking',()=>{assert.equal(run('denied').loads.length,0);assert.equal(run('granted',true).loads.length,0)});
test('opt-in loads the existing container once with analytics only',()=>{let s=run('granted');assert.deepEqual(s.loads,['https://www.googletagmanager.com/gtm.js?id=GTM-T33LBNF']);let update=s.window.dataLayer.find(x=>x[0]==='consent'&&x[1]==='update');assert.equal(update[2].analytics_storage,'granted');assert.equal(update[2].ad_storage,'denied');assert.equal(update[2].ad_user_data,'denied');s.window.gtag('event','generate_lead');assert.ok(s.window.dataLayer.some(x=>x[1]==='generate_lead'))});
test('reject choice after prior opt-in shuts down tracking and reloads',()=>{let s=run('granted');const panel=s.document.body.children[0];const actions=panel.children[3];actions.children[1].click();assert.equal(s.store.get('pp911-analytics-consent-v1'),'denied');assert.deepEqual(s.events,['reload']);let update=s.window.dataLayer.filter(x=>x[0]==='consent'&&x[1]==='update').at(-1);assert.equal(update[2].analytics_storage,'denied')});
