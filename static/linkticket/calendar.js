(() => {
  const host=document.querySelector('[data-calendar]');if(!host)return;
  const config=JSON.parse(document.getElementById('payment-config').textContent), rows=config.calendar;
  const buttons=[...document.querySelectorAll('.lt-dates [data-date]')];
  let current=new Date(rows[0].day+'T12:00:00');current.setDate(1);
  const pad=n=>String(n).padStart(2,'0'), iso=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
  function draw(){
    host.replaceChildren();const head=document.createElement('div');head.className='calendar-heading';
    for(const step of [-1,0,1]){const el=document.createElement(step?'button':'strong');
      if(step){el.type='button';el.textContent=step<0?'‹':'›';el.setAttribute('aria-label',step<0?'이전 달':'다음 달');el.onclick=()=>{current.setMonth(current.getMonth()+step);draw();};}
      else{el.textContent=`${current.getFullYear()}년 ${current.getMonth()+1}월`;el.setAttribute('aria-live','polite');}head.append(el);}
    host.append(head);const grid=document.createElement('div');grid.className='calendar-grid';
    for(const day of ['일','월','화','수','목','금','토']){const label=document.createElement('small');label.textContent=day;grid.append(label);}
    for(let i=0;i<current.getDay();i++)grid.append(document.createElement('span'));
    const selected=rows.find(r=>buttons.find(b=>b.dataset.date===r.id)?.classList.contains('active'))?.day;
    const total=new Date(current.getFullYear(),current.getMonth()+1,0).getDate();
    for(let day=1;day<=total;day++){const date=new Date(current.getFullYear(),current.getMonth(),day),key=iso(date),available=rows.filter(r=>r.day===key),b=document.createElement('button');
      b.type='button';b.textContent=day;b.disabled=!available.length;b.className='calendar-day';b.dataset.day=key;
      b.classList.toggle('today',key===iso(new Date()));b.classList.toggle('selected',key===selected);
      b.setAttribute('aria-label',`${key} ${available.length?'공연 가능':'공연 없음'}`);b.setAttribute('aria-pressed',String(key===selected));
      if(key===iso(new Date()))b.setAttribute('aria-current','date');
      b.onclick=()=>{buttons.find(x=>x.dataset.date===available[0].id).click();};grid.append(b);}
    host.append(grid);const legend=document.createElement('p');legend.className='calendar-legend';legend.textContent='● 공연 가능   ■ 선택 날짜   ○ 오늘   · 회색: 공연 없음';host.append(legend);
    buttons.forEach(b=>{b.hidden=rows.find(r=>r.id===b.dataset.date).day!==selected;});
  }
  buttons.forEach(b=>b.addEventListener('click',()=>{current=new Date(rows.find(r=>r.id===b.dataset.date).day+'T12:00:00');current.setDate(1);draw();}));
  const selected=rows.find(r=>buttons.find(b=>b.dataset.date===r.id)?.classList.contains('active'));if(selected)current=new Date(selected.day.slice(0,7)+'-01T12:00:00');draw();
})();
