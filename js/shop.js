/* Equipment shop filters. Product cards are rendered from /shop/catalog.json
 * by tools/shop_page.py, so this file only shows and hides categories. */
(function(){
  'use strict';
  var buttons=document.querySelectorAll('[data-shop-filter]');
  var cards=document.querySelectorAll('[data-shop-category]');
  if(!buttons.length||!cards.length) return;

  function apply(id){
    buttons.forEach(function(btn){
      var on=btn.getAttribute('data-shop-filter')===id;
      btn.setAttribute('aria-pressed', on?'true':'false');
    });
    cards.forEach(function(card){
      card.hidden=id!=='all'&&card.getAttribute('data-shop-category')!==id;
    });
  }

  buttons.forEach(function(btn){
    btn.addEventListener('click', function(){
      apply(btn.getAttribute('data-shop-filter')||'all');
    });
  });
})();
