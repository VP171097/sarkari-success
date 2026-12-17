/* Shared site chrome: top navigation, corner menu and footer (used by every page). */
(function(){
  /* Optional: set a public contact e-mail here and it appears on the Contact page and in the footer. */
  var CONTACT_EMAIL = 'contact@rozgaarkhabar.in';
  /* Social profiles: paste a page URL and its coloured icon appears in the footer and on the Contact page. Empty = hidden. */
  var SOCIAL = {
    linkedin: 'https://www.linkedin.com/company/rozgaar-khabar',
    facebook: 'https://www.facebook.com/',   /* TODO: replace with the Rozgaar Khabar page URL */
    instagram: 'https://www.instagram.com/'  /* TODO: replace with the Rozgaar Khabar profile URL */
  };
  var ADDRESS = 'Noida, Uttar Pradesh, India';
  var ISSUES = 'https://github.com/VP171097/sarkari-success/issues';
  var home = document.body.dataset.page === 'home';
  var YEAR = new Date().getFullYear();
  var SECS = [['jobs','Latest Jobs'],['results','Results'],['admit','Admit Cards'],['answer','Answer Keys'],['admission','Admissions'],['syllabus','Syllabus'],['yojna','Sarkari Yojana'],['upcoming','Upcoming']];
  var MORE = [['archive','Archive'],['saved','Saved']];
  var INFO = [['about.html','About us'],['contact.html','Contact'],['disclaimer.html','Disclaimer'],['privacy.html','Privacy Policy'],['terms.html','Terms & Conditions']];
  var CREDIT = 'Inspired by <b>rojgarresult.com</b> (formerly known as sarkariresult.com)';
  var ICON = {
    menu:'<svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
    close:'<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg>',
    theme:'<svg viewBox="0 0 24 24"><path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/></svg>'
  };
  function cat(k){ return (home ? '' : 'index.html') + '#cat-' + k; }
  function a(h,t,c){ return '<a href="'+h+'"'+(c?' class="'+c+'"':'')+'>'+t+'</a>'; }

  /* ---------- inline top nav (desktop) ---------- */
  var nl = document.getElementById('navLinks');
  if (nl) {
    nl.innerHTML = a(home ? '#cat-all' : 'index.html','Home') + SECS.slice(0,4).map(function(s){ return a(cat(s[0]),s[1]); }).join('') + a('blog/','Blog');
    nl.setAttribute('aria-label','Primary');
    var here = location.pathname.split('/').pop();
    nl.querySelectorAll('a').forEach(function(l){ if(!home && (l.getAttribute('href')===here || (l.getAttribute('href')==='blog/' && /\/blog\//.test(location.pathname)))) l.classList.add('on'); });
  }

  /* ---------- corner menu button + slide-in panel ---------- */
  var slot = document.getElementById('menuSlot');
  if (slot) slot.innerHTML = '<button class="icon-btn menu-btn" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="menuPanel">'+ICON.menu+'<b>Menu</b></button>';
  var ov = document.createElement('div');
  ov.className = 'menu-ov'; ov.id = 'menuOv'; ov.hidden = true;
  ov.innerHTML =
    '<aside class="menu-panel" id="menuPanel" role="dialog" aria-modal="true" aria-label="Site menu">'+
      '<div class="menu-head"><a class="brand" href="'+(home?'#cat-all':'index.html')+'"><span class="logo">R</span><b>Rozgaar<em>Khabar</em></b></a>'+
      '<button class="icon-btn" id="menuClose" aria-label="Close menu">'+ICON.close+'</button></div>'+
      '<p class="credit-note">'+CREDIT+'</p>'+
      '<nav class="menu-sec"><div class="fh">Browse</div>'+ a(home?'#cat-all':'index.html','Home','m-link')+ a('blog/','Blog','m-link')+
        SECS.map(function(s){ return a(cat(s[0]),s[1],'m-link'); }).join('')+
        MORE.map(function(s){ return a(cat(s[0]),s[1],'m-link'); }).join('')+'</nav>'+
      '<nav class="menu-sec"><div class="fh">Information</div>'+ INFO.map(function(i){ return a(i[0],i[1],'m-link'); }).join('')+'</nav>'+
      '<div class="menu-sec"><div class="fh">Appearance</div><button class="m-link m-theme" id="menuTheme" type="button">'+ICON.theme+'<span>Switch light / dark theme</span></button></div>'+
    '</aside>';
  document.body.appendChild(ov);
  var btn = document.getElementById('menuBtn'), lastFocus;
  function openMenu(){ lastFocus=document.activeElement; ov.hidden=false; requestAnimationFrame(function(){ ov.classList.add('open'); }); document.body.classList.add('menu-open'); if(btn) btn.setAttribute('aria-expanded','true'); document.getElementById('menuClose').focus(); }
  function closeMenu(){ ov.classList.remove('open'); document.body.classList.remove('menu-open'); if(btn) btn.setAttribute('aria-expanded','false'); setTimeout(function(){ ov.hidden=true; },220); if(lastFocus&&lastFocus.focus) lastFocus.focus(); }
  if (btn) btn.onclick = openMenu;
  document.getElementById('menuClose').onclick = closeMenu;
  ov.addEventListener('click', function(e){ if(e.target===ov || e.target.closest('a.m-link')) closeMenu(); });
  document.addEventListener('keydown', function(e){ if(e.key==='Escape' && !ov.hidden) closeMenu(); });
  document.getElementById('menuTheme').onclick = function(){ var t=document.documentElement.dataset.theme==='dark'?'light':'dark'; document.documentElement.dataset.theme=t; try{localStorage.setItem('ss-theme',t)}catch(e){} };
  var tb = document.getElementById('themeBtn');
  if (tb && !home) tb.onclick = document.getElementById('menuTheme').onclick;

  var SOCIAL_ICON = {
    linkedin: ['LinkedIn','<svg viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="sgL" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#38bdf8"/><stop offset="1" stop-color="#6366f1"/></linearGradient></defs><rect width="24" height="24" rx="7" fill="url(#sgL)"/><g class="gl" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="7" cy="12" r="1.9" fill="#fff" stroke="none"/><circle cx="17" cy="7" r="1.9" fill="#fff" stroke="none"/><circle cx="17" cy="17" r="1.9" fill="#fff" stroke="none"/><path d="M8.7 11.2l6.6-3.4M8.7 12.8l6.6 3.4"/></g></svg>'],
    facebook: ['Facebook','<svg viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="sgF" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#60a5fa"/><stop offset="1" stop-color="#c084fc"/></linearGradient></defs><rect width="24" height="24" rx="7" fill="url(#sgF)"/><g class="gl" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 7.5a2.5 2.5 0 0 1 2.5-2.5h8a2.5 2.5 0 0 1 2.5 2.5v6a2.5 2.5 0 0 1-2.5 2.5h-4.2L8 19.5V16a2.5 2.5 0 0 1-2.5-2.5z"/><path d="M9.3 11.6c.8 1 1.9 1.4 2.7 1.4s1.9-.4 2.7-1.4"/></g></svg>'],
    instagram: ['Instagram','<svg viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="sgI" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fbbf24"/><stop offset="1" stop-color="#ec4899"/></linearGradient></defs><rect width="24" height="24" rx="7" fill="url(#sgI)"/><g class="gl" fill="none" stroke="#fff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 9.5A2.5 2.5 0 0 1 7.5 7h1l1-1.5h5l1 1.5h1A2.5 2.5 0 0 1 19 9.5v6a2.5 2.5 0 0 1-2.5 2.5h-9A2.5 2.5 0 0 1 5 15.5z"/><circle cx="12" cy="12.5" r="2.6"/></g></svg>']
  };
  function socialHTML(){
    var h='';
    Object.keys(SOCIAL).forEach(function(k){
      if(!SOCIAL[k]) return;
      var i=SOCIAL_ICON[k];
      h+='<a class="soc soc-'+k+'" href="'+SOCIAL[k]+'" target="_blank" rel="noopener me" aria-label="Rozgaar Khabar on '+i[0]+'" title="'+i[0]+'">'+i[1]+'</a>';
    });
    return h ? '<div class="soc-row">'+h+'</div>' : '';
  }
  var MAIL_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zm0 1.5V8l8 5 8-5v-.5M4 17l5.5-5.5M20 17l-5.5-5.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  /* ---------- footer ---------- */
  var f = document.getElementById('site-footer');
  if (f) {
    var contact = a(ISSUES,'Report an issue on GitHub').replace('<a ','<a target="_blank" rel="noopener" ');
    var mail = CONTACT_EMAIL ? '<a class="foot-mail" href="mailto:'+CONTACT_EMAIL+'"><span class="fm-ic">'+MAIL_ICON+'</span><span class="fm-tx"><small>Write to us</small><b>'+CONTACT_EMAIL+'</b></span></a>' : '';
    f.innerHTML =
      '<div class="wrap foot-grid">'+
        '<div class="foot-brand"><a class="brand" href="'+(home?'#cat-all':'index.html')+'"><span class="logo">R</span><b>Rozgaar<em>Khabar</em></b></a>'+
          '<p>A free, fast and independent place to follow government job notifications, results, admit cards, answer keys and schemes — all in one clean feed.</p>'+
          (home?'<p class="small">Last synced: <b id="synced">—</b></p>':'')+socialHTML()+'<p class="foot-addr">'+ADDRESS+'</p>'+'</div>'+
        '<nav><div class="fh">Explore</div>'+ a(home?'#cat-all':'index.html','Home')+ SECS.slice(0,4).map(function(s){ return a(cat(s[0]),s[1]); }).join('')+'</nav>'+
        '<nav><div class="fh">More</div>'+ SECS.slice(4).map(function(s){ return a(cat(s[0]),s[1]); }).join('')+ a(cat('archive'),'Archive')+ a('browse/','Browse all')+ a('blog/','Blog')+'</nav>'+
        '<nav><div class="fh">Company</div>'+ a('about.html','About us')+ a('contact.html','Contact')+ a('disclaimer.html','Disclaimer')+'</nav>'+
        '<nav><div class="fh">Legal</div>'+ a('privacy.html','Privacy Policy')+ a('terms.html','Terms &amp; Conditions')+ '<span class="foot-contact">'+contact+'</span>'+mail+'</nav>'+
      '</div>'+
      '<div class="wrap foot-bar"><span>© '+YEAR+' Rozgaar Khabar. All rights reserved.</span>'+
        '<span>Independent website — not affiliated with, endorsed by or connected to any government department, commission or recruiting body.</span></div>';
  }
  /* ---------- floating WhatsApp contact button ---------- */
  var wa = document.createElement('a');
  wa.className = 'wa-fab'; wa.href = 'https://wa.me/919990091677?text=Hi%2C%20I%27m%20contacting%20you%20from%20the%20Rozgaar%20Khabar%20website.'; wa.target = '_blank'; wa.rel = 'noopener';
  wa.setAttribute('aria-label','Chat with us on WhatsApp'); wa.title = 'Chat with us on WhatsApp';
  wa.innerHTML = '<svg viewBox="0 0 32 32" aria-hidden="true"><path fill="#fff" stroke="none" d="M16.01 3C8.83 3 3 8.83 3 16c0 2.29.6 4.52 1.73 6.49L3 29l6.68-1.75A12.97 12.97 0 0 0 16.01 29C23.17 29 29 23.17 29 16S23.17 3 16.01 3zm0 23.7c-1.96 0-3.88-.53-5.55-1.52l-.4-.24-3.96 1.04 1.06-3.86-.26-.4A10.67 10.67 0 0 1 5.3 16c0-5.89 4.8-10.7 10.7-10.7 5.9 0 10.7 4.8 10.7 10.7 0 5.9-4.8 10.7-10.69 10.7zm5.87-8c-.32-.16-1.9-.94-2.2-1.05-.3-.1-.51-.16-.73.16-.21.32-.83 1.05-1.02 1.26-.19.22-.37.24-.7.08-.32-.16-1.36-.5-2.59-1.6-.96-.85-1.6-1.9-1.79-2.22-.19-.32-.02-.5.14-.66.14-.14.32-.37.48-.56.16-.19.21-.32.32-.54.1-.21.05-.4-.03-.56-.08-.16-.73-1.76-1-2.4-.26-.63-.53-.54-.73-.55h-.62c-.21 0-.56.08-.85.4-.3.32-1.12 1.1-1.12 2.68 0 1.58 1.15 3.1 1.31 3.32.16.21 2.27 3.46 5.5 4.85.77.33 1.37.53 1.84.68.77.24 1.47.21 2.02.13.62-.09 1.9-.78 2.17-1.53.27-.75.27-1.4.19-1.53-.08-.14-.3-.22-.62-.38z"/></svg><span>Chat with us</span>';
  document.body.appendChild(wa);
  /* hide while scrolling, show again once scrolling stops */
  var waT;
  addEventListener('scroll', function(){
    wa.classList.add('wa-hide');
    clearTimeout(waT); waT = setTimeout(function(){ wa.classList.remove('wa-hide'); }, 600);
  }, {passive:true});
  window.SS_CONTACT = {email:CONTACT_EMAIL, issues:ISSUES, address:ADDRESS, social:socialHTML(), mailIcon:MAIL_ICON};
})();
