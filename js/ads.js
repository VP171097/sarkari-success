/* Analytics, ads and cookie consent. Everything stays OFF until an ID is set in js/config.js. */
(function(){
  var C = window.SS_CONFIG || {}, KEY = 'ss-consent';
  function consent(){ try{ return localStorage.getItem(KEY); }catch(e){ return null; } }
  function setConsent(v){ try{ localStorage.setItem(KEY,v); }catch(e){} }
  function js(src,attrs){ var s=document.createElement('script'); s.async=true; s.src=src; for(var k in (attrs||{})) s.setAttribute(k,attrs[k]); document.head.appendChild(s); return s; }

  /* visitor analytics - only after the visitor accepts */
  function loadAnalytics(){
    if (window.__ssAn) return; window.__ssAn = 1;
    if (C.googleTag) {      // Google tag container (GTM-XXXX) - it carries the Analytics stream, so the plain GA4 snippet is skipped to avoid double counting
      window.dataLayer = window.dataLayer || [];
      window.gtag = function(){ dataLayer.push(arguments); };
      gtag('js', new Date());
      js('https://www.googletagmanager.com/gtm.js?id=' + encodeURIComponent(C.googleTag));
    } else if (C.ga4) {
      window.dataLayer = window.dataLayer || [];
      window.gtag = function(){ dataLayer.push(arguments); };
      js('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(C.ga4));
      gtag('js', new Date()); gtag('config', C.ga4, {anonymize_ip:true});
    }
    if (C.adsConversionId) {   // Google Ads tag (conversion tracking), loads only after the visitor accepts
      window.dataLayer = window.dataLayer || [];
      if (!window.gtag) window.gtag = function(){ dataLayer.push(arguments); };
      js('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(C.adsConversionId));
      if (!C.googleTag) gtag('js', new Date());
      gtag('config', C.adsConversionId);
    }
    if (C.clarity) {
      (function(c,l,a,r,i,t,y){ c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)}; t=l.createElement(r); t.async=1; t.src='https://www.clarity.ms/tag/'+i; y=l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t,y); })(window,document,'clarity','script',C.clarity);
    }
  }
  /* Google Ads "Contact" conversion: counted when someone taps a WhatsApp or e-mail contact link */
  document.addEventListener('click', function(e){
    var a = e.target.closest && e.target.closest('a[href]'); if (!a || !window.__ssAn || !C.adsConversionId || !C.adsContactLabel) return;
    var h = a.getAttribute('href') || '';
    if (/^mailto:|^https?:\/\/(wa\.me|api\.whatsapp\.com)\//i.test(h)) { try{ gtag('event','conversion',{send_to: C.adsConversionId+'/'+C.adsContactLabel}); }catch(x){} }
  }, true);
  window.ssTrack = function(name,params){ try{ if(window.gtag) gtag('event',name,params||{}); }catch(e){} };

  /* ads (Google AdSense): non-personalised unless the visitor accepted */
  function loadAds(){
    if (!C.adsenseClient || window.__ssAds) return; window.__ssAds = 1;
    window.adsbygoogle = window.adsbygoogle || [];
    if (consent() !== 'yes') window.adsbygoogle.requestNonPersonalizedAds = 1;
    js('https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(C.adsenseClient), {crossorigin:'anonymous'});
  }
  /* fills every empty <div class="ad-slot" data-slot="..."> on the page; slots without an ad unit stay hidden */
  window.ssAds = function(root){
    if (!C.adsenseClient) return;
    (root||document).querySelectorAll('.ad-slot:not([data-done])').forEach(function(el){
      var id = (C.adSlots||{})[el.dataset.slot]; if(!id) return;
      el.dataset.done = 1; el.classList.add('on');
      el.innerHTML = '<small>Advertisement</small><ins class="adsbygoogle" style="display:block" data-ad-client="'+C.adsenseClient+'" data-ad-slot="'+id+'" data-ad-format="auto" data-full-width-responsive="true"></ins>';
      try{ (window.adsbygoogle = window.adsbygoogle||[]).push({}); }catch(e){}
    });
  };

  /* cookie banner */
  var tracking = !!(C.googleTag || C.ga4 || C.clarity || C.adsConversionId), any = tracking || !!C.adsenseClient;
  function banner(){
    if (document.getElementById('ckBar')) return;
    var b = document.createElement('div'); b.id='ckBar'; b.className='ck-bar'; b.setAttribute('role','dialog'); b.setAttribute('aria-label','Cookie preferences');
    b.innerHTML = '<p>We use cookies to understand how the site is used and to show ads that keep it free. Choose “Accept” to allow analytics and personalised ads, or “Decline” for essentials and non-personalised ads only. <a href="privacy.html#s4">Learn more about cookies</a></p><div><button type="button" id="ckNo">Decline</button><button type="button" id="ckYes" class="pri">Accept</button></div>';
    document.body.appendChild(b); requestAnimationFrame(function(){ b.classList.add('on'); });
    function done(v){ setConsent(v); b.classList.remove('on'); setTimeout(function(){ b.remove(); },300); if(v==='yes'){ loadAnalytics(); if(window.adsbygoogle) window.adsbygoogle.requestNonPersonalizedAds=0; } }
    document.getElementById('ckYes').onclick = function(){ done('yes'); };
    document.getElementById('ckNo').onclick = function(){ done('no'); };
  }
  window.ssConsent = banner;

  function init(){
    if (!any) return;
    if (consent() === 'yes') loadAnalytics();
    else if (consent() === null && tracking) banner();
    else if (consent() === null && C.adsenseClient) banner();
    /* ads script is heavy: load it after the page has settled or on the first interaction */
    var go=function(){ loadAds(); window.ssAds(); }, once=function(){ ['scroll','pointerdown','keydown'].forEach(function(e){ removeEventListener(e,once); }); go(); };
    ['scroll','pointerdown','keydown'].forEach(function(e){ addEventListener(e,once,{passive:true,once:true}); });
    if (document.readyState==='complete') setTimeout(go,3500); else addEventListener('load',function(){ setTimeout(go,3500); });
    var fc = document.querySelector('.foot-contact');
    if (fc) { var a=document.createElement('a'); a.href='#'; a.textContent='Cookie settings'; a.style.display='block'; a.style.marginTop='6px'; a.onclick=function(e){e.preventDefault();banner()}; fc.parentNode.insertBefore(a,fc); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
