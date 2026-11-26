# Security Residence — versão 2

Aplicação web acadêmica de reconhecimento facial e controle de acesso em condomínios. Revisão preparada em 09/10/2026 para Felipe Alves Santos. Abra **LEIA_PRIMEIRO.html** no navegador para ler o guia completo, as mudanças, os módulos e as evidências de teste.

## Você já instalou a primeira versão? Comece aqui

**Não apague nem sobrescreva sua pasta anterior.** Esta revisão usa outro método facial e acrescenta vínculos entre pessoas e responsáveis. A importação preserva contas, hashes de senha e histórico, cria uma cópia de segurança e mantém o original intacto. As fotos do LBPH anterior precisam ser recadastradas no novo método; as amostras antigas permanecem no banco original e no backup, sendo removidas apenas da base de trabalho migrada.

1. Encerre o servidor antigo com **Ctrl+C** no terminal onde ele está rodando.
2. Extraia todo este ZIP para uma **nova pasta**, por exemplo `C:\SecurityResidenceV2`. O ZIP contém os arquivos diretamente na raiz: nessa pasta você deverá ver `app.py`, `setup_windows.bat` e `models`.
3. Abra o PowerShell nessa pasta. Como você já instalou Python 3.12, execute somente:

```powershell
.\setup_windows.bat
```

Espere a instalação e o diagnóstico terminarem. Não pressione Ctrl+C durante a instalação.

4. **Antes de executar a aplicação ou criar outro administrador**, importe o banco antigo:

```powershell
.\importar_dados_windows.bat
```

Quando o programa pedir o caminho anterior, cole **somente o caminho da pasta**, sem `PS`, sem `>` e sem comando `cd`. No caso mostrado nesta conversa:

```text
C:\Users\marli\OneDrive\Área de Trabalho\security-residence-completo\security-residence
```

Você também pode informar o caminho completo de `instance\residence.sqlite3`. O programa não altera a origem. Se já houver banco na pasta da v2, ele cancela em vez de sobrescrever dados. Nesse caso, preserve ambas as pastas e prepare uma pasta nova para importar; não exclua o banco para contornar a proteção sem revisar seu conteúdo.

5. Após a mensagem de importação concluída:

```powershell
.\run_windows.bat
```

6. Abra **http://127.0.0.1:5000** e entre com o administrador que você já criou: seu e-mail e sua senha anteriores. **Não precisa executar `create_admin.bat` após importar.**
7. Se a aparência antiga continuar, use **Ctrl+F5** no navegador e confirme que só o servidor da v2 está rodando.
8. Em **Pessoas**, revise os cadastros antigos de visitantes/prestadores: clique em Editar e selecione o morador responsável. A unidade numérica `17` é associada a `Casa 17` se essa casa existir no catálogo.
9. Use as áreas **Portaria, Academia e Mercado interno**, conforme o perfil. Áreas antigas fora do catálogo, como `test`, permanecem nos registros históricos, mas não são destinos válidos para novas liberações.
10. Recadastre uma foto nítida por pessoa e defina novamente as liberações necessárias pelo painel do morador.

Recomenda-se executar o banco em pasta local fora de sincronização enquanto estiver aberto. O carregamento dos modelos agora usa bytes lidos pelo Python, inclusive em caminhos com acentos; ainda é necessário validar no seu Windows.

## Se for uma instalação nova

Requisito: Python 3.12 de 64 bits com launcher `py`, navegador Chrome/Edge e webcam. Internet somente para instalar dependências; os dois modelos faciais estão incluídos no ZIP.

```powershell
.\setup_windows.bat
.\create_admin.bat
.\run_windows.bat
```

Execute **um comando por vez**. No cadastro administrativo, a senha tem de 10 a 128 caracteres e fica invisível no terminal. Não há credenciais padrão. O cadastro público nunca cria administradores.

## O novo fluxo

1. **Página inicial:** o morador informa nome, e-mail, telefone, casa, senha e confirmação.
2. **Administrador → Solicitações:** confirma o vínculo real com a casa e aprova uma vez. Isso impede que alguém ganhe acesso simplesmente escolhendo qualquer casa na lista.
3. **Morador → Pessoas da casa:** cadastra familiar, visitante ou prestador. Esses cadastros não dependem de aprovação individual do administrador.
4. **Foto:** captura uma única imagem ou escolhe um JPG/PNG; confirma o aviso e clica em **Validar e salvar foto**. O sistema precisa confirmar um único rosto nítido e rejeita semelhança com outro cadastro para revisão de duplicidade.
5. **Liberações:** escolhe a pessoa, marca as áreas permitidas e define início e término em horário da Bahia. Familiares podem ter acesso contínuo até revogação. Visitantes e prestadores exigem período definido.
6. **Administrador → Portaria:** ativa a webcam, escolhe a área e clica em Verificar acesso. Identificação e autorização são etapas diferentes. Cada tentativa válida de portaria é registrada.
7. **Histórico e solicitações:** somente o administrador acessa essas páginas e a exportação do histórico.
8. **Meus dados:** administrador e morador podem atualizar nome, e-mail e telefone ou trocar a senha, confirmando com a senha atual. A alteração encerra a sessão para novo login. Troca de casa é feita pela administração para não permitir mudança de vínculo sem verificação.

Uma pessoa cadastrada como “Morador da casa” na lista familiar não recebe automaticamente uma conta de painel. Se ela precisar gerenciar os próprios convidados, cria sua conta na página inicial e passa pela aprovação de vínculo.

## Catálogo demonstrativo e regras iniciais

**As 50 casas são exemplos, não representam uma lista fornecida por Felipe.** Antes de utilizar em um condomínio, ajuste `condominio.json` com sua lista real.

| Área | Morador | Visitante | Prestador |
|---|---|---|---|
| Portaria | Permitida | Pode receber liberação | Pode receber liberação |
| Academia | Permitida | Não | Não |
| Mercado interno | Permitida | Pode receber liberação | Não |

O administrador modifica os perfis permitidos e ativa/desativa áreas na tela **Condomínio**. Os nomes das casas e áreas não são digitados livremente nessa tela. A lista vem do catálogo. Para modificar a lista real: pare o servidor, faça backup, edite as listas do JSON e reinicie. Códigos de áreas devem ser estáveis; não reutilize um código para outro local. Retirar uma casa/área do catálogo a torna indisponível para novas operações, preservando os dados e o histórico. As alterações de permissão por perfil feitas na interface prevalecem sobre os valores iniciais do JSON já importados.

Se duas contas forem aprovadas na mesma casa, cada morador gerencia **os cadastros que ele criou**. Um morador não edita a conta nem os convidados de outro. O administrador tem visão geral e pode corrigir vínculos.

## Uma foto e reconhecimento real

A v1 usava Haar + LBPH com cinco amostras. A v2 usa **YuNet** para detecção e pontos do rosto, seguido de **SFace** para alinhamento e um vetor de 128 valores. Uma única foto é armazenada como recorte alinhado junto com esse vetor.

A imagem da tentativa nunca precisa ser idêntica à do cadastro. O sistema compara a semelhança dos vetores. O limiar inicial de cosseno é **0,50**, com diferença mínima **0,08** entre os dois melhores candidatos. São parâmetros de implementação, **não uma precisão medida**. O exemplo oficial do OpenCV utiliza outro limiar em seu contexto; não se deve transferir seus resultados de benchmark para este condomínio.

Não usamos a lógica do trecho de exemplo que retorna sempre `Felipe, 0.95`: ela simula um nome quando encontra qualquer rosto. Aqui, detectar um rosto não basta. Desconhecidos, ambiguidades, dados inativos, responsáveis indisponíveis e liberações fora do horário são negados.

O período limita **novas entradas**, não comprova presença, não acompanha a saída e não retira fisicamente ninguém do local. A liberação é visual. Não há prova de vida: uma fotografia/vídeo pode enganar o sistema, como também demonstrado pelo ensaio com vídeo simulado.

## Diagnóstico e solução de problemas

```powershell
.\diagnostico_windows.bat
```

O resultado fica em `instance\relatorio-diagnostico.txt`. Falhas internas da aplicação ficam em `instance\diagnostico.log`, com código para correlacionar à mensagem da tela. Esses arquivos não registram imagens nem senhas. Não é necessário enviar seu banco ou suas fotos para relatar um erro.

| Situação | Como proceder |
|---|---|
| `setup_windows.bat` não encontrado | Use `dir` e entre na pasta que contém `app.py`; execute com `.\` |
| Python 3.12 ausente | Instale Python 3.12 64 bits; no launcher usado anteriormente, `py install 3.12` |
| Modelo ausente/incompleto | Extraia o ZIP inteiro, incluindo `models`; execute diagnóstico |
| Erro do OpenCV ou pacote conflitante | Instale em nova pasta com novo `.venv` e este requirements; não misture distribuições OpenCV |
| Foto sem rosto ou com várias pessoas | Refaça frontal, perto e com boa luz, mostrando somente a pessoa correta |
| Foto escura ou borrada | Aumente iluminação e estabilize a câmera; verifique a prévia |
| Rosto semelhante a outro cadastro | Revise duplicidades; exclua o cadastro facial incorreto, sem diminuir a proteção só para passar |
| Pessoa reconhecida mas negada | Confira responsável ativo, casa, perfil da área e período da liberação |
| Sem cadastro facial após migração | Esperado: recadastre uma foto usando o novo método |
| “Aprovação pendente” | Administrador deve validar a conta em Solicitações |
| Portaria indisponível no morador | Esperado: morador faz liberações; a portaria é operada pelo administrador |
| Limiar inválido ao iniciar | Remova variáveis antigas de LBPH, caso as tenha definido: `Remove-Item Env:SR_FACE_THRESHOLD -ErrorAction SilentlyContinue` e idem para `SR_FACE_MARGIN` |

## Custos, encomendas e demonstração remota

A v2 inclui **Custos e transparência** (somente administrador) e **Encomendas** (administrador registra e dá baixa; cada morador vê apenas as encomendas da própria unidade). Despesas, limites e encomendas começam vazios: nenhum valor fictício é inserido. A atualização do banco é aditiva e preserva os demais cadastros e históricos.

Para testar no próprio computador, continue usando `.\run_windows.bat` e `http://127.0.0.1:5000`. Para uma demonstração remota temporária, execute `.\run_cloudflare_demo.bat` a partir desta pasta. O script confirma que o servidor **v2** está respondendo antes de iniciar o Cloudflare Tunnel. Se o Cloudflare não estiver instalado no caminho padrão, coloque `cloudflared.exe` no `PATH` ou ajuste o caminho no arquivo.

O Quick Tunnel cria um endereço `trycloudflare.com` temporário, que muda quando o túnel é reiniciado. Portanto, o endereço `productive-reef-admit-andale.trycloudflare.com` não é permanente; `Unauthorized: Tunnel not found` normalmente indica que aquele túnel já não existe. O script usa HTTP/2 para evitar depender de QUIC/UDP. Erros de DNS e timeout ainda exigem que a rede permita resolver os domínios Cloudflare e acessar a internet; o script não consegue corrigir bloqueios do provedor/firewall.

**Nunca exponha dados reais, fotos faciais, credenciais ou o banco de produção por um Quick Tunnel.** Use uma base de demonstração com dados fictícios e encerre o túnel com Ctrl+C. Para um endereço permanente ou uso real, é necessário configurar um Named Tunnel, domínio, autenticação e controles de produção; esta aplicação acadêmica continua não sendo certificada para uso operacional. A v2 não cria perfis de Supervisor/Porteiro: a portaria permanece restrita ao administrador.

## Testes executados

- Suíte de backend, autorização, migração e modelos: resultado em `docs/test-results.txt`.
- Uma foto, YuNet e SFace reais, autorização/negação e rejeição de outra fotografia: `docs/face-smoke-results.json`.
- Fluxo completo pelas telas, câmera simulada com imagem, salvamento de uma foto, liberação pelo morador, reconhecimento real e histórico: `docs/browser-results.json`.
- Capturas das telas executadas em `docs/tela-*.png`, com dados fictícios de teste, não incluídos no banco entregue.

**Windows 11 e webcam física ainda precisam ser verificados no seu computador.** Os ensaios desta entrega foram executados em Linux. As evidências não demonstram precisão de reconhecimento, desempenho em escala ou proteção contra fraude.

Para repetir a suíte principal:

```powershell
.\test_windows.bat
```

## Backup, privacidade e autoria

Com o servidor encerrado, copie a pasta `instance` inteira para local protegido. Ela contém banco, hashes de senha, biometria, logs e backups. Não publique essa pasta nem a envie como anexo do TCC. O ZIP entregue não contém seu banco, suas credenciais nem biometria de usuários. Os modelos genéricos são incluídos com licenças e hashes.

O cadastro facial ativo mantém um recorte e um vetor por pessoa. Ao substituir, a linha anterior é atualizada; ao excluir, ambos são removidos logicamente do banco ativo. Backups e resíduos físicos do SQLite não são apagados por essa operação. Não há criptografia do banco, política automática de retenção nem declaração de conformidade integral com LGPD.

A aplicação foi elaborada especificamente para o Security Residence com assistência de IA. Os modelos, frameworks e bibliotecas são de terceiros, identificados em `docs/GUIA_TECNICO.md` e `models/`. Não afirmar autoria exclusivamente humana nem autoria dos algoritmos/modelos pré-treinados.
