// 페이지를 만든 뒤 재고나 가격이 바뀌었으면 휠로그가 올린 최신 값으로 고칩니다
fetch('/data/products.json', { cache: 'no-cache' }).then(r => r.json()).then(j => {
  const a = document.querySelector('article'), i = j.items.find(x => x.id === a.dataset.id), s = a.querySelector('.st');
  const on = !!(i && i.stock); s.classList.toggle('no', !on);
  s.textContent = on ? '매장에 있어요' : i ? '지금은 품절이에요' : '지금은 매장에 없는 자전거예요';
  if (i && i.price > 0) a.querySelectorAll('dl div').forEach(d => { if (d.firstChild.textContent === '가격') d.lastChild.textContent = i.price.toLocaleString('ko-KR') + '원' + (i.price_from ? '부터' : ''); });
}).catch(() => {});
