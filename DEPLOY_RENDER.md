# Deploy do VibeTalk Backend no Render

Este guia detalha como fazer o deploy do backend Flask/Socket.IO do VibeTalk no Render.

## Pré-requisitos

1. Conta no [Render](https://render.com)
2. Repositório Git com o código do projeto
3. Arquivo `requirements.txt` atualizado

## Configuração das Variáveis de Ambiente

O backend utiliza as seguintes variáveis de ambiente:

### Variáveis Obrigatórias

- `FLASK_ENV`: `production`
- `FLASK_DEBUG`: `false`
- `HOST`: `0.0.0.0`
- `PORT`: `5000` (ou a porta fornecida pelo Render)
- `CORS_ORIGINS`: `*` (ou domínios específicos)
- `SECRET_KEY`: Chave secreta para Flask (será gerada automaticamente)

### Variáveis Opcionais

- `DATABASE_URL`: URL do banco de dados (padrão: SQLite local)

## Passos para Deploy

### 1. Preparar o Repositório

```bash
# Atualizar requirements.txt
cd vibetalk-server
source venv/bin/activate
pip freeze > requirements.txt

# Fazer commit das mudanças
git add .
git commit -m "Preparar para deploy no Render"
git push origin main
```

### 2. Criar Serviço no Render

1. Acesse [render.com](https://render.com) e faça login
2. Clique em "New +" > "Web Service"
3. Conecte sua conta do GitHub/GitLab/Bitbucket
4. Selecione o repositório do VibeTalk

### 3. Configurar o Serviço

#### Configurações Básicas
- **Name**: `vibetalk-backend`
- **Environment**: `Python 3`
- **Region**: Escolha a região mais próxima
- **Branch**: `main`
- **Root Directory**: `vibetalk-server/` (se o backend estiver em subpasta)

#### Comandos de Build e Start
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `python src/main.py`

#### Configurações Avançadas
- **Plan**: Free (ou pago conforme necessidade)
- **Auto-Deploy**: Habilitado

### 4. Configurar Variáveis de Ambiente

Na seção "Environment Variables", adicione:

```
FLASK_ENV = production
FLASK_DEBUG = false
HOST = 0.0.0.0
PORT = 5000
CORS_ORIGINS = *
SECRET_KEY = [Gerar automaticamente]
```

### 5. Deploy

1. Clique em "Create Web Service"
2. Aguarde o build e deploy completar
3. Anote a URL fornecida pelo Render (ex: `https://vibetalk-backend.onrender.com`)

### 6. Testar o Deploy

Teste os endpoints principais:

```bash
# Health check
curl https://sua-url.onrender.com/

# Socket.IO
curl https://sua-url.onrender.com/socket.io/
```

## Configuração de Domínio Personalizado (Opcional)

1. No dashboard do serviço no Render
2. Vá para "Settings" > "Custom Domains"
3. Adicione seu domínio personalizado
4. Configure os DNS conforme instruções

## Monitoramento e Logs

### Visualizar Logs
1. No dashboard do serviço
2. Clique na aba "Logs"
3. Monitore erros e performance

### Métricas
- CPU e memória disponíveis na aba "Metrics"
- Alertas podem ser configurados

## Configurações de Banco de Dados

### SQLite (Padrão)
- Funciona out-of-the-box
- Dados são perdidos a cada deploy
- Adequado para desenvolvimento/teste

### PostgreSQL (Recomendado para Produção)
1. Crie um banco PostgreSQL no Render
2. Configure a variável `DATABASE_URL`
3. Atualize o código para usar PostgreSQL

## Troubleshooting

### Build Falha
- Verifique se `requirements.txt` está correto
- Confirme se todas as dependências são compatíveis
- Verifique os logs de build

### Aplicação Não Inicia
- Confirme se o comando de start está correto
- Verifique se a porta está configurada corretamente
- Analise os logs de runtime

### Problemas de CORS
- Verifique se `CORS_ORIGINS` está configurado
- Teste com `*` primeiro, depois restrinja conforme necessário

### Socket.IO Não Conecta
- Confirme se o Socket.IO está configurado corretamente
- Verifique se o frontend está usando a URL correta
- Teste a conectividade WebSocket

## Atualizações Automáticas

O Render fará deploy automático a cada push para a branch principal.

## Backup e Recuperação

### Backup de Dados
- Para SQLite: Não há persistência entre deploys
- Para PostgreSQL: Backups automáticos disponíveis

### Rollback
1. No dashboard do serviço
2. Vá para "Deploys"
3. Selecione um deploy anterior e clique em "Redeploy"

## URLs Importantes

- Dashboard do Render: https://dashboard.render.com
- Documentação: https://render.com/docs
- Suporte: https://render.com/support
- Status: https://status.render.com

## Custos

### Plano Free
- 750 horas/mês
- Aplicação hiberna após 15 minutos de inatividade
- Adequado para desenvolvimento/teste

### Planos Pagos
- Sem hibernação
- Mais recursos de CPU/memória
- SSL personalizado
- Suporte prioritário

