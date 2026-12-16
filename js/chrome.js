/* Shared site chrome: top navigation, corner menu and footer (used by every page). */
(function(){
  /* Optional: set a public contact e-mail here and it appears on the Contact page and in the footer. */
  var CONTACT_EMAIL = '';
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
    nl.innerHTML = a(home ? '#cat-all' : 'index.html','Home') + SECS.slice(0,4).map(function(s){ return a(cat(s[0]),s[1]); }).join('');
    nl.setAttribute('aria-label','Primary');
    var here = location.pathname.split('/').pop();
    nl.querySelectorAll('a').forEach(function(l){ if(!home && l.getAttribute('href')===here) l.classList.add('on'); });
  }

  /* ---------- corner menu button + slide-in panel ---------- */
  var slot = document.getElementById('menuSlot');
  if (slot) slot.innerHTML = '<button class="icon-btn menu-btn" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="menuPanel">'+ICON.menu+'<b>Menu</b></button>';
  var ov = document.createElement('div');
  ov.className = 'menu-ov'; ov.id = 'menuOv'; ov.hidden = true;
  ov.innerHTML =
    '<aside class="menu-panel" id="menuPanel" role="dialog" aria-modal="true" aria-label="Site menu">'+
      '<div class="menu-head"><a class="brand" href="'+(home?'#cat-all':'index.html')+'"><span class="logo">S</span><b>Sarkari<em>Success</em></b></a>'+
      '<button class="icon-btn" id="menuClose" aria-label="Close menu">'+ICON.close+'</button></div>'+
      '<p class="credit-note">'+CREDIT+'</p>'+
      '<nav class="menu-sec"><h6>Browse</h6>'+ a(home?'#cat-all':'index.html','Home','m-link')+
        SECS.map(function(s){ return a(cat(s[0]),s[1],'m-link'); }).join('')+
        MORE.map(function(s){ return a(cat(s[0]),s[1],'m-link'); }).join('')+'</nav>'+
      '<nav class="menu-sec"><h6>Information</h6>'+ INFO.map(function(i){ return a(i[0],i[1],'m-link'); }).join('')+'</nav>'+
      '<div class="menu-sec"><h6>Appearance</h6><button class="m-link m-theme" id="menuTheme" type="button">'+ICON.theme+'<span>Switch light / dark theme</span></button></div>'+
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

  /* ---------- footer ---------- */
  var f = document.getElementById('site-footer');
  if (f) {
    var contact = CONTACT_EMAIL ? '<a href="mailto:'+CONTACT_EMAIL+'">'+CONTACT_EMAIL+'</a>' : a(ISSUES,'Report an issue on GitHub').replace('<a ','<a target="_blank" rel="noopener" ');
    f.innerHTML =
      '<div class="wrap foot-grid">'+
        '<div class="foot-brand"><a class="brand" href="'+(home?'#cat-all':'index.html')+'"><span class="logo">S</span><b>Sarkari<em>Success</em></b></a>'+
          '<p>A free, fast and independent place to follow government job notifications, results, admit cards, answer keys and schemes — all in one clean feed.</p>'+
          '<p class="credit-note">'+CREDIT+'</p>'+
          '<p class="small">Last synced: <b id="synced">—</b></p></div>'+
        '<nav><h6>Explore</h6>'+ SECS.slice(0,4).map(function(s){ return a(cat(s[0]),s[1]); }).join('')+'</nav>'+
        '<nav><h6>More</h6>'+ SECS.slice(4).map(function(s){ return a(cat(s[0]),s[1]); }).join('')+ a(cat('archive'),'Archive')+'</nav>'+
        '<nav><h6>Company</h6>'+ a('about.html','About us')+ a('contact.html','Contact')+ a('disclaimer.html','Disclaimer')+'</nav>'+
        '<nav><h6>Legal</h6>'+ a('privacy.html','Privacy Policy')+ a('terms.html','Terms &amp; Conditions')+ '<span class="foot-contact">'+contact+'</span></nav>'+
      '</div>'+
      '<div class="wrap foot-bar"><span>© '+YEAR+' Sarkari Success. All rights reserved.</span>'+
        '<span>Independent website — not affiliated with, endorsed by or connected to any government department, commission or recruiting body.</span></div>';
  }
  window.SS_CONTACT = {email:CONTACT_EMAIL, issues:ISSUES};
})();
