(function(root){
  async function loadAll(client){
    const items=[];
    const pageSize=500;
    for(let start=0;start<=20000;start+=pageSize){
      const {data,error}=await client.from('price_book_items').select('*').eq('active',true).order('section_number').order('sku').order('id').range(start,start+pageSize-1);
      if(error)throw error;
      items.push(...(data||[]));
      if(items.length>20000)throw new Error('Price book exceeds 20,000 services. Contact the administrator.');
      if(!data||data.length<pageSize)return items;
    }
  }
  function filter(items,query,category){
    const text=query.trim().toLowerCase();
    return items.filter(x=>(!category||x.category===category)&&(!text||[x.sku,x.service_name,x.description,x.category].some(v=>String(v||'').toLowerCase().includes(text))));
  }
  const api={loadAll,filter};
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.PP911PriceBook=api;
})(typeof window==='object'?window:globalThis);
