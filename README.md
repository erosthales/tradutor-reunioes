# Ponte — tradutor de reuniões

Legendas ao vivo, interpretação da sua voz e notas de reunião em **português, inglês, espanhol e italiano**.
Funciona com **qualquer app** (Teams, Zoom, Meet, Discord, YouTube…), porque ouve o áudio do próprio Windows. Não entra nenhum bot na reunião.

- **Legendas:** uma janela flutuante, sempre no topo, que **não aparece** para quem vê sua tela compartilhada. O botão **Original** mostra ou esconde a frase no idioma original, e dá para rolar e ver as últimas 30 falas.
- **Interpretação:** segure **Ctrl direito** e fale em português. Cada frase é traduzida assim que você faz uma pausa, e os outros ouvem numa voz neural. Sem segurar a tecla, sua voz normal passa direto.
- **Notas:** ao final, gera resumo, decisões e itens de ação (Markdown e Word), além da transcrição e das legendas `.srt`.

## Custo

Usa o **plano gratuito do Groq** (sem cartão) e as vozes do **Edge TTS** (grátis).
Se um dia passar do limite gratuito, o plano pago sai por cerca de US$ 0,20 por hora de reunião. O app mostra quanto custaria.

## Instalação (Windows 10/11)

1. **Python:** abra o PowerShell e rode `winget install -e --id Python.Python.3.12`
   (ou baixe em python.org/downloads e marque **"Add python.exe to PATH"**). Depois feche o PowerShell.
2. **Chave grátis:** crie em **console.groq.com/keys** (começa com `gsk_`).
3. **VB-Cable** *(só para a interpretação)*: baixe em vb-audio.com/Cable, extraia o `.zip`, clique com o botão direito em
   **`VBCABLE_Setup_x64.exe` → Executar como administrador → Install Driver** e reinicie o PC.
4. **Instalar o app:** extraia esta pasta (ex.: `Documentos\Ponte`), entre na pasta que tem o `main.py`,
   digite `powershell` na barra de endereço do Explorer e rode **uma única vez**:
   ```powershell
   python -m pip install -r requirements.txt
   ```
5. **Atalho na Área de Trabalho:** botão direito → **Novo → Atalho** → cole o caminho abaixo, trocando pela sua pasta,
   e dê o nome **Ponte**:
   ```
   pythonw "C:\caminho\da\pasta\main.py"
   ```
6. Abra pelo atalho. Na primeira vez, a **tela de boas-vindas** guia a criação e o teste da chave do Groq e verifica se o VB-Cable está instalado. Dá para reabrir em **Configuração → Assistente inicial**.

> O `run.bat` e o `build.bat` podem ser bloqueados pelo **Controle Inteligente de Aplicativos** do Windows 11.
> Use o atalho acima. Não desligue essa proteção, porque ela não pode ser religada sem reinstalar o Windows.

## Uso

1. Escolha os idiomas: **Legendas em** (o que você lê), **Eu falo em** e **Interpretar para** (o idioma da reunião).
2. Clique em **Iniciar** e entre na reunião normalmente.
3. Para a interpretação, escolha **CABLE Output** como **microfone** no Teams/Zoom/Discord.
   - Com "Repassar minha voz original" ligado, sua voz normal continua passando pelo cabo. Só quando você segura a tecla é que entra a versão traduzida.
4. No fim, clique em **Gerar notas**. Os arquivos vão para `Documentos\Ponte\AAAA-MM-DD_HHMM`.

## Dicas

- **Problemas?** O rodapé da aba Reunião mostra o status e os tempos de cada etapa. Os erros ficam em `%APPDATA%\Ponte\ponte.log`.

- **Glossário:** coloque termos como `Enel, BND, Dante, ServiceNow, WBE`. Isso melhora o reconhecimento e evita traduções erradas.
- **Use fone de ouvido.** Sem ele, o microfone capta o som da reunião.
- **Limite gratuito:** quando a fila cresce, o app junta trechos num pedido só. Se o limite for atingido, ele espera sozinho e mostra o aviso no rodapé.
- **Trocar de provedor:** qualquer API compatível com OpenAI serve. Para a OpenAI, por exemplo: URL `https://api.openai.com/v1`, modelos `gpt-4o-mini-transcribe` e `gpt-4o-mini`, e esforço de raciocínio vazio.

## Privacidade e segurança

- O áudio vai para o provedor de IA escolhido (Groq, por padrão) só para ser transcrito. O Ponte não tem servidor próprio.
- A chave fica no **Gerenciador de Credenciais do Windows**, não em arquivo.
- O app não lê o que você digita: a tecla de falar é consultada isoladamente, sem gancho de teclado.
- **Avise os participantes** de que a reunião está sendo transcrita (LGPD), e confira a política de dados da sua empresa.

Detalhes em [PRIVACY.md](PRIVACY.md) e [SECURITY.md](SECURITY.md).

## Estrutura

```
ponte/
  audio.py     captura (loopback WASAPI e microfone) e corte por pausas
  ai.py        Whisper, tradução, notas, TTS e espera nos limites
  engine.py    sessão: fila de trechos, legendas e intérprete com VB-Cable
  overlay.py   janela de legendas
  notes.py     exportação para .md, .docx e .srt, e limpeza automática
  onboarding.py  tela de boas-vindas
  app.py       janela principal
```

## Créditos e licença

Inspirado no projeto [Cicada (知了)](https://github.com/wquguru/cicada), de [@wquguru](https://github.com/wquguru).
O Ponte foi escrito do zero, em Python, e não reutiliza código do Cicada.

Distribuído sob a licença [MIT](LICENSE).
