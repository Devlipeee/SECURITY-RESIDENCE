'use strict';
const root=document.getElementById('camera-app');
const video=document.getElementById('video');
const canvas=document.getElementById('canvas');
const start=document.getElementById('start-camera');
const stop=document.getElementById('stop-camera');
const capture=document.getElementById('capture');
const save=document.getElementById('save-face');
const check=document.getElementById('check-access');
const file=document.getElementById('photo-file');
const preview=document.getElementById('preview');
const clear=document.getElementById('clear-photo');
const result=document.getElementById('result');
let stream=null,photo=null,busy=false;
function message(text,kind='error') {result.textContent=text;result.className='notice '+kind;}
function controls(){
 start.disabled=Boolean(stream)||busy;stop.disabled=!stream||busy;
 if(capture)capture.disabled=!stream||busy;
 if(save)save.disabled=!photo||busy;
 if(check)check.disabled=!stream||busy||!document.getElementById('area').value;
 if(clear)clear.disabled=busy;
 if(file)file.disabled=busy;
}
function shutdown(){
 if(stream)stream.getTracks().forEach(track=>track.stop());
 stream=null;video.srcObject=null;
 document.getElementById('camera-state').textContent='Câmera desligada';
 document.getElementById('camera-hint').hidden=false;
 document.getElementById('camera-status').textContent='A câmera está desligada.';
 controls();
}
start.addEventListener('click',async()=>{
 busy=true;controls();
 try{
  if(!navigator.mediaDevices?.getUserMedia)throw new Error('Abra o sistema em http://127.0.0.1:5000 no computador com a webcam.');
  stream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640},height:{ideal:480}},audio:false});
  video.srcObject=stream;await video.play();
  document.getElementById('camera-state').textContent='Câmera ativa';
  document.getElementById('camera-hint').hidden=true;
  document.getElementById('camera-status').textContent='Mantenha um rosto de frente, bem iluminado e próximo da câmera.';
  stream.getVideoTracks().forEach(track=>track.addEventListener('ended',shutdown));
 }catch(error){shutdown();message(error.name==='NotAllowedError'?'Permita o uso da câmera nas configurações do navegador.':error.name==='NotFoundError'?'Nenhuma câmera encontrada. Conecte uma webcam.':'Não foi possível abrir a câmera. Feche outros aplicativos que a utilizem. '+(error.name==='Error'?error.message:''));}
 finally{busy=false;controls();}
});
stop.addEventListener('click',shutdown);
window.addEventListener('pagehide',shutdown);
function toPhoto(source,width,height){
 const scale=Math.min(1,960/Math.max(width,height));
 canvas.width=Math.round(width*scale);canvas.height=Math.round(height*scale);
 if(canvas.width<120||canvas.height<120)throw new Error('Escolha uma foto com pelo menos 120 pixels por dimensão.');
 canvas.getContext('2d').drawImage(source,0,0,canvas.width,canvas.height);
 return canvas.toDataURL('image/jpeg',0.9);
}
function snapshot(){
 if(!stream||!video.videoWidth)throw new Error('Aguarde a câmera exibir a imagem.');
 return toPhoto(video,video.videoWidth,video.videoHeight);
}
function selectPhoto(value){
 photo=value;preview.src=value;preview.hidden=false;
 document.getElementById('preview-empty').hidden=true;controls();
 message('Foto selecionada. Confira a prévia e clique em Validar e salvar foto.','');
}
capture?.addEventListener('click',()=>{try{selectPhoto(snapshot());}catch(error){message(error.message);}});
clear?.addEventListener('click',()=>{
 photo=null;preview.hidden=true;preview.removeAttribute('src');
 document.getElementById('preview-empty').hidden=false;file.value='';controls();
 message('Seleção descartada. O cadastro salvo anteriormente foi preservado.','');
});
file?.addEventListener('change',async()=>{
 const selected=file.files[0];if(!selected)return;
 if(!['image/jpeg','image/png'].includes(selected.type)||selected.size>5*1024*1024){message('Escolha JPG ou PNG de até 5 MB.');file.value='';return;}
 busy=true;controls();const url=URL.createObjectURL(selected);
 try{const image=new Image();image.src=url;await image.decode();selectPhoto(toPhoto(image,image.width,image.height));}
 catch{message('Não foi possível ler esta foto. Escolha outro arquivo.');}
 finally{URL.revokeObjectURL(url);busy=false;controls();}
});
async function post(url,body){
 const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),30000);
 try{
  const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':document.querySelector('meta[name="csrf-token"]').content},body:JSON.stringify(body),signal:controller.signal});
  const text=await response.text();let data;
  try{data=JSON.parse(text);}catch{throw new Error('Resposta inválida do servidor. Confira o diagnóstico e atualize a página.');}
  if(!response.ok)throw new Error(data.error||'Operação não concluída.');
  return data;
 }finally{clearTimeout(timer);}
}
save?.addEventListener('click',async()=>{
 if(!document.getElementById('acknowledged').checked)return message('Confirme que informou à pessoa a finalidade da coleta.');
 busy=true;controls();message('Validando rosto e salvando cadastro…','');
 try{
  const data=await post(`/api/faces/${root.dataset.personId}`,{frame:photo,acknowledged:true});
  photo=null;preview.src=data.photo_url+'?t='+Date.now();message(data.message,'success');
 }catch(error){message(error.name==='AbortError'?'A operação demorou além do esperado. Confira o cadastro antes de tentar novamente.':error.message);}
 finally{busy=false;controls();}
});
check?.addEventListener('click',async()=>{
 busy=true;controls();message('Identificando a pessoa e conferindo a liberação…','');
 try{
  const data=await post('/api/access',{frame:snapshot(),area_id:document.getElementById('area').value});
  message(`${data.message}. ${data.person?data.person+'. ':''}${data.reason}.`,data.allowed?'success':'error');
 }catch(error){message(error.name==='AbortError'?'Resultado não confirmado. Consulte o histórico antes de repetir.':'Acesso não liberado. '+error.message);}
 finally{busy=false;controls();}
});
