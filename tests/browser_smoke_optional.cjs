// Ensaio opcional: Node + Playwright; servidor descartável na porta 5001.
const {chromium}=require('playwright');
const path=require('path');
(async()=>{
 const launch={headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--no-zygote','--single-process','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']};
 if(process.env.SR_BROWSER_EXECUTABLE){launch.executablePath=process.env.SR_BROWSER_EXECUTABLE;launch.args.push('--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader');}
 if(!process.env.SR_TEST_VIDEO)throw new Error('Defina SR_TEST_VIDEO com um vídeo Y4M de teste com um rosto.');
 launch.args.push('--use-file-for-fake-video-capture='+path.resolve(process.env.SR_TEST_VIDEO));
 const browser=await chromium.launch(launch);
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const base='http://127.0.0.1:5001';
 async function login(email){await page.goto(base+'/login');await page.getByLabel('E-mail *',{exact:true}).fill(email);await page.getByLabel('Senha *',{exact:true}).fill('TestPassword123!');await page.getByRole('button',{name:'Entrar no meu painel'}).click();await page.waitForURL('**/dashboard');}
 async function logout(){await page.getByRole('button',{name:'Sair',exact:true}).click();}
 await page.goto(base);await page.screenshot({path:'docs/tela-inicial.png',fullPage:true});
 await page.getByLabel('Nome completo *').fill('Morador de demonstração');await page.getByLabel('E-mail *',{exact:true}).fill('morador@test.local');
 await page.getByLabel('Sua casa *').selectOption({label:'Casa 17'});await page.getByLabel('Senha *',{exact:true}).fill('TestPassword123!');await page.getByLabel('Confirmar senha *').fill('TestPassword123!');
 await page.getByLabel('Entendo que os dados').check();await page.getByRole('button',{name:'Criar minha conta'}).click();await page.waitForURL('**/login');
 await page.screenshot({path:'docs/tela-login.png',fullPage:true});
 await login('admin@test.local');await page.getByRole('link',{name:'Solicitações',exact:false}).click();await page.getByRole('button',{name:'Confirmar vínculo e aprovar'}).click();await logout();
 await login('morador@test.local');await page.screenshot({path:'docs/tela-morador.png',fullPage:true});
 if(await page.getByRole('link',{name:'Histórico',exact:false}).count())throw new Error('Histórico exposto ao morador');
 await page.goto(base+'/people/new');await page.getByLabel('Nome completo *').fill('Visitante de demonstração');await page.getByLabel('Perfil *').selectOption('visitante');await page.getByRole('button',{name:'Salvar cadastro'}).click();
 const row=page.getByRole('row').filter({hasText:'Visitante de demonstração'});await row.getByRole('link',{name:'Foto',exact:true}).click();
 const personId=new URL(page.url()).searchParams.get('person_id');
 await page.getByRole('button',{name:'Ativar câmera'}).click();await page.waitForFunction(()=>document.querySelector('video').videoWidth>0);
 await page.getByRole('button',{name:'Capturar foto',exact:true}).click();await page.getByLabel('Informei à pessoa').check();await page.getByRole('button',{name:'Validar e salvar foto'}).click();
 await page.waitForFunction(()=>document.querySelector('#result').textContent.includes('Foto validada e salva'),{timeout:30000});
 await page.screenshot({path:'docs/tela-foto.png',fullPage:true});
 await page.goto(base+'/permissions?person_id='+personId);await page.getByLabel('Portaria',{exact:true}).check();await page.getByLabel('Início *').fill('2026-01-01T00:00');await page.getByLabel('Término *').fill('2027-01-01T00:00');await page.getByRole('button',{name:'Salvar liberação'}).click();
 await page.screenshot({path:'docs/tela-liberacao.png',fullPage:true});
 await page.goto(base+'/account');const form=page.locator('form').filter({has:page.getByRole('button',{name:'Salvar meus dados'})});await form.getByLabel('Nome completo *').fill('Morador atualizado');await form.getByLabel('Telefone').fill('77000000000');await form.getByLabel('Senha atual para confirmar *').fill('TestPassword123!');await form.getByRole('button',{name:'Salvar meus dados'}).click();await page.waitForURL('**/login');
 await login('admin@test.local');await page.goto(base+'/camera');await page.getByRole('button',{name:'Ativar câmera'}).click();await page.waitForFunction(()=>document.querySelector('video').videoWidth>0);
 await page.getByLabel('Área *').selectOption({label:'Portaria'});await page.getByRole('button',{name:'Verificar acesso'}).click();await page.waitForFunction(()=>document.querySelector('#result').textContent.includes('Acesso autorizado'));
 await page.screenshot({path:'docs/tela-portaria.png',fullPage:true});
 await page.getByLabel('Área *').selectOption({label:'Academia'});await page.getByRole('button',{name:'Verificar acesso'}).click();await page.waitForFunction(()=>document.querySelector('#result').textContent.includes('Acesso negado'));
 await page.goto(base+'/history');await page.getByText('Liberação vigente do responsável',{exact:true}).waitFor();await page.screenshot({path:'docs/tela-historico.png',fullPage:true});
 await page.goto(base+'/dashboard');await page.screenshot({path:'docs/tela-admin.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:'docs/tela-mobile.png',fullPage:true});
 if(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth))throw new Error('Overflow horizontal na página móvel');
 await browser.close();
 console.log(JSON.stringify({result:'PASS',browser:'Chromium headless',desktop:'1440x1000',mobile:'390x844',flows:['cadastro público','aprovação inicial','login morador','cadastro visitante pelo morador','captura de UMA foto por câmera simulada','YuNet/SFace reais e armazenamento','liberação por morador','edição dos próprios dados','reconhecimento e acesso autorizado','área não permitida negada','histórico admin','layout mobile'],pageErrors:errors,limitation:'Vídeo de câmera simulado derivado de fotografia pública. Não é validação de webcam física, prova de vida ou precisão.'},null,2));
 if(errors.length)process.exit(1);
})().catch(error=>{console.error(error);process.exit(1)});
