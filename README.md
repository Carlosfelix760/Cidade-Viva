# Cidade Viva
Protótipo PWA com Flask e SQLite. Python 3.10+.

## Windows / VS Code
Abra esta pasta, abra o terminal e execute:

    py -m pip install -r requirements.txt
    py app.py

Abra http://127.0.0.1:8000. O banco data/cidade.db é criado automaticamente. Não envie a pasta data ao GitHub.

## GitHub e hospedagem
Envie os arquivos e a pasta static à raiz do repositório, incluindo .gitignore. GitHub Pages não executa Python. Use hospedagem Python com HTTPS e disco persistente. Build: pip install -r requirements.txt. Start Linux: gunicorn --bind 0.0.0.0:$PORT app:app. Configure DATA_DIR para o disco persistente, HTTPS_ONLY=1 e SECRET_KEY aleatória e privada. Use apenas uma instância com SQLite. Sem disco persistente os registros podem desaparecer.

## Celular
Abra o endereço HTTPS da hospedagem. No Chrome, menu > Instalar aplicativo / Adicionar à tela inicial; no iPhone, Safari > Compartilhar > Adicionar à Tela de Início. Autorize GPS e câmera. HTTP na rede local pode mostrar o site, mas não garante GPS ou PWA. Envio exige internet. Google Tradutor depende do serviço externo e pode não carregar.

## Limites
Protótipo, não integrado à prefeitura. Telefones fornecidos pelo solicitante; confirme o número municipal antes de publicar. CPF tem apenas validação de tamanho e guarda últimos quatro dígitos. Senhas com hash. Antes de uso público real, implementar política de privacidade/LGPD, consentimento adequado, exclusão de dados, verificação de e-mail, limitação de tentativas, backups, fluxo administrativo e revisão de segurança. Não use dados reais em testes. Imagens fornecidas pelo usuário; verificar direitos de publicação. O tradutor externo pode processar conteúdo da página; não usar dados pessoais reais neste protótipo.

## Versão 2 — central
Configure ADMIN_PASSWORD no Render (senha privada, pelo menos 12 caracteres), mantendo SECRET_KEY. Abra /central no computador, entre e clique Ativar e testar som. Atualização a cada 4 segundos enquanto a página estiver ativa. Use outro navegador ou celular para o cidadão. O painel não envia chamadas aos órgãos oficiais. Para teste local PowerShell: $env:ADMIN_PASSWORD='uma-senha-de-teste-longa'; py app.py. O banco existente recebe uma coluna status automaticamente. Faça backup antes de atualizar. No Render gratuito, o banco e fotos podem desaparecer; para uso permanente, configure disco persistente em serviço compatível e DATA_DIR apontando para ele. Não publique dados reais sem revisão de segurança e privacidade. O CPF continua guardando apenas os últimos quatro dígitos. A imagem da Defesa Civil fornecida tem resolução baixa; não foi inventado detalhe adicional.

## Versão 4.0
Na central /central, entre com ADMIN_PASSWORD e clique em Relatório de usuários. Pesquisa por nome/e-mail, totais e impressão em PDF. CPF e senha não aparecem no relatório. Tema claro/escuro disponível nas duas telas. Render gratuito não garante persistência do SQLite após reinício; use armazenamento persistente e backup antes de atualizar.
