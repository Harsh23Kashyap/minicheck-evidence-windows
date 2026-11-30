function reveal(target) {
  let node = target?.parentElement;
  while (node) { if (node.tagName === 'DETAILS') node.open = true; node = node.parentElement; }
}
function followHash(focus = false) {
  const id = decodeURIComponent(location.hash.slice(1));
  const target = id && document.getElementById(id);
  if (!target) return;
  reveal(target);
  if (target.tagName === 'DETAILS') target.open = true;
  requestAnimationFrame(() => { target.scrollIntoView({ block:'start', behavior:'auto' }); if (focus) { target.setAttribute('tabindex','-1'); target.focus({ preventScroll:true }); } });
}
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#"]');
  if (!link || link.getAttribute('href') === '#') return;
  const target = document.getElementById(link.hash.slice(1));
  if (!target) return;
  reveal(target); if (target.tagName === 'DETAILS') target.open = true;
  if (link.classList.contains('skip')) requestAnimationFrame(() => { target.setAttribute('tabindex','-1'); target.focus({ preventScroll:true }); });
});
window.addEventListener('hashchange', () => followHash());
followHash();
