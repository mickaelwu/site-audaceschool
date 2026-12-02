/* Suivi du funnel VSL (vsl.html → iClosed → appel-reserve.html).
   Chaque étape est comptée 1 fois par visiteur, par jour et par source.
   Source : ?src=xxx (gardée 3 semaines), lien partenaire ?a=CODE → « partenaire », sinon « direct ».
   Compteurs lus par le tableau de bord du funnel : f-<etape>-<source> (total) et f-<etape>-<source>-AAAA-MM (mois). */
(function(){
  var W=18144e5,U='https://abacus.jasoncameron.dev/hit/audaceschool/';
  function ls(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}
  function src(){
    var q=new URLSearchParams(location.search);
    var s=(q.get('src')||'').toLowerCase().replace(/[^a-z0-9-]/g,'').slice(0,40);
    if(s)ls('src30',JSON.stringify({c:s,t:Date.now()}));
    var a=(q.get('a')||'').replace(/[^A-Za-z0-9-]/g,'');
    try{var o=JSON.parse(ls('amb30')||'null');if(o&&o.c&&Date.now()-o.t<W)a=a||o.c}catch(e){}
    if(/^setter-/.test(s))return s;
    if(a)return 'partenaire';
    if(s)return s;
    try{var r=JSON.parse(ls('src30')||'null');if(r&&r.c&&Date.now()-r.t<W)return r.c}catch(e){}
    var g=auto(q);if(g){ls('src30',JSON.stringify({c:g,t:Date.now()}));return g}
    return 'direct';
  }
  /* Sans lien tracké : on devine la source (app d'où vient la personne, ou identifiant de clic des pubs) */
  function auto(q){
    var u=navigator.userAgent||'',r=document.referrer||'';
    if(q.get('ttclid'))return 'ads-tiktok';
    if(q.get('gclid')||q.get('gbraid')||q.get('wbraid'))return 'ads-google';
    if(/musical_ly|BytedanceWebview|TikTok/i.test(u)||/tiktok\.com/.test(r))return 'tiktok';
    if(/Instagram/i.test(u)||/instagram\.com/.test(r))return 'insta';
    if(/FBAN|FBAV|FB_IAB/.test(u)||/facebook\.com/.test(r))return 'facebook';
    if(/youtube\.com|youtu\.be/.test(r))return 'youtube';
    if(/snapchat/i.test(u)||/snapchat\.com/.test(r))return 'snapchat';
    if(/linkedin/i.test(u+r))return 'linkedin';
    if(/(^|\.)(x|twitter)\.com|t\.co\//.test(r))return 'x';
    if(/google\./.test(r))return 'google';
    return '';
  }
  var S=src();
  function hit(step){
    try{
      var d=new Date().toISOString().slice(0,10),k='audf-'+step+'-'+S;
      if(ls(k)===d)return;ls(k,d);
      var key='f-'+step+'-'+S;
      fetch(U+key,{keepalive:true}).catch(function(){});
      fetch(U+key+'-'+d.slice(0,7),{keepalive:true}).catch(function(){});
      /* A/B test VSL : même étape, comptée aussi par version (ab-a-… / ab-b-…) */
      var ab=ls('vsl-ab');
      if(ab==='a'||ab==='b'){var ka='ab-'+ab+'-'+step,da='audab-'+step;if(ls(da)!==d+ab){ls(da,d+ab);fetch(U+ka,{keepalive:true}).catch(function(){});fetch(U+ka+'-'+d.slice(0,7),{keepalive:true}).catch(function(){})}}
    }catch(e){}
  }
  window.AUDF={source:S,hit:hit};

  var page=location.pathname.split('/').pop()||'index.html';
  if(page==='vsl.html'){
    hit('visite');
    var v=document.getElementById('vsl');
    if(v){
      var done={},last=null,wt=0;
      try{var o=JSON.parse(ls('audf-wt')||'null');if(o&&Date.now()-o.t<W)wt=o.s||0}catch(e){}
      function save(){ls('audf-wt',JSON.stringify({s:Math.round(wt),t:Date.now()}))}
      var M=[[60,'min1'],[120,'min2'],[300,'min5'],[600,'min10'],[900,'min15'],[1200,'min20']];
      v.addEventListener('play',function(){if(!done.l){done.l=1;hit('lecture')}});
      v.addEventListener('seeking',function(){last=null});
      v.addEventListener('pause',save);
      v.addEventListener('timeupdate',function(){
        var t=v.currentTime,D=v.duration||0;
        if(!v.paused&&last!=null){var d=t-last;if(d>0&&d<2){wt+=d}}
        last=t;
        if(Math.floor(wt)%5===0)save();
        M.forEach(function(m){if(wt>=m[0]&&!done[m[1]]){done[m[1]]=1;hit(m[1])}});
        if(D&&t>=D*.5&&!done.p50){done.p50=1;hit('moitie')}
        if(D&&t>=D*.95&&!done.p100){done.p100=1;hit('fin')}
      });
      window.addEventListener('pagehide',save);
    }
    /* clic dans l'agenda iClosed : la page perd le focus pendant que la souris est sur l'agenda */
    var over=false,ag=document.getElementById('icw');
    if(ag){ag.addEventListener('mouseenter',function(){over=true});ag.addEventListener('mouseleave',function(){over=false});ag.addEventListener('touchstart',function(){hit('agenda')},{passive:true})}
    window.addEventListener('blur',function(){if(over||(document.activeElement&&document.activeElement.tagName==='IFRAME'&&ag&&ag.contains(document.activeElement)))hit('agenda')});
  }
  if(page==='appel-reserve.html'){
    var q=new URLSearchParams(location.search);
    if(q.get('event_start_time')||q.get('invitee_full_name')||q.get('invitee_email')){
      hit('reservation');
      var w=0;try{var o2=JSON.parse(ls('audf-wt')||'null');if(o2)w=o2.s||0}catch(e){}
      var b=w<60?'b0':w<180?'b1':w<300?'b3':w<600?'b5':w<900?'b10':w<1200?'b15':'b20';
      hit('resawt-'+b);
    }
  }
})();
