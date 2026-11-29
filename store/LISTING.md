# Textos para o envio na Microsoft Store

Copie e cole cada bloco no campo correspondente do Partner Center.

---

## Preços e disponibilidade
- **Mercados:** todos os mercados (padrão)
- **Público:** público
- **Preço base:** Gratuito

## Propriedades
- **Categoria:** Produtividade
- **Categoria secundária:** Utilitários e ferramentas
- **URL da política de privacidade:** https://github.com/erosthales/tradutor-reunioes/blob/main/PRIVACY.md
- **Site:** https://github.com/erosthales/tradutor-reunioes
- **Contato de suporte:** https://github.com/erosthales/tradutor-reunioes/issues
- **Requisitos do sistema:** Windows 10 versão 2004 ou posterior; conexão com a internet; microfone (só para a interpretação)

## Classificação etária (questionário)
- O app não tem violência, conteúdo sexual, linguagem imprópria, drogas nem apostas.
- **Os usuários interagem entre si?** Não. O app não tem chat, contas nem conteúdo compartilhado entre usuários.
- **Compartilha a localização?** Não.
- **Compras no app?** Não.
- **Acesso irrestrito à internet / navegador?** Não.
- **Conteúdo gerado por usuários?** Não exibe conteúdo de outros usuários.

---

## Listagem — Português (Brasil)

**Nome:** Ponte – Tradutor de Reuniões

**Descrição:**
Entenda e seja entendido em reuniões em outros idiomas.

O Ponte traduz em tempo real o que é falado no Teams, Zoom, Google Meet, Discord, YouTube ou em qualquer outro app do Windows. Não entra nenhum robô na reunião, e os outros participantes não precisam instalar nada.

• Legendas ao vivo: a tradução aparece numa janela flutuante que só você vê. Ela não aparece nem quando você compartilha a tela.
• Interpretação da sua voz: segure uma tecla, fale em português, e os outros ouvem a tradução numa voz natural. Requer o VB-Cable, gratuito.
• Notas da reunião: resumo, decisões e itens de ação em Word e Markdown, além da transcrição e das legendas .srt.
• Idiomas: português, inglês, espanhol e italiano, com detecção automática de quem está falando.
• Privacidade: sem servidor próprio e sem cadastro. As transcrições ficam no seu computador.

O Ponte usa a sua própria chave gratuita do Groq para transcrever e traduzir. Um assistente na primeira abertura mostra como criá-la em um minuto.

**Recursos do app (um por linha):**
Legendas traduzidas em tempo real para qualquer app do Windows
Janela de legendas invisível no compartilhamento de tela
Interpretação da sua voz com tecla de segurar para falar
Notas da reunião com resumo, decisões e itens de ação
Exporta para Word, Markdown e legendas SRT
Português, inglês, espanhol e italiano com detecção automática
Funciona com Teams, Zoom, Meet, Discord e vídeos
Sem cadastro e sem servidor próprio

**Palavras-chave:** tradutor, reunião, legendas, tradução simultânea, transcrição, Teams, Zoom

**Direitos autorais:** © 2026 Eros Thales. Código aberto sob licença MIT.

---

## Listing — English (United States)

**Name:** Ponte – Meeting Translator

**Description:**
Understand and be understood in meetings in other languages.

Ponte translates speech in real time from Teams, Zoom, Google Meet, Discord, YouTube or any other Windows app. No bot joins the meeting, and other participants don't need to install anything.

• Live subtitles: translations appear in a floating window that only you can see, even while you share your screen.
• Voice interpretation: hold a key, speak, and others hear the translation in a natural voice. Requires the free VB-Cable driver.
• Meeting notes: summary, decisions and action items in Word and Markdown, plus the full transcript and .srt subtitles.
• Languages: Portuguese, English, Spanish and Italian, with automatic detection of who is speaking.
• Privacy: no backend server and no sign-up. Transcripts stay on your computer.

Ponte uses your own free Groq API key for transcription and translation. A first-run assistant shows how to create one in a minute.

**Keywords:** translator, meeting, subtitles, live translation, transcription, Teams, Zoom

---

## Opções de envio → Notas para certificação

Ponte is a Win32 desktop app (Python) packaged as MSIX.

How to test:
1. On first launch, the welcome assistant asks for a Groq API key. A free key can be created at https://console.groq.com/keys. [If you prefer, use this test key: COLE_AQUI_UMA_CHAVE_DE_TESTE]
2. Click "Iniciar" (Start) and play any YouTube video in English: translated subtitles appear in the floating window.
3. Voice interpretation is optional and requires the third-party VB-Cable driver (https://vb-audio.com/Cable/). Without it, the app shows a notice and subtitles and notes keep working.

Restricted capability runFullTrust: required because this is a Win32 desktop app that captures system audio output (WASAPI loopback) to provide live subtitles for meetings from any app.
Microphone: used only while the user holds the push-to-talk key, to translate the user's own speech.
Audio and text are sent only to the AI provider configured by the user (Groq by default), using the user's own key. The app has no backend and collects no telemetry. Privacy policy: https://github.com/erosthales/tradutor-reunioes/blob/main/PRIVACY.md

## Capturas de tela (mínimo 1, recomendado 4)
Tire no seu PC, em 1920×1080 ou 1366×768:
1. Janela de legendas sobre um vídeo em inglês, com a tradução visível
2. Tela principal (aba Reunião)
3. Tela de boas-vindas (passo da chave)
4. `notas.docx` aberto no Word com o resumo de uma reunião
