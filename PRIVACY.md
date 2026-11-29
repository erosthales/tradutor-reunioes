# Política de privacidade — Ponte

*Última atualização: 29/11/2026*

O Ponte é um app para Windows que traduz reuniões e vídeos. Esta política explica quais dados ele usa, para onde vão e como apagar.

## Resumo

- O Ponte **não tem servidor próprio**, não cria contas e não coleta estatísticas de uso.
- Para transcrever e traduzir, trechos de áudio e texto são enviados ao **provedor de IA que você configurou** (padrão: Groq), usando **a sua própria chave**.
- A voz da interpretação é gerada pelo serviço de leitura em voz alta da **Microsoft (Edge)**, que recebe o texto já traduzido.
- As transcrições e as notas ficam **somente no seu computador**.

## Dados tratados

| Dado | Para que serve | Para onde vai | Onde fica guardado |
|---|---|---|---|
| Áudio da reunião ou do vídeo (trechos de poucos segundos) | Transcrever a fala | Provedor de IA (padrão: Groq) | Não é guardado pelo app |
| Áudio do seu microfone (só enquanto você segura a tecla) | Transcrever sua fala para interpretação | Provedor de IA | Não é guardado pelo app |
| Texto transcrito | Traduzir e gerar notas | Provedor de IA | `Documentos\Ponte\<data>` no seu PC |
| Sua fala traduzida (texto) | Gerar a voz da interpretação | Serviço de voz da Microsoft (Edge) | Não é guardado pelo app |
| Chave da API | Acessar o provedor de IA | Só ao próprio provedor, por HTTPS | Gerenciador de Credenciais do Windows |
| Preferências (idiomas, dispositivos) | Funcionamento do app | Nenhum lugar | `%APPDATA%\Ponte\config.json` |
| Registro de erros | Diagnóstico | Nenhum lugar | `%APPDATA%\Ponte\ponte.log` (sem conteúdo das falas) |

O tratamento desses dados pelo provedor de IA e pela Microsoft segue as políticas de privacidade de cada um. Consulte a do Groq em groq.com/privacy-policy.

## O que o Ponte não faz

- Não grava a reunião inteira em arquivo de áudio.
- Não lê o que você digita: a tecla de "segurar para falar" é consultada isoladamente, sem gancho de teclado.
- Não envia nada para os desenvolvedores do Ponte.
- Não aparece no compartilhamento de tela: a janela de legendas fica oculta para quem assiste.

## Responsabilidade de quem usa

Transcrever uma reunião envolve a voz e as falas de **outras pessoas**. Pela LGPD e pelas regras da sua empresa, **avise os participantes** de que você usa um tradutor automático que transcreve as falas. Em reuniões com informações confidenciais, confirme antes se a sua empresa permite enviar esse conteúdo a serviços externos.

## Como apagar seus dados

- **Reuniões:** apague as pastas em `Documentos\Ponte`, ou defina em *Configuração → Apagar reuniões após (dias)* para o app apagar sozinho.
- **Chave:** apague o campo da chave e clique em *Salvar*. Ela também pode ser removida no *Gerenciador de Credenciais do Windows*, item "Ponte".
- **Preferências e registro:** apague a pasta `%APPDATA%\Ponte`.
- **Nos provedores:** revogue a chave em console.groq.com/keys.

## Contato

Dúvidas ou problemas: abra uma *issue* em github.com/erosthales/tradutor-reunioes.
