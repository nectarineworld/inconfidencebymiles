/**
 * MILES · Form intercepteur — envoie une copie de chaque réservation dans Supabase
 * en plus de Netlify Forms (fallback garanti).
 *
 * S'accroche aux formulaires:
 * - contact-es, contact-en, contact-fr, contact-ca
 *
 * Ne bloque JAMAIS l'envoi Netlify — le user ne s'aperçoit pas d'un éventuel échec Supabase.
 */
(function(){
  'use strict';

  var SUPABASE_URL = 'https://fmikzxqquazduyhyvxfz.supabase.co';
  var SUPABASE_KEY = 'sb_publishable_xjRTJL038pSL__ZrH70Otg_PXOd_oZS';

  var FORM_NAMES = ['contact-es', 'contact-en', 'contact-fr', 'contact-ca'];

  function getLang(formName) {
    return formName.split('-')[1] || 'es';
  }

  function extractUtm() {
    try {
      var p = new URLSearchParams(window.location.search);
      var s = JSON.parse(sessionStorage.getItem('miles_src') || '{}');
      var click = s.gclid ? 'gclid: ' + s.gclid : (s.gbraid ? 'gbraid: ' + s.gbraid : (s.wbraid ? 'wbraid: ' + s.wbraid : ''));
      return {
        utm_source: p.get('utm_source') || s.utm_source || (click ? 'google' : (s.ref || null)),
        utm_medium: p.get('utm_medium') || s.utm_medium || (click ? 'cpc' : (s.ref ? 'referral' : null)),
        utm_campaign: p.get('utm_campaign') || s.utm_campaign || null,
        click: click
      };
    } catch(e) { return {}; }
  }

  function edadMedia(fd) {
    var v = (fd.get('edad_media') || '').toString(); if (v !== 'manual') return v || null;
    var a = parseInt(fd.get('edad_min'), 10), b = parseInt(fd.get('edad_max'), 10);
    return (a >= 18 && b <= 99 && a <= b) ? a + '-' + b : null;
  }

  function pushToSupabase(form) {
    var fd = new FormData(form);
    var edad = edadMedia(fd);
    var utm = extractUtm();
    var idioma = getLang(form.getAttribute('name') || 'contact-es');
    var solRef = 'W-' + ((window.crypto && crypto.randomUUID) ? crypto.randomUUID() : (Date.now().toString(36) + Math.random().toString(36).slice(2))).replace(/-/g,'').slice(0,8).toUpperCase();

    // Détection honeypot
    var honeypot = fd.get('bot-field');
    var honeypotTriggered = !!(honeypot && String(honeypot).length > 0);

    var payload = {
      nombre: (fd.get('nombre') || fd.get('name') || '').toString().trim().substring(0, 200),
      email: (fd.get('email') || '').toString().trim().substring(0, 200),
      telefono: (fd.get('telefono') || fd.get('phone') || fd.get('tel') || '').toString().trim().substring(0, 50) || null,
      idioma: idioma,
      tipo: ({ reserva:'mesa', evento:'grupo', 'in-confidence':'privatizacion_ic', corporativo:'grupo', otro:'mesa' })[(fd.get('type') || '').toString()] || 'mesa',
      fecha: fd.get('fecha') || fd.get('date') || null,
      hora: fd.get('hora') || fd.get('time') || null,
      num_personas: parseInt(fd.get('personas') || fd.get('people') || fd.get('guests') || fd.get('num_personas') || '0') || null,
      ocasion: ((fd.get('type') || '').toString() === 'corporativo' ? 'empresa' : null),
      mensaje: (fd.get('mensaje') || fd.get('message') || fd.get('comentarios') || '').toString().substring(0, 5000) || null,
      privacy_consent: !!fd.get('privacy_consent'),
      marketing_consent: !!fd.get('marketing_consent'),
      status: 'nueva',
      admin_notes: 'Formulario de contacto (home ' + idioma.toUpperCase() + ') · Ref web: ' + solRef + ' · tipo: ' + (fd.get('type') || '-') + (edad ? ' · Edad media: ' + edad : '') + (utm.click ? ' · ' + utm.click : ''),
      user_agent: navigator.userAgent.substring(0, 500),
      utm_source: utm.utm_source,
      utm_medium: utm.utm_medium,
      utm_campaign: utm.utm_campaign,
      honeypot_triggered: honeypotTriggered,
      como_conociste: (fd.get('como_conociste') || '').toString() || null,
      como_conociste_otro: ((fd.get('como_conociste') || '') === 'otro' && (fd.get('como_conociste_otro') || '').toString().trim()) ? (fd.get('como_conociste_otro') || '').toString().trim().substring(0, 120) : null
    };

    // Grupo : 10–30 max côté serveur → au-delà, on classe en privatisation totale
    if (payload.tipo === 'grupo' && payload.num_personas > 30) payload.tipo = 'privatizacion_total';
    if (!payload.nombre || !payload.email || !payload.fecha || !payload.num_personas || !payload.privacy_consent || !payload.como_conociste || !edad || !payload.telefono || payload.telefono.replace(/\D/g, '').length < 8) {
      return Promise.resolve({ ok: false, error: 'missing' });
    }

    return fetch(SUPABASE_URL + '/rest/v1/reservations', {
      method: 'POST',
      headers: {
        'apikey': SUPABASE_KEY,
        'Authorization': 'Bearer ' + SUPABASE_KEY,
        'Content-Type': 'application/json',
        'Prefer': 'return=minimal'
      },
      body: JSON.stringify(payload)
    }).then(function(r){
      if (r.ok) return { ok: true, ref: solRef, resumen: { type: (fd.get('type') || '').toString(), date: payload.fecha || '', time: payload.hora || '', pers: payload.num_personas || '', nombre: payload.nombre, ref: solRef, lang: idioma } };
      return r.text().then(function(t){ return { ok: false, error: /fecha_bloqueada|sala_ocupada/.test(t) ? 'blocked' : /fecha_pasada/.test(t) ? 'past' : 'server' }; });
    }).catch(function(){ return { ok: false, error: 'network' }; });
  }
  window.milesPushContact = pushToSupabase;

  function attachForm(form) {
    if (form.dataset.milesFormAttached) return;
    form.dataset.milesFormAttached = 'true';

    // Date et nombre de personnes obligatoires (colonnes NOT NULL en base)
    var d = form.querySelector('[name="date"]'); if (d) { d.required = true; d.min = new Date().toISOString().slice(0,10); }
    var g = form.querySelector('[name="guests"]'); if (g) g.required = true;
  }

  function init() {
    FORM_NAMES.forEach(function(name){
      var form = document.querySelector('form[name="' + name + '"]');
      if (form) attachForm(form);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

document.addEventListener('change', function (e) {
  if (e.target && e.target.id === 'edad') { var r = document.getElementById('edad-rango'); if (r) r.style.display = e.target.value === 'manual' ? 'flex' : 'none'; }
  if (e.target && e.target.id === 'como') { var o = document.getElementById('como-otro'); if (o) o.style.display = e.target.value === 'otro' ? '' : 'none'; }
});
