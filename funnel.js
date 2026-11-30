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
    if(a)return 'partenaire';
    if(s)return s;
    try{var r=JSON.parse(ls('src30')||'null');if(r&&r.c&&Date.now()-r.t<W)return r.c}catch(e){}
    return 'direct';
  }
  var S=src();
  function hit(step){
    try{
      var d=new Date().toISOString().slice(0,10),k='audf-'+step+'-'+S;
      if(ls(k)===d)return;ls(k,d);
      var key='f-'+step+'-'+S;
      fetch(U+key,{keepalive:true}).catch(function(){});
      fetch(U+key+'-'+d.slice(0,7),{keepalive:true}).catch(function(){});
    }catch(e){}
  }
  window.AUDF={source:S,hit:hit};

  var page=location.pathname.split('/').pop()||'index.html';
  if(page==='vsl.html'){
    hit('visite');
    var v=document.getElementById('vsl');
    if(v){
      var done={};
      v.addEventListener('play',function(){if(!done.l){done.l=1;hit('lecture')}});
      v.addEventListener('timeupdate',function(){
        var t=v.currentTime,D=v.duration||0;
        if(t>=60&&!done.m1){done.m1=1;hit('min1')}
        if(t>=300&&!done.m5){done.m5=1;hit('min5')}
        if(D&&t>=D*.5&&!done.p50){done.p50=1;hit('moitie')}
        if(D&&t>=D*.95&&!done.p100){done.p100=1;hit('fin')}
      });
    }
    /* clic dans l'agenda iClosed : la page perd le focus pendant que la souris est sur l'agenda */
    var over=false,ag=document.getElementById('icw');
    if(ag){ag.addEventListener('mouseenter',function(){over=true});ag.addEventListener('mouseleave',function(){over=false});ag.addEventListener('touchstart',function(){hit('agenda')},{passive:true})}
    window.addEventListener('blur',function(){if(over||(document.activeElement&&document.activeElement.tagName==='IFRAME'&&ag&&ag.contains(document.activeElement)))hit('agenda')});
  }
  if(page==='appel-reserve.html'){
    var q=new URLSearchParams(location.search);
    if(q.get('event_start_time')||q.get('invitee_full_name')||q.get('invitee_email'))hit('reservation');
  }
})();
