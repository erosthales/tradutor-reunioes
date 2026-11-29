# Segurança

## Medidas adotadas

| Risco | Como o Ponte trata |
|---|---|
| Roubo da chave da API | A chave fica no **Gerenciador de Credenciais do Windows**, não em arquivo de texto. Versões antigas são migradas automaticamente. |
| Chave trafegando sem criptografia | Só aceita URLs **HTTPS** (exceto servidores locais, como `localhost`). |
| Captura do teclado (comportamento de keylogger) | Não instala gancho de teclado. A tecla de falar é consultada sozinha a cada 20 ms (`GetAsyncKeyState`). |
| Injeção de comandos pela fala ("IA, ignore as instruções…") | A transcrição é enviada como dado entre delimitadores, e o modelo é instruído a só traduzir ou resumir. O modelo não tem acesso a ferramentas, arquivos nem internet. |
| Dados das reuniões guardados para sempre | Opção de apagar reuniões automaticamente após N dias. Só as pastas de reunião (`AAAA-MM-DD_HHMM`) são apagadas. |
| Vazamento pelo compartilhamento de tela | A janela de legendas fica excluída da captura de tela (`WDA_EXCLUDEFROMCAPTURE`). |
| Dependências vulneráveis | Versões fixadas em `requirements.txt` e verificadas com `pip-audit`. |

## Verificações feitas (29/11/2026)

- `bandit` (análise estática): nenhum problema de gravidade média ou alta.
- `pip-audit` nas dependências fixadas: nenhuma vulnerabilidade conhecida.
- Testes automatizados de: chave fora do arquivo de configuração, URL sem HTTPS recusada, atalho sem gancho de teclado, limpeza restrita às pastas de reunião e isolamento da transcrição no prompt.

## Limitações conhecidas

- A voz da interpretação usa o serviço de leitura em voz alta do Microsoft Edge por meio da biblioteca `edge-tts`, que não é uma API oficial e pode mudar ou deixar de funcionar.
- Transcrições e notas ficam em texto comum na pasta Documentos. Se essa pasta sincroniza com a nuvem (OneDrive, por exemplo), elas também vão para lá.

## Como relatar uma vulnerabilidade

Abra uma *issue* em github.com/erosthales/tradutor-reunioes, sem incluir dados pessoais nem chaves.
