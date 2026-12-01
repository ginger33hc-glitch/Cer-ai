/* Authenticated PDF preparation; keep the assessment page and inputs intact. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const tr = (en, turkish) => document.documentElement.lang === 'tr' ? turkish : en;
  const buttons = ['openPDF', 'downloadPDF', 'print', 'sharePDF'];
  let key = '', archive = null, generation = 0, request = null, url = null, file = null;
  function status(en, turkish) { $('pdfStatus').textContent = tr(en, turkish); }
  function release() {
    request?.abort(); request = null;
    if (url) URL.revokeObjectURL(url);
    url = null; file = null;
    buttons.forEach(id => { $(id).disabled = true; });
  }
  async function prepare(value, token) {
    request = new AbortController();
    $('retryPDF').hidden = true;
    status('Preparing PDF…', 'PDF hazırlanıyor…');
    try {
      const response = await fetch(`/archive/cases/${encodeURIComponent(value.case_id)}/revisions/${encodeURIComponent(value.revision_id)}/report/pdf?locale=${document.documentElement.lang}`, {credentials:'same-origin', signal:request.signal, redirect:'error', cache:'no-store'});
      if (response.status === 401) throw new Error(tr('Your session expired. Sign in in a separate tab, then retry here. Your results remain on this page.', 'Oturumunuz sona erdi. Ayrı bir sekmede giriş yapıp burada yeniden deneyin. Sonuçlarınız bu sayfada korunur.'));
      if (!response.ok || !(response.headers.get('content-type') || '').includes('application/pdf')) throw new Error(tr('PDF could not be prepared. Please retry.', 'PDF hazırlanamadı. Lütfen yeniden deneyin.'));
      const blob = await response.blob();
      if (token !== generation) return;
      url = URL.createObjectURL(blob);
      file = new File([blob], 'CER-AI_Keratoconus_Screening.pdf', {type:'application/pdf'});
      buttons.forEach(id => { $(id).disabled = false; });
      status('PDF ready and archived.', 'PDF hazır ve arşivlendi.');
    } catch (error) {
      if (token !== generation || error.name === 'AbortError') return;
      $('pdfStatus').textContent = error.message;
      $('retryPDF').hidden = false;
    }
  }
  function setCase(value) {
    const next = value ? JSON.stringify([value.case_id, value.revision_id, document.documentElement.lang]) : '';
    if (next === key) return;
    key = next; archive = value; generation++; release();
    $('pdfReport').hidden = !value;
    if (value) void prepare(value, generation);
  }
  function download() {
    if (!url) return;
    const link = document.createElement('a'); link.href = url; link.download = file.name;
    document.body.append(link); link.click(); link.remove();
  }
  function open(print = false) {
    if (!url) return;
    const viewer = window.open(url, '_blank');
    if (!viewer) { status('Allow pop-ups or download the PDF.', 'Açılır pencerelere izin verin veya PDF’yi indirin.'); return; }
    viewer.opener = null;
    if (print) {
      viewer.addEventListener('load', () => { try { viewer.focus(); viewer.print(); } catch (_) {} }, {once:true});
      status('Use the PDF viewer’s Print command if needed.', 'Gerekirse PDF görüntüleyicisinin Yazdır komutunu kullanın.');
    }
  }
  $('openPDF').onclick = () => open();
  $('print').onclick = () => open(true);
  $('downloadPDF').onclick = download;
  $('sharePDF').onclick = async () => {
    if (!file) return;
    if (!navigator.share || !navigator.canShare?.({files:[file]})) { download(); return; }
    try { await navigator.share({files:[file], title:'CER-AI'}); }
    catch (error) { if (error.name !== 'AbortError') status('Sharing failed. Download the PDF to share it.', 'Paylaşım tamamlanamadı. Paylaşmak için PDF’yi indirin.'); }
  };
  $('retryPDF').onclick = () => { const value = archive; key = ''; setCase(value); };
  window.addEventListener('pagehide', () => { generation++; release(); key = ''; });
  window.addEventListener('pageshow', event => { if (event.persisted && archive) setCase(archive); });
  window.CERAI_KC_REPORT = {setCase};
})();
