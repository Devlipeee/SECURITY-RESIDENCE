'use strict';
document.querySelectorAll('form[data-confirm]').forEach(form => form.addEventListener('submit',event => {
  if (!window.confirm(form.dataset.confirm)) event.preventDefault();
}));
const noExpiry=document.getElementById('no-expiry');
function adjustDates(){
  document.querySelectorAll('input[type="datetime-local"]').forEach(input=>{
    input.disabled=Boolean(noExpiry?.checked);
    input.required=!noExpiry?.checked;
  });
}
if(document.querySelector('input[type="datetime-local"]'))adjustDates();
noExpiry?.addEventListener('change',adjustDates);
