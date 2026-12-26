/* CorrerIA · a tela (JavaScript puro, sem build). Abre na conversa com a IA (os apps); a engrenagem leva às
   Opções, em abas: Integrações (1.14.0; antes, Apps: os apps, a IA e as últimas mensagens), WhatsApp (a Meta, o webhook, quem conversa) e MCP (o
   conector para outras IAs). Ações por data-a; tudo vem de /api/estado. */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const IC = {
  blocks: '<path d="M10 22V7a1 1 0 0 0-1-1H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5a1 1 0 0 0-1-1H2"/><rect x="14" y="2" width="8" height="8" rx="1"/>',
    // 1.53.0: o tempo (a cara de previsão do Agora) e o que é cada linha de Hoje nos apps
    'cloud-sun': '<path d="M12 2v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="M20 12h2"/><path d="m19.07 4.93-1.41 1.41"/><path d="M15.947 12.65a4 4 0 0 0-5.925-4.128"/><path d="M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6Z"/>',
    'cloud-rain': '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M16 14v6"/><path d="M8 14v6"/><path d="M12 16v6"/>',
    'cloud-lightning': '<path d="M6 16.326A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 .5 8.973"/><path d="m13 12-3 5h4l-3 5"/>',
    'cloud-snow': '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M8 15h.01"/><path d="M8 19h.01"/><path d="M12 17h.01"/><path d="M12 21h.01"/><path d="M16 15h.01"/><path d="M16 19h.01"/>',
    'cloud-fog': '<path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M16 17H7"/><path d="M17 21H9"/>',
    wind: '<path d="M12.8 19.6A2 2 0 1 0 14 16H2"/><path d="M17.5 8a2.5 2.5 0 1 1 2 4H2"/><path d="M9.8 4.4A2 2 0 1 1 11 8H2"/>',
    droplet: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z"/>',
    // 1.138.0 (o dono: "no correria no adicionar do inventaria ter a opção de adicionar amados e adicionar odiados")
    heart: '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    'thumbs-down': '<path d="M17 14V2"/><path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/>',
    'door-open': '<path d="M11 20H2"/><path d="M11 4.562v16.157a1 1 0 0 0 1.242.97L19 20V5.562a2 2 0 0 0-1.515-1.94l-4-1A2 2 0 0 0 11 4.561z"/><path d="M11 4H8a2 2 0 0 0-2 2v14"/><path d="M14 12h.01"/><path d="M22 20h-3"/>',  // 1.87.2: o Cômodo do InventarIA 1.141.0
    notebook: '<path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><rect width="16" height="20" x="4" y="2" rx="2"/><path d="M16 2v20"/>',  // 1.87.2: o Bloco do MemorIA
    sheet: '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><line x1="3" x2="21" y1="9" y2="9"/><line x1="3" x2="21" y1="15" y2="15"/><line x1="9" x2="9" y1="9" y2="21"/><line x1="15" x2="15" y1="9" y2="21"/>',
    'notebook-text': '<path d="M2 6h4"/><path d="M2 10h4"/><path d="M2 14h4"/><path d="M2 18h4"/><rect width="16" height="20" x="4" y="2" rx="2"/><path d="M9.5 8h5"/><path d="M9.5 12H16"/><path d="M9.5 16H14"/>',  // a Folha
    tag: '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z"/><circle cx="7.5" cy="7.5" r=".5" fill="currentColor"/>',  // a Categoria do MemorIA; 1.89.0: e o Item à venda do InventarIA
    monitor: '<rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/>',  // 1.116.2: o App do computador do InventarIA 1.176.0
    thermometer: '<path d="M14 4v10.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0Z"/>',
    fuel: '<path d="M3 22h12M4 9h10M14 22V4a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v18"/><path d="M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 4 0V9.83a2 2 0 0 0-.59-1.42L18 5"/>',
    snowflake: '<path d="M2 12h20M12 2v20M20 16l-4-4 4-4M4 8l4 4-4 4M16 4l-4 4-4-4M8 20l4-4 4 4"/>',
    battery: '<rect width="16" height="10" x="2" y="7" rx="2"/><path d="M22 11v2M6 11v2"/>',
    pill: '<path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z"/><path d="m8.5 8.5 7 7"/>',
    'spray-can': '<path d="M3 3h.01"/><path d="M7 5h.01"/><path d="M11 7h.01"/><path d="M3 7h.01"/><path d="M7 9h.01"/><path d="M3 11h.01"/><rect width="4" height="4" x="15" y="5"/><path d="m19 9 2 2v10c0 .6-.4 1-1 1h-6c-.6 0-1-.4-1-1V11l2-2"/><path d="m13 14 8-2"/><path d="m13 19 8-2"/>',
    wrench: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    cart: '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>',
    mail: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    gift: '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5A4.8 8 0 0 1 12 8a4.8 8 0 0 1 4.5-5 2.5 2.5 0 0 1 0 5"/>',
    gamepad: '<line x1="6" x2="10" y1="11" y2="11"/><line x1="8" x2="8" y1="9" y2="13"/><line x1="15" x2="15.01" y1="12" y2="12"/><line x1="18" x2="18.01" y1="10" y2="10"/><path d="M17.32 5H6.68a4 4 0 0 0-3.978 3.59c-.006.052-.01.101-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258-.007-.05-.011-.1-.017-.151A4 4 0 0 0 17.32 5z"/>',
    'seta-cima': '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
    'seta-baixo': '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
    tv: '<rect width="20" height="15" x="2" y="7" rx="2" ry="2"/><polyline points="17 2 12 7 7 2"/>',
    // 1.120.0: o YouTube e o Chrome virtual da Tela cheia
    youtube: '<path d="M2.5 17a24.12 24.12 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.56 49.56 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24.12 24.12 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.55 49.55 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/>',
    chrome: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/><line x1="21.17" x2="12" y1="8" y2="8"/><line x1="3.95" x2="8.54" y1="6.06" y2="14"/><line x1="10.88" x2="15.46" y1="21.94" y2="15.88"/>',
    zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    chat: '<path d="M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719"/>',
    link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    layers: '<path d="m12 2 10 5-10 5L2 7l10-5Z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
    inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1Z"/>',
    entra: '<path d="M17 7 7 17M17 17H7V7"/>',
    sai: '<path d="M7 17 17 7M7 7h10v10"/>',
    ban: '<circle cx="12" cy="12" r="9"/><path d="m5.6 5.6 12.8 12.8"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/>',
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    send: '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
    clip: '<path d="m21.4 11.1-9.2 9.2a6 6 0 0 1-8.5-8.5l8.6-8.6a4 4 0 1 1 5.7 5.7l-8.6 8.6a2 2 0 0 1-2.8-2.8l8-8"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/>',
    'panel-left-close': '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m16 15-3-3 3-3"/>',
    'panel-left-open': '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m14 9 3 3-3 3"/>',
    book: '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>',
    voltar: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    baixar: '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    subir: '<path d="M12 3v12"/><path d="m17 8-5-5-5 5"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>',
    // 1.68.0: a alça de arrastar (a do ResolvIA)
    'grip-vertical': '<circle cx="9" cy="12" r="1"/><circle cx="9" cy="5" r="1"/><circle cx="9" cy="19" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="15" cy="5" r="1"/><circle cx="15" cy="19" r="1"/>',
    // 1.140.0: a Ordem dos cartões (os do ResolvIA)
    'sliders-horizontal': '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
    'rotate-ccw': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    nova: '<path d="M12 20h9"/><path d="M16.4 3.6a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    conversas: '<path d="M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2Z"/><path d="M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1"/>',
    camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
    mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v5"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    // 1.36.3 (o dono: "aquele amarelo parece que tem notificação"): a bússola, como no aviso (🧭); o caminho de antes
    // tinha um círculo no canto, onde fica o ponto dos atrasados
    ronda: '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
    image: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 16v-4M12 8h.01"/>',
    chev: '<path d="m9 18 6-6-6-6"/>',
    back: '<path d="m15 18-6-6 6-6"/>',
    hourglass: '<path d="M5 22h14M5 2h14"/><path d="M17 22v-4.2a2 2 0 0 0-.6-1.4L12 12l-4.4 4.4a2 2 0 0 0-.6 1.4V22"/><path d="M7 2v4.2a2 2 0 0 0 .6 1.4L12 12l4.4-4.4a2 2 0 0 0 .6-1.4V2"/>',
    'external-link': '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    'calendar-days': '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M8 2v4M16 2v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/>',
    'list-checks': '<path d="M13 5h8M13 12h8M13 19h8"/><path d="m3 17 2 2 4-4M3 7l2 2 4-4"/>',
    'list-plus': '<path d="M16 5H3"/><path d="M11 12H3"/><path d="M16 19H3"/><path d="M18 9v6"/><path d="M21 12h-6"/>',  // 1.89.0: a Lista do ResolvIA 2.128.0
    wallet: '<path d="M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a1 1 0 0 1-1-1V7Z"/><path d="M4 7V6a2 2 0 0 1 2-2h10"/><circle cx="16" cy="13.5" r="1.3"/>',
    package: '<path d="M11 21.7a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7z"/><path d="M12 22V12M3.3 7 12 12l8.7-5"/>',
    receipt: '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
    // 1.59.3 (o PADROES.md: Configurações com o ícone de ajustes, não a engrenagem): o mesmo nome, o desenho dos outros apps
    gear: '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    plug: '<path d="M12 22v-5M9 8V2M15 8V2M18 8v5a6 6 0 0 1-12 0V8Z"/>',
    mais: '<circle cx="12" cy="12" r="1.6" fill="currentColor"/><circle cx="19" cy="12" r="1.6" fill="currentColor"/><circle cx="5" cy="12" r="1.6" fill="currentColor"/>',
    database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    palette: '<circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/><circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.926 0 1.648-.746 1.648-1.688 0-.437-.18-.835-.437-1.125-.29-.289-.438-.652-.438-1.125a1.64 1.64 0 0 1 1.668-1.668h1.996c3.051 0 5.555-2.503 5.555-5.554C21.965 6.012 17.461 2 12 2z"/>',
    contrast: '<circle cx="12" cy="12" r="10"/><path d="M12 18a6 6 0 0 0 0-12v12z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
    moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    phone: '<rect width="14" height="20" x="5" y="2" rx="2"/><path d="M12 18h.01"/>',
    chart: '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    sparkles: '<path d="M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z"/><path d="M20 2v4"/><path d="M22 4h-4"/><circle cx="4" cy="20" r="2"/>',
    archive: '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
    flag: '<path d="M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528"/>',
    'archive-restore': '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h2"/><path d="M20 8v11a2 2 0 0 1-2 2h-2"/><path d="m9 15 3-3 3 3"/><path d="M12 12v9"/>',
    arquivo: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
    spark: '<path d="M9.9 15.5a2 2 0 0 0-1.4-1.4L2.4 12.5a.5.5 0 0 1 0-1l6.1-1.6a2 2 0 0 0 1.4-1.4l1.6-6.1a.5.5 0 0 1 1 0l1.6 6.1a2 2 0 0 0 1.4 1.4l6.1 1.6a.5.5 0 0 1 0 1l-6.1 1.6a2 2 0 0 0-1.4 1.4l-1.6 6.1a.5.5 0 0 1-1 0z"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.8-9.8M17 6l3 3M14.5 8.5l2 2"/>',
    lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    hash: '<path d="M4 9h16M4 15h16M10 3 8 21M16 3l-2 18"/>',
    cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
    code: '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    gauge: '<path d="m12 14 4-4"/><path d="M3.3 19a10 10 0 1 1 17.4 0"/>',
    coroa: '<path d="M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.734H5.81a1 1 0 0 1-.957-.734L2.02 6.02a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z"/><path d="M5 21h14"/>',
    trofeu: '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    colunas: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="M15 3v18"/>',
    calendar: '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M8 2v4M16 2v4M3 10h18"/>',
    // 1.166.0: o Criar backup sozinho (Dados) e o Novidades da versão (o Sobre)
    'calendar-clock': '<path d="M16 14v2.2l1.6 1"/><path d="M16 2v3"/><path d="M21 7.338V5a2 2 0 00-2-2H5a2 2 0 00-2 2v14a2 2 0 002 2h2.338"/><path d="M3 9h5.859"/><path d="M8 2v3"/><circle cx="16" cy="16" r="6"/>',
    megaphone: '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
    refresh: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12A9 9 0 0 1 18.5 5.8L21 8"/><path d="M21 3v5h-5M3 21v-5h5"/>',
    toggle: '<rect x="2" y="6" width="20" height="12" rx="6"/><circle cx="16" cy="12" r="3"/>',
    unlink: '<path d="m18.8 13.4 1.8-1.8a5 5 0 0 0-7.1-7.1l-1.8 1.8M5.2 10.6l-1.8 1.8a5 5 0 0 0 7.1 7.1l1.8-1.8M8 2v3M2 8h3M16 22v-3M22 16h-3"/>',
    pin: '<path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/>',
    recolher: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M15 3v18"/><path d="m8 9 3 3-3 3"/>',
    'skip-forward': '<path d="M5 4 15 12 5 20z"/><path d="M19 5v14"/>',  // 1.157.0: a Próxima do YouTube
  maximize: '<path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/>',
    minimize: '<path d="M8 3v3a2 2 0 0 1-2 2H3M21 8h-3a2 2 0 0 1-2-2V3M3 16h3a2 2 0 0 1 2 2v3M16 21v-3a2 2 0 0 1 2-2h3"/>',
    casa: '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    luz: '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    clapperboard: '<path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3Z"/><path d="m6.2 5.3 3.1 3.9"/><path d="m12.4 3.4 3.1 4"/><path d="M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
    busca: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    'book-open': '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
    eye: '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',  // 1.83.0: a Prévia
    // 1.84.0: o Acontecendo agora (o mesmo do painel da CronologIA)
    activity: '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    // 1.86.0: os ícones do que os apps criam pelo Adicionar (os `ic` dos `novos`; sem o ícone aqui, o do app)
    film: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18M3 7.5h4M3 12h18M3 16.5h4M17 3v18M17 7.5h4M17 16.5h4"/>',
    banknote: '<rect width="20" height="12" x="2" y="6" rx="2"/><circle cx="12" cy="12" r="2"/><path d="M6 12h.01M18 12h.01"/>',
    'piggy-bank': '<path d="M19 5c-1.5 0-2.8 1.4-3 2-3.5-1.5-11-.3-11 5 0 1.8 0 3 2 4.5V20h4v-2h3v2h4v-4c1-.5 1.7-1 2-2h2v-4h-2c0-1-.5-1.5-1-2V5z"/><path d="M2 9v1c0 1.1.9 2 2 2h1"/><path d="M16 11h.01"/>',
    'trending-up': '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
    landmark: '<path d="M3 22h18M6 18v-7M10 18v-7M14 18v-7M18 18v-7"/><path d="m12 2 8 5H4z"/>',
    target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    'calendar-plus': '<path d="M8 2v4M16 2v4M3 10h18M16 19h6M19 16v6"/><path d="M21 13V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h8"/>',
    car: '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/>',
    'file-text': '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4M16 13H8M16 17H8M10 9H8"/>',
    plane: '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
    qr: '<rect width="5" height="5" x="3" y="3" rx="1"/><rect width="5" height="5" x="16" y="3" rx="1"/><rect width="5" height="5" x="3" y="16" rx="1"/><path d="M21 16h-3a2 2 0 0 0-2 2v3M21 21v.01M12 7v3a2 2 0 0 1-2 2H7M3 12h.01M12 3h.01M12 16v.01M16 12h1M21 12v.01M12 21v-1"/>',
    relatorio: '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4M12 16h4M8 11h.01M8 16h.01"/>',
  };
  IC['shopping-cart'] = IC.cart;
  const ic = (n, cls = 'ic') => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[n] || ''}</svg>`;

  // tela: '' (a conversa, onde o app abre), 'mais' (o menu, como nos outros apps), 'opcoes' (Configurações) ou 'sobre';
  // aba: a de Configurações (fica guardada neste aparelho)
  // Opções (0.13.0): o Atalho no celular, como nos outros apps; só dentro do Home Assistant (fora dele, a aba some)
  const ABAS = [['apps', 'Integrações', 'blocks'], ['whatsapp', 'WhatsApp', 'chat'], ['mcp', 'MCP', 'plug'], ['dados', 'Dados', 'archive'], ['aparencia', 'Aparência', 'palette'], ['opcoes', 'Opções', 'toggle']];
  // 1.7.0: Opções sempre (as conversas velhas valem em qualquer lugar)
  const abasDe = () => ABAS;
  const guardada = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* sem armazenamento: só nesta vez */ } };
  const S = { e: null, salvando: false, form: {}, tela: '', busca: {}, aba: guardada('correria-aba') || 'apps', tema: guardada('correria-tema') || 'auto', usoPor: guardada('correria-uso-por') || 'linha',
    rel: { periodo: '30d', ronda: '', dados: null, lendo: false },  // o Mostrar histórico: relHist()
    chTesta: {},  // 1.159.0: {gemini, claude}: o modelo que está respondendo ao teste
    outro: {}, num: {},  // 1.159.0: o Outro aberto de cada tempo (TEMPOS) e o que se escreve no número dele, pelo id do campo
    ch: { msgs: null, texto: '', anexos: [], enviando: false, pessoa: '', ola: '', conversa: null, lista: undefined, fala: '', novas: {} } };
  /* 1.8.0: no computador (1000 px ou mais, fora da Tela cheia), a barra lateral da família (como no GerencIA, no
     CronologIA e no ResolvIA), em todas as telas: o app, Conversa e Mais, as conversas e a versão (pintarLado) */
  const DESK = window.matchMedia ? matchMedia('(min-width: 1000px)') : null;
  const lateral = () => !!(DESK && DESK.matches && !S.cheia);
  let carregandoLista = false;
  /* 1.158.0 (a revisão final): sem rede, o navegador responde em inglês («Failed to fetch»); com o app reiniciando, sem corpo
     («Erro 502»). As frases da casa, num lugar só: todo pedido ao servidor passa por aqui. 1.160.0: a sessão do Home Assistant
     que acabou tem a sua, porque tentar de novo não adianta */
  const SEM_REDE = 'Sem conexão com o Home Assistant. Tente de novo.', SEM_RESPOSTA = 'O CorrerIA não respondeu. Espere um pouco e tente de novo.',
    SEM_SESSAO = 'A sessão do Home Assistant expirou. Recarregue a página.';
  const caiu = txt => Object.assign(new Error(txt), { caiu: true });
  const pedir = (rota, op = { cache: 'no-store' }) => fetch('api/' + rota, op).catch(() => { throw caiu(SEM_REDE); }).then(ok);
  const api = {
    get: () => pedir('estado'),
    post: (rota, corpo) => pedir(rota, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo || {}) }),
    conversa: () => pedir('conversa'),
    rondas: () => pedir('rondas'),
    relatorio: qs => pedir('relatorio' + (qs ? '?' + qs : '')),
    conversas: () => pedir('conversas'),
  };
  async function ok(r) {
    let j = null;
    try { j = await r.json(); } catch (e) { /* sem corpo */ }
    if (!r.ok && j && j.erro) throw new Error(j.erro);
    if (!r.ok || !j) throw caiu(r.status === 401 || r.status === 403 ? SEM_SESSAO : SEM_RESPOSTA);
    contarNovas(j);
    return j;
  }
  /* 1.158.0 (o dono, com o print do menu do lado: "deve mostrar do lado em vermelho a quantidade de mensagens não lidas na
     conversa"): a resposta que chegou com a pessoa em outra tela (ou em outra conversa) e o Resumo do dia. O servidor guarda o
     que cada pessoa não leu; aqui, S.ch.novas ({conversa: quantas}). O número vai no menu do lado, na lista das conversas e,
     no celular, no botão Conversas e no ‹ Conversa; na Tela cheia, no botão de abrir. A conversa à vista não conta: um
     instante na tela e ela está lida (o lerNovas); a resposta da pergunta que a pessoa acabou de fazer, na hora em que
     chega */
  const vendoConversa = () => !S.tela && !document.hidden && (!S.cheia || !!S.aberta) && iaOn(S.e);
  function contarNovas(r) {  // uma resposta do servidor com as mensagens de uma conversa
    if (!r.conversa || !Array.isArray(r.mensagens)) return;
    const n = r.mensagens.filter(m => m.nova).length;
    if (n) S.ch.novas[r.conversa] = n; else delete S.ch.novas[r.conversa];
  }
  function quantasNovas(id) {  // de uma conversa ou, sem o id, de todas
    if (!iaOn(S.e)) return 0;  // 1.170.0: sem a IA não há Conversa para abrir (os e-mails do governo ficam nos Gráficos)
    const { novas, conversa, msgs } = S.ch, vendo = vendoConversa();
    if (vendo && msgs === null) return 0;  // abrindo: a conversa que vai aparecer é quem diz
    return Object.keys(novas).reduce((t, k) => t + ((!id || k === id) && !(vendo && k === conversa) ? novas[k] : 0), 0);
  }
  const novasTxt = n => `${n} ${n === 1 ? 'mensagem não lida' : 'mensagens não lidas'}`;
  const nomeNovas = nome => (n => (n ? `${nome}: ${novasTxt(n)}` : nome))(quantasNovas());
  const novasB = (id = '') => (n => `<em class="n-atras" data-novas="${esc(id)}"${n ? ` role="img" aria-label="${novasTxt(n)}" title="${novasTxt(n)}">${n > 99 ? '99+' : n}` : ' hidden>'}</em>`)(quantasNovas(id));
  function pintarNovas() {  // só os números, sem desenhar a tela de novo (a conversa ficaria pulando)
    const L = S.ch.lista;
    if (L && !carregandoLista && Object.keys(S.ch.novas).some(id => !L.some(x => x.id === id))) carregarLista();  // o Resumo do dia abriu uma conversa
    document.querySelectorAll('[data-novas]').forEach(x => { x.outerHTML = novasB(x.dataset.novas); });
    document.querySelectorAll('[data-novas-nome]').forEach(b => b.setAttribute('aria-label', nomeNovas(b.dataset.novasNome)));
    contarAoPainel();
  }
  function lida(conversa, lidas) {
    const c = S.ch;
    c.lendo = (c.lendo || 0) + 1;
    return api.post('conversa/lida', { conversa, lidas }).then(r => { c.novas = r.nao_lidas || {}; }).catch(() => { /* a próxima leitura do estado traz o número de volta */ })
      .then(() => { c.lendo -= 1; c.lidaEm = Date.now(); pintarNovas(); });
  }
  // 1.170.0: a tela, ao ser redesenhada sozinha, vai para o fim da conversa: quem está lendo o meio dela continua na mesma mensagem,
  // também quando uma de cima muda de altura (outra pessoa dispensou um e-mail, e os botões dele saíram)
  function semDescer(fazer) {
    const lista = $('#ch-lista'), noPainel = cabPainel() && lista, r = noPainel || document.scrollingElement, topo = noPainel ? r.getBoundingClientRect().top : 0;
    const lendo = !S.tela && iaOn(S.e) && lista && r.scrollHeight - r.clientHeight - r.scrollTop > 8;
    const k = lendo ? [...lista.children].findIndex(m => m.matches('.ch-msg') && m.getBoundingClientRect().bottom > topo + 90) : -1;
    if (k < 0) fazer(); else semPular(`#ch-lista > :nth-child(${k + 1})`, fazer);
  }
  function lerNovas(ja) {
    const c = S.ch, podeLer = () => c.novas[c.conversa] && c.msgs && vendoConversa() && !c.enviando && !c.trocando;
    const marcar = () => {
      c.vistaEm = clearTimeout(c.vistaEm);
      const N = podeLer() ? c.msgs.filter(m => m.nova) : [];
      if (!N.length) return;
      const lidas = N.map(m => m.nova);
      N.forEach(m => { delete m.nova; });
      delete c.novas[c.conversa];
      lida(c.conversa, lidas);
    };
    if (!podeLer()) return;
    if (!c.msgs.some(m => m.nova)) {  // chegou depois de a conversa carregar: lê de novo
      if (!c.relendo) { c.relendo = true; carregarConversa(semDescer).then(() => { c.relendo = false; }); }
    } else if (ja) marcar();
    else if (!c.vistaEm) c.vistaEm = setTimeout(marcar, 800);
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden && S.e) { lerNovas(); pintarNovas(); } });
  /* 1.158.0: um valor não se parte em duas linhas: depois do R$ e do US$, o espaço que não quebra. O que chega pronto dos
     apps e do servidor só para mostrar passa pelo paraVer */
  const junto = t => String(t).replace(/(R\$|US\$) (?=[\d−-])/g, '$1\u00a0');
  const paraVer = j => JSON.parse(junto(JSON.stringify(j)));
  const usd = n => junto(n > 0 && n < 0.01 ? 'menos de US$ 0,01' : 'US$ ' + (Math.round(n * 100) / 100).toFixed(2).replace('.', ','));
  /* 1.158.0: o que não carregou. A tela diz o porquê, com o Tentar de novo embaixo; quando a conexão volta, tudo o que faltou
     por ela é lido sozinho (o religar, na próxima leitura do estado que dá certo) */
  const FALTOU = {};  // {o que: o erro}
  const LER = { abertura: () => carregar(), google_blocos: () => carregarBlocosG(), conversa: () => carregarConversa(), conversas: () => carregarLista(), agora: () => { carregarAgora(); if (FALTOU.casa) carregarCasa(); },
    casa: () => carregarCasa(), relatorio: () => carregarRelatorio(true), rondas: () => carregarRondas(), escolha: () => (S.ch.rondas ? lerEscolhaRondas() : veio('escolha')),
    dados: () => carregarDados(), memoria: () => carregarLembrancas() };
  const veio = k => { delete FALTOU[k]; };
  const porque = k => esc(FALTOU[k].message.replace(/ (Espere um pouco e tente|Tente) de novo\.$/, ''));  // o botão já diz
  // 1.158.0: o caminho para ligar um app da família, o mesmo na Conversa vazia, em Rondas, em Roteiros e nos Gráficos
  const LIGAR_APPS = 'Em cada app, ligue Mais › Configurações › Integrações › CorrerIA.';
  const tentar = k => `<button class="btn out" data-a="de-novo" data-v="${k}">${ic('refresh', 'ic-s')}Tentar de novo</button>`;
  const deNovo = (k, antes = '') => `<p class="lead">${antes}${porque(k)}</p><div class="dados-acoes">${tentar(k)}</div>`;
  const cardDeNovo = (k, antes) => `<section class="card">${deNovo(k, antes)}</section>`;
  function religar() {
    Object.keys(FALTOU).filter(k => FALTOU[k].caiu && !FALTOU[k].lendo && !(k === 'conversa' && S.ch.enviando)).forEach(k => { FALTOU[k].lendo = true; LER[k](); });
  }
  // 1.158.0: acao: {rotulo, fazer} (o Desfazer do que se apagou, como nos outros apps)
  function toast(t, acao) {
    const el = $('#toast');
    el.innerHTML = `<span class="toast-t">${esc(t)}</span>${acao ? `<button type="button" class="toast-a">${ic('voltar', 'ic-s')}${esc(acao.rotulo)}</button>` : ''}`;
    el.classList.toggle('com-acao', !!acao);
    el.classList.add('on');
    clearTimeout(toast.t);
    const fechar = () => el.classList.remove('on', 'com-acao');
    if (acao) el.querySelector('.toast-a').onclick = () => { clearTimeout(toast.t); fechar(); acao.fazer(); };
    toast.t = setTimeout(fechar, acao ? 6000 : Math.min(9000, Math.max(2600, String(t).length * 55)));  // o texto longo fica mais tempo
  }

  /* ---------- tema: o claro/escuro do Home Assistant (como os outros apps), senão o do sistema */
  function temaHA() {
    try {
      if (window.parent && window.parent !== window) {
        const ha = window.parent.document.querySelector('home-assistant');
        const dm = ha && ha.hass && ha.hass.themes && ha.hass.themes.darkMode;
        if (typeof dm === 'boolean') return dm ? 'dark' : 'light';
      }
    } catch (e) { /* fora do Home Assistant */ }
    return window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  }
  /* 1.160.0 (o combinado dos 8 apps; o dono: "sim para todos"): importar, restaurar e começar do zero são de quem administra o
     Home Assistant. Para os outros, esses cartões e botões não aparecem; sem saber quem é, aparecem, e o servidor decide */
  function administra() {
    try {
      const ha = window.parent !== window && window.parent.document.querySelector('home-assistant');
      return !(ha && ha.hass && ha.hass.user && ha.hass.user.is_admin === false);
    } catch (e) { return true; }  // fora do Home Assistant
  }
  function aplicarTema() {
    const t = S.tema === 'claro' ? 'light' : S.tema === 'escuro' ? 'dark' : temaHA();
    if (document.documentElement.dataset.theme !== t) document.documentElement.dataset.theme = t;
  }
  // a paleta da família: as 12 cores, nesta ordem e com estes nomes, em todos os apps (a do CronologIA)
  const PALETA = [['vermelho', 'Vermelho', '#FF5A4F', '#C42A1F'], ['coral', 'Coral', '#FF8A65', '#B23909'], ['laranja', 'Laranja', '#FFA23E', '#A34A07'],
    ['ouro', 'Ouro', '#F2C14E', '#8A6100'], ['verde', 'Verde', '#8BD45F', '#3F7A17'], ['menta', 'Menta', '#4ED3A6', '#0E7A57'],
    ['turquesa', 'Turquesa', '#3CCBDA', '#0B7285'], ['azul', 'Azul', '#62B5FF', '#0B67A8'], ['indigo', 'Índigo', '#8F9BFF', '#3D4BC2'],
    ['lilas', 'Lilás', '#B99BFF', '#6D3FD6'], ['rosa', 'Rosa', '#FF77A9', '#BE185D'], ['grafite', 'Grafite', '#B5B9C2', '#4E5560']]
    .map(([id, nome, fill, ink]) => ({ id, nome, fill, ink }));
  // a Cor do dia: as 11 sem o Grafite, pelo número do dia na data local (a mesma em todos os apps no mesmo dia)
  function corDoDia(d = new Date()) {
    const L = PALETA.filter(c => c.id !== 'grafite'), n = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5);
    return L[((n % L.length) + L.length) % L.length].id;
  }
  // a cor do app é da casa toda (no config.json); o aparelho guarda uma cópia só para abrir já com ela
  function corAtual(e) {
    let ap = (e || S.e || {}).aparencia;
    if (!ap) { try { ap = JSON.parse(guardada('correria-cor') || '{}'); } catch (x) { ap = {}; } }
    return ap.cor_dia !== false ? corDoDia() : (PALETA.some(c => c.id === ap.cor) ? ap.cor : 'ouro');
  }
  function aplicarCor() {
    const c = PALETA.find(x => x.id === corAtual()), r = document.documentElement.style;
    r.setProperty('--accent', c.fill);
    r.setProperty('--accent-ink', c.ink);
    r.setProperty('--accent-claro', c.id === 'vermelho' ? '#FF7268' : c.fill); // a letra no tema escuro: a do vermelho, mais clara, se lê sobre o fundo clarinho dele
    if (S.e && S.e.aparencia) guardar('correria-cor', JSON.stringify(S.e.aparencia));
  }
  aplicarTema();
  aplicarCor();
  setInterval(aplicarTema, 2000);
  setInterval(aplicarCor, 60000);  // passou da meia-noite com o app aberto: a cor do dia novo
  try { matchMedia('(prefers-color-scheme: light)').addEventListener('change', aplicarTema); } catch (e) { /* antigo */ }

  /* ---------- datas (o quando() fica mais abaixo, com a lista das conversas) */
  const horaCurta = isoTxt => {
    const d = new Date(isoTxt), h = new Date();
    return d.toDateString() === h.toDateString() ? d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
  };
  const fone = n => {
    const d = String(n || '').replace(/\D/g, '');
    const m = d.match(/^55(\d{2})(\d{4,5})(\d{4})$/);
    return m ? `+55 ${m[1]} ${m[2]}-${m[3]}` : (d ? '+' + d : '');
  };

  /* ---------- a tela */
  // 0.16.0 (padrão da família): toda linha com título tem um ícone pequeno antes dele; todo campo também
  const tituloLinha = (icone, titulo) => `<b>${ic(icone, 'ic-s')}${titulo}</b>`;
  // 1.14.0: onde a tela fala de um site (o painel da Meta, o da Cloudflare, o do provedor da IA), o nome abre o site
  const site = (href, texto) => `<a href="${href}" target="_blank" rel="noopener noreferrer">${texto}</a>`, siteFora = site;
  // 1.139.0: a página de entrar da própria Meta, que depois abre os apps (o dono: o /apps/ sem entrar dizia «O link que
  // você clicou é inválido»)
  const META = 'https://business.facebook.com/business/loginpage/?next=https%3A%2F%2Fdevelopers.facebook.com%2Fapps%2F';
  // 1.14.2: o Duck DNS (onde se cria o endereço da casa) e a Cloudflare, em todo lugar onde a tela fala deles
  const DUCK = () => site('https://www.duckdns.org/', 'Duck DNS'), NUVEM = () => site('https://dash.cloudflare.com/', 'Cloudflare');
  const rotulo = (para, icone, titulo) => `<label for="${para}">${ic(icone, 'ic-s')}${titulo}</label>`;
  // 1.83.0: na Prévia do quadro (semDobra), o cartão como nos Gráficos, mas o título não fecha (é só para ver)
  let semDobra = false;
  // 1.110.0: a chave do que fica fechado é o título; a chave própria (chave) separa dois cartões com o mesmo título (o
  // Resumo do Agora e o do Relatório de rondas)
  const cab = (icone, titulo, extra = '', chave = titulo) => (semDobra ? `<div class="rot"><span class="rot-ic">${ic(icone)}</span><h2>${titulo}</h2>${extra}</div>`
    : `<div class="rot" role="button" tabindex="-1" data-dobra="${esc(chave)}" aria-expanded="${!fechadas().has(chave)}"><span class="rot-ic">${ic(icone)}</span><h2>${titulo}</h2>${extra}<span class="dobra-ic" aria-hidden="true">${ic('chev', 'ic-s')}</span></div>`);
  // 1.64.0 (o dono: "algum atalho para expandir e retrair TUDO"; "também vale para o correria… quadros, rondas, gráficos,
  // editar rondas, editar quadros"): o botão do dobrartudo.js (o mesmo em todos os apps), à direita
  /* 1.79.0 (o dono, na janela do quadro: "conforme vou clicando nos botões o scroll vai se alterando loucamente"): o botão
     nasce à vista, com a altura dele (o dobrartudo.js esconde depois, se não há o que dobrar); escondido, a linha sumia até o
     dobrartudo.js mostrar, a tela ficava 50 px mais curta e, perto do fim, a rolagem era cortada e a tela pulava */
  const dobrarTudoB = (cabecas, escopo = '#app') => `<button type="button" class="dobrar-tudo" data-cabecas="${cabecas}" data-escopo="${escopo}"><span class="dt-l">Fechar tudo</span></button>`;
  const dobrarTudoBt = (cabecas, escopo = '#app') => `<div class="dobrar-linha">${dobrarTudoB(cabecas, escopo)}</div>`;
  // 0.17.0 (padrão da família): toda seção (cartão) contrai e expande num toque no cabeçalho; o aparelho lembra as fechadas
  const fechadas = () => { try { return new Set(JSON.parse(guardada('correria-fechadas') || '[]')); } catch (e) { return new Set(); } };
  /* 1.60.0 (o dono: "botões de busca rápida"), 1.61.0 (o dono: "deixar o buscar igual os outros apps, direto num campo em
     cima"): o campo fica sempre no alto da lista e filtra enquanto se escreve, sem acento nem maiúscula; o X limpa e a lista
     volta inteira. S.busca: o que está escrito em cada busca. O que se filtra tem data-bq (a chave) e data-bt (o texto); um
     grupo, data-bq-grupo; o «Nada encontrado», data-bq-vazio. O filtro é feito na página, sem desenhar de novo (o teclado não
     fecha). */
  const buscaTxt = k => (S.busca && S.busca[k]) || '';
  // 1.66.0 (o dono: "Deixa o abrir e o fechar ao lado da busca"): lado, o que vai na mesma linha, à direita do campo
  // 1.80.0 (o PADROES.md, «Toda busca igual»; o dono: "o padrão pode ser sempre procurar, não precisa ser procurar XXXXX"):
  // dentro do campo, só «Procurar»; o ph é o nome para o leitor de tela («Procurar etapa»)
  // 1.158.0 (igual nos 8 apps): sem nada com o que se procura, a mesma frase em toda tela e o Limpar embaixo
  const NADA_ACHADO = 'Nada com esse nome. Tente outra palavra.';
  const limparBusca = k => `<button type="button" class="btn out" data-a="busca-limpar" data-v="${k}">${ic('x', 'ic-s')}Limpar</button>`;
  const nadaAchado = k => `<p class="lead">${NADA_ACHADO}</p>${limparBusca(k)}`;
  const campoBusca = (k, ph, lado = '') => {
    const campo = `<div class="busca-rapida"><span class="br-ic" aria-hidden="true">${ic('busca', 'ic-s')}</span>
      <input id="busca-${k}" class="inp" type="search" autocomplete="off" enterkeyhint="search" data-busca="${k}" placeholder="Procurar" aria-label="${ph}" value="${esc(buscaTxt(k))}">${['conv', 'config', 'rondas', 'quadros'].includes(k) ? '<kbd aria-hidden="true">/</kbd>' : ''}
      <button type="button" class="busca-x" data-a="busca-limpar" data-v="${k}" aria-label="Limpar a busca"${buscaTxt(k) ? '' : ' hidden'}>${ic('x', 'ic-s')}</button></div>`;
    return `${lado ? `<div class="busca-linha">${campo}${lado}</div>` : campo}
    <div class="bq-vazio" data-bq-vazio="${k}" hidden>${nadaAchado(k)}</div>`;
  };
  const bqAttr = (k, ...txt) => ` data-bq="${k}" data-bt="${esc(semAcento(txt.join(' ')))}"`;
  function aplicarBuscas() {
    document.querySelectorAll('input[data-busca]').forEach(inp => {
      const k = inp.dataset.busca, q = semAcento(buscaTxt(k));
      const x = inp.parentNode.querySelector('.busca-x');
      if (x) x.hidden = !buscaTxt(k);
      if (k === 'conv') return;  // 1.61.0: as conversas são procuradas no servidor (também dentro das mensagens)
      if (k === 'config') document.querySelectorAll('#app > .cfg-grade > section.card').forEach(c => { c.dataset.bq = 'config'; });
      let algum = false;
      document.querySelectorAll(`[data-bq="${k}"]`).forEach(x => {
        const v = !q || temTudo(x.dataset.bt != null ? x.dataset.bt : semAcento(x.textContent), q);
        x.hidden = !v;
        if (v) algum = true;
      });
      document.querySelectorAll(`[data-bq-grupo="${k}"]`).forEach(g => {
        g.hidden = !!q && !g.querySelector(`[data-bq="${k}"]:not([hidden])`);
        g.classList.toggle('buscando', !!q);
      });
      document.querySelectorAll(`[data-bq-vazio="${k}"]`).forEach(v => { v.hidden = !q || algum; });
    });
    if (document.querySelector('#app .cfg-grade')) mosaicoDepois();  // 1.115.0: o cartão que a busca deixou sozinho, na largura toda
  }
  function dobrar(rot) {
    const t = rot.dataset.dobra, F = fechadas(), fechar = !F.has(t);
    if (fechar) F.add(t); else F.delete(t);
    guardar('correria-fechadas', JSON.stringify([...F]));
    // 1.152.2 (o dono: "se eu clico em expandir, o scroll sobe e some o uso da ia, tendo que ir no scroll de novo"): o título
    // tocado fica no mesmo lugar da tela, aberto ou fechado
    semPular(`.rot[data-dobra="${CSS.escape(t)}"]`, render);
  }

  function cardWhatsApp(e) {
    const c = e.config;
    let st;
    if (!e.pronto) st = '<div class="status manual">Falta configurar: o ID do número, o token e a chave secreta.</div>';
    else if (e.conta) st = `<div class="status">${esc(e.conta.numero)}${e.conta.nome ? ' · ' + esc(e.conta.nome) : ''}</div>`;
    else st = '<div class="status manual">Configurado. Toque em Conferir para testar com a Meta.</div>';
    const f = e.fala || {};  // 0.15.0: o áudio é do WhatsApp (antes, em Apps, "ouve pela fala para texto")
    const audio = !e.pronto ? '' : f.pronta ? `<div class="status">Áudios do WhatsApp viram texto pelo ${esc(f.nome)}.</div>`
      : `<div class="status manual">Áudios do WhatsApp não viram texto. ${esc(f.motivo || 'Falta a fala para texto no Home Assistant.')}</div>`;
    // 0.17.0: liga e desliga como o conector MCP; ligado, o resto fica no quadro embaixo da chave
    const usar = `<div class="linha-sw"><div>${tituloLinha('chat', 'Usar o WhatsApp')}<span>As pessoas da casa conversam com os apps pelo WhatsApp.</span></div>
        <button class="sw${c.whatsapp ? ' on' : ''}" data-a="whatsapp" role="switch" aria-checked="${!!c.whatsapp}" aria-label="Usar o WhatsApp"></button></div>`;
    if (!c.whatsapp) return `<section class="card" id="whatsapp">${cab('chat', 'WhatsApp')}
      <p class="lead">A conta do WhatsApp Business, criada no ${site(META, 'painel da Meta')}.</p>${usar}</section>`;
    return `<section class="card" id="whatsapp">${cab('chat', 'WhatsApp')}
      <p class="lead">A conta do WhatsApp Business, criada no ${site(META, 'painel da Meta')}.</p>${usar}
      <div class="sub-op"><div class="sub-box">
      ${e.pronto ? `<div class="linha-sw"><div>${tituloLinha('send', 'Responder pelo WhatsApp')}<span>A IA responde as mensagens que chegam.</span></div>
        <button class="sw${c.ligado ? ' on' : ''}" data-a="ligado" role="switch" aria-checked="${c.ligado}" aria-label="Responder pelo WhatsApp"></button></div>` : ''}
      ${st}${audio}
      <div class="campo">${rotulo('f-numero', 'hash', 'ID do número de telefone')}
        <input id="f-numero" class="inp" inputmode="numeric" autocomplete="off" data-f="numero_id" value="${esc(S.form.numero_id != null ? S.form.numero_id : c.numero_id)}" placeholder="Ex.: 109876543210"></div>
      <div class="campo">${rotulo('f-token', 'key', 'Token de acesso')}
        <input id="f-token" class="inp" type="password" autocomplete="off" data-f="token" value="${esc(S.form.token || '')}" placeholder="${c.token ? esc(c.token) + ' · cole outro para trocar' : 'Do Usuário do sistema, que não vence'}"></div>
      <div class="campo">${rotulo('f-segredo', 'lock', 'Chave secreta do aplicativo')}
        <input id="f-segredo" class="inp" type="password" autocomplete="off" data-f="segredo" value="${esc(S.form.segredo || '')}" placeholder="${c.segredo ? esc(c.segredo) + ' · cole outra para trocar' : 'Configurações do app › Básico'}"></div>
      <button class="btn out larga" data-a="conferir"${e.pronto ? '' : ' disabled'}>${ic('refresh', 'ic-s')}Conferir com a Meta</button>
      </div></div>
    </section>`;
  }

  const nomeDe = x => { try { return x ? new URL(x).hostname : ''; } catch (_) { return ''; } };
  // 1.13.0: o túnel é do conector; o webhook só passa por ele quando o endereço é o mesmo
  const pelaNuvem = (e, mcp) => { const t = (e.webhook || {}).tunel || {}, M = e.mcp || {}, end = (e.config || {}).endereco;
    return !!t.ligado && (mcp || (!!end && nomeDe(end) === nomeDe(M.endereco))); };
  // 1.139.0: o app Duck DNS e o IP para onde o endereço leva (o dono: «sim», depois de o Duck DNS ficar 3 semanas parado)
  const DUCK_AVISO = { parado: ['O app Duck DNS está parado', 'Em Configurações › Aplicativos › Duck DNS, toque em Iniciar.'],
    sem_dominio: ['O app Duck DNS está sem domínio', 'Na Configuração do app Duck DNS, ponha o domínio deste endereço e reinicie o app.'],
    outro_dominio: ['O app Duck DNS atualiza outro domínio', 'Na Configuração do app Duck DNS, ponha o domínio deste endereço e reinicie o app.'] };
  function saudeDe(sd, host) {
    const out = [], duck = host.endsWith('.duckdns.org'), erro = (t, p, a) => `<div class="status erro" ${a}><span><b>${t}</b> · ${p}</span></div>`;
    if (DUCK_AVISO[sd.duck]) out.push(erro(...DUCK_AVISO[sd.duck], 'data-duck'));
    if (sd.existe === false) out.push(erro('O endereço não existe na internet', duck ? 'Confira o nome aqui e no app Duck DNS.' : 'Confira o nome.', 'data-ip'));
    else if (sd.leva) out.push(erro('O endereço leva a outro IP', `A casa está no ${esc(sd.casa)}, e o endereço leva ao ${esc(sd.leva)}. `
      + (duck ? 'Reinicie o app Duck DNS e confira o domínio e o token dele.' : 'Confira o serviço que atualiza o endereço.'), 'data-ip'));
    return out;
  }

  // 1.11.0: o caminho de fora até aqui: de que endereço é o certificado, a porta no endereço e a última conexão de fora
  // (assim dá para saber se o que falta é o Duck DNS, o roteador ou o certificado)
  function caminhoDeFora(e, semCert, { mcp = false } = {}) {
    // 1.14.0: o conector MCP tem o endereço público dele (e.mcp.endereco); o webhook, o seu
    const w = e.webhook || {}, M = e.mcp || {}, end = (mcp ? M.endereco : (e.config || {}).endereco) || '', f = w.fora || {}, out = [], t = w.tunel || {};
    const confere = mcp ? M.cert_confere : w.cert_confere;
    // 1.13.0: pelo túnel da Cloudflare, o https e a porta 443 são os dela: só a última conexão que chegou por ele
    if (pelaNuvem(e, mcp)) {
      if (!t.aberto) out.push(`<div class="status erro" data-fora><span><b>A porta ${t.porta} não abriu</b> · Reinicie o CorrerIA.</span></div>`);
      else if (end) out.push(t.em ? `<div class="status" data-fora>Chegou uma conexão pelo túnel ${quando(t.em)}.</div>`
        : `<div class="status manual" data-fora><span><b>Nada chegou pelo túnel desde que o app abriu</b> · Confira o app Cloudflared e abra o endereço do conector.</span></div>`);
      return out.join('');
    }
    if (!w.https) out.push(`<div class="status manual"><span>${semCert}</span></div>`);  // num span: a linha é flex, e os links partiriam o texto
    else if (confere === false) out.push(`<div class="status erro"><span><b>O certificado é de ${esc(w.cert_nome)}</b> · No app ${DUCK()}, confira o domínio; depois reinicie o CorrerIA.</span></div>`);
    else out.push(`<div class="status">Certificado ${w.cert_nome ? 'de ' + esc(w.cert_nome) : esc(w.certificado)} · porta ${w.porta}</div>`);
    out.push(...saudeDe((w.saude || {})[nomeDe(end)] || {}, nomeDe(end)));
    let u = null;
    try { u = end ? new URL(end) : null; } catch (_) { u = null; }
    // 1.139.0: com uma conexão de fora que abriu, a porta 443 já chega aqui (o aviso laranja ficava mesmo assim)
    if (u && !u.port && Number(w.porta) !== 443 && !(f.ok && f.via !== 'tunel')) out.push(`<div class="status manual" data-porta><span>No roteador, mande a porta 443 para a ${w.porta}: o endereço não tem o <b>:${w.porta}</b> no fim.</span></div>`);
    // 1.13.0: o Claude (e outras IAs) só conectam na porta 443: com outra porta no endereço, o conector não abre
    if (mcp && u && u.port && u.port !== '443') out.push(`<div class="status erro" data-porta><span><b>As IAs só conectam na porta 443</b> · Tire o :${esc(u.port)} do endereço e, no roteador, mande a 443 para a ${w.porta} (ou use o túnel da ${NUVEM()}).</span></div>`);
    if (end && w.https) out.push(!f.em ? `<div class="status manual" data-fora><span><b>Nenhuma conexão de fora desde que o app abriu</b> · Pelo 5G, abra o endereço do conector.</span></div>`
      : f.ok ? `<div class="status" data-fora>Chegou uma conexão de fora ${quando(f.em)}.</div>`
        : `<div class="status erro" data-fora><span><b>Chegou de fora ${quando(f.em)}, mas não abriu</b> · ${esc(f.erro)}.</span></div>`);
    return out.join('');
  }

  function cardWebhook(e) {
    const c = e.config, w = e.webhook;
    const cert = caminhoDeFora(e, `Sem certificado: instale o app ${DUCK()} com o Let's Encrypt (a ${site(META, 'Meta')} só aceita https).`);
    // 1.139.0: chegou assinada, mas a assinatura não conferiu (antes, só o registro do app dizia «assinatura inválida»)
    const meta = w.assinatura_errada && (!w.ultimo || w.assinatura_errada > w.ultimo)
      ? `<div class="status erro" data-assinatura><span><b>Chegou uma mensagem, mas a assinatura não confere</b> · Copie de novo a chave secreta na ${site(META, 'Meta')}, em Configurações do app › Básico.</span></div>`
      : w.ultimo ? `<div class="status">Última mensagem da Meta ${quando(w.ultimo)}.</div>`
      : w.verificado_em ? `<div class="status">A Meta confirmou o endereço ${quando(w.verificado_em)}.</div>`
        : '<div class="status manual">A Meta não confirmou o endereço.</div>';
    return `<section class="card" id="webhook">${cab('link', 'Webhook na Meta')}
      <p class="lead">${pelaNuvem(e, false) ? `O endereço que recebe as mensagens da ${site(META, 'Meta')}. Elas chegam pelo túnel da ${NUVEM()}, como as do conector.`
        : `O endereço que recebe as mensagens da ${site(META, 'Meta')}, como o do ${DUCK()}. No roteador, mande a porta ${w.porta} para o Home Assistant.`}</p>
      <div class="campo">${rotulo('f-endereco', 'globe', 'Endereço público')}
        <input id="f-endereco" class="inp" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" data-f="endereco" value="${esc(S.form.endereco != null ? S.form.endereco : c.endereco)}" placeholder="https://casa-exemplo.duckdns.org:${w.porta}"></div>
      ${c.webhook ? `<ol class="passos"><li>Na ${site(META, 'Meta')}, em WhatsApp › Configuração › <b>Webhook</b>, toque em Editar.</li><li>Cole a <b>URL de retorno</b> e o <b>Token de verificação</b> abaixo e toque em Verificar e salvar.</li><li>Em Campos do webhook, assine <b>messages</b>.</li></ol>
      <div class="campo">${rotulo('f-url', 'link', 'URL de retorno')}<div class="copiar"><input id="f-url" class="inp" readonly value="${esc(c.webhook)}"><button class="btn peq out" data-a="copiar" data-v="f-url" aria-label="Copiar a URL de retorno">${ic('copy', 'ic-s')}Copiar</button></div></div>` : ''}
      <div class="campo">${rotulo('f-verif', 'shield', 'Token de verificação')}<div class="copiar"><input id="f-verif" class="inp" readonly value="${esc(c.verificacao)}"><button class="btn peq out" data-a="copiar" data-v="f-verif" aria-label="Copiar o token de verificação">${ic('copy', 'ic-s')}Copiar</button></div></div>
      ${cert}${meta}
    </section>`;
  }

  function cardPessoas(e) {
    const P = e.pessoas;
    const linhas = P.map(p => `<div class="pessoa${p.numero ? ' com' : ''}"><span class="av">${esc((p.nome || '?').slice(0, 1).toUpperCase())}</span>
      <b>${esc(p.nome)}${p.fora ? '<small>Não está mais no Home Assistant</small>' : ''}</b>
      <input class="inp" type="tel" inputmode="tel" autocomplete="off" data-pessoa="${esc(p.id)}" value="${esc(fone(p.numero))}" placeholder="55 11 99999-0000" aria-label="WhatsApp de ${esc(p.nome)}"></div>`).join('');
    return `<section class="card" id="pessoas">${cab('users', 'Quem conversa')}
      <p class="lead">Só esses números recebem resposta. Os outros ficam em Últimas mensagens, sem resposta.</p>
      ${linhas || '<p class="vazio">Nenhuma pessoa da casa no Home Assistant.</p>'}
    </section>`;
  }

  // o que a Conversa faz em cada app: consultar e mudar (as ferramentas) ou só perguntar à IA dele e, além de texto, mandar
  // fotos e PDF (pelo correria.json dele)
  function oQueFaz(a) {
    // 1.24.0: o que o app recebe: o que ele lê com a IA dele (anexos) e o que as ferramentas dele recebem (guarda)
    const t = [...(a.anexos || []), ...(a.guarda || [])], foto = t.some(x => x.startsWith('image/')), pdf = t.includes('application/pdf');
    const le = foto && pdf ? 'fotos e PDF' : foto ? 'fotos' : pdf ? 'PDF' : '';
    if (a.erro) return '';
    const f = [...(a.ferramentas ? ['consulta', ...(a.gravam ? ['muda'] : [])] : a.conversa ? ['faz perguntas'] : []), ...(le ? [`manda ${le}`] : [])];
    return !f.length ? '' : `A Conversa ${f.length === 1 ? `só ${f[0]}` : `${f.slice(0, -1).join(', ')} e ${f[f.length - 1]}`}.`;
  }
  function cardApps(e) {
    const A = e.apps;
    // 1.50.0 (o dono: "não está muito evidente o que está ativo ou não"): cada app diz Ligado (verde) ou Desligado ao lado do
    // nome; os desligados vêm depois, embaixo de Desligados (n), com o ícone apagado
    const nomeApp = a => `<b class="wm">${esc(a.nome.slice(0, -2))}<span>${esc(a.nome.slice(-2))}</span></b>`;
    const st = on => `<span class="app-st${on ? ' on' : ''}">${on ? 'Ligado' : 'Desligado'}</span>`;
    const lista = A.length ? A.map(a => `<div class="app-l"><span class="rot-ic">${ic(icApp(a.nome))}</span><span class="app-t"><span class="app-n">${nomeApp(a)}${st(true)}</span><small>${esc(maiuscula(a.assunto || ''))}</small>${a.erro ? `<small class="le erro">${esc(a.erro)}</small>` : oQueFaz(a) ? `<small class="le">${oQueFaz(a)}</small>` : ''}</span></div>`).join('')
      : `<div class="status manual">Nenhum app ligado. ${LIGAR_APPS}</div>`;
    // 1.15.0: todos os apps da família aparecem; os que estão com a integração desligada, depois dos ligados, dizendo isso
    const D = e.apps_desligados || [];
    const fora = D.map(a => `<div class="app-l off"><span class="rot-ic">${ic(icApp(a.nome))}</span><span class="app-t"><span class="app-n">${nomeApp(a)}${st(false)}</span><small>${esc(maiuscula(a.assunto || ''))}</small></span></div>`).join('');
    return `<section class="card" id="apps">${cab('layers', 'Apps')}
      ${lista}${D.length ? `<p class="apps-off-t">${ic('unlink', 'ic-s')}Desligados (${D.length})${A.length ? '<small>Ligue no app: Mais › Configurações › Integrações › CorrerIA.</small>' : ''}</p>${fora}` : ''}
    </section>`;
  }

  /* ---------- Configurações › Integrações › IA (0.16.0): qual IA conversa (no WhatsApp e aqui), como nos outros apps; o nome dela
     no que deu certo ou errado (sem cota, por exemplo) e no Uso da IA. 1.6.0: e a que pesquisa na internet (a conversa da
     tela), vazia igual à de conversar */
  function cardIA(e) {
    const i = e.ia || {}, L = (e.ias || {}).lista || [], sel = (e.ias || {}).escolhida || '', pesq = (e.ias || {}).pesquisa || '';
    if (!e.apps.some(a => a.ferramentas) && !L.length) return '';
    // como nos outros apps: o estado (verde quando está tudo certo), a caixa de seleção da IA e o Verificar de novo
    const saiu = sel && !L.some(x => x.id === sel), nome = i.nome || (L.find(x => x.id === sel) || {}).nome || (!sel && L.length === 1 ? L[0].nome : '');
    const st = i.ok === false ? `<div class="status erro"><span><b>${esc(nome || 'IA do Home Assistant')}</b> · ${esc(i.erro)}</span></div>`
        : !L.length ? '<div class="status manual"><span><b>Nenhuma IA</b> · Cole a chave do Gemini ou do Claude mais abaixo, ou adicione uma IA no Home Assistant.</span></div>'
          : saiu ? '<div class="status manual"><span><b>A IA escolhida não está mais no Home Assistant</b> · Usando a padrão. Escolha outra abaixo.</span></div>'
            : `<div class="status"><span><b>Pronta para conversar</b> · ${nome ? `Usando ${esc(nome)}` : 'Usando a IA padrão do Home Assistant'}${i.simulada ? ' (simulada, fora do Home Assistant)' : i.ok ? `, que respondeu ${quando(i.em)}` : ''}.</span></div>`;
    /* 1.132.0 (o dono: «Claude direto e Gemini direto»; «tem que ter como configurar os dois»): quem responde na Conversa (aqui e
       no WhatsApp): a IA do Home Assistant ou o Claude direto, que só aparece com a chave dele; se ele falhar, a mensagem vai
       pela IA do Home Assistant */
    const Q = e.conversa_ia || {}, QO = Q.opcoes || [], quem = QO.find(o => o.id === Q.escolhida && o.id !== 'ha');
    // 1.134.0: na IA do Home Assistant, com a chave do Gemini: escolher as ferramentas pelo sentido (a pergunta vai ao Google)
    const SN = Q.sentido || {};
    const swSentido = SN.pode && !quem ? `<div class="linha-sw" id="ia-sentido"><div>${tituloLinha('gauge', 'Entender de qual app é cada pergunta')}<span>O Gemini ajuda a IA do Home Assistant a usar o app do assunto em cada pergunta. Cada pergunta também vai para o Google.</span></div>
        <button class="sw${SN.ligado ? ' on' : ''}" data-a="ia-sentido" role="switch" aria-checked="${!!SN.ligado}" aria-label="Entender de qual app é cada pergunta"></button></div>` : '';
    const stQuem = quem ? `<div class="status"><span><b>Pronta para conversar</b> · ${esc(quem.nome)}${quem.modelo ? `, com o ${esc(quem.modelo)}` : ''}.</span></div>` : '';
    /* 1.142.0 (o dono: «No correria ter a opção separada igual nos outros apps para quem conversa , para ler imagens e PDFs e
       para pesquisar na internet»): as três escolhas dos outros apps. Para conversar: as IAs do Home Assistant e, com a chave,
       o Claude API e o Gemini API (o Resumo e as Rondas vão por ela). Para ler fotos e PDFs e Para pesquisar na internet:
       vazias, iguais à de conversar; a de fotos só com as que leem foto. */
    const diretas = QO.filter(o => o.id !== 'ha'), fotos = (e.ias || {}).fotos || '', conv = quem ? quem.id : sel;
    const opD = v => diretas.map(o => `<option value="${esc(o.id)}"${o.id === v ? ' selected' : ''}>${esc(o.nome)}</option>`).join('');
    const opH = (v, soImagem) => L.map(x => {
      const nao = soImagem && x.imagens === false;
      return `<option value="${esc(x.id)}"${x.id === v ? ' selected' : ''}${nao ? ' disabled' : ''}>${esc(x.nome)}${nao ? ' (só texto)' : ''}</option>`;
    }).join('');
    const caixa = (id, icone, rot, attr, primeira, v, soImagem) => `<div class="campo">${rotulo(id, icone, rot)}<select id="${id}" class="inp" ${attr} aria-label="IA ${rot[0].toLowerCase() + rot.slice(1)}">
        <option value=""${v ? '' : ' selected'}>${primeira}</option>${opH(v, soImagem)}${opD(v)}</select></div>`;
    // como nos outros apps: a pesquisa pela IA do Home Assistant precisa da busca na web ligada lá
    const pesqHA = pesq ? pesq.startsWith('ai_task.') : !quem;
    // 1.50.0 (o dono: "ter opção de desligar a IA do CorrerIA e, claro, desativar o que não funcionar mais sem a IA"): a chave
    // Usar IA; desligada, some o resto deste cartão, a Memória da IA, o Falar, o Uso da IA, o Resumo, as Rondas e a Conversa
    const on = e.ia_on !== false;
    // 1.108.0 (o dono: "não seria melhor explicar os benefícios de ativar as opções?… parece que elas se justificam"): cada
    // frase embaixo de uma chave diz o que a pessoa ganha ao ligar, como no ResolvIA
    const chave = `<div class="linha-sw" id="ia-chave"><div>${tituloLinha('sparkles', 'Usar IA')}<span>Você conversa com os apps aqui e no WhatsApp e usa o Resumo e as Rondas.</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="ia-ligar" role="switch" aria-checked="${on}" aria-label="Usar IA"></button></div>`;
    if (!on) return `<section class="card" id="ia">${cab('sparkles', 'IA')}${chave}</section>`;
    return `<section class="card" id="ia">${cab('sparkles', 'IA')}${chave}<div class="sub-op"><div class="sub-box">${stQuem || st}
      ${L.length || diretas.length ? caixa('f-ia', 'chat', 'Para conversar', 'data-ia-conversa', 'Padrão do Home Assistant', conv) + swSentido
        + caixa('f-ia-fotos', 'image', 'Para ler fotos e PDFs', 'data-ia-fotos', 'Igual à de conversar', fotos, true)
        + caixa('f-ia-pesquisa', 'globe', 'Para pesquisar na internet', 'data-ia-pesq', 'Igual à de conversar', pesq)
        + (pesqHA ? '<small class="ia-nota">Para pesquisar, a IA precisa da busca na web ligada no Home Assistant.</small>' : '') : swSentido}
      </div></div>
      <div class="dados-acoes"><button class="btn out" data-a="ia-verificar">${ic('refresh', 'ic-s')}Verificar de novo</button></div></section>`;
  }

  // 1.142.0: o nome de uma escolha de IA (uma do Home Assistant, o Claude API ou o Gemini API); "" na padrão
  function nomeIA(v) {
    const x = ((S.e.conversa_ia || {}).opcoes || []).find(o => o.id === v && v !== 'ha') || ((S.e.ias || {}).lista || []).find(o => o.id === v);
    return x ? x.nome : '';
  }

  /* 1.131.0 (o dono: «Claude direto e Gemini direto»; «tem que ter como configurar os dois e em todos os apps… lá nas caixas de
     seleção das IAs»; «o correria seja a central dessa configuração»): Configurações › Integrações › Gemini e Claude, depois
     do Uso da IA: a chave de cada um (só o fim volta), o Salvar e testar, os passos com os links (abertos sem a chave,
     recolhidos com ela), o modelo numa caixa de seleção e a nota do provedor. E Chaves para os apps: a chave «Os apps podem
     usar estas chaves», os limites de cada app e quem usou. */
  const CH = {
    gemini: { nome: 'Gemini', ic: 'sparkles', lead: 'Com a chave, o Gemini pode responder na Conversa.',
      nota: '',
      passos: () => `<div class="yt-saiba"><ol>
        <li>Entre no ${site('https://aistudio.google.com/apikey', 'Google AI Studio')} com a sua conta do Google.</li>
        <li>Toque em <b>Criar chave de API</b> e escolha um projeto (ou crie um).</li>
        <li>Ligue o faturamento do projeto em ${site('https://aistudio.google.com/billing', 'Billing')}: sem ele, a pesquisa na internet não funciona.</li>
        <li>Copie a chave (começa com AIza), cole aqui e toque em <b>Salvar e testar</b>.</li></ol></div>` },
    claude: { nome: 'Claude', ic: 'spark', lead: 'Com a chave, o Claude pode responder na Conversa.',
      nota: '',
      passos: () => `<div class="yt-saiba"><ol>
        <li>Entre no ${site('https://platform.claude.com/', 'Claude Console')}.</li>
        <li>Em ${site('https://platform.claude.com/settings/billing', 'Billing')}, ponha créditos.</li>
        <li>Em ${site('https://platform.claude.com/settings/keys', 'API Keys')}, toque em <b>Create Key</b>.</li>
        <li>Copie a chave (começa com sk-ant-), cole aqui e toque em <b>Salvar e testar</b>.</li></ol></div>` },
  };
  function cardChave(e, prov) {
    const C = (e.central || {})[prov] || {}, X = CH[prov], M = C.modelos || [];
    // 1.159.0 (o dono, a este campo: «já não tem modelos novos aqui?»; «não tem como ser dinamico? pq tipo em cada troca de agente
    // vamos ter que codar aqui?»): as opções são as que o Google e a Anthropic servem hoje. O escolhido só fica depois de
    // responder a um teste (o campo espera), e o app diz quando o de antes saiu do ar e qual entrou no lugar
    // 1.167.0 (CO-R48): no alto, O mais novo: o app troca sozinho para o do mesmo tipo do escolhido, depois do mesmo teste. O campo
    // fechado diz qual é (Opus 5.6 · o mais novo); a frase e a etiqueta da lista entram ao abrir (arrumarLista)
    const testa = S.chTesta[prov], vale = testa || (C.novo ? NOVO : C.modelo), nomeDe = id => (M.find(m => m.id === id) || { nome: id }).nome;
    const ops = `<option value="${NOVO}"${vale === NOVO ? ' selected' : ''}>${vale === NOVO ? `${esc(soNome(nomeDe(testa ? C.mais_novo : C.modelo)))} · o mais novo` : 'O mais novo'}</option>`
      + M.map(m => `<option value="${esc(m.id)}"${m.id === vale ? ' selected' : ''}>${esc(soModelo(m))}</option>`).join('');
    const dica = testa ? `Testando o ${nomeDe(testa === NOVO ? C.mais_novo : testa)}…` : C.saiu ? `O ${C.saiu.de} saiu do ar, e o ${C.saiu.para} entrou no lugar.` : C.novo ? TROCA_SOZINHO : '';
    return `<section class="card" id="ch-${prov}">${cab(X.ic, X.nome)}<p class="lead">${X.lead}</p>
      ${C.chave ? `<div class="status">Chave ${esc(C.chave)} · funcionando</div>` : ''}
      <div class="campo">${rotulo('f-ch-' + prov, 'key', 'Chave da API')}
        <input id="f-ch-${prov}" class="inp" type="password" autocomplete="off" spellcheck="false" placeholder="${C.chave ? esc(C.chave) + ' · cole outra para trocar' : 'Cole aqui'}"></div>
      ${C.chave && M.length ? `<div class="campo">${rotulo('f-ch-' + prov + '-modelo', X.ic, 'Modelo')}<select id="f-ch-${prov}-modelo" class="inp" data-ch-modelo="${prov}" aria-label="Modelo do ${X.nome}"${testa ? ' disabled' : ''}>${ops}</select>${dica ? `<span class="dica">${esc(dica)}</span>` : ''}</div>` : ''}
      ${C.chave ? `<details class="uso-ult ch-como" data-v="${prov}"${(S.chComo || {})[prov] ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('key', 'ic-s')}Como criar outra chave</summary>${X.passos()}</details>` : X.passos()}
      ${X.nota ? `<p class="uso-nota">${X.nota}</p>` : ''}
      <div class="dados-acoes${C.chave ? ' dois' : ''}">${C.chave ? `<button class="btn perigo" data-a="ch-apagar" data-v="${prov}">${ic('trash', 'ic-s')}Apagar</button>` : ''}<button class="btn pri" data-a="ch-salvar" data-v="${prov}">${ic('check', 'ic-s')}Salvar e testar</button></div></section>`;
  }
  const CH_SERV = { gerar: 'perguntas à IA', buscar: 'pesquisa na internet', embeddings: 'reconhecer o mesmo produto', transcrever: 'passar a fala para texto' };
  // 1.137.1 (a revisão ux-copy): no Modelo, uma palavra que compara («o mais capaz», «o mais barato») no lugar do preço por
  // milhão de tokens; 1.159.0: ela vem do servidor. 1.158.0: sem o nome da IA (o do cartão): inteiro, a caixa do celular
  // cortava a comparação
  const soNome = nome => nome.replace(/^(Claude|Gemini) /, '');
  const soModelo = m => [soNome(m.nome), m.compara].filter(Boolean).join(' · ');
  /* 1.167.0 (CO-R48 e CO-R49): a lista de modelos é a folha de opções da família (o selectsheet.js, igual nos 8 apps, que só
     conhece o nome de cada opção). Assim que ela abre, entram a frase do O mais novo e a etiqueta Melhor custo-benefício, e o que
     saiu já foi visto: a linha do alto some (CO-R47) */
  const NOVO = 'novo', TROCA_SOZINHO = 'Troca sozinho quando sai um novo do mesmo tipo.';
  function arrumarLista(folha) {
    const prov = Object.keys(CH).find(p => folha.querySelector(`.ss-sheet[aria-label="Modelo do ${CH[p].nome}"]`)), C = prov && (S.e.central || {})[prov];
    if (!C) return;
    folha.querySelectorAll('.ss-opt > span').forEach((x, i) => {
      const m = C.modelos[i - 1];
      if (!i) x.innerHTML = `O mais novo<small class="ss-frase">${TROCA_SOZINHO}</small>`;
      else if (m && m.indicado) x.innerHTML = `${esc(soModelo(m))} <em class="ss-selo">Melhor custo-benefício</em>`;
    });
    if (C.linhas) api.post('central/vistos', { provedor: prov }).then(e => { mudou(e); render(); }).catch(() => { /* fica para a próxima vez */ });
  }
  /* 1.167.0: com uma caixa de escolha aberta, a tela só é refeita depois de ela fechar: refeita por baixo, a escolha ia para o campo
     que já tinha saído da página e se perdia */
  let refazer = false;
  const folhaAberta = () => !!(window.__selectSheet && window.__selectSheet.isOpen());
  new MutationObserver(ms => ms.forEach(m => {
    const folha = nos => [...nos].find(n => n.classList && n.classList.contains('ss-wrap')), abriu = folha(m.addedNodes);
    if (abriu) arrumarLista(abriu);
    if (folha(m.removedNodes) && refazer) render();
  })).observe(document.body, { childList: true });
  // 1.167.0 (CO-R47): o que saiu, no alto dos Gráficos e da Conversa, até alguém abrir a lista. Só conta uma novidade: não entra no número
  const linhasModelos = e => Object.keys(CH).flatMap(p => (((e.central || {})[p] || {}).linhas || []).map(t => `<button class="aviso-topo novo" data-a="ir-modelos" data-v="${p}">${ic('sparkles', 'ic-s')}<span>${esc(t)}</span>${ic('chev', 'ic-s')}</button>`)).join('');
  // 1.169.0: o login do Google que não vale mais: o que dele parou, e a pessoa vai direto ao cartão. 1.170.0: os e-mails do governo param
  // também sem a permissão do Gmail; quem nunca a deu não ganha o aviso (o cartão diz)
  const linhaGoogle = e => {
    const g = e.google || {}, m = e.emails || {}, venceu = !!(g.conta || {}).vencido;
    const parou = [g.ligado && venceu ? 'as planilhas do Google' : '', m.on && (venceu || (m.ultima && (m.erro || {}).login)) ? 'os e-mails do governo' : ''].filter(Boolean);
    return parou.length ? `<button class="aviso-topo" data-a="ir-google">${ic('cloud', 'ic-s')}<span>${maiuscula(juntarE(parou))} pararam: entre com o Google de novo.</span>${ic('chev', 'ic-s')}</button>` : '';
  };
  const resta = n => (n > 0 ? `${n === 1 ? 'Resta' : 'Restam'} ${n}` : 'Acabou');
  // 1.146.0: faixa colorida de uso/cota (mesmo visual do YouTube: verde < 70%, amarelo 70–89%, vermelho >= 90% ou cheio)
  function faixaCota(rotulo, usado, limite, unidade, extra, tomForcado) {
    const u = Math.max(0, Number(usado) || 0), lim = Math.max(0, Number(limite) || 0);
    const restam = lim > 0 ? Math.max(0, lim - u) : 0;
    const pct = tomForcado === 'erro' ? 100 : (lim > 0 ? Math.min(100, Math.round((u / lim) * 100)) : 0);
    const tom = tomForcado ? ` ${tomForcado}` : (lim > 0 ? ((pct >= 90 || restam === 0) ? ' erro' : pct >= 70 ? ' aviso' : ' ok') : ' ok');
    const dir = extra != null ? extra : (lim > 0 ? resta(restam) : '');
    const meio = lim > 0 ? `${u} de ${lim}` : `${u}`;
    return `<div class="yt-cota${tom}">
      <div class="yt-cota-top"><span class="yt-cota-k">${esc(rotulo)}</span><b class="yt-cota-v">${esc(meio)}${unidade ? ` ${esc(unidade)}` : ''}</b>${dir ? `<span class="yt-cota-r">${esc(dir)}</span>` : ''}</div>
      <div class="yt-cota-bar" aria-hidden="true"><i style="width:${pct}%"></i></div>
    </div>`;
  }
  function cardCentral(e) {
    const C = e.central || {};
    if (!(C.gemini || {}).chave && !(C.claude || {}).chave) return '';  // sem chave nenhuma, não há o que dar aos apps
    const on = C.apps !== false, L = C.limites || {}, O = C.opcoes || {};
    const sel = (k, titulo, icone, un) => `<div class="campo">${rotulo('f-lim-' + k, icone, titulo)}<select id="f-lim-${k}" class="inp" data-ch-limite="${k}" aria-label="${titulo}">${(O[k] || []).map(n => `<option value="${n}"${n === L[k] ? ' selected' : ''}>${n} ${un}</option>`).join('')}</select></div>`;
    const U = C.usado || [], usados = U.map(u => `<li><b>${esc(u.nome)}</b><span>${CH_SERV[u.servico] || esc(u.servico)}</span><span class="t">${esc(quando(u.quando))}${u.hoje ? ` · ${u.hoje} ${u.hoje === 1 ? 'vez' : 'vezes'} hoje` : ''}</span></li>`).join('');
    // 1.146.0: faixas coloridas do maior uso hoje por app frente ao limite configurado (perguntas e pesquisas)
    const cotaCentral = (srv, rot, un) => {
      const lim = Number(L[srv]) || 0;
      if (!lim) return '';
      const top = U.filter(u => u.servico === srv && (u.hoje || 0) > 0).sort((a, b) => (b.hoje || 0) - (a.hoje || 0))[0];
      const u = top ? (top.hoje || 0) : 0;
      const unTxt = top ? `${un} (${top.nome})` : un;
      return faixaCota(rot, u, lim, unTxt);
    };
    const cotas = `${cotaCentral('gerar', 'Perguntas hoje', 'perguntas')}${cotaCentral('buscar', 'Pesquisas hoje', 'pesquisas')}`;
    return `<section class="card" id="central">${cab('plug', 'Chaves para os apps')}
      <div class="linha-sw" id="central-chave"><div>${tituloLinha('plug', 'Dividir com os outros apps')}<span>Eles usam o Claude e o Gemini daqui, sem colar a chave em cada um.</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="central-ligar" role="switch" aria-checked="${on}" aria-label="Dividir com os outros apps"></button></div>
      ${on ? `<div class="sub-op"><div class="sub-box">${cotas}<div class="como">${tituloLinha('gauge', 'Limite de cada app')}</div>${sel('gerar', 'Perguntas por dia', 'spark', 'perguntas')}${sel('buscar', 'Pesquisas por dia', 'globe', 'pesquisas')}${sel('transcrever', 'Falas por dia', 'mic', 'falas')}${sel('embeddings', 'Comparações de produto por minuto', 'gauge', 'vezes')}
        <details class="uso-ult ch-usado"${S.chUsado ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('clock', 'ic-s')}Quem usou${U.length ? ` (${U.length})` : ''}</summary><ul>${usados || '<li>Nenhum app usou.</li>'}</ul></details></div></div>` : ''}
    </section>`;
  }

  /* 1.38.0 (o padrão da família): o Falar, com os textos dos outros apps: Pronto para ouvir · Transcreve com…, a Fala para
     texto (Automático: nome, ou um motor do Home Assistant), Verificar de novo e, sem fala para texto, Como configurar. A
     escolhida vale para o microfone da Conversa e para os áudios do WhatsApp. */
  // 1.164.0: o Gemini, com a chave daqui, como mais um motor da lista; a frase aparece com ele escolhido, igual nos 8 apps
  const FALA_GOOGLE = 'O áudio vai para o Google. No nível grátis, o Google usa o áudio para melhorar os produtos dele.';
  function cardFalar(e) {
    const f = e.fala_tela || {}, w = e.fala || {}, escolha = e.fala_escolha || '', ops = f.opcoes || [];
    const st = f.pronta ? ['', 'Pronto para ouvir', `Transcreve com ${esc(f.nome || 'a fala para texto do Home Assistant')}.${f.escolha_sumiu ? ' O escolhido não foi encontrado: usando o automático.' : ''}`]
      : ['erro', 'Sem fala para texto', f.sem_motor ? 'Veja abaixo como ligar.' : esc(f.motivo || '')];
    // os áudios do WhatsApp (OGG) podem não servir no motor do microfone: só diz quando o WhatsApp está ligado e não dá
    const wa = (e.config || {}).whatsapp && f.pronta && w.pronta === false ? `<div class="status manual"><span><b>Áudios do WhatsApp</b> · ${esc(w.motivo || '')}</span></div>` : '';
    const auto = f.automatico ? `: ${esc(f.automatico)}` : '';
    return `<section class="card" id="falar">${cab('mic', 'Falar')}
      <p class="lead">Quem transforma a fala em texto, no microfone da Conversa e nos áudios do WhatsApp.</p>
      <div class="status ${st[0]}"><span><b>${st[1]}</b>${st[2] ? ` · ${st[2]}` : ''}</span></div>${wa}
      ${ops.length ? `<div class="campo">${rotulo('f-fala', 'mic', 'Fala para texto')}<select id="f-fala" class="inp" data-fala aria-label="Fala para texto">
        <option value=""${escolha ? '' : ' selected'}>Automático${auto}</option>${ops.map(o => `<option value="${esc(o.id)}"${o.id === escolha ? ' selected' : ''}>${esc(o.nome)}</option>`).join('')}</select>${escolha === 'correria.gemini' && !f.escolha_sumiu ? `<span class="dica">${FALA_GOOGLE}</span>` : ''}</div>` : ''}
      <button class="btn out larga" data-a="fala-verificar">${ic('refresh', 'ic-s')}Verificar de novo</button>
      ${f.pronta || f.fora ? '' : `<div class="como">${tituloLinha('info', 'Como configurar')}</div><ol class="passos">
        <li>Com o ${site('https://www.nabucasa.com/', 'Home Assistant Cloud')}, a fala para texto já vem pronta.</li>
        <li>Sem ele, instale o app Whisper e aceite a integração que o Home Assistant oferecer. Ele é de graça e roda em casa.</li>
        <li>Volte aqui, toque em Verificar de novo e escolha o motor na lista.</li></ol>`}
    </section>`;
  }

  // o conector MCP (para qualquer IA que aceite um, sem nome de marca na tela): o endereço, os pedidos esperando aprovação e quem está conectado
  /* 1.166.0 (CO-R41): o que cada IA conectada pode fazer, escolhido no pedido e trocado nos Conectados. Em Só ver, as
     ferramentas que gravam ou agem na casa nem aparecem para ela, e o servidor recusa a que ela chamar direto (o mcp.py) */
  const MCP_PODE = [['', 'Ver e mudar', 'nova', 'Lê os apps e faz o que você pedir.'], ['ver', 'Só ver', 'eye', 'Só lê os apps. Não muda nada.']];
  const mcpPode = (toque, id, nome, soVer, diz) => `<div class="chips-tempo mcp-pode" role="radiogroup" aria-label="O que ${esc(nome)} pode fazer">
        ${MCP_PODE.map(([v, txt, i]) => { const on = !!v === !!soVer; return `<button type="button" role="radio" aria-checked="${on}" class="chip${on ? ' on' : ''}" data-a="${toque}" data-v="${esc(id)}" data-pode="${v}"${diz ? ` aria-describedby="mcp-diz-${v || 'mudar'}-${esc(id)}"` : ''}>${ic(i, 'ic-s')}${txt}</button>`; }).join('')}
        ${diz ? MCP_PODE.map(([v, , , frase]) => `<span class="dica" id="mcp-diz-${v || 'mudar'}-${esc(id)}">${frase}</span>`).join('') : ''}</div>`;
  function cardMcp(e) {
    const m = e.mcp || {};
    const sw = `<div class="linha-sw"><div>${tituloLinha('plug', 'Ligar o conector')}<span>As IAs que você aprovar leem os apps e, se você deixar, mudam.</span></div>
        <button class="sw${m.ligado ? ' on' : ''}" data-a="mcp" role="switch" aria-checked="${!!m.ligado}" aria-label="Ligar o conector"></button></div>`;
    // 1.108.0: o lead diz para que serve (antes: «Os apps dentro de outras IAs, como um conector.»)
    const lead = 'Pergunte e peça aos apps de dentro de qualquer IA que aceite um conector MCP.';
    if (!m.ligado) return `<section class="card" id="mcp">${cab('plug', 'Conector MCP')}
      <p class="lead">${lead}</p>${sw}</section>`;
    // 1.169.0: aprovar e trocar o que a IA pode é de quem administra, como o servidor confere
    const dono = administra();
    const pedidos = (m.pedidos || []).map(p => `<div class="pedido"><div class="pedido-t"><b>${esc(p.nome)} quer se conectar</b><span>Código <b class="cod">${esc(p.codigo)}</b> · ${esc(p.host)}</span>${dono ? '' : '<span>Quem administra o Home Assistant aprova.</span>'}</div>
        ${dono ? mcpPode('mcp-pode', p.id, p.nome, (S.mcpVer || {})[p.id], true) : ''}
        ${dono ? `<div class="btns"><button class="btn out" data-a="mcp-recusar" data-v="${esc(p.id)}">${ic('x', 'ic-s')}Recusar</button><button class="btn pri" data-a="mcp-aprovar" data-v="${esc(p.id)}">${ic('check', 'ic-s')}Aprovar</button></div>` : ''}</div>`).join('');
    const C = m.conexoes || [], conexoes = C.map(c => `<div class="conexao"><span class="av">${esc((c.nome || '?').slice(0, 1).toUpperCase())}</span>
        <div class="conexao-t"><b>${esc(c.nome)}</b>${c.saiu ? `<span class="saiu">${esc(c.pessoa || 'Quem aprovou')} não está mais no Home Assistant, e esta IA não entra mais.</span>`
          : `<span>${[c.pessoa, c.usado ? 'usou ' + quando(c.usado) : ''].filter(Boolean).map(esc).join(' · ')}</span>`}</div>
        <button class="btn peq out" data-a="mcp-desconectar" data-v="${esc(c.id)}">${ic('unlink', 'ic-s')}Desconectar</button>${c.saiu || !dono ? '' : mcpPode('mcp-escolher', c.id, c.nome, c.so_ver)}</div>`).join('');
    // 1.166.0 (CO-R42): com duas ou mais, todas de uma vez; é de quem administra o Home Assistant, como o servidor confere
    const todas = C.length < 2 || !dono ? '' : S.confirma === 'mcp-todas'
      ? confirma('mcp-desconectar-todas', `Desconectar as ${C.length} IAs? Cada uma vai pedir para conectar de novo.`, 'unlink', 'Desconectar todas')
      : `<div class="dados-acoes"><button class="btn perigo" data-a="dados-pedir" data-v="mcp-todas">${ic('unlink', 'ic-s')}Desconectar todas</button></div>`;
    const w = e.webhook || {};  // 0.15.0: o endereço público e o certificado aqui também (antes: "Escreva o endereço público na aba WhatsApp")
    // 1.14.0: o endereço público do conector é dele (antes era o mesmo campo do webhook, nas duas abas)
    const publico = `<div class="campo">${rotulo('f-endereco-mcp', 'globe', 'Endereço da casa na internet')}
        <input id="f-endereco-mcp" class="inp" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" data-f="endereco_mcp" value="${esc(S.form.endereco_mcp != null ? S.form.endereco_mcp : (m.endereco || ''))}" placeholder="https://correria.casa-exemplo.com.br"></div>
      ${caminhoDeFora(e, `Sem certificado: instale o app ${DUCK()} com o Let's Encrypt (as IAs só conectam por https), ou use o túnel da ${NUVEM()}.`, { mcp: true })}`;
    const endereco = m.url ? `<div class="campo">${rotulo('f-mcp', 'plug', 'Endereço do conector')}<div class="copiar"><input id="f-mcp" class="inp" readonly value="${esc(m.url)}"><button class="btn peq out" data-a="copiar" data-v="f-mcp" aria-label="Copiar o endereço do conector">${ic('copy', 'ic-s')}Copiar</button></div></div>
      ${conexoes ? '' : `<ol class="passos"><li>Toque em <b>Copiar</b>.</li><li>Na IA, em Conectores, adicione um <b>conector personalizado</b> e cole o endereço que termina em <b>/mcp</b>.</li><li>Ao entrar, abre uma página com um <b>código</b>: aprove aqui o pedido com o mesmo código.</li></ol>`}`
      : '';
    // 0.16.3: tudo o que depende do conector (os pedidos, os endereços, os conectados e as Últimas mudanças) fica num
    // quadro recuado logo abaixo de Ligar o conector, dentro do cartão dele
    // 1.13.0: o túnel da Cloudflare (o app Cloudflared): sem abrir porta no roteador, na 443 dela (a operadora pode
    // bloquear a 443 de casa); o que vai no additional_hosts do app, pronto para copiar
    const t = w.tunel || {};
    // 1.139.0: o IP que o Supervisor sabe (antes, aberto pelo nome, «IP-do-Home-Assistant»)
    const ipHa = t.ip || (/^\d{1,3}(\.\d{1,3}){3}$/.test(location.hostname) ? location.hostname : 'IP-do-Home-Assistant');
    let hostPub = '';
    try { hostPub = m.endereco ? new URL(m.endereco).hostname : ''; } catch (_) { hostPub = ''; }
    const yaml = `- hostname: ${hostPub || 'correria.seu-dominio.com.br'}\n  service: http://${ipHa}:${t.porta || 8444}`;
    // 1.108.0: uma frase só, a mesma ligado ou não (o PADROES.md: embaixo de uma chave, o que o recurso faz)
    const tunel = `<div class="linha-sw"><div>${tituloLinha('cloud', 'Pelo túnel da Cloudflare')}<span>Para quando a operadora bloqueia a porta 443: entra pela Cloudflare, sem abrir porta no roteador.</span></div>
        <button class="sw${t.ligado ? ' on' : ''}" data-a="tunel" role="switch" aria-checked="${!!t.ligado}" aria-label="Pelo túnel da Cloudflare"></button></div>
      ${t.ligado ? `<div class="sub-op"><div class="sub-box"><div class="campo">${rotulo('f-tunel', 'code', 'No app Cloudflared, em Additional Hosts')}
        <textarea id="f-tunel" class="inp mono" rows="2" readonly data-size="off">${esc(yaml)}</textarea>
        <button class="btn peq out" data-a="copiar" data-v="f-tunel" aria-label="Copiar a configuração do túnel">${ic('copy', 'ic-s')}Copiar</button></div></div></div>` : ''}`;
    const R = e.registro_mcp || [];
    const mudancas = `<details class="uso-ult mudancas" id="mudancas"${S.mudAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('clock', 'ic-s')}Últimas mudanças (${R.length})</summary>
      ${listaMsgs(R, 'Nenhuma mudança.', 'mcp')}</details>`;
    return `<section class="card" id="mcp">${cab('plug', 'Conector MCP')}
      <p class="lead">${lead} O endereço, como o do ${DUCK()}, precisa abrir de fora, na porta 443. No roteador, mande a 443 para a ${w.porta}, ou ligue o túnel da ${NUVEM()}.</p>${sw}
      <div class="sub-op"><div class="sub-box">${pedidos}${publico}${tunel}${endereco}
        ${conexoes ? `<div class="lbl">${ic('users', 'ic-s')}Conectados</div>${conexoes}${todas}` : ''}
        ${mudancas}</div></div>
    </section>`;
  }

  const TIPO = { recebida: ['entra', 'Recebida'], enviada: ['sai', 'Enviada'], bloqueada: ['ban', 'Número sem cadastro'], erro: ['alert', 'Erro'], mcp: ['plug', 'Conector MCP'] };
  // limpar: o Limpar no fim da lista (1.158.0: no cabeçalho das Últimas mensagens, o título passava por baixo dele)
  function listaMsgs(R, vazio, limpar) {
    return R.length ? `<div class="msgs">${R.map(r => {
      const [icone, rot] = TIPO[r.tipo] || ['chat', r.tipo];
      return `<div class="msg ${esc(r.tipo)}"><span class="msg-ic" title="${rot}">${ic(icone, 'ic-s')}</span><div>
        <div class="msg-t"><b>${esc(r.quem)}${r.tipo === 'bloqueada' ? ' · sem cadastro' : ''}</b><time datetime="${esc(r.em)}">${horaCurta(r.em)}</time></div>
        <p>${esc(r.texto)}${r.app && r.tipo === 'mcp' ? ` <small>· ${esc(r.app)}</small>` : ''}</p></div></div>`;
    }).join('')}</div>
      <div class="dados-acoes"><button class="btn perigo" data-a="limpar" data-v="${limpar}">${ic('trash', 'ic-s')}Limpar</button></div>` : `<p class="vazio">${vazio}</p>`;
  }
  // as últimas mensagens do WhatsApp (as do conector ficam no cartão dele, 0.16.3)
  function cardMensagens(e) {
    const R = e.registro || [];
    return `<section class="card" id="mensagens">${cab('inbox', 'Últimas mensagens')}
      ${listaMsgs(R, 'Nenhuma mensagem.', 'whatsapp')}
    </section>`;
  }

  // um pedido de uma IA para conectar esperando: aparece no alto da conversa e das Opções (quem abriu o app só para aprovar).
  // 1.169.0: numa conversa com mensagens, embaixo da última, onde a tela abre (no alto, ficava fora da vista)
  function pendentes(e) {
    const n = ((e.mcp || {}).pedidos || []).length;
    if (!n || (S.tela === 'opcoes' && S.aba === 'mcp')) return '';
    return `<button class="aviso-topo" data-a="ir-mcp">${ic('plug', 'ic-s')}<span>${n === 1 ? esc(e.mcp.pedidos[0].nome) + ' quer se conectar' : n + ' pedidos para conectar'}</span>${ic('chev', 'ic-s')}</button>`;
  }
  /* 1.158.0 (a revisão final): o arquivo dos dados estragou. O app voltou sozinho à última versão boa (o aviso fica até alguém
     da casa tocar em Entendi) ou, sem nenhuma, não grava nada por cima até restaurar, importar ou começar do zero. O cartão
     fica no alto de onde o app começa (a Conversa ou, sem a IA, os Gráficos); numa conversa com mensagens, embaixo da última,
     que é onde a tela abre. */
  const naoAbriu = () => `Não consegui abrir os dados guardados. Nada foi apagado. ${administra() ? 'Restaure um backup ou importe um arquivo.' : 'Quem administra o Home Assistant pode restaurar uma versão.'}`;
  function avisoDados(e) {
    const d = e.dados || {};
    if (!d.nao_abriu && !d.voltou) return '';
    const dono = administra(), ver = (v, icone, nome) => `<button class="btn out" data-a="janela" data-v="${v}">${ic(icone, 'ic-s')}${nome}</button>`;
    return `<section class="card" id="dados-aviso">${cab('alert', 'Os dados não abriram')}
      <p class="lead">${d.nao_abriu ? naoAbriu() : `O arquivo ${esc(d.de || 'dos dados')} estragou. Voltei à versão de ${esc(dataCurta(d.voltou).replace(' ', ', '))}. O que mudou depois dela se perdeu.`}</p>
      ${d.nao_abriu ? (dono ? `<div class="dados-acoes">${ver('backups', 'archive-restore', 'Ver backups')}</div>` : '')
        : `<div class="dados-acoes${dono ? ' dois' : ''}"><button class="btn out" data-a="dados-entendi">${ic('check', 'ic-s')}Entendi</button>${dono ? ver('versoes', 'archive-restore', 'Ver versões') : ''}</div>`}</section>`;
  }
  function opcoes(e) {
    const aba = abasDe(e).some(([k]) => k === S.aba) ? S.aba : 'apps';
    const corpoDe = aba => aba === 'whatsapp' ? cardWhatsApp(e) + (e.config.whatsapp ? cardWebhook(e) + cardPessoas(e) + cardMensagens(e) : '') : aba === 'mcp' ? cardMcp(e)
      : aba === 'dados' ? cardDados(e) : aba === 'aparencia' ? cardTema() + cardCor(e) : aba === 'opcoes' ? cardQuadro(e) + (e.ia_on !== false ? cardResumo(e) + cardRondas(e) + cardConversas(e) : '') + cardAvisos(e) + cardTelaCheia(e) + cardAtalho(e) + cardAprovar(e)
        : cardApps(e) + cardIA(e) + (e.ia_on !== false ? cardMemoria() + cardFalar(e) + cardUso(e) : '') + cardChave(e, 'gemini') + cardChave(e, 'claude') + cardCentral(e) + cardCasa(e) + (e.cheia && e.youtube && e.youtube.ligado ? cardYouTube(e) : '') + cardNotebook(e) + cardGoogle(e) + cardSensores(e);  // 1.50.0: sem a IA, some o que é dela; 1.120.0: o YouTube
    // 1.60.0 (o dono: "botões de busca rápida de uma config, vale para todos os apps"): com algo escrito na busca, os cartões
    // de todas as abas, um embaixo do outro, e o filtro pelo texto de cada um
    const busca = !!semAcento(buscaTxt('config'));
    // 1.67.0 (o dono: "nas telas de configurações o abrir tudo e fechar vale para todas as abas"): por um instante (S.cfgTodas),
    // os cartões de todas as abas, e o Abrir tudo e o Fechar tudo tocam em todos
    const corpo = busca || S.cfgTodas ? abasDe(e).map(([k]) => corpoDe(k)).join('') : corpoDe(aba);
    // 0.15.0: o estado do WhatsApp só na aba dele (o MCP funciona sem o WhatsApp)
    return `${topoTela('Configurações', 'Mais')}
      ${pendentes(e)}
      ${campoBusca('config', 'Procurar', dobrarTudoB('.card > .rot').replace('<button ', '<button data-todas '))}
      ${busca ? '' : `<div class="abas-wrap"><nav class="abas" role="tablist" aria-label="Configurações">${abasDe(e).map(([k, n, i]) => `<button role="tab" aria-selected="${k === aba}" class="${k === aba ? 'on' : ''}" data-a="aba" data-v="${k}">${ic(i, 'ic-s')}<span>${n}</span></button>`).join('')}</nav>
        <span class="abas-fim esq" aria-hidden="true">${ic('back', 'ic-s')}</span><span class="abas-fim dir" aria-hidden="true">${ic('chev', 'ic-s')}</span></div>`}
      <div class="cfg-grade">${corpo}</div>`;
  }
  // Mais, um menu como nos outros apps: Configurações e, por último, Sobre (cada um na sua tela)
  function telaMais() {
    const linha = (a, icone, titulo, txt) => `<button class="linha" data-a="${a}"><span class="rot-ic">${ic(icone)}</span><span class="linha-t"><b>${titulo}</b><small>${txt}</small></span>${ic('chev', 'ic-s chev')}</button>`;
    // 1.52.0: com a IA ligada, o Agora é a primeira linha; sem ela, é onde o app abre (o ‹ volta para ele)
    // 1.61.0 (o dono: "renomear de Agora para Gráficos")
    // 1.68.0 (o dono: "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais, ajustar isto em
    // todos os apps"): com a barra lateral à vista (lateral(), que o DESK desenha de novo), os Gráficos ficam só nela. 1.73.0 (o
    // dono: "renomear para minhas rondas, e acho que você tirou da tela mais a aba rondas, que é onde configura as rondas"): a
    // linha da barra lateral é a escolha da ronda (Roteiros; 1.137.1, antes Minhas rondas); as Rondas do Mais (a configuração) ficam também no computador
    const lado = lateral(), comIA = iaOn(S.e), rondas = S.e && S.e.apps.length && rondasOn(S.e);
    return `${topoTela('Mais', lado ? '' : comIA ? 'Conversa' : 'Gráficos')}
      <section class="card linha-card mais-menu">${comIA && !lado ? linha('tela-agora', 'chart', 'Gráficos', 'Os apps, o tempo, a energia e os sensores.') : ''}${rondas ? linha('tela-rondas', 'ronda', 'Rondas', 'Os roteiros pelos apps e o aviso de cada um.') : ''}${rondas && !lado ? linha('tela-relatorio', 'relatorio', 'Relatório', 'Histórico das rondas, atrasos e PDF.') : ''}${quadrosOn(S.e) ? linha('tela-quadros', 'gauge', 'Quadros', 'Os sensores, o tempo e o placar dos Gráficos.') : ''}${linha('opcoes', 'gear', 'Configurações', 'Integrações, WhatsApp, MCP, dados e aparência.')}
        ${linha('sobre', 'info', 'Sobre', 'CorrerIA Code, os apps e o GitHub.')}</section>
      <p class="mais-ver"><b>Correr<span class="ia">IA</span></b><small>v${esc((S.e && S.e.versao) || '')} · Pergunte e peça a qualquer app, na Conversa ou no WhatsApp.</small></p>`;  // 1.63.1 (o dono: "Coloca a versão e objetivo e não coisas técnicas"): o nome, a versão e o que o app é
  }

  /* ---------- 1.107.0: Relatório das rondas (tela + Baixar PDF) */
  /* 1.159.0 (o dono: "filtros por data também precisam de um Outro"; o PADROES.md, «O mesmo Período nos Gráficos e no
     Relatório»): os nomes da família, na ordem dela, em botões, e no fim o Outro, com o De e o Até (S.rel.de e S.rel.ate,
     AAAA-MM-DD; o S.rel.cal é o mês aberto de um dos dois: {lado, mes, meses}) */
  const REL_PERIODOS = [['7d', 'Últimos 7 dias'], ['mes', 'Este mês'], ['mes-passado', 'Mês passado'], ['30d', 'Últimos 30 dias'], ['90d', 'Últimos 3 meses'], ['tudo', 'Tudo']];
  const isoDia = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const diaBR = iso => iso.split('-').reverse().join('/');
  const mesMais = (ym, n) => { const [y, m] = ym.split('-').map(Number); return isoDia(new Date(y, m - 1 + n, 1)).slice(0, 7); };
  /* O mês no desenho da família (o do InventarIA e o do GerencIA), nunca a janela de data do navegador: as setas trocam o
     mês, e o nome dele mostra os meses do ano, para uma data longe. c: o S.rel.cal; valor: o dia escolhido; ate: o último
     dia que dá para escolher */
  function calendario(c, valor, ate) {
    const [y, m] = c.mes.split('-').map(Number), hoje = isoDia(new Date()), dois = n => String(n).padStart(2, '0');
    const seta = (n, nome, pode) => `<button type="button" class="bt-icone peq" data-a="cal-mes" data-v="${n}" aria-label="${nome}"${pode ? '' : ' disabled'}>${ic(n < 0 ? 'back' : 'chev', 'ic-s')}</button>`;
    const alto = (n, titulo, diz, volta, vai, pode) => `<div class="tcal-h">${seta(-n, volta, true)}<button type="button" class="tcal-t" data-a="cal-meses" aria-live="polite" aria-label="${titulo}: ${diz}">${titulo}</button>${seta(n, vai, pode)}</div>`;
    const classe = (k, on, hj) => `${k}${on ? ' on' : ''}${hj ? ' hoje' : ''}`;
    if (c.meses) {
      return `<div class="tcal ${c.lado}" role="group" aria-label="Escolher o mês">${alto(12, String(y), 'voltar aos dias', 'Ano anterior', 'Próximo ano', y < Number(ate.slice(0, 4)))}
        <div class="tcal-m">${['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'].map((nome, k) => { const x = `${y}-${dois(k + 1)}`; return `<button type="button" class="${classe('tcal-mes', x === valor.slice(0, 7), x === hoje.slice(0, 7))}" data-a="cal-ir" data-v="${x}"${x > ate.slice(0, 7) ? ' disabled' : ''}>${nome}</button>`; }).join('')}</div></div>`;
    }
    const nome = new Date(y, m - 1, 1).toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' }), titulo = nome[0].toUpperCase() + nome.slice(1);
    const dias = Array.from({ length: new Date(y, m, 0).getDate() }, (_, k) => `${c.mes}-${dois(k + 1)}`);
    return `<div class="tcal ${c.lado}" role="group" aria-label="Escolher a data">${alto(1, titulo, 'escolher o mês e o ano', 'Mês anterior', 'Próximo mês', c.mes < ate.slice(0, 7))}
      <div class="tcal-g">${['D', 'S', 'T', 'Q', 'Q', 'S', 'S'].map(d => `<span class="tcal-w" aria-hidden="true">${d}</span>`).join('')}${'<span></span>'.repeat(new Date(y, m - 1, 1).getDay())}${dias.map((x, k) => `<button type="button" class="${classe('tcal-d', x === valor, x === hoje)}" data-a="cal-dia" data-v="${x}" aria-pressed="${x === valor}" aria-label="${diaBR(x)}"${x > ate ? ' disabled' : ''}>${k + 1}</button>`).join('')}</div></div>`;
  }
  function campoPeriodo() {
    const R = S.rel;
    const chip = (v, txt, icone) => `<button role="radio" aria-checked="${R.periodo === v}" class="chip${R.periodo === v ? ' on' : ''}" data-a="rel-periodo" data-v="${v}">${ic(icone, 'ic-s')}${txt}</button>`;
    const lado = (v, txt) => `<button type="button" class="chip" id="rel-${v}" data-a="rel-dia" data-v="${v}" aria-expanded="${!!R.cal && R.cal.lado === v}">${ic('calendar', 'ic-s')}${txt} ${diaBR(R[v])}</button>`;
    return `<div class="campo">${tituloLinha('calendar', 'Período')}
        <div class="chips-tempo rel-per" id="rel-periodo" role="radiogroup" aria-label="Período">${REL_PERIODOS.map(([v, txt]) => chip(v, txt, 'calendar')).join('')}${chip('outro', 'Outro', 'nova')}</div>
        ${R.periodo !== 'outro' ? '' : `<div class="sub-box rel-datas"><div class="chips-tempo" role="group" aria-label="As datas do período">${lado('de', 'De')}${lado('ate', 'Até')}${R.cal ? calendario(R.cal, R[R.cal.lado], isoDia(new Date())) : ''}</div></div>`}</div>`;
  }
  /* 1.167.0 (o dono, com o print de um Filtros numa caixa fechada: "nao deveria ser assim a lsita, deveria aparecer todas na
     tela, conforme padrão"): a Ronda em botões, todas à vista, com Todas na frente; com uma só, não há o que escolher */
  function campoRonda(opcoes) {
    if (opcoes.length < 2 && !S.rel.ronda) return '';
    const chip = (v, nome, icone) => `<button role="radio" aria-checked="${S.rel.ronda === v}" class="chip${S.rel.ronda === v ? ' on' : ''}" data-a="rel-ronda" data-v="${esc(v)}">${ic(icone, 'ic-s')}<span>${esc(nome)}</span></button>`;
    return `<div class="campo">${tituloLinha('ronda', 'Ronda')}
        <div class="chips-tempo rel-qual" id="rel-ronda" role="radiogroup" aria-label="Ronda">${chip('', 'Todas', 'layers')}${opcoes.map(o => chip(o.id, o.nome, 'ronda')).join('')}</div></div>`;
  }
  /* 1.110.0 (o dono, com o print do Relatório de rondas: "opção de mostrar histórico, desmarcado por padrão"): a chave
     Mostrar histórico (o Mostrar itens dos outros apps), guardada no aparelho; desligada, a tela e o PDF sem o Histórico */
  const REL_HIST = 'correria.relHistorico';
  const relHist = () => guardada(REL_HIST) === '1';
  const REL_FECHADO = 'correria.relFiltrosFechado', relFechado = () => { const v = guardada(REL_FECHADO); return v === null ? !lateral() : v === '1'; };
  function relatorioQuery() {
    const q = new URLSearchParams();
    q.set('periodo', S.rel.periodo || '30d');
    if (S.rel.periodo === 'outro') { q.set('de', S.rel.de); q.set('ate', S.rel.ate); }
    if (S.rel.ronda) q.set('ronda', S.rel.ronda);
    q.set('historico', relHist() ? '1' : '0');
    const hex = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
    if (/^#[0-9a-f]{6}$/i.test(hex)) q.set('cor', hex);
    return q.toString();
  }
  function trocarHist() {
    guardar(REL_HIST, relHist() ? '0' : '1');
    carregarRelatorio(true);
    render();
  }
  function carregarRelatorio(forcar) {
    const qs = relatorioQuery();
    if (!forcar && S.rel.qs === qs && (S.rel.dados || S.rel.lendo)) return;
    S.rel.qs = qs; S.rel.lendo = true; veio('relatorio');
    if (S.tela === 'relatorio') render();
    api.relatorio(qs).then(r => { if (S.rel.qs === qs) { S.rel.dados = paraVer(r); S.rel.lendo = false; if (S.tela === 'relatorio') render(); } })
      .catch(err => { if (S.rel.qs === qs) { FALTOU.relatorio = err; S.rel.lendo = false; if (S.tela === 'relatorio') render(); } });
  }
  /* 1.127.0 (o dono, à análise das IAs: «pode fazer o 1, 2, 3, 4, 5, 6»): os gráficos da casa também no Relatório (e no PDF),
     os mesmos dos Gráficos (a mesma leitura, api/casa/graficos, guardada 10 minutos), os cinco, depois do Por pessoa; são os
     números de agora, e o período e a ronda não mudam eles */
  // 1.137.0 (o dono, com o print: "trirar esse texto perdido aqui"): sem a nota «Gráficos da casa» em cima
  /* 1.166.0 (o dono: "RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS"): os cartões do Relatório, na ordem da Ordem
     dos cartões dele (relatorio.ordem e relatorio.ocultos, para a casa toda); o PDF segue a mesma (o em_ordem do relatorio.py).
     O que não tem nada neste período fica na janela, para dar para pôr no lugar. A chave do Histórico é a do Mostrar histórico
     do Filtros, a mesma deste aparelho: uma chave só para a mesma coisa. */
  function cartoesRelatorio(e, d) {
    const G = e.relatorio || { ordem: [], ocultos: [] }, oc = new Set(G.ocultos), r = d.resumo;
    const cartao = (id, icone, nome, tem, html, mais) => ({ id, ic: icone, nome, off: oc.has(id), sub: tem ? '' : 'Sem nada neste período', html: tem ? html : null, ...mais });
    const barras = (id, icone, titulo, lista) => cartao(id, icone, titulo, lista.length, () => {
      const mx = Math.max(1, ...lista.map(x => x.vezes));
      return `<section class="card" id="rel-${id}">${cab(icone, titulo)}<div class="rel-bars">${lista.map(x => `<div class="rel-bar">
          <div class="rel-bar-top"><b>${esc(x.nome)}</b><span>${x.vezes}x${x.ultima ? ` · ${esc(x.ultima.slice(0, 10))}` : ''}</span></div>
          <div class="rel-track"><i class="rel-fill" style="width:${Math.max(4, Math.round((x.vezes / mx) * 100))}%"></i></div></div>`).join('')}</div></section>`;
    }, { grafico: true });
    return ordenarCartoes([
      cartao('resumo', 'gauge', 'Resumo', true, () => `<section class="card" id="rel-resumo">${cab('gauge', 'Resumo', '', 'Resumo do relatório')}<div class="rel-kpis">
          <div class="rel-kpi"><span class="rel-kpi-ic">${ic('ronda', 'ic-s')}</span><span>Rondas feitas</span><b>${r.feitas}</b><small>${r.perguntas} ${r.perguntas === 1 ? 'etapa' : 'etapas'}</small></div>
          <div class="rel-kpi${r.atrasadas ? ' perigo' : ''}"><span class="rel-kpi-ic">${ic('alert', 'ic-s')}</span><span>Atrasadas</span><b>${r.atrasadas}</b><small>${r.atrasadas === 1 ? 'precisa de atenção' : r.atrasadas ? 'precisam de atenção' : r.com_prazo ? 'tudo em dia' : 'nenhum prazo vencido'}</small></div>
          <div class="rel-kpi${r.com_prazo ? ' com-anel' : ''}"><span class="rel-kpi-ic">${ic('check', 'ic-s')}</span><span>Em dia</span><b>${r.em_dia}</b>${r.com_prazo ? anel(r.em_dia, r.com_prazo, r.atrasadas ? 'bad' : '') : ''}<small>${r.com_prazo ? `de ${r.com_prazo} com prazo` : 'nenhuma com prazo'}</small></div>
          <div class="rel-kpi"><span class="rel-kpi-ic">${ic('casa', 'ic-s')}</span><span>Cômodos</span><b>${r.comodos}</b><small>checados no período</small></div>
        </div></section>`),
      cartao('atrasadas', 'alert', 'Rondas atrasadas', d.atrasadas.length, () => `<section class="card" id="rel-atras">${cab('alert', 'Rondas atrasadas')}<ul class="rel-list">${d.atrasadas.map(a => `<li class="atras"><span class="rel-m"><b>${esc(a.nome)}${a.onde ? ` — ${esc(a.onde)}` : ''}</b><small>Prazo: ${a.prazo} ${a.prazo === 1 ? 'dia' : 'dias'}</small></span><span class="rel-r">${a.dias == null ? 'nunca feita' : `há ${a.dias} dias`}</span></li>`).join('')}</ul></section>`),
      barras('rondas', 'ronda', 'Por ronda', d.por_ronda),
      barras('comodos', 'casa', 'Por cômodo', d.por_comodo),
      barras('pessoas', 'users', 'Por pessoa', d.por_pessoa.length > 1 ? d.por_pessoa : []),
      ...(S.casaG || []).map(g => cartao('casa:' + g.id, CASA_IC[g.id] || 'chart', g.titulo, true, () => cardCasaG(g), { grafico: true })),
      cartao('historico', 'clock', 'Histórico', true, () => (d.historico.length ? `<section class="card" id="rel-hist">${cab('clock', `Histórico (${d.historico_total})`)}<ul class="rel-list">${d.historico.map(h => `<li><span class="rel-m"><b>${esc(h.nome)}${h.onde ? ` · ${esc(h.onde)}` : ''}</b><small>${esc(h.pessoa)}${h.perguntas ? ` · ${h.perguntas} etapas` : ''}</small></span><span class="rel-r">${esc(h.quando)}</span></li>`).join('')}</ul></section>` : '<section class="card"><p class="vazio">Nenhuma ronda concluída nesse período.</p></section>'), { off: !relHist(), nota: 'Só neste aparelho' }),
    ], G.ordem);
  }
  // 1.142.0 (o dono, com o print do Relatório: «Tirar opção de retrair, relatório não deve ter essa opção»): os cartões do
  // Relatório sem a seta, como na Prévia do quadro (o semDobra)
  function telaRelatorio() { semDobra = true; try { return telaRelatorioCorpo(); } finally { semDobra = false; } }
  function telaRelatorioCorpo() {
    if (S.casaG === undefined && S.e && S.e.apps.length) { S.casaG = null; carregarCasa(); }
    const d = S.rel.dados, opcoes = (d && d.opcoes) || [], qs = relatorioQuery();
    // 1.160.4 (o dono, com o print do Relatório: "cade opção de retrair? só dos filtros no caso dos relatórios"; "e o baixar pdf deve estar fora do retrair"; "igual o gerencia"):
    // o que se escolhe fica no Filtros, que fecha pelo título (o aparelho lembra; de início, fechado só no celular)
    const fechado = relFechado(), per = REL_PERIODOS.find(([k]) => k === S.rel.periodo);
    const val = [per ? per[1] : `${diaBR(S.rel.de)} a ${diaBR(S.rel.ate)}`, (opcoes.find(o => o.id === S.rel.ronda) || {}).nome, relHist() && 'com o histórico'].filter(Boolean).join(', ');
    // 1.167.0: com todos os cartões escondidos, o PDF sairia vazio: o Baixar PDF fica apagado
    const visiveis = d ? cartoesRelatorio(S.e, d).filter(x => x.html && !x.off) : [], pdf = ic('baixar', 'ic-s') + 'Baixar PDF';
    const filtros = `<div class="rel-tools"><div class="alto-card"><div class="agrupar${fechado ? ' fechado' : ''}"><button type="button" class="agrupar-l" id="rel-filtros" tabindex="-1" data-a="rel-filtros" aria-expanded="${!fechado}">${ic('sliders-horizontal', 'ic-s')}<span>Filtros</span>${fechado ? `<span class="agrupar-val">· ${esc(val)}</span>` : ''}${ic('chev', 'ic-s seta')}</button>
      ${fechado ? '' : `<div class="rel-fil">${campoPeriodo()}
        ${campoRonda(opcoes)}
        <button type="button" class="btn out rel-sw" data-a="rel-hist" role="switch" aria-checked="${relHist()}"><span class="rel-sw-l">${ic('clock', 'ic-s')}<span>Mostrar histórico</span></span><span class="sw${relHist() ? ' on' : ''}" aria-hidden="true"></span></button></div>`}</div></div>
      ${d && !visiveis.length ? `<button type="button" class="btn pri" disabled>${pdf}</button>` : `<a class="btn pri" href="api/relatorio.pdf?${esc(qs)}" download="correria-rondas.pdf">${pdf}</a>`}</div>`;
    let corpo = '';
    if (FALTOU.relatorio) corpo = cardDeNovo('relatorio');
    // 1.111.0 (o dono: "conforme eu vou mudando os filtros ele vai pipocando a tela"): o esqueleto só na primeira vez; ao
    // filtrar, o relatório de antes fica, apagado (.lendo), até o novo chegar
    else if (!d) corpo = '<section class="card"><p class="sr-only">Montando relatório das rondas…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:42%"></div><div class="skel-bar" style="width:92%"></div><div class="skel-bar" style="width:70%"></div></div></section>';
    else {
      const r = d.resumo;
      /* 1.108.0 (o dono: "e o relatório do correria que parece estar mais fora do padrão"; o PADROES.md, «Relatórios»):
         o cabeçalho dos relatórios dos apps, como o do InventarIA: o cartão com a faixa na cor do app, o ícone, Correr**IA**
         · o que é o app, o título, a contagem e quando; os números; e, no fim, a marca da CorrerIA Code como no Sobre */
      const agora = new Date(), dd = n => String(n).padStart(2, '0');
      const quando = `${dd(agora.getDate())}/${dd(agora.getMonth() + 1)}/${agora.getFullYear()} às ${dd(agora.getHours())}:${dd(agora.getMinutes())}`;
      const contagem = `${r.feitas} ${r.feitas === 1 ? 'ronda feita' : 'rondas feitas'}`;
      // 1.137.0 (o dono, com o print do Relatório: "não está otimizado para 2 colunas igual os outros apps"): os gráficos
      // (Por ronda, Por cômodo, Por pessoa e os da casa) na grade dos Gráficos, em duas colunas no computador (o mosaico);
      // 1.166.0: os que ficam seguidos na Ordem dos cartões, na mesma grade
      const blocos = [];
      visiveis.forEach(x => {
        const ult = blocos[blocos.length - 1];
        if (x.grafico && ult && ult.grade) ult.html += x.html(); else blocos.push({ grade: !!x.grafico, html: x.html() });
      });
      const falta = casaErro(), grades = blocos.map(b => b.grade), cartoes = blocos.map((b, i) => (b.grade ? `<div class="ag-grade"${i === grades.indexOf(true) ? ' id="rel-graficos"' : ''}>${b.html}</div>` : b.html));
      if (falta) cartoes.splice(grades.includes(true) ? grades.lastIndexOf(true) + 1 : cartoes.length, 0, falta);
      corpo = `<header class="card rel-cab">${ICONE_APP}<div class="rel-cab-t"><p class="rel-app"><span class="sb-wm">Correr<span>IA</span></span> · os apps na Conversa, no WhatsApp e em outras IAs</p>
        <h2 class="rel-tit">Relatório</h2>
        <p class="rel-meta">${d.ronda ? `${esc(d.ronda_nome)} · ` : ''}${contagem} · ${esc(d.periodo.texto)} · ${quando}</p></div></header>
        ${cartoes.join('') || `<section class="card" id="rel-nada"><p class="vazio">${SEM_CARTOES}</p></section>`}
        <footer class="rel-marca"><span class="rel-raio" aria-hidden="true">${ic('zap')}</span><span><b class="sb-wm">Correr<span>IA</span> Code</b><small>desenvolvimento de softwares</small></span></footer>${botaoOrdem('rel')}`;
      // cada bloco do relatório de antes (o cabeçalho, os cartões e a marca, filhos do #app) com o .lendo e o aria-busy
      if (S.rel.lendo) corpo = corpo.replace(/<(header|section|footer) class="/g, '<$1 aria-busy="true" class="lendo ');
    }
    return `${topoTela('Relatório', lateral() ? '' : 'Mais')}${filtros}${corpo}`;  // 1.139.0: só «Relatório», como na barra
  }

  /* ---------- 1.52.0 (o dono: "tirar fora a parte de conversas se não usar IA, colocar algumas coisas do tipo agora com os
     dados da tela cheia, para que o correria vire uma centralzinha de infos"): a tela Agora. Sem a IA, é onde o app abre; com
     ela, a primeira linha do Mais. No alto, Hoje nos apps (a ferramenta agora de cada app); depois as listas ligadas do Quadro,
     as mesmas da Tela cheia (o Tempo, a energia, o Placar e as listas de sensores). Lê de novo a cada 30 s. */
  const AGORA_MS = 30000;
  let agoraLendo = false, agTentou = 0;
  function carregarAgora(novo) {
    if (agoraLendo) return;
    agoraLendo = true; agTentou = Date.now();
    pedir('agora' + (novo ? '?novo=1' : ''), { cache: 'no-store', priority: 'low' })
      .then(r => { S.ag = paraVer(r); S.agEm = Date.now(); veio('agora'); })
      .catch(err => { if (S.ag && !FALTOU.agora) toast(err.message); FALTOU.agora = err; })  // 1.158.0: com os de antes na tela, avisa uma vez
      .finally(() => { agoraLendo = false; if (naAgora()) render(); });
  }
  const naAgora = () => !!S.e && (S.tela === 'agora' || (!S.tela && !iaOn(S.e)));
  // pelo id (resolvia) ou pelo nome (ResolvIA); as etapas e as ferramentas da casa vêm com o nome Home Assistant
  const icApp = id => {
    const n = String(id || '-').toLowerCase();
    return ['casa', 'home assistant'].includes(n) ? 'casa' : (PRODUTOS.find(p => p[0].toLowerCase() === n || p[1].toLowerCase().startsWith(n)) || [])[2] || 'layers';
  };
  // 1.135.0: de, a escala da linha (a bateria e a umidade vão de 0 a 100), em vez do maior do quadro
  const barra = (n, max, de) => { const t = de > 0 ? de : max; return n != null && t > 0 ? `<span class="ag-bar" aria-hidden="true"><i style="width:${Math.max(2, Math.min(100, Math.round((n / t) * 100)))}%"></i></span>` : ''; };
  // 1.53.0 (o dono: "faltou ícones… o ícone da lista de compras, ícone do remédio"): o que é cada linha (o tipo que o app
  // manda no agora) vira o ícone; sem o tipo (um app de antes), o ícone do app
  const TIPO_IC = { remedio: 'pill', rotina: 'spray-can', conta: 'receipt', manutencao: 'wrench', evento: 'calendar', tarefa: 'list-checks',
    lista: 'list-checks', compras: 'cart', repor: 'refresh', consumivel: 'package', garantia: 'shield', fatura: 'mail', aviso: 'alert',
    beneficio: 'gift', oportunidade: 'chart', saldo: 'wallet', bloco: 'book-open', serie: 'tv', filme: 'clapperboard', jogo: 'gamepad', livro: 'book',
    horas: 'clock', nota: 'receipt', novidade: 'sparkles', recall: 'alert' };
  /* 1.160.4 (o dono: "nada de dentro dos gráficos opção de clicar, gráfico é gráfico"): sem o Abrir, aqui e nos gráficos da casa.
     1.137.0 (o dono, com o print do Adicionar nas Horas de dezembro: "gráfico só deve mostrar e não dar opção de alterar
     algo"): a linha do Hoje nos apps sem o Adicionar da 1.105.0, e sem o Em dia (o dono: "pode tirar essa info daqui") */
  function cardHojeApps(A) {
    const app = a => `<div class="ag-app" data-app="${esc(a.app)}"><div class="ag-app-h"><span class="rot-ic">${ic(icApp(a.app))}</span><b>${marcaNome(a.nome)}</b></div>
      <ul class="ag-linhas">${a.linhas.map(l => `<li${l.tom ? ` class="${l.tom}"` : ''}><span class="ag-l-ic" aria-hidden="true">${ic(TIPO_IC[l.tipo] || icApp(a.app))}</span><span class="ag-t">${esc(l.texto)}</span>${l.detalhe ? `<small>${esc(l.detalhe)}</small>` : ''}</li>`).join('')}</ul>
      ${a.total > a.linhas.length ? `<p class="ag-mais">e mais ${a.total - a.linhas.length}</p>` : ''}</div>`;
    // 1.79.0 (o dono: "hoje nos apps quebrar em duas colunas quando tela grande"): os apps na .ag-apps-cols (.duas com dois
    // ou mais), que o CSS põe em duas colunas no computador
    // 1.170.1: o app que não respondeu sumia daqui sem uma palavra
    const falta = A.sem_resposta ? `<p class="cg-${A.apps.length ? 'falta' : 'vazio'}">${ic('info', 'ic-s')}${esc(A.sem_resposta)}</p>` : '';
    return `<section class="card" id="ag-apps">${cab('layers', 'Hoje nos apps')}
      ${A.apps.length ? `<div class="ag-apps-cols${A.apps.length > 1 ? ' duas' : ''}">${A.apps.map(app).join('')}</div>` : ''}${falta}</section>`;
  }
  /* 1.137.0 (o dono: "nos gráficos do correria deixa o placar naquele modelo padrão bonitão"): o desenho do placar da
     CronologIA (o _renderPlacarNow): com duas pessoas, o duelo (a inicial na bolinha, a coroa em quem está na frente, os pontos
     grandes e a barra de cabo de guerra); com mais, o ranking; embaixo, quem está na frente e por quantos pontos. As cores são
     as do CorrerIA, uma por pessoa, na ordem da CronologIA. 1.76.0: o compacto (o dono: "para se eu quiser usar em um quadro
     menor, ele caber"): o ranking, sem a linha de baixo nem o prêmio */
  const COR_PESSOA = ['var(--accent)', '#5b8def', '#3fbf8f', '#b07cf0', '#e86f9a', '#4fb3d9', '#d9a441', '#8a94a2'];
  function cardPlacarAgora(p) {
    const P = p.placar, comp = p.tamanho === 'compacto', cor = i => COR_PESSOA[i % COR_PESSOA.length];
    const gente = P.pessoas.map((x, i) => ({ ...x, i })), ord = [...gente].sort((a, b) => b.pontos - a.pontos);
    const lider = /^(empate|ningu)/i.test(P.lider || '') ? '' : P.lider || '';
    const av = (x, grande) => `<span class="pl-av${grande ? ' xl' : ''}" aria-hidden="true">${esc((x.nome.trim()[0] || '?').toUpperCase())}${grande && x.nome === lider ? `<span class="pl-coroa">${ic('coroa')}</span>` : ''}</span>`;
    let corpo;
    if (!comp && gente.length === 2) {
      const [a, b] = gente, lo = Math.min(0, a.pontos, b.pontos), vao = a.pontos - lo + (b.pontos - lo), parte = vao ? (a.pontos - lo) / vao : 0.5;
      const lado = x => `<div class="pl-lado${x.nome === lider ? ' lider' : ''}" style="--c:${cor(x.i)}">${av(x, true)}<b class="pl-nome">${esc(x.nome)}</b><span class="pl-pts">${esc(String(x.pontos))}</span></div>`;
      corpo = `<div class="pl-duelo">${lado(a)}<span class="pl-x" aria-hidden="true">×</span>${lado(b)}</div>
        <div class="pl-cabo" style="--a:${cor(0)};--b:${cor(1)}" role="img" aria-label="${esc(a.nome)} ${a.pontos} pontos, ${esc(b.nome)} ${b.pontos} pontos"><span style="width:${(parte * 100).toFixed(1)}%"></span></div>`;
    } else {
      const max = Math.max(1, ...gente.map(x => x.pontos));
      corpo = `<ul class="pl-rank">${ord.map((x, n) => `<li${x.nome === lider ? ' class="lider"' : ''} style="--c:${cor(x.i)}"><span class="pl-n">${n + 1}</span>${av(x)}<span class="pl-m"><b>${esc(x.nome)}</b><span class="pl-bar" aria-hidden="true"><i style="width:${Math.max(0, (x.pontos / max) * 100).toFixed(1)}%"></i></span></span><span class="pl-pts">${esc(String(x.pontos))}</span></li>`).join('')}</ul>`;
    }
    const dif = ord[1] ? ord[0].pontos - ord[1].pontos : 0;
    const pe = comp ? '' : lider ? `${ic('coroa', 'ic-s')}<span><b>${esc(lider)}</b> na frente${dif > 0 ? ` por ${dif} ${dif === 1 ? 'ponto' : 'pontos'}` : ''}</span>`
      : /^empate/i.test(P.lider || '') ? '<span>Empatados</span>' : /^ningu/i.test(P.lider || '') ? '<span>Ninguém pontuou</span>' : '';
    return `<section class="card ag-pag${comp ? ' compacto' : ''}" id="ag-${esc(p.id)}">${cab('trofeu', esc(p.titulo), P.periodo ? `<small class="ag-sub">${esc(P.periodo)}</small>` : '')}
      ${corpo}${pe ? `<p class="pl-pe">${pe}</p>` : ''}${P.premio && !comp ? `<p class="ag-premio">${ic('trofeu', 'ic-s')}${esc(P.premio)}</p>` : ''}</section>`;
  }
  // 1.53.0 (o dono: "deixa com cara de previsão do tempo mesmo"): a condição do Home Assistant vira o ícone; de noite, o
  // céu limpo é a lua
  const TEMPO_IC = { sunny: 'sun', 'clear-night': 'moon', partlycloudy: 'cloud-sun', cloudy: 'cloud', fog: 'cloud-fog', rainy: 'cloud-rain',
    pouring: 'cloud-rain', 'lightning-rainy': 'cloud-lightning', lightning: 'cloud-lightning', snowy: 'cloud-snow', 'snowy-rainy': 'cloud-snow',
    hail: 'cloud-snow', windy: 'wind', 'windy-variant': 'wind', exceptional: 'alert' };
  const grau = n => (n == null ? '' : `${n}°`);
  function cardTempo(p) {
    const T = p.tempo, a = T.agora, hoje = T.dias[0] && T.dias[0].nome === 'Hoje' ? T.dias[0] : null;
    const extra = [a.sensacao != null && a.sensacao !== a.temp ? `Sensação de ${a.sensacao}°` : '', a.umidade != null ? `Umidade ${a.umidade}%` : '',
      a.vento != null ? `Vento ${a.vento} ${esc(a.vento_un || 'km/h')}` : ''].filter(Boolean);
    const dia = d => `<li${d.chuva >= 50 ? ' class="chove"' : ''}><span class="tp-dia">${esc(d.curto)}</span><span class="tp-dic" title="${esc(d.texto)}">${ic(TEMPO_IC[d.cond] || 'cloud')}</span>
        <span class="tp-mx">${grau(d.max)}</span><span class="tp-mn">${grau(d.min)}</span><span class="tp-ch">${d.chuva ? `${ic('droplet', 'ic-s')}${d.chuva}%` : ''}</span></li>`;
    return `<section class="card ag-pag ag-tempo" id="ag-${esc(p.id)}">${cab(TEMPO_IC[a.cond] || 'sun', esc(p.titulo))}
      <div class="tp-agora"><span class="tp-ic" aria-hidden="true">${ic(TEMPO_IC[a.cond] || 'cloud')}</span>
        <div class="tp-num"><b>${a.temp != null ? `${a.temp}<small>${esc(T.un)}</small>` : '–'}</b><span>${esc(a.texto)}</span></div>
        ${hoje && (hoje.max != null || hoje.min != null) ? `<div class="tp-hoje"><span aria-label="Máxima">${ic('seta-cima', 'ic-s')}${grau(hoje.max)}</span><span class="mn" aria-label="Mínima">${ic('seta-baixo', 'ic-s')}${grau(hoje.min)}</span>${hoje.chuva ? `<span class="ch">${ic('droplet', 'ic-s')}${hoje.chuva}%</span>` : ''}</div>` : ''}</div>
      ${extra.length ? `<p class="tp-extra">${extra.join(' · ')}</p>` : ''}
      ${T.dias.length > 1 ? `<ul class="tp-dias" style="--n:${T.dias.length}">${T.dias.map(dia).join('')}</ul>` : ''}</section>`;
  }
  /* 1.55.0 (o dono: "Energia agora, capricha em um estilo mais bonito de mostrar a distribuição da energia"): a rosca com o
     total no meio e, ao lado (embaixo no celular), cada parte com a cor, os watts e a porcentagem do total. O que não coube
     nas linhas (os menores) vira «Outros», em cinza. A cor de cada parte vem da ordem dos nomes, para não pular de cor
     quando o gasto muda. */
  const EN_CORES = ['ouro', 'turquesa', 'coral', 'indigo', 'verde', 'rosa', 'azul', 'laranja', 'lilas', 'menta', 'vermelho']
    .map(id => PALETA.find(c => c.id === id));
  const fmtW = w => (w >= 1000 ? `${(w / 1000).toFixed(2).replace('.', ',')} kW` : `${Math.round(w)} W`);
  function cardEnergia(p) {
    const E = p.energia, partes = p.linhas.filter(l => !l.destaque && l.n > 0).map(l => ({ nome: l.nome, valor: l.valor, n: l.n, outros: l.nome === 'Outros' }));
    const soma = partes.reduce((t, l) => t + l.n, 0), total = Math.max(E.total || 0, soma), fora = total - soma;
    if (fora >= Math.max(1, total * 0.005)) {
      const o = partes.find(l => l.outros);
      if (o) { o.n += fora; o.valor = fmtW(o.n); } else partes.push({ nome: 'Outros', valor: fmtW(fora), n: fora, outros: true });
    }
    partes.sort((x, y) => (x.outros - y.outros) || (y.n - x.n));
    const nomes = partes.filter(l => !l.outros).map(l => l.nome).sort((a, b) => a.localeCompare(b, 'pt'));
    const cor = l => (l.outros ? 'var(--muted)' : EN_CORES[nomes.indexOf(l.nome) % EN_CORES.length].fill);
    const R = 52, C = 2 * Math.PI * R, vao = partes.length > 1 ? 2.2 : 0;
    let ini = 0;
    const arcos = total > 0 ? partes.map(l => {
      const tam = (l.n / total) * C, d = Math.max(0.6, tam - vao);
      const arco = `<circle cx="64" cy="64" r="${R}" stroke="${cor(l)}" stroke-dasharray="${d.toFixed(2)} ${C.toFixed(2)}" stroke-dashoffset="${(-ini).toFixed(2)}"><title>${esc(l.nome)}: ${esc(l.valor)}</title></circle>`;
      ini += tam;
      return arco;
    }).join('') : '';
    const pct = l => { const v = (l.n / total) * 100; return v >= 10 || v === 0 ? `${Math.round(v)}%` : `${v.toFixed(1).replace('.', ',')}%`; };
    const [num, un] = String(E.valor || fmtW(total)).split(' ');
    return `<section class="card ag-pag ag-en" id="ag-${esc(p.id)}">${cab('zap', esc(p.titulo))}
      <div class="en-dist">
        <div class="en-rosca" role="img" aria-label="${esc(p.titulo)}: ${esc(E.valor || fmtW(total))}">
          <svg viewBox="0 0 128 128" aria-hidden="true"><circle class="en-trilho" cx="64" cy="64" r="${R}"/>${arcos}</svg>
          <div class="en-centro"><b>${esc(num)}<small>${esc(un || '')}</small></b><span>agora</span></div>
        </div>
        <ul class="en-leg">${partes.map(l => `<li${l.outros ? ' class="outros"' : ''}><i style="--c:${cor(l)}"></i><span class="en-n">${esc(l.nome)}</span><b>${esc(l.valor)}</b><span class="en-p">${pct(l)}</span>
          <span class="en-bar" aria-hidden="true"><s style="--c:${cor(l)};width:${Math.max(1.5, Math.round((l.n / total) * 1000) / 10)}%"></s></span></li>`).join('')}</ul>
      </div></section>`;
  }
  function cardPagina(p) {
    if (p.tempo && p.tempo.agora) return cardTempo(p);
    if (p.energia && p.linhas.some(l => l.n > 0)) return cardEnergia(p);
    const ns = p.linhas.filter(l => l.n != null).map(l => l.n), max = ns.length ? Math.max(...ns) : 0;
    const icone = p.id === 'tempo' ? 'sun' : p.id === 'energia' || p.id === 'comodos' ? 'zap' : IC_MODELO[p.id] || IC_FIXO[p.id] || 'gauge';  // 1.72.0: o do quadro pronto
    if (p.estilo === 'cartoes' || (p.estilo === 'proprio' && p.vis === 'cartoes')) return `<section class="card ag-pag" id="ag-${esc(p.id)}">${cab(icone, esc(p.titulo))}${cartoesQd(p)}</section>`;  // 1.73.0
    if (p.estilo === 'proprio' && VIS_DESENHO[p.vis]) return `<section class="card ag-pag vis-pag" id="ag-${esc(p.id)}">${cab(icone, esc(p.titulo))}${VIS_DESENHO[p.vis](p)}</section>`;  // 1.97.0
    return `<section class="card ag-pag" id="ag-${esc(p.id)}">${cab(icone, esc(p.titulo))}
      <dl class="ag-qd${p.colunas > 1 ? ' cols' : ''}" style="--c:${p.colunas || 1}">${p.linhas.map(l => `<div class="${l.destaque ? 'big' : ''}"><dt>${esc(l.nome)}</dt><dd>${valorQd(l)}</dd>${barra(l.n, max, l.de)}</div>`).join('')}</dl></section>`;
  }
  /* 1.71.0 (o dono: "colocar ícones ali na temperatura e ícones na umidade"): a linha com partes (o Clima da casa) leva o
     ícone de cada uma (PARTE_IC); sem partes, o valor em texto */
  const PARTE_IC = { temperatura: 'thermometer', umidade: 'droplet' };
  /* 1.73.0 (o dono: "na parte de quadros temos que ter a opção de indicar se queremos em forma de linha (e a quantidade de
     colunas) ou em forma animada"; "revisa todos os modelos… para estar preparado para modo lista e modo cartão"): o modo
     Cartões. Cada linha vira um cartão: o ícone (o da linha, cartao.ic, ou o do quadro, p.ic), o nome, o grande (a temperatura,
     a bateria; sem ele, um valor curto) e o pequeno; a linha em destaque fica em cima, como o resumo. O ar, o frio e o vento
     giram devagar, o seco e o calor pulsam (parados com o "reduzir movimento" do aparelho). */
  const CARTAO_IC = { ...TIPO_IC, frio: 'snowflake', calor: 'sun', seco: 'droplet', vento: 'wind', auto: 'refresh', ligado: 'wind',
    temperatura: 'thermometer', umidade: 'droplet', luz: 'luz', porta: 'lock', trava: 'lock', bateria: 'battery', tocando: 'tv',
    sem_sinal: 'unlink', atualizar: 'refresh', combustivel: 'fuel', dinheiro: 'wallet', entrada: 'entra', saida: 'sai', energia: 'zap', sensor: 'gauge', voo: 'plane' };
  const noResumo = l => (l.valor ? `<span>${esc(l.nome)}</span><b>${esc(l.valor)}</b>` : `<b>${esc(l.nome)}</b>`);  // 1.158.0: o resumo que é uma frase só (as Cotas)
  function cartoesQd(p) {
    const destaque = p.linhas.filter(l => l.destaque), resto = p.linhas.filter(l => !l.destaque);
    const letras = v => v.length + (v.match(/[mw%]/gi) || []).length / 2; // as largas (o W, o m e o %) contam por uma e meia
    const curto = l => String(l.valor || '').length <= (/^-?R\$/.test(l.valor) ? 13 : 10), grandeDe = l => String((l.cartao || {}).grande || (curto(l) ? l.valor || '' : ''));
    const um = l => {
      const c = l.cartao || {}, k = CARTAO_IC[c.ic] ? c.ic : p.ic;
      const grande = grandeDe(l), pequeno = c.pequeno || (curto(l) ? '' : l.valor);
      return `<div class="qd-card${l.tom ? ` ${l.tom}` : ''}${k ? ` ic-${k}` : ''}"><span class="qd-c-ic" aria-hidden="true">${ic(CARTAO_IC[k] || 'gauge')}</span>
        <span class="qd-c-n">${esc(l.nome)}</span>${grande ? `<b class="qd-c-g">${esc(grande)}</b>` : ''}${c.titulo ? `<span class="qd-c-t">${esc(c.titulo)}</span>` : ''}
        ${pequeno ? `<span class="qd-c-p">${esc(pequeno)}</span>` : ''}</div>`;
    };
    return `${destaque.map(l => `<p class="qd-c-resumo">${noResumo(l)}</p>`).join('')}
      <div class="qd-cards" style="--c:${p.colunas || 2};--n:${Math.max(4, ...resto.map(l => letras(grandeDe(l))))}">${resto.map(um).join('')}</div>`;
  }
  /* 1.97.0 (o dono, aos desenhos de cada quadro: "Pode fazer de todos ficou excelente"): o desenho próprio de cada quadro
     pronto (estilo proprio; o servidor diz qual, vis). numeros: cada valor grande num quadrinho; barras: quanto cada um; estado:
     o que está ligado, aberto ou em casa, com o ponto; agenda: a hora à esquerda e a linha do dia; lista: o que fazer, com a
     faixa da cor do prazo; capas: os filmes, as séries, os jogos e os livros. A linha em destaque é o resumo, em cima. O mesmo
     desenho na Tela cheia (o _pnProprio da CronologIA). */
  const VIS_ALERTA = /destrancad|abert[ao]|desarmad|vazamento|fumaça|monóxido|sem resposta|regar|fraca|atrasad/i;
  // 1.135.0 (o dono: "uns tão bonitos, outros tão podres"): o que está seguro ou em paz fica verde (trancado, fechado,
  // armado, em casa, nenhum); destrancado e desarmado não entram (a letra antes)
  const VIS_OK = /(^|[^\p{L}])(trancad|fechad|armad|em casa|tudo certo|nenhum)/iu;
  const visSegs = v => String(v || '').split(' · ').map(x => x.trim()).filter(Boolean);
  const visResumo = p => p.linhas.filter(l => l.destaque).map(l => `<p class="vis-hero">${noResumo(l)}</p>`).join('');
  const visIc = (l, p) => { const k = (l.cartao && CARTAO_IC[l.cartao.ic]) ? l.cartao.ic : p.ic; return CARTAO_IC[k] || 'gauge'; };
  const visCor = nome => { let h = 0; for (const ch of String(nome)) h = (h * 31 + ch.charCodeAt(0)) >>> 0; return EN_CORES[h % EN_CORES.length].fill; };
  const visIniciais = nome => String(nome).replace(/^(o|a|os|as)\s+/i, '').split(/\s+/).filter(w => /^[\p{L}\p{N}]/u.test(w)).slice(0, 2).map(w => w[0].toUpperCase()).join('');
  const VIS_DESENHO = {
    numeros: p => {
      const um = l => {
        const ps = Array.isArray(l.partes) ? l.partes.filter(x => x && x.texto) : [], sg = visSegs(l.valor), c = l.cartao || {};
        const grande = c.grande || (ps[0] && ps[0].texto) || sg[0] || '', resto = c.pequeno || (ps.length ? ps.slice(1).map(x => x.texto) : sg.slice(1)).join(' · ');
        /* a letra pelo tamanho do número: o mais comprido do quadro cabe na largura do quadrinho (--k em cqi), e todos ficam do
           mesmo tamanho; o resumo, sozinho na largura toda */
        const k = l.destaque ? Math.min(40, Math.floor(190 / Math.max(4, grande.length))) : 0;
        return `<div class="vis-n${l.destaque ? ' hero' : ''}${l.tom ? ` ${l.tom}` : ''}"${k ? ` style="--k:${k}"` : ''}><span class="vis-n-t">${ic(visIc(l, p), 'ic-s')}<span>${esc(l.nome)}</span></span>
          <span class="vis-n-c"><b class="vis-n-g">${esc(grande)}</b>${resto ? `<small>${esc(resto)}</small>` : ''}</span></div>`;
      };
      const grandes = p.linhas.filter(l => !l.destaque).map(l => { const ps = Array.isArray(l.partes) ? l.partes.filter(x => x && x.texto) : [];
        return String((l.cartao && l.cartao.grande) || (ps[0] && ps[0].texto) || visSegs(l.valor)[0] || ''); });
      const k = Math.min(40, Math.floor(190 / Math.max(4, ...grandes.map(g => g.length))));
      return `<div class="vis-num" style="--k:${k}">${p.linhas.map(um).join('')}</div>`;
    },
    /* 1.135.0: de, a escala da linha (a bateria, a umidade: de 0 a 100); ref, a marca de outro dia (o de ontem dos medidores),
       que entra na escala: um medidor só não enche mais a barra toda */
    barras: p => {
      const num = v => typeof v === 'number' && v >= 0;
      const ls = p.linhas.filter(l => !l.destaque), ns = ls.filter(l => num(l.n)).map(l => Math.max(l.n, num(l.ref) ? l.ref : 0)), max = ns.length ? Math.max(...ns) : 0;
      const pc = (v, t) => Math.min(100, Math.round((v / t) * 100));
      return `${visResumo(p)}<ul class="vis-bar">${ls.map((l, k) => { const sg = visSegs(l.valor), t = l.de > 0 ? l.de : max;
        return `<li class="${l.tom || ''}"><span class="vis-b-l"><span>${esc(l.nome)}</span><b>${esc(sg[0] || '')}</b></span>${sg.length > 1 ? `<small>${esc(maiuscula(sg.slice(1).join(' · ')))}</small>` : ''}
          ${num(l.n) && t > 0 ? `<span class="vis-b-t" aria-hidden="true"><i style="--c:${l.tom === 'atrasado' ? 'var(--danger)' : EN_CORES[k % EN_CORES.length].fill};width:${Math.max(2, pc(l.n, t))}%"></i>${num(l.ref) ? `<u style="left:${pc(l.ref, t)}%"></u>` : ''}</span>` : ''}</li>`; }).join('')}</ul>`;
    },
    estado: p => {
      const ls = p.linhas.filter(l => !l.destaque);
      // 1.135.0: o tom que o servidor manda decide (o Tocando agora manda o dele: o nome da música não é alerta); sem ele, as
      // palavras: o alerta em vermelho, o seguro em verde, o resto na cor do app
      const um = l => { const tom = l.tom || (VIS_ALERTA.test(`${l.nome} ${l.valor}`) ? 'atrasado' : VIS_OK.test(l.valor) ? 'hoje' : '');
        return `<li class="${tom === 'atrasado' ? 'alerta' : tom === 'hoje' ? 'ok' : ''}"><i class="vis-dot" aria-hidden="true"></i><span><b>${esc(l.nome)}</b>${l.valor ? `<small>${esc(l.valor)}</small>` : ''}</span></li>`; };
      const resumo = p.linhas.filter(l => l.destaque).map(l => { const alerta = VIS_ALERTA.test(l.valor) && !/tudo|nenhum|em dia/i.test(l.valor);
        return `<p class="vis-hero${ls.length ? '' : ' so'}${alerta ? ' alerta' : ''}"><span>${ls.length ? '' : ic(alerta ? 'alert' : 'check', 'ic-s')}${esc(l.nome)}</span><b>${esc(l.valor)}</b></p>`; }).join('');
      return `${resumo}${ls.length ? `<ul class="vis-est">${ls.map(um).join('')}</ul>` : ''}`;
    },
    agenda: p => `${visResumo(p)}<ol class="vis-ag">${p.linhas.filter(l => !l.destaque).map(l => { const sg = visSegs(l.valor), h = String(sg[0] || '').replace(/^às\s+/i, '');
      return `<li class="${l.tom || ''}"><span class="vis-ag-h">${esc(h)}</span><i class="vis-ag-p" aria-hidden="true"></i><span class="vis-ag-t"><b>${esc(l.nome)}</b>${sg.length > 1 ? `<small>${esc(sg.slice(1).join(' · '))}</small>` : ''}</span></li>`; }).join('')}</ol>`,
    lista: p => `${visResumo(p)}<ul class="vis-lst">${p.linhas.filter(l => !l.destaque).map(l => { const sg = visSegs(l.valor), direita = sg[0] && sg[0].length <= 14 && /R\$|\d/.test(sg[0]) && !/^(há|em|até|às)\b/i.test(sg[0]);
      return `<li class="${l.tom || ''}"><span class="vis-l-ic" aria-hidden="true">${ic(visIc(l, p), 'ic-s')}</span><span class="vis-l-t"><b>${esc(l.nome)}</b>${(direita ? sg.slice(1) : sg).length ? `<small>${esc((direita ? sg.slice(1) : sg).join(' · '))}</small>` : ''}</span>${direita ? `<b class="vis-l-v">${esc(sg[0])}</b>` : ''}</li>`; }).join('')}</ul>`,
    capas: p => `${visResumo(p)}<div class="vis-capas">${p.linhas.filter(l => !l.destaque).map(l => `<div class="vis-capa${l.tom ? ` ${l.tom}` : ''}" style="--c:${visCor(l.nome)}">
      <span class="vis-capa-arte" aria-hidden="true">${ic(visIc(l, p))}<b>${esc(visIniciais(l.nome))}</b></span><b class="vis-capa-n">${esc(l.nome)}</b>${l.valor ? `<small>${esc(l.valor)}</small>` : ''}</div>`).join('')}</div>`,
    // 1.144.0 (o dono: "um template de quadro para o voo, quanto tempo falta para o voo e para onde, com base na integração airlabs, deixa bem bonito"):
    // cartão de embarque com contagem regressiva em destaque, rota ORIGEM ✈ DESTINO, linha picotada e terminal/portão; demais voos abaixo
    voo: p => {
      const ls = p.linhas.filter(l => l.voo);
      if (!ls.length) return `<p class="vis-hero so"><span>${ic('plane', 'ic-s')}${esc((p.linhas[0] && (p.linhas[0].valor || p.linhas[0].nome)) || 'Nenhum voo acompanhado')}</span></p>`;
      const um = ls[0], v = um.voo, resto = ls.slice(1);
      const cls = um.tom === 'atrasado' ? ' alerta' : um.tom === 'hoje' ? ' hoje' : '';
      const temRota = v.origem || v.destino;
      const meta = [
        v.data ? ['Data', v.data] : null,
        v.hora ? ['Partida', v.hora] : null,
        v.terminal ? ['Terminal', v.terminal] : null,
        v.portao ? ['Portão', v.portao, true] : null,
      ].filter(Boolean);
      return `<div class="vis-voo${cls}">
        <div class="vis-voo-pass">
          <div class="vis-voo-top">
            <span class="vis-voo-cod">${ic('plane', 'ic-s')}<b>${esc(v.codigo)}</b>${v.nota ? `<em class="vis-voo-nota">${esc(v.nota)}</em>` : ''}</span>
            <span class="vis-voo-st">${esc(v.situacao || 'Programado')}</span>
          </div>
          <div class="vis-voo-tempo">
            <small>Embarque</small>
            <b>${esc(v.falta)}</b>
          </div>
          ${temRota ? `<div class="vis-voo-rota">
            <div class="vis-voo-pt"><b>${esc(v.origem || '—')}</b>${v.origem_nome ? `<span>${esc(v.origem_nome)}</span>` : ''}${v.hora ? `<small>${esc(v.hora)}</small>` : ''}</div>
            <div class="vis-voo-trilha" aria-hidden="true"><i></i>${ic('plane', 'vis-voo-av')}<i></i></div>
            <div class="vis-voo-pt dir"><b>${esc(v.destino || '—')}</b>${v.destino_nome ? `<span>${esc(v.destino_nome)}</span>` : ''}${v.chegada ? `<small>${esc(v.chegada)}</small>` : ''}</div>
          </div>` : `<div class="vis-voo-aguarda">${ic('clock', 'ic-s')}<span>${esc(v.data ? `Voo em ${v.data} · atualiza na véspera` : 'Aguardando dados do voo')}</span></div>`}
          ${meta.length ? `<div class="vis-voo-perf" aria-hidden="true"></div><div class="vis-voo-meta">${meta.map(([k, val, dest]) => `<div${dest ? ' class="dest"' : ''}><span>${esc(k)}</span><b>${esc(val)}</b></div>`).join('')}</div>` : ''}
        </div>
        ${resto.length ? `<ul class="vis-voo-prox">${resto.map(l => { const x = l.voo; const rt = x.origem && x.destino ? `${x.origem} → ${x.destino}` : x.destino || x.origem || x.data;
          return `<li${l.tom ? ` class="${l.tom}"` : ''}>${ic('plane', 'ic-s')}<span class="vis-vp-t"><b>${esc(x.codigo)}${x.nota ? ` · ${esc(x.nota)}` : ''}</b>${rt ? `<small>${esc(rt)}${x.destino_nome ? ` (${esc(x.destino_nome)})` : ''}</small>` : ''}</span><b class="vis-vp-f">${esc(x.falta)}</b></li>`; }).join('')}</ul>` : ''}
      </div>`;
    },
  };
  function valorQd(l) {
    const ps = Array.isArray(l.partes) ? l.partes.filter(x => x && PARTE_IC[x.ic] && x.texto) : [];
    return ps.length ? ps.map(x => `<span class="qd-p">${ic(PARTE_IC[x.ic], 'ic-s')}${esc(x.texto)}</span>`).join('') : esc(l.valor);
  }
  /* 1.124.0 (o dono: «Gostei de todas as sugestões, faça todas», aos gráficos que trazem o bom e o ruim): os gráficos da casa,
     no fim dos Gráficos, dos números que cada app manda (a ferramenta indicadores): a Saúde da casa, a Carga por pessoa, O que
     piorou no mês, o Orçamento × realizado e O que acaba em 14 dias. Cada um com a frase do bom ou do ruim (a bolinha na cor do
     sinal) e o «Abrir o <app>» onde agir; sem os números, o porquê («Atualize o InventarIA para ver os números dele.»). O
     servidor guarda 10 minutos; a tela lê de novo a cada 5. A Saúde da casa que está nos quadros não aparece duas vezes. */
  const CASA_MS = 300000;
  let casaLendo = false;
  function carregarCasa(novo) {
    if (casaLendo) return;
    casaLendo = true;
    pedir('casa/graficos' + (novo ? '?novo=1' : ''), { cache: 'no-store', priority: 'low' })
      .then(r => { S.casaG = paraVer(r.graficos || []); S.casaEm = Date.now(); veio('casa'); })
      .catch(err => { S.casaG = S.casaG || []; S.casaEm = Date.now(); FALTOU.casa = err; })
      .finally(() => { casaLendo = false; if (naAgora() || S.tela === 'relatorio') render(); });
  }
  const casaErro = () => (FALTOU.casa && !(S.casaG || []).length ? cardDeNovo('casa', 'Não consegui ler os gráficos da casa. ') : '');
  const CASA_IC = { saude_da_casa: 'activity', carga_por_pessoa: 'users', o_que_piorou: 'trending-up', orcamento_realizado: 'wallet', acaba_14_dias: 'hourglass' };
  const cgFrase = g => (g.frase ? `<p class="cg-frase s-${esc(g.sinal || 'neutro')}"><i aria-hidden="true"></i><span>${esc(g.frase)}</span></p>` : '');
  const cgBarra = (n, max, cls = '') => `<span class="cg-bar${cls ? ` ${cls}` : ''}" aria-hidden="true"><i style="width:${max > 0 ? Math.max(n > 0 ? 3 : 0, Math.round((n / max) * 100)) : 0}%"></i></span>`;
  const cgLinha = (x, valor, cls = '') => `<li${cls ? ` class="${cls}"` : ''}><span class="cg-t"><b>${esc(x.titulo)}</b><small>${esc([x.nome, x.detalhe].filter(Boolean).join(' · '))}</small></span><span class="cg-v">${esc(valor)}</span></li>`;
  const CASA_CORPO = {
    saude_da_casa: g => `<div class="cg-nota s-${esc(g.sinal)}"><b>${g.nota}</b><span>de 100</span></div>
      <ul class="cg-apps">${g.apps.map(a => `<li><span class="cg-an">${marcaNome(a.nome)}</span>${cgBarra(a.total - a.ruins, a.total, a.ruins ? '' : 'ok')}<small>${a.ruins ? `${a.ruins} de ${a.total} ${a.ruins === 1 ? 'pede' : 'pedem'} atenção` : 'tudo bem'}</small></li>`).join('')}</ul>
      ${g.linhas.length ? `<ul class="cg-lin">${g.linhas.map(x => cgLinha(x, x.valor, 'ruim')).join('')}</ul>` : ''}`,
    carga_por_pessoa: g => {
      const feitas = p => p.numeros.filter(x => x.id === 'feitas_30_dias').reduce((s, x) => s + x.valor, 0);
      const max = Math.max(0, ...g.pessoas.map(feitas));
      return `<ul class="cg-pessoas">${g.pessoas.map(p => `<li${p.atrasadas ? ' class="ruim"' : ''}><span class="cg-pn">${esc(p.nome)}</span>${max ? cgBarra(feitas(p), max) : ''}<small>${esc(p.texto || '')}</small></li>`).join('')}</ul>`;
    },
    o_que_piorou: g => (g.linhas.length ? `<ul class="cg-lin">${g.linhas.map(x => cgLinha({ titulo: x.titulo, nome: x.nome }, `${x.antes} → ${x.agora}`, 'ruim')).join('')}</ul>` : ''),
    orcamento_realizado: g => {
      return `<ul class="cg-orc">${g.linhas.map(x => { const max = Math.max(x.realizado, x.orcamento);
        return `<li class="${x.acima ? 'ruim' : ''}"><span class="cg-on">${esc(x.titulo)}</span><span class="cg-ob" aria-hidden="true"><i style="width:${max ? Math.round((x.realizado / max) * 100) : 0}%"></i><u style="left:${max ? Math.round((x.orcamento / max) * 100) : 0}%"></u></span>
          <small>${esc(x.texto_realizado)} de ${esc(x.texto_orcamento)}${(x.outros || []).map(o => ` · ${esc(o.nome)}: ${esc(o.valor)}`).join('')}</small></li>`; }).join('')}</ul>
        <p class="cg-leg"><i aria-hidden="true"></i>a média do gasto da casa nos 3 últimos meses</p>`;
    },
    acaba_14_dias: g => (g.linhas.length ? `<ul class="cg-lin">${g.linhas.map(x => cgLinha(x, x.valor, x.sinal === 'ruim' ? 'ruim' : '')).join('')}</ul>` : ''),
  };
  /* 1.152.0 (o dono: "no correria nos gráficos quero um gráfico de uso das IAs também com o custo atual do mês e o total de
     tokens por Tipo, por app, pode ser um card de gráfico com vários gráficos dentro, manda um exemplo antes de sair
     fazendo"; ao exemplo: "show, ficou excelente, pode fazer dessa maneira o card"): o cartão Uso da IA nos Gráficos. Em
     cima, o custo do mês (com a previsão até o fim do mês), os tokens e os pedidos, e o de hoje; embaixo, o custo por app
     (quem gasta), os tokens por tipo (o que gasta), o Claude e o Gemini e o custo por dia (hoje na cor do app). Tudo nas
     cores do app; os nomes são os do Agrupar por do Uso da IA (grupoUso). */
  function cardUsoIAG(c) {
    const milT = n => n >= 1e6 ? `${String(Math.round(n / 1e5) / 10).replace('.', ',')} mi` : n >= 1000 ? `${String(Math.round(n / 100) / 10).replace('.', ',')} mil` : String(Math.round(n || 0));
    const tok = t => (t.entrada || 0) + (t.cache_lida || 0) + (t.cache_gravada || 0) + (t.saida || 0);
    const soma = (por, val) => {
      const g = {};
      for (const t of c.tipos) { const k = grupoUso(t.tipo, por, t.ia); g[k] = (g[k] || 0) + val(t); }
      return Object.entries(g).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
    };
    const agora = new Date(), nDias = new Date(agora.getFullYear(), agora.getMonth() + 1, 0).getDate();
    const tokens = c.tipos.reduce((s, t) => s + tok(t), 0), pedidos = c.tipos.reduce((s, t) => s + (t.chamadas || 0), 0);
    const tile = (k, v, s) => `<div class="uso-t din"><span class="k">${k}</span><b>${v}</b>${s ? `<span class="s">${s}</span>` : ''}</div>`;
    const barras = (rot, lin, fmt) => `<ul class="ia-barras" aria-label="${rot}">${lin.map(([k, v]) => `<li><span class="ia-n">${esc(k)}</span>${cgBarra(v, lin[0][1])}<span class="ia-v">${fmt(v)}</span></li>`).join('')}</ul>`;
    const bloco = (titulo, corpo, cls = '') => `<div class="ia-b${cls}"><div class="ia-st">${titulo}</div>${corpo}</div>`;
    const porIA = soma('ia', t => +t.usd || 0), totIA = porIA.reduce((s, [, v]) => s + v, 0) || 1;
    const corIA = k => (k === 'Claude API' ? 'ia-c' : k === 'Gemini API' ? 'ia-gem' : 'ia-o');
    return `<section class="card ag-casa ag-ia" id="cg-uso-ia">${cab('sparkles', 'Uso da IA')}
      <div class="uso-ts ia-ts">${tile('Custo do mês', usd(c.mes), `previsão: ${usd(c.mes / agora.getDate() * nDias)}`)}${tile('Tokens do mês', milT(tokens), `${pedidos} ${pedidos === 1 ? 'pedido' : 'pedidos'}`)}${tile('Hoje', usd(c.hoje), `7 dias: ${usd(c.semana)}`)}</div>
      <div class="ia-graf">
        ${bloco('Custo por app', barras('Custo por app', soma('app', t => +t.usd || 0), usd))}
        ${bloco('Claude e Gemini', `<div class="ia-div" aria-hidden="true">${porIA.map(([k, v]) => `<i class="${corIA(k)}" style="flex:${Math.max(1, Math.round(v / totIA * 100))}"></i>`).join('')}</div>
          <ul class="ia-leg">${porIA.map(([k, v]) => `<li><i class="${corIA(k)}" aria-hidden="true"></i>${esc(k)} · ${usd(v)} (${Math.round(v / totIA * 100)}%)</li>`).join('')}</ul>`)}
        ${/* 1.152.2 (o dono: "tokens por tipo deixa sozinho abaixo dos dois para não cortar os nomes"): na largura do cartão */
          bloco('Tokens por tipo', barras('Tokens por tipo', soma('tipo', tok), milT), ' ia-larga')}
      </div></section>`;
  }
  function cardCasaG(g) {  // 1.124.0 (o cardCasa é o da Casa nas Configurações)
    const corpo = g.vazio ? g.vazio.map(v => `<p class="cg-vazio">${ic('info', 'ic-s')}${esc(v)}</p>`).join('') : `${cgFrase(g)}${(CASA_CORPO[g.id] || (() => ''))(g)}`;
    return `<section class="card ag-casa" id="cg-${esc(g.id)}">${cab(CASA_IC[g.id] || 'chart', esc(g.titulo))}${corpo}
      ${(g.faltam || []).map(v => `<p class="cg-falta">${ic('info', 'ic-s')}${esc(v)}</p>`).join('')}</section>`;
  }
  // 1.125.0: o gráfico da casa que também é um quadro ligado (Saúde, O que piorou, O que acaba, Orçamento) aparece uma vez só
  const CASA_QUADRO = { saude_da_casa: 'saude', o_que_piorou: 'piorou', acaba_14_dias: 'acaba', orcamento_realizado: 'orcamento' };
  /* 1.140.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão
     ordem dos cards»; «Tem que ficar na aba no botão lá debaixo»; à pergunta se o CorrerIA também ganha: «sim»): a Ordem dos
     cartões no fim dos Gráficos, como a do ResolvIA. Os cartões (Hoje nos apps, os quadros e os gráficos da casa) vêm na
     ordem guardada (graficos.ordem, a mesma para a casa toda; vazia, a de sempre; um cartão novo entra no lugar de sempre).
     A chave Mostrar de um quadro é a dele nos Quadros (ligada); a de Hoje nos apps e a de um gráfico da casa,
     graficos.ocultos. */
  function ordenarCartoes(rows, salvo) {
    const pos = new Map(salvo.map((id, i) => [id, i]));
    const out = rows.filter(r => pos.has(r.id)).sort((a, b) => pos.get(a.id) - pos.get(b.id));
    rows.forEach((r, i) => { if (!pos.has(r.id)) out.splice(Math.min(i, out.length), 0, r); });
    return out;
  }
  /* 1.167.0: a ordem que se grava leva também o cartão que não está na janela agora (sem dado, os Quadros desligados): ele
     continua depois do mesmo vizinho. Antes, arrastar outro tirava esse da ordem. O quadro apagado sai. */
  function ordemInteira(ids, salvo) {
    const tudo = [...ids], ha = id => !id.startsWith('q:') || S.e.quadro.listas.some(l => 'q:' + l.id === id);
    salvo.forEach((id, i) => {
      if (tudo.includes(id) || !ha(id)) return;
      let antes = i - 1;
      while (antes >= 0 && !tudo.includes(salvo[antes])) antes -= 1;
      tudo.splice(antes < 0 ? 0 : tudo.indexOf(salvo[antes]) + 1, 0, id);
    });
    return tudo;
  }
  /* 1.166.0: a mesma janela para os Gráficos e o Relatório: o que cada um ordena, a ordem guardada e as chaves dela no config */
  const ORDEM = {
    gr: { diz: 'A ordem dos Gráficos e quais cartões aparecem, para todos da casa.', rows: e => (S.ag ? cartoesGraficos(e, S.ag) : []), abrindo: () => !S.ag, de: e => e.graficos || {}, ordem: 'graficos_ordem', ocultos: 'graficos_ocultos' },
    rel: { diz: 'A ordem do Relatório e do PDF e quais cartões aparecem, para todos da casa.', rows: e => (S.rel.dados ? cartoesRelatorio(e, S.rel.dados) : []), abrindo: () => !S.rel.dados, de: e => e.relatorio || {}, ordem: 'relatorio_ordem', ocultos: 'relatorio_ocultos' },
  };
  const SEM_CARTOES = 'Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.';
  const botaoOrdem = g => `<button type="button" class="ordem-fim" data-a="${g}-ordem-abrir">${ic('sliders-horizontal')}Ordem dos cartões</button>`;
  function ordemCorpo(g, e) {
    const O = ORDEM[g], rows = O.rows(e);
    // 1.140.2 (o dono: «E em todos os apps onde fizemos a ordem dos cards também deve ter o botão voltar ao original, o
    // mesmo do resolvia»): o Voltar sempre à vista (1.166.0: preso no fim da janela); na ordem de sempre, apagado
    return `<p class="lead gr-nota">${O.diz}</p>
        ${O.abrindo() ? '<p class="vazio">Abrindo…</p>' : ''}<ol class="gr-ordem">${rows.map((r, i) => `<li class="gr-linha${r.off || r.sub ? ' off' : ''}" data-ordem="${i}" data-cartao="${esc(r.id)}"><span class="rot-ic">${ic(r.ic)}</span>
          <div class="gr-nome"><b>${esc(r.nome)}</b>${r.sub || r.nota ? `<small>${r.sub || r.nota}</small>` : ''}</div>${rows.length > 1 ? alca(g, r.nome) : ''}
          <button class="sw${r.off ? '' : ' on'}" data-a="${g}-mostrar" data-v="${esc(r.id)}" role="switch" aria-checked="${!r.off}" aria-label="Mostrar ${esc(r.nome)}"></button></li>`).join('')}</ol>
        <div class="jn-pe"><button class="btn out gr-voltar" data-a="${g}-ordem-voltar"${(O.de(e).ordem || []).length ? '' : ' disabled'}>${ic('rotate-ccw', 'ic-s')}Voltar à ordem de sempre</button></div>`;
  }
  function cartoesGraficos(e, A) {
    const G = e.graficos || { ordem: [], ocultos: [] }, oc = new Set(G.ocultos), rows = [];
    if (A.apps.length || A.sem_resposta) rows.push({ id: 'hoje', ic: 'layers', nome: 'Hoje nos apps', off: oc.has('hoje'), html: () => cardHojeApps(A) });
    const pags = new Map(A.paginas.filter(p => !p.fixo).map(p => [p.id, p]));
    const pag = p => () => (p.placar ? cardPlacarAgora(p) : cardPagina(p));
    const listas = quadrosOn(e) ? e.quadro.listas.filter(l => !FIXOS_CR.includes(l.pronta)) : [];
    listas.forEach(l => {
      const p = pags.get(l.id);
      rows.push({ id: 'q:' + l.id, ic: icLista(l), nome: l.nome, off: !l.ligada, sub: l.ligada && !p ? 'Sem nada agora' : '', html: p ? pag(p) : null });
    });
    // 1.140.1: a página que ainda não está nas listas (a leitura do Agora chegou antes do config) aparece, depois dos quadros
    pags.forEach(p => { if (!listas.some(l => l.id === p.id)) rows.push({ id: 'q:' + p.id, ic: IC_MODELO[p.id] || 'gauge', nome: p.titulo, off: false, sub: '', html: pag(p) }); });
    // 1.124.0: os da casa, no fim (de início); só os porquês (nenhum gráfico com números) não tiram o caminho para os Quadros
    if (e.apps.length && (A.apps.length || pags.size || (S.casaG || []).some(g => !g.vazio))) {
      (S.casaG || []).filter(g => !A.paginas.some(p => p.id === CASA_QUADRO[g.id])).forEach(g => {
        rows.push({ id: 'casa:' + g.id, ic: CASA_IC[g.id] || 'chart', nome: g.titulo, off: oc.has('casa:' + g.id), html: () => cardCasaG(g) });
      });
    }
    // 1.147.0 (o dono: "adicionar nos gráficos do correria as cotas de uso das integrações também. IGUAL FIZEMOS no quadro"):
    // aparece direto nos Gráficos (sem duplicar se o quadro Cotas já estiver ligado)
    if (A.cotas && !pags.has('cotas')) rows.push({ id: 'cotas', ic: 'gauge', nome: 'Cotas das integrações', off: oc.has('cotas'), html: () => cardPagina(A.cotas) });
    // 1.152.0: o Uso da IA, com o custo do mês; sem custo neste mês, sem o cartão
    const ci = e.custo_ia;
    if (ci && ci.mes > 0 && (ci.tipos || []).length) rows.push({ id: 'uso_ia', ic: 'sparkles', nome: 'Uso da IA', off: oc.has('uso_ia'), html: () => cardUsoIAG(ci) });
    return ordenarCartoes(rows, G.ordem);
  }
  function telaAgora(e, inicio) {
    if (S.ag === undefined) { S.ag = null; carregarAgora(); } else if (!agoraLendo && !S.agEm && !FALTOU.agora) carregarAgora();
    if (S.casaG === undefined && e.apps.length) { S.casaG = null; carregarCasa(); }  // 1.124.0
    const A = S.ag;
    const topo = inicio ? `<header class="cab"><div class="cab-l">${eyebrowApp()}<h1>${tituloTela('Gráficos')}</h1></div>
        <div class="cab-bts">${botaoCheia(e)}${botaoAdicionar(e)}${lateral() || S.cheia ? '' : `<button class="bt-icone" data-a="mais" aria-label="Mais" title="Mais">${ic('mais')}</button>`}</div></header>${pendentes(e)}${avisoDados(e)}`
      // 1.97.4 (o dono, com o print dos Gráficos no computador: "pq o gráfico mostra o mais, se ele não veio da sessão mais?"):
      // com a barra lateral, os Gráficos vêm dela (saíram do Mais na 1.68.0), sem o ‹ Mais
      : topoTela('Gráficos', lateral() ? '' : 'Mais');
    const falta = !A && !!FALTOU.agora;  // 1.158.0: não carregou: o porquê no alto e, embaixo, o que veio (o Uso da IA, os da casa)
    const saiu = linhaGoogle(e) + linhasModelos(e) + cardGov(e);  // 1.167.0; 1.169.0: e a do Google; 1.170.0: e os e-mails do governo, sem a Conversa
    if (!A && !falta) return `${topo}${saiu}<p class="vazio">Abrindo…</p>`;
    // 1.76.0: os da CronologIA só na Tela cheia; 1.140.0: na Ordem dos cartões, sem os escondidos
    const rows = cartoesGraficos(e, A || { paginas: [], apps: [], em_dia: [] }), cards = rows.filter(r => r.html && !r.off).map(r => r.html()).join('');
    const escondidos = e.apps.length && rows.length && rows.every(r => r.off);  // 1.167.0: a frase da família, a do Relatório
    const hora = S.agEm ? new Date(S.agEm).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : '';
    return `${topo}${saiu}${falta ? cardDeNovo('agora') : ''}${cards ? `${dobrarTudoBt('.ag-grade .card > .rot')}<div class="ag-grade">${cards}</div>` : falta ? '' : escondidos ? `<section class="card" id="ag-nada"><p class="vazio">${SEM_CARTOES}</p></section>` : `<div class="ch-vazio ag-vazio"><p>${e.apps.length ? (quadrosOn(e) ? 'Nada para mostrar. Escolha os quadros em Mais › Quadros.' : 'Nada para mostrar.') : `Nenhum app ligado. ${LIGAR_APPS}`}</p>
        <button class="btn out" data-a="ir-quadro">${e.apps.length && quadrosOn(e) ? `${ic('gauge', 'ic-s')}Quadros` : `${ic('gear', 'ic-s')}Configurações`}</button></div>`}
      ${falta ? '' : casaErro()}${cards && hora ? `<p class="ag-em">Atualizado às ${hora}</p>` : ''}
      ${rows.length ? botaoOrdem('gr') : ''}`;
  }
  setInterval(() => {
    if (naAgora() && !document.hidden && Date.now() - agTentou >= AGORA_MS) carregarAgora();
    if (naAgora() && !document.hidden && S.casaEm && Date.now() - S.casaEm >= CASA_MS) carregarCasa();  // 1.124.0
  }, 5000);
  /* 1.79.0 (o dono, nos Gráficos: "veja o espaço vazio do lado do energia agora, ali embaixo caberia ainda mais algum card…
     inteligente para saber como montar"): no computador, a .ag-grade é um mosaico. As linhas da grade têm 2 px e cada cartão
     ocupa as linhas da altura dele (com o vão), então o seguinte entra na coluna mais curta, logo embaixo do que acabou. No fim
     de cada trecho (até um cartão na largura toda, como o Hoje nos apps), o último de cada coluna estica até o fim do mais
     comprido: a borda de baixo continua alinhada (1.63.5); o fechado não estica. 1.115.0 (o dono: "amei a ideia de duas
     colunas nas config. faz em TODOS os apps na config."): as Configurações (a .cfg-grade de cada aba) em duas colunas; 1.115.1
     (o dono: "deixar os cards sempre alinhados igual fizemos no ronda… eles sempre 'encerram' junto"): sem o mosaico, em linhas
     de dois (o CSS), e aqui só o .mos-um: o cartão que a busca deixou sozinho usa a largura toda. */
  const MOSAICO_LINHA = 2, MOSAICO_VAO = 18;
  function mosaico() {
    document.querySelectorAll('#app .ag-grade').forEach(mosaicoGrade);
    document.querySelectorAll('#app .cfg-grade').forEach(g => {
      g.classList.toggle('mos-um', [...g.children].filter(c => !c.hidden).length < 2);
    });
  }
  function mosaicoGrade(g) {
    const cards = [...g.children].filter(c => !c.hidden);
    [...g.children].forEach(c => { c.style.removeProperty('--mos'); });  // as linhas de cada um (o CSS só usa no computador)
    g.classList.remove('mosaico');
    g.classList.toggle('mos-um', cards.length < 2);
    if (cards.length < 2 || !(DESK && DESK.matches) || getComputedStyle(g).gridTemplateColumns.split(' ').length < 2) return;
    g.classList.add('mosaico', 'medindo');  // as alturas sem esticar
    const alt = cards.map(c => c.getBoundingClientRect().height);
    g.classList.remove('medindo');
    const span = cards.map((c, i) => Math.max(1, Math.ceil((alt[i] + MOSAICO_VAO) / MOSAICO_LINHA)));
    cards.forEach((c, i) => { c.style.setProperty('--mos', span[i]); });
    const larg = g.getBoundingClientRect().width;
    const fim = ts => {  // o último de cada coluna do trecho estica até o mais comprido
      const ult = new Map();
      ts.forEach(i => {
        const r = cards[i].getBoundingClientRect(), x = Math.round(r.left);
        if (!ult.has(x) || r.bottom > ult.get(x).b) ult.set(x, { i, b: r.bottom });
      });
      const max = Math.max(...[...ult.values()].map(u => u.b));
      ult.forEach(({ i, b }) => {
        const n = Math.round((max - b) / MOSAICO_LINHA);
        if (n > 0 && !cards[i].classList.contains('fechada')) cards[i].style.setProperty('--mos', span[i] + n);
      });
    };
    let trecho = [];
    cards.forEach((c, i) => {
      if (c.getBoundingClientRect().width > larg * 0.75) { if (trecho.length) fim(trecho); trecho = []; } else trecho.push(i);
    });
    if (trecho.length) fim(trecho);
  }
  let mosaicoAgendado = false;
  const mosaicoDepois = () => {
    if (mosaicoAgendado) return;
    mosaicoAgendado = true;
    requestAnimationFrame(() => { mosaicoAgendado = false; mosaico(); });
  };
  window.addEventListener('resize', mosaicoDepois);
  if (DESK && DESK.addEventListener) DESK.addEventListener('change', mosaicoDepois);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(mosaicoDepois);

  /* ---------- Configurações › Dados e Aparência (como nos outros apps) */
  // 1.29.0: Configurações › Dados, na ordem da família: Exportar › Backup na pasta share › Importar › Versões anteriores ›
  // Onde ficam os dados › Começar do zero. O arquivo leva tudo (o token, a chave secreta e as conversas).
  function carregarDados() {
    return pedir('dados').then(r => { S.dados = r; veio('dados'); render(); }).catch(err => { S.dados = S.dados || { backups: [], versoes: [] }; FALTOU.dados = err; render(); });
  }
  const tamanho = n => n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
  // a confirmação fica no lugar do botão: Cancelar e o botão que faz, lado a lado
  // 1.54.0 (PADROES.md: "botões de apagar devem ser sempre assim nesse tom vermelho"): o Apagar da confirmação em vermelho
  // (1.166.0: e o Desconectar todas)
  // 1.97.4: o Apagar do pé de uma janela que edita (o quadro, a ronda): só a lixeira, à esquerda do Salvar, com o nome no
  // aria-label e no title (como no OdisseIA e no InventarIA)
  const apagarPe = (v, nome) => `<button class="btn perigo so-ic" data-a="dados-pedir" data-v="${v}" aria-label="${nome}" title="${nome}">${ic('trash', 'ic-s')}</button>`;
  const confirma = (id, texto, icone, rotuloBotao, dados2) => `<div class="dados-conf"><p>${esc(texto)}</p><div class="dados-acoes dois">
      <button class="btn out" data-a="dados-cancelar">${ic('x', 'ic-s')}Cancelar</button>
      <button class="btn ${/^(Apagar|Desconectar)/.test(rotuloBotao) ? 'perigo' : 'pri'}" data-a="${id}" ${dados2 || ''}>${ic(icone, 'ic-s')}${esc(rotuloBotao)}</button></div></div>`;
  // 1.54.0 (PADROES.md, A aba Dados): a data «às» hora em negrito; embaixo, o tamanho e o arquivo (backup) ou o porquê (versão)
  const dataAs = iso => dataCurta(iso).replace(' ', ' às ');
  const menosIas = () => ((S.dados || {}).ias_ficam ? ', menos as IAs conectadas' : '');  // 1.158.0: a que foi desconectada não volta
  function listaZips(origem, lista) {
    return `<ul class="zips">${lista.map(x => {
      const chave = `${origem}:${x.nome}`;
      return `<li><span><b>${esc(dataAs(x.em))}</b><small>${esc(tamanho(x.tamanho))} · ${esc(origem === 'backup' ? x.nome : (x.motivo || 'automática'))}</small></span>
        ${S.confirma === chave ? '' : `<button class="btn out peq" data-a="dados-pedir" data-v="${esc(chave)}">${ic('archive-restore', 'ic-s')}Restaurar</button>`}
        ${S.confirma === chave ? confirma('dados-restaurar', `${origem === 'backup' ? 'Restaurar este backup' : 'Restaurar esta versão'}? Troca tudo o que há agora${menosIas()}.`, 'archive-restore', 'Restaurar', `data-origem="${origem}" data-nome="${esc(x.nome)}"`) : ''}</li>`;
    }).join('')}</ul>`;
  }
  // 1.54.0 (o dono: "padronizar os nomes… mesma coisa as cores dos botões… cor só na parte importante"; "no correria faltou o
  // recurso de versões anteriores"): os seis cartões da família, na ordem e com os nomes de todos os apps; os backups e as
  // versões numa janela (Ver backups, Ver versões)
  function cardDados(e) {
    // 1.166.0: relidos a cada vez que se entra na aba: o app cria backup e versão sozinho, e o espaço que faltava pode ter voltado
    if (!S.dadosPedidos) { S.dadosPedidos = true; carregarDados(); }
    const imp = S.importar, ruim = !!(e.dados || {}).nao_abriu, zip = ic('baixar', 'ic-s') + 'Baixar ZIP', dono = administra();
    // 1.158.0: com os dados sem abrir, o Exportar e o Criar backup guardariam uma casa vazia: apagados, com o porquê em cima
    return `${ruim ? `<section class="card" id="nao-abriu">${cab('alert', 'Os dados não abriram')}
        <p class="lead">${naoAbriu()}</p>
        <p class="lead">Até lá, o Exportar e o Criar backup ficam desligados, para não guardar uma cópia vazia.</p></section>
      ` : ''}<section class="card" id="exportar">${cab('baixar', 'Exportar')}
        <p class="lead">Leva as configurações, as conversas e as suas chaves (WhatsApp, Gemini, Claude e YouTube): guarde como uma senha. O Gemini Notebook e a Conta do Google, você liga de novo.</p>
        <div class="exp-linha"><span class="exp-ic">${ic('arquivo', 'ic-s')}</span><div><b>Tudo (ZIP)</b><small>As configurações, as conversas, as rondas e o Uso da IA.</small></div>
          ${ruim ? `<button class="btn out" disabled>${zip}</button>` : `<a class="btn out" href="api/dados/exportar" download>${zip}</a>`}</div></section>
      <section class="card" id="backup">${cab('archive', 'Backup na pasta share')}
        <p class="lead">Cópia completa em <code>share/correria/backups</code>. Os backups do Home Assistant também incluem o CorrerIA.</p>
        <div class="dados-acoes${dono ? ' dois' : ''}"><button class="btn pri" data-a="dados-backup"${ruim ? ' disabled' : ''}>${ic('archive', 'ic-s')}Criar backup</button>
          ${dono ? `<button class="btn out" data-a="janela" data-v="backups">${ic('archive-restore', 'ic-s')}Ver backups</button>` : ''}</div>
        ${e.backup_auto && (S.dados || {}).sem_espaco ? '<div class="status erro" role="status"><span>O backup sozinho está parado: há menos de 2&nbsp;GB livres no Home Assistant. Libere espaço.</span></div>' : ''}
        <div class="linha-sw"><div>${tituloLinha('calendar-clock', 'Criar backup sozinho')}<span>Um por semana. Ficam os 10 últimos.</span></div>
          <button class="sw${e.backup_auto ? ' on' : ''}" data-a="backup-auto" role="switch" aria-checked="${!!e.backup_auto}" aria-label="Criar backup sozinho"${ruim ? ' disabled' : ''}></button></div></section>
      ${dono ? `<section class="card" id="importar">${cab('subir', 'Importar')}
        <p class="lead">O arquivo de um Exportar ou de um backup. Troca tudo o que há agora.</p>
        ${imp ? confirma('dados-importar', `Trocar tudo pelo arquivo ${imp.nome}${menosIas()}?`, 'subir', 'Importar')
          : `<div class="dados-acoes"><button class="btn out" data-a="dados-escolher">${ic('subir', 'ic-s')}Escolher arquivo</button></div>`}
        <input type="file" id="dados-arquivo" accept=".zip,application/zip" hidden></section>
      <section class="card" id="versoes">${cab('archive-restore', 'Versões anteriores')}
        <p class="lead">O app guarda uma cópia sozinho enquanto você usa e antes de importar, restaurar ou começar do zero.</p>
        <div class="dados-acoes"><button class="btn out" data-a="janela" data-v="versoes">${ic('archive-restore', 'ic-s')}Ver versões</button></div></section>` : ''}
      <section class="card" id="onde">${cab('database', 'Onde ficam os dados')}
        <p class="lead">Na pasta <code>/data</code> do app, que entra no backup do Home Assistant.</p>
        <p class="lead">A Memória da IA é de todos os apps e fica na pasta share (<code>share/familia/memoria_ia.json</code>).</p></section>
      ${dono ? `<section class="card" id="zerar">${cab('trash', 'Começar do zero')}
        <p class="lead">Apaga as conversas, as rondas feitas, as que você criou ou mudou e o Uso da IA. As configurações e as IAs conectadas ficam. ${(e.google || {}).ligado ? 'A Conta do Google sai, e as planilhas continuam no seu Drive. ' : (e.emails || {}).on ? 'A Conta do Google sai. ' : ''}${(e.emails || {}).on ? 'Os E-mails do governo desligam. ' : ''}Antes, o app guarda uma cópia em Versões anteriores.</p>
        ${S.confirma === 'zerar' ? confirma('dados-zerar', 'Apagar tudo, menos as configurações?', 'trash', 'Apagar tudo')
          : `<div class="dados-acoes"><button class="btn perigo" data-a="dados-pedir" data-v="zerar">${ic('trash', 'ic-s')}Apagar tudo</button></div>`}</section>` : ''}`;
  }
  /* 1.54.0 (o dono: "só clicar no quadro para editar ele, abrir em nova janela, ficou feio abrindo na mesma, mesma coisa para
     a ronda"): a janela da família, por cima da tela (embaixo no celular, no meio no computador): os backups, as versões
     anteriores, uma lista do Quadro e o editor de uma ronda. O Voltar do celular, o X e o fundo fecham. */
  function janelaConteudo(e) {
    const d = S.dados || { backups: [], versoes: [] };
    // o Abrir tudo e o Fechar tudo da janela (o Editar ronda, o Novo quadro) no cabeçalho, antes do X, sem a linha fina
    // (o dono, com as duas linhas no alto: "gostei da ideia 1, pode seguir")
    const cabJ = (icone, titulo, dobrar = '') => `<div class="jn-cab"><span class="rot-ic">${ic(icone)}</span><h2>${esc(titulo)}</h2>${dobrar.replace('class="dobrar-tudo"', 'class="dobrar-tudo dt-cab"')}<button class="bt-icone" data-a="janela-fechar" tabindex="-1" aria-label="Fechar">${ic('x')}</button></div>`;
    if (S.tela === 'ronda-editor' && S.ed) return { larga: true, titulo: S.ed.id ? 'Editar ronda' : 'Nova ronda', html: cabJ('ronda', S.ed.id ? 'Editar ronda' : 'Nova ronda', dobrarTudoB('.rot, .rd-app-h, .dobra-campo', '#janela .janela')) + telaEditor(true) };
    if (S.qd && S.tela === 'quadros') return { larga: true, titulo: S.qd.id ? S.qd.nome || 'Quadro' : 'Novo quadro', html: cabJ(icLista(S.qd), S.qd.id ? S.qd.nome || 'Quadro' : 'Novo quadro', dobrarTudoB('.rot, .rd-app-h, .dobra-campo', '#janela .janela')) + editorQuadro(e) };
    const daOrdem = /^(gr|rel)-ordem$/.exec(S.janela || '');  // 1.140.0: a dos Gráficos; 1.166.0: e a do Relatório
    if (daOrdem) return { titulo: 'Ordem dos cartões', html: cabJ('grip-vertical', 'Ordem dos cartões') + ordemCorpo(daOrdem[1], e) };
    if (S.janela === 'backups') return { titulo: 'Backups', html: cabJ('archive', 'Backups') + (FALTOU.dados ? deNovo('dados') : d.backups.length ? listaZips('backup', d.backups) : `<p class="vazio">Nenhum backup. ${(e.dados || {}).nao_abriu ? 'Importe um arquivo em Mais › Configurações › Dados' : 'Toque em Criar backup'}.</p>`) };
    if (S.janela === 'versoes') return { titulo: 'Versões anteriores', html: cabJ('archive-restore', 'Versões anteriores') + (FALTOU.dados ? deNovo('dados') : d.versoes.length ? listaZips('versao', d.versoes) : '<p class="vazio">Nenhuma versão anterior. A primeira aparece depois que você mudar alguma coisa.</p>') };
    return null;
  }
  /* 1.60.0 (o dono: "vale para todos os apps, se eu altero algo e clico em fechar ou voltar, deve perguntar se quero mesmo
     descartar sem salvar ou salvar as alterações"): o editor da ronda e o do quadro guardam o que era (orig); mudou, o X, o
     fundo e o Voltar perguntam «Salvar as mudanças?». O Voltar do celular já saiu da entrada do editor quando o app fica
     sabendo: o app volta para ela com o history.forward() (nenhuma entrada nova, que o Chrome pularia) e mostra a pergunta;
     o Voltar com a pergunta aberta fecha o editor sem salvar (1.66.0). */
  const sigEd = ed => JSON.stringify([ed.nome || '', ed.resumo || '', !!ed.onde, ed.etapas.map(x => [x.de || x.ferramenta || x.id || '', x.pergunta || '', x.quando || '', x.pedido || ''])]);
  const sigQd = qd => JSON.stringify([qd.nome || '', qd.bloco || '', qd.modo || '', qd.sensores.map(x => [x.id, x.nome || '']), qd.estilo || '', qd.colunas || 0, qd.tamanho || '']);
  // 1.73.0 (o dono: "na parte de quadros temos que ter a opção de indicar se queremos em forma de linha (e a quantidade de
  // colunas) ou em forma animada"): o estilo e as colunas de cada lista (os de início, como o quadro.estilo_de do servidor)
  const ESTILO_INICIO = {};  // 1.97.0: os prontos começam no desenho próprio (o do Ar-condicionado são os cartões)
  const proprios = () => (S.e && S.e.quadro && S.e.quadro.proprios) || [];  // 1.97.0: os quadros com desenho próprio (quadro.VIS)
  // 1.76.0: o que era fixo no painel da CronologIA (ela desenha; aqui só o bloco): A seguir, Depois, Tarefas do dia e a folha;
  // 1.84.0 (o dono: "separar o agora e o depois em itens separados para ser adicionado em diferentes quadros"): o Acontecendo agora
  const FIXOS_CR = ['aseguir', 'depois', 'tarefasdia', 'folha', 'agora'];
  const SEM_ESTILO = ['placar', 'tempo', 'energia', ...FIXOS_CR];
  const estiloDe = l => {
    const tem = proprios().includes(l.pronta);
    const e = l.estilo === 'linhas' || l.estilo === 'cartoes' || (l.estilo === 'proprio' && tem) ? l.estilo : ESTILO_INICIO[l.pronta] || (tem ? 'proprio' : 'linhas');
    return [e, [1, 2, 3].includes(l.colunas) ? l.colunas : e === 'linhas' ? 1 : 2];
  };
  const mudouEditor = () => !!((S.tela === 'ronda-editor' && S.ed && S.ed.orig !== sigEd(S.ed)) || (S.tela === 'quadros' && S.qd && S.qd.orig !== sigQd(S.qd)));
  const perguntaSair = () => `<div class="sair-fundo" id="sair" data-a="sair-ficar"><div class="sair-caixa" role="alertdialog" aria-modal="true" aria-labelledby="sair-t">
      <div class="jn-cab"><span class="rot-ic">${ic('alert')}</span><h2 id="sair-t">Salvar as mudanças?</h2></div>
      <p>Você mudou e não salvou.</p>
      <div class="dados-acoes dois"><button class="btn perigo" data-a="sair-descartar">${ic('x', 'ic-s')}Descartar</button><button class="btn pri" data-a="sair-salvar">${ic('check', 'ic-s')}Salvar</button></div></div></div>`;
  function descartarEditor() {
    S.sair = false;
    if (S.tela === 'ronda-editor' && S.ed) {
      S.ed.orig = sigEd(S.ed);
      if ((history.state || {}).tela === 'ronda-editor') voltar();
      else { S.tela = (history.state || {}).tela || 'rondas'; render(); }
    } else { S.qd = null; S.confirma = null; render(); }
  }
  function fecharJanela() {
    if (mudouEditor()) { S.sair = true; render(); return; }  // 1.60.0
    if (S.tela === 'ronda-editor') { voltar(); return; }
    S.janela = null; S.qd = null; S.confirma = '';
    render();
  }
  function pintarJanela(e) {
    let el = document.getElementById('janela');
    const j = S.e ? janelaConteudo(e) : null;
    document.body.classList.toggle('com-janela', !!j);
    if (!j) { S.qdVer = false; if (el) el.remove(); return; }
    const novo = !el;
    if (novo) { el = document.createElement('div'); el.id = 'janela'; el.className = 'jn-fundo'; document.body.appendChild(el); }
    const corpo = el.querySelector('.janela'), topo = corpo ? corpo.scrollTop : 0;
    const foco = focoDe(el);  // 1.63.0: desenhada de novo, a janela devolve o foco do teclado para o mesmo lugar
    // 1.111.0 (o PADROES.md, «Janelas largas»): as de editar (a ronda, o quadro) vão até 1280 px no computador
    el.innerHTML = `<div class="janela${j.larga ? ' larga' : ''}" role="dialog" aria-modal="true" tabindex="-1" aria-label="${esc(j.titulo)}">${j.html}</div>`;
    // 1.59.3 (o dono: "quando clico em retrair ali nas etapas, ele não retrai"): os cartões da janela também fecham pelo
    // cabeçalho (antes, só os da tela: o toque gravava e nada mudava)
    const F = fechadas();
    el.querySelectorAll('section.card > .rot[data-dobra]').forEach(r => r.parentElement.classList.toggle('fechada', F.has(r.dataset.dobra)));
    dobrarCampos(el);
    // 1.79.0: a linha do Fechar tudo (a do app e a que o dobrartudo.js põe nas outras janelas) antes de voltar a rolagem
    if (window.dobrarTudo) window.dobrarTudo.rotular(document);
    el.querySelector('.janela').scrollTop = topo;
    if (S.sair && mudouEditor()) el.insertAdjacentHTML('beforeend', perguntaSair()); else S.sair = false;  // 1.60.0
    if (S.qdVer && S.qd && !S.sair) {  // 1.137.1
      el.insertAdjacentHTML('beforeend', previaJanela());
      // 1.139.0 (o dono, com o print da Prévia: "A tela deve ficar no padrão de retrair e lá embaixo antes da prévia deve
      // ter um título chamado Prévia retraível conforme padrões"): os campos dela fecham pelo título, com o Abrir tudo
      dobrarCampos(el.querySelector('#qd-ver'));
      if (window.dobrarTudo) window.dobrarTudo.rotular(document);
    } else if (!S.qd) S.qdVer = false;
    if (foco) voltarFoco(el, foco);
    else if (novo && teclado()) el.querySelector('.janela').focus({ preventScroll: true });  // 1.63.0: o Tab começa na janela
  }
  /* 1.63.0 (o dono: "fui tentando usar tab… muda da tela atrás, focando nas opções da barra lateral"): o teclado de verdade
     (o computador); o elemento com o foco dentro de uma caixa, para pôr de novo depois de desenhar */
  const teclado = () => matchMedia('(hover: hover) and (pointer: fine)').matches;
  /* 1.80.0 (o PADROES.md, «Campo obrigatório»; o dono: "o foco deve ir para o campo obrigatório quando rodado em desktop, no
     celular nunca ir para o campo automático, pois isso iria disparar o teclado do celular"): o campo que o Salvar recusou
     ganha a borda vermelha (aria-invalid, que sai assim que a pessoa escreve); no computador, o foco nele, já à vista; no
     celular, nunca o foco (abriria o teclado): só a rolagem até ele, quando está fora da tela. Devolve "foco", "rolou" ou "". */
  function recusar(campo, win = window) {
    if (!campo) return '';
    campo.setAttribute('aria-invalid', 'true');
    campo.addEventListener('input', () => campo.removeAttribute('aria-invalid'), { once: true });
    if (win.matchMedia && win.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      campo.focus({ preventScroll: true });
      campo.scrollIntoView({ block: 'center' });
      return 'foco';
    }
    const r = campo.getBoundingClientRect(), pe = campo.closest && campo.closest('.janela') && document.querySelector('#janela .jn-pe');  // 1.166.0: ou atrás do pé
    if (r.top < 0 || r.bottom > (pe ? pe.getBoundingClientRect().top : win.innerHeight || 0)) { campo.scrollIntoView({ block: 'center' }); return 'rolou'; }
    return '';
  }
  const FOCO_SEL = 'a[href], button, input, select, textarea, [tabindex]';
  /* 1.152.0 (o dono: "quando clico no agrupar por ele fica mudando o scroll da tela e sobe pra cima"): redesenha com o que foi
     tocado no mesmo lugar da tela. Rola o que rola em volta dele (o painel da Tela cheia, a página do app ou a do Home
     Assistant, quando é a mesma origem) só o que ele andou. */
  function semPular(sel, fazer) {
    const antes = document.querySelector(sel), y0 = antes ? antes.getBoundingClientRect().top : null;
    fazer();
    const depois = document.querySelector(sel);
    if (y0 == null || !depois) return;
    const d = Math.round(depois.getBoundingClientRect().top - y0);
    if (Math.abs(d) < 2) return;
    for (let p = depois.parentElement; p && p !== document.body && p !== document.documentElement; p = p.parentElement) {
      const o = getComputedStyle(p).overflowY;
      if ((o === 'auto' || o === 'scroll') && p.scrollHeight > p.clientHeight) { p.scrollTop += d; return; }
    }
    window.scrollBy(0, d);
  }
  function focoDe(caixa) {
    const a = document.activeElement;
    if (!a || a === document.body || !caixa.contains(a)) return null;
    return { id: a.id, a: a.dataset && a.dataset.a, v: a.dataset && a.dataset.v, i: [...caixa.querySelectorAll(FOCO_SEL)].indexOf(a), janela: a.classList.contains('janela') };
  }
  function voltarFoco(caixa, f) {
    const sel = f.janela ? '.janela' : f.id ? '#' + CSS.escape(f.id) : f.a ? `[data-a="${CSS.escape(f.a)}"]${f.v != null ? `[data-v="${CSS.escape(f.v)}"]` : ':not([data-v])'}` : '';
    // 1.158.0: o que está à vista (com a lista do Novo quadro fechada, o Ver prévia perdia o foco para um olho escondido)
    const el = (sel && [...caixa.querySelectorAll(sel)].find(x => x.getClientRects().length)) || (f.i >= 0 ? caixa.querySelectorAll(FOCO_SEL)[f.i] : null);
    if (el && el !== document.activeElement) el.focus({ preventScroll: true });
  }
  /* 1.56.0 (o dono: "faltando opção de retrair nos sensores ali, não colocamos o retrair como padrão?"): na janela, cada campo
     fecha pelo título, como nos outros apps; fechado, o escolhido ao lado do título (sem nada, «Nenhum»). O nome do que se
     cria não fecha, nem os campos de cada etapa de uma ronda (a etapa inteira é que fecha, 1.158.0). O aparelho lembra (pelo
     título). */
  const rdAppsFechados = () => { try { return new Set(JSON.parse(guardada('correria-rd-apps') || '[]')); } catch (e) { return new Set(); } };  // 1.60.0
  const camposFechados = () => { try { return new Set(JSON.parse(guardada('correria-campos') || '[]')); } catch (e) { return new Set(); } };
  function valorCampo(c) {
    const meu = x => x.closest('.campo') === c && !x.closest('.dobra-campo');
    // 1.82.3 (o dono, com o print de «O que mostrar · Meus sensoresOs sensores que você escolher.»: "tá mostrando tudo colado"):
    // o botão sem a linha de baixo (small) e sem os ícones, em qualquer nível (nos prontos, a small fica dentro de um span)
    const txt = b => { const k = b.cloneNode(true); k.querySelectorAll('small, svg').forEach(x => x.remove()); return k.textContent.replace(/\s+/g, ' ').trim(); };
    const v = [...c.querySelectorAll('.on, [aria-checked="true"]')].filter(b => meu(b) && b.matches('button')).map(txt).filter(Boolean);
    if (v.length) return [...new Set(v)].join(', ');
    const nomes = [...c.querySelectorAll('.qd-esc li b')].filter(meu).map(b => b.textContent.trim()).filter(Boolean);
    if (nomes.length) return nomes.join(', ');
    return [...c.querySelectorAll('select, textarea, input')].filter(meu)
      .map(x => (x.tagName === 'SELECT' ? (x.selectedOptions[0] || {}).textContent || '' : x.value || '').split('\n')[0].trim()).filter(Boolean).join(' · ');
  }
  function dobrarCampos(raiz) {
    const F = camposFechados();
    // 1.158.0: O que mostrar, do Novo quadro, abre em todo quadro novo e fecha com o escolhido (não fica guardado no aparelho)
    if (S.qd && !S.qd.lista) F.add('#qd-pronto'); else F.delete('#qd-pronto');
    raiz.querySelectorAll('.janela .campo, .qd-ver-caixa .campo').forEach(c => {
      const r = c.firstElementChild;
      if (!r || !r.matches('label, b') || !c.children[1] || c.closest('li') || c.querySelector('#qd-nome, #rd-nome')) return;
      const k = c.id ? '#' + c.id : r.textContent.replace(/\s*\(.*\)\s*$/, '').trim();  // com id, o do campo (dois «Sensores» na pronta)
      r.classList.add('dobra-campo');
      r.dataset.campo = k;
      r.setAttribute('role', 'button');
      r.setAttribute('tabindex', '-1');  // 1.63.0 (o dono: "o tab foca em expandir/retrair, quando nunca deveria")
      r.setAttribute('aria-expanded', String(!F.has(k)));
      const v = c.hasAttribute('data-sem-valor') ? '' : valorCampo(c) || (c.querySelector('#qd-busca') ? '' : 'Nenhum');  // 1.83.0: a Prévia não tem escolhido
      r.insertAdjacentHTML('beforeend', (v ? `<span class="fl-val">· ${esc(v)}</span>` : '') + ic('chev', 'ic-s seta'));
      c.classList.toggle('fechado', F.has(k));
    });
  }
  function dobrarCampo(r) {
    const F = camposFechados(), k = r.dataset.campo;
    if (k === '#qd-pronto') { S.qd.lista = !S.qd.lista; render(); return; }
    if (F.has(k)) F.delete(k); else F.add(k);
    guardar('correria-campos', JSON.stringify([...F]));
    render();
  }
  const TEMAS = [['auto', 'Sistema', 'phone'], ['claro', 'Claro', 'sun'], ['escuro', 'Escuro', 'moon']];
  function cardTema() {
    return `<section class="card" id="tema">${cab('contrast', 'Tema')}<p class="lead">Cada aparelho guarda a sua escolha. Sistema segue o do Home Assistant.</p>
      <div class="temas" role="radiogroup" aria-label="Tema">${TEMAS.map(([k, n, i]) => `<button role="radio" aria-checked="${S.tema === k}" class="${S.tema === k ? 'on' : ''}" data-a="tema" data-v="${k}">${ic(i)}<span>${n}</span></button>`).join('')}</div></section>`;
  }
  const TAG = 'M8 0h20a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8L0 13V7z', FURO = 'M9.7 10a2.7 2.7 0 1 0-5.4 0a2.7 2.7 0 1 0 5.4 0z';
  function cardCor(e) {
    const ap = e.aparencia || {}, dia = ap.cor_dia !== false, atual = corAtual(e);
    return `<section class="card" id="cor">${cab('palette', 'Cor do app')}<p class="lead">Vale para todos os aparelhos.</p>
      <div class="linha-sw"><div>${tituloLinha('calendar', 'Cor do dia')}<span>Muda a cor do app todo dia, a mesma em todos os apps.</span></div>
        <button class="sw${dia ? ' on' : ''}" data-a="cor-dia" role="switch" aria-checked="${dia}" aria-label="Cor do dia"></button></div>
      <div class="cores" role="radiogroup" aria-label="Cor do app">${PALETA.map(c => `<button class="tsw${c.id === atual ? ' on' : ''}" role="radio" aria-checked="${c.id === atual}" style="--a:${c.fill}" data-a="cor" data-v="${c.id}">
        <svg viewBox="-5 -5 40 30" aria-hidden="true"><path class="sw-ring" d="${TAG}"/><path class="sw-gap" d="${TAG}"/><path class="sw-fill" d="${TAG + FURO}"/><path class="sw-check" d="m14.6 10.3 3.2 3.2 6.5-6.9"/></svg><span>${c.nome}</span></button>`).join('')}</div></section>`;
  }

  // Atalho no celular (igual em todos os apps da família): o caminho do app no Home Assistant, para um ícone na tela inicial
  // que abre o app direto (Atalho fixado do app do Home Assistant no Android). Fora do Home Assistant, não aparece.
  function cardAtalho(e) {
    if (!e.atalho) return '';
    return `<section class="card" id="atalho">${cab('phone', 'Atalho no celular')}<p class="lead">Um ícone na tela inicial do celular que abre o CorrerIA direto.</p>
      <ol class="passos"><li>No app do Home Assistant: <b>Configurações › Aplicativo complementar › Gerenciar atalhos</b>.</li><li>Em <b>Atalho fixado</b>, escolha o tipo <b>Painel</b> e cole o <b>Caminho</b> abaixo.</li></ol>
      <div class="campo">${rotulo('f-atalho', 'phone', 'Caminho')}<div class="copiar pilha"><input id="f-atalho" class="inp" readonly value="${esc(e.atalho)}"><button class="btn peq out" data-a="copiar" data-v="f-atalho" aria-label="Copiar o caminho">${ic('copy', 'ic-s')}Copiar</button></div></div></section>`;
  }

  /* ---------- Configurações › Integrações › Uso da IA: as chamadas da IA do WhatsApp e da conversa da tela (tokens estimados), no
     padrão dos outros apps (0.15.0): Hoje, 7 dias e Este mês; uma barra por dia (tocar mostra o dia); os tipos; Últimas chamadas recolhidas */
  // 1.151.0 (o dono: "tudo que chama a IA precisa ter um nome claro do que é"; "IA é custo, quando o custo ficar alto
  // precisaremos saber o que mais gera custo"): o WhatsApp é o responder no WhatsApp; o Resumo, o do dia e o da semana no celular
  const TIPO_USO = { whatsapp: 'Responder no WhatsApp', conversa: 'Conversa por chat', pesquisa: 'Pesquisa na internet', resumo: 'Resumo do dia e da semana',
    'conversa:claude': 'Conversa por chat (Claude API)', 'whatsapp:claude': 'Responder no WhatsApp (Claude API)',  // 1.132.0
    'conversa:gemini': 'Conversa por chat (Gemini API)', 'whatsapp:gemini': 'Responder no WhatsApp (Gemini API)',  // 1.133.0
    'pesquisa:gemini': 'Pesquisa na internet (Gemini API)', 'pesquisa:claude': 'Pesquisa na internet (Claude API)',
    arquivo: 'Ler fotos e PDFs', 'arquivo:claude': 'Ler fotos e PDFs (Claude API)', 'arquivo:gemini': 'Ler fotos e PDFs (Gemini API)',  // 1.142.0
    'teste:claude': 'Testar o modelo escolhido (Claude API)', 'teste:gemini': 'Testar o modelo escolhido (Gemini API)',  // 1.159.0
    'resumo:claude': 'Resumo do dia e da semana (Claude API)', 'resumo:gemini': 'Resumo do dia e da semana (Gemini API)', 'ferramentas:sentido': 'Entender de qual app é cada pergunta (Gemini API)',
    email: 'Resumir os e-mails do governo', 'email:claude': 'Resumir os e-mails do governo (Claude API)', 'email:gemini': 'Resumir os e-mails do governo (Gemini API)' };  // 1.170.0
  // 1.131.0: os apps que usam a central daqui (1.135.0, nas palavras de quem usa): «EconomIA: achar parecidos», «InventarIA: pesquisa na internet», «GerencIA: perguntas à IA (Claude)»
  const APP_NOME = { cronologia: 'CronologIA', economia: 'EconomIA', gerencia: 'GerencIA', inventario: 'InventarIA', memoria: 'MemorIA', odisseia: 'OdisseIA', resolvia: 'ResolvIA', correria: 'CorrerIA' };
  // 1.151.0 (o dono, com o print do custo: "tem coisas ali sem o app que originou ela, tem que ter sempre, tem que aparecer
  // APP: Conversa"): o que é do próprio CorrerIA também com o nome do app na frente, como as linhas dos outros apps
  function nomeUso(k) {
    if (TIPO_USO[k]) return `CorrerIA: ${TIPO_USO[k]}`;
    const m = /^(sentido|busca|direta|fala):([a-z0-9]+)(?::(claude|gemini))?(?::(.+))?$/.exec(String(k || ''));
    if (!m) return String(k || '');
    const a = APP_NOME[m[2]] || m[2], q = m[3] === 'gemini' ? 'Gemini' : 'Claude';
    // 1.152.0 (o dono: "conversa é conversar, e pergunta à IA não é conversar também?"): o que o app pediu («GerencIA: Ler
    // holerite (Gemini)»); sem o nome do pedido (os de antes), «pedidos sem descrição». 1.152.1 (o dono: "precisa ser claro o
    // que é, estamos falando de custos"; "pedidos do app é igual escrever banana e mandioca"): o achar parecidos do EconomIA
    // diz o que é, «reconhecer o mesmo produto nas lojas e ofertas»
    if (m[1] === 'fala') return `${a}: ${m[2] === 'correria' ? 'Passar' : 'passar'} a fala para texto (Gemini${m[2] === 'correria' ? ' API' : ''})`;  // 1.164.0
    return m[1] === 'sentido' ? `${a}: ${m[2] === 'economia' ? 'reconhecer o mesmo produto nas lojas e ofertas' : 'comparar textos pelo sentido'}` : m[1] === 'busca' ? `${a}: pesquisa na internet${m[3] ? ` (${q})` : ''}` : `${a}: ${m[4] ? maiuscula(m[4]) : 'pedidos antigos sem descrição'} (${q})`;
  }
  // 1.151.0 (o dono: "criar agrupamentos, por Agente (Claude, Gemini), por Tipo e App e por Modelo Aplicado (Conversa,
  // Perguntas, Resumo)"; antes, "como saber mais detalhes sobre quem e o que está consumindo tokens"): o custo do mês por
  // app e tipo (uma linha cada, como antes), só por app (quem gasta), por IA ou só pelo tipo (o que gasta)
  const AGRUPAR_USO = [['linha', 'App e tipo', 'list-checks'], ['app', 'App', 'package'], ['ia', 'IA', 'sparkles'], ['tipo', 'Tipo', 'tag']];
  const TIPO_GRUPO = { conversa: 'Conversa por chat', whatsapp: 'Responder no WhatsApp', pesquisa: 'Pesquisa na internet', busca: 'Pesquisa na internet', resumo: 'Resumo do dia e da semana',
    arquivo: 'Ler fotos e PDFs', teste: 'Testar o modelo escolhido', ferramentas: 'Entender de qual app é cada pergunta', sentido: 'Reconhecer o mesmo produto', fala: 'Passar a fala para texto', direta: 'Pedidos antigos sem descrição', email: 'Resumir os e-mails do governo' };
  const maiuscula = t => String(t).charAt(0).toUpperCase() + String(t).slice(1);
  function grupoUso(k, por, ia) {
    const s = String(k || ''), m = /^(sentido|busca|direta|fala):([a-z0-9]+)(?::(?:claude|gemini))?(?::(.+))?$/.exec(s);
    if (por === 'app') return m ? (APP_NOME[m[2]] || m[2]) : 'CorrerIA';
    // 1.152.0: o pedido do app pelo que ele pediu (a conversa do GerencIA junto da Conversa)
    // 1.152.3 (o dono: "os tipos do economia não deveriam aparecer no correria? já que lá tem o uso da IA de TODOS OS APPS?"): o
    // pedido antigo, de antes de o CorrerIA guardar o nome (1.152.0), diz de qual app é
    if (por === 'tipo') return m && m[1] === 'direta' ? (m[3] ? maiuscula(m[3]) : `Pedidos antigos sem descrição (${APP_NOME[m[2]] || m[2]})`) : TIPO_GRUPO[s.split(':')[0]] || nomeUso(s);
    if (por === 'ia') {
      const p = ia || (/:claude(:|$)/.test(s) ? 'claude' : /:gemini(:|$)/.test(s) || /^(sentido:|ferramentas:sentido$)/.test(s) ? 'gemini' : '');
      return p === 'claude' ? 'Claude API' : p === 'gemini' ? 'Gemini API' : 'Pedidos antigos, sem o nome da IA';
    }
    return nomeUso(s);
  }
  // o custo estimado das chamadas diretas (os tokens de verdade, pelos preços da tabela do app)
  function custoUso(c, mil) {
    if (!c || !(c.tipos || []).length) return '';
    // 1.137.1 (o dono, com o print do Uso da IA: "organizar isso aqui, olha a zona"): um título, os três quadros como os de
    // cima e a lista do mês em linhas, no lugar da frase comprida e das etiquetas coladas nela
    const tile = (k, n) => `<div class="uso-t din"><span class="k">${k}</span>${n > 0 && n < 0.01 ? `<b>${junto('US$ 0')}</b><span class="s">menos de 1 centavo</span>` : `<b>${usd(n)}</b>`}</div>`;
    // 1.151.0 (o dono, com o print: "é o total de tokens agrupados isso?"): cada linha é o mês inteiro daquele tipo; com
    // quantos pedidos ele somou. Sem a frase «A lista é deste mês…» embaixo (o dono: "pode tirar fora esse comentário")
    const pedidos = t => t.chamadas ? ` · ${t.chamadas} ${t.chamadas === 1 ? 'pedido' : 'pedidos'}` : '';
    // o dono: "deixa dentro de um card chamado Agrupar por, que já tem nos padrões" (PADROES.md, «O alto das listas»):
    // um cartão, a linha que fecha e abre (fechado, o escolhido ao lado) e as escolhas numa barra só
    const por = AGRUPAR_USO.some(([k]) => k === S.usoPor) ? S.usoPor : 'linha', grupos = {}, agF = guardada('correria-uso-por-fechado') === '1';
    for (const t of c.tipos) {
      const g = grupoUso(t.tipo, por, t.ia), x = grupos[g] || (grupos[g] = { nome: g, usd: 0, tokens: 0, chamadas: 0, buscas: 0 });
      x.usd += +t.usd || 0;
      x.tokens += (t.entrada || 0) + (t.cache_lida || 0) + (t.cache_gravada || 0) + (t.saida || 0);
      x.chamadas += t.chamadas || 0;
      x.buscas += t.buscas || 0;
    }
    const linhas = Object.values(grupos).sort((a, b) => b.usd - a.usd);
    // 1.159.0: um modelo novo pode chegar antes de o app saber quanto ele custa: os tokens contam, e o custo diz o que falta
    const sp = c.sem_preco || [], falta = sp.length ? `<p class="uso-nota">Sem preço na tabela: ${esc(sp.length > 1 ? `${sp.slice(0, -1).join(', ')} e ${sp[sp.length - 1]}` : sp[0])}. O custo ${sp.length > 1 ? 'deles' : 'dele'} não está somado.</p>` : '';
    // 1.152.0 (o dono: "renomear para Custo do mês do ...")
    return `<div class="como">${tituloLinha('wallet', 'Custo do mês do Claude API e do Gemini API')}</div>
      <div class="uso-ts">${tile('Hoje', c.hoje)}${tile('7 dias', c.semana)}${tile('Este mês', c.mes)}</div>${falta}
      <div class="alto-card uso-agrupar"><div class="agrupar${agF ? ' fechado' : ''}"><button class="agrupar-l" id="uso-por-l" data-a="uso-por-dobra" aria-expanded="${!agF}">${ic('layers', 'ic-s')}<span>Agrupar por</span>${agF ? `<span class="agrupar-val">· ${AGRUPAR_USO.find(([k]) => k === por)[1]}</span>` : ''}${ic('chev', 'ic-s seta')}</button>
      <div class="chips-tempo quatro uso-por" role="radiogroup" aria-labelledby="uso-por-l"${agF ? ' hidden' : ''}>${AGRUPAR_USO.map(([k, n, i]) => `<button role="radio" aria-checked="${por === k}" class="chip${por === k ? ' on' : ''}" data-a="uso-por" data-v="${k}">${ic(i, 'ic-s')}${n}</button>`).join('')}</div></div></div>
      <ul class="uso-custo" aria-label="Custo neste mês">${linhas.map(t => `<li><b>${esc(t.nome)}</b><span class="v">${usd(t.usd)}</span><span class="t">${mil(t.tokens)} tokens${pedidos(t)}${t.buscas ? ` · ${t.buscas} ${t.buscas === 1 ? 'busca' : 'buscas'}` : ''}</span></li>`).join('')}</ul>`;
  }
  const RES_USO = { cota: 'recusado pelo limite', formato: 'resposta que não deu para ler', erro: 'erro' };
  const SEM = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
  const chamadas = n => `${n} ${n === 1 ? 'pedido' : 'pedidos'}`;  // 1.137.0: «chamada» vira «pedido»
  // 1.14.0: onde ver o consumo e o saldo de cada IA em uso (a de conversar e a de pesquisar), como nos outros apps
  const PROVEDORES = [
    [/google|gemini/, () => `Gemini: veja o consumo e o limite no ${site('https://aistudio.google.com/', 'Google AI Studio')}, em Dashboard › Usage. O saldo fica em Billing.`],
    [/openai|chatgpt|gpt/, () => `OpenAI: veja o consumo e o custo em ${site('https://platform.openai.com/usage', 'platform.openai.com/usage')}.`],
    [/anthropic|claude/, () => `Claude: veja o consumo e o custo no ${site('https://platform.claude.com/usage', 'Claude Console')}. O saldo fica em ${site('https://platform.claude.com/settings/billing', 'Billing')}.`],
  ];
  function provedoresIA(e) {
    const I = e.ias || {}, L = I.lista || [], de = id => { const x = L.find(y => y.id === id); return x ? `${x.id} ${x.nome}` : (id || ''); };
    const acha = t => PROVEDORES.filter(([re]) => re.test(String(t).toLowerCase()));
    let achados = acha([de(I.escolhida), de(I.pesquisa), (e.ia || {}).nome || '', ...((e.uso_ia || {}).ultimas || []).map(c => c.ia || '')].join(' '));
    if (!achados.length) {  // na padrão do Home Assistant: o provedor das IAs de lá, se for um só
      const todos = new Set(L.flatMap(x => acha(`${x.id} ${x.nome}`)));
      if (todos.size === 1) achados = [...todos];
    }
    // 1.137.0 (T5): sem a nota que não diz onde. 1.152.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil
    // para não aparecer sempre sem necessidade"): numa dobra, fechada de início
    return achados.length ? `<details class="uso-onde"${S.usoOndeAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('info', 'ic-s')}Onde ver o consumo e o saldo</summary>
      ${achados.map(([, nota]) => `<p class="uso-nota">${nota()}</p>`).join('')}</details>` : '';
  }

  function cardUso(e) {
    const u = e.uso_ia;
    if (!u || !u.hoje || !(u.dias || []).length) return '';
    const mil = n => n >= 1000 ? `${String(Math.round(n / 100) / 10).replace('.', ',')} mil` : String(Math.round(n || 0));
    const sub = t => t.cota ? `<span class="s alerta">${t.cota} ${t.cota > 1 ? 'recusados' : 'recusado'} pelo limite</span>` : t.erros ? `<span class="s alerta">${t.erros} com erro</span>` : `<span class="s">≈ ${mil(t.tokens)} tokens</span>`;
    const tile = (k, t) => `<div class="uso-t"><span class="k">${k}</span><b>${t.chamadas || 0}</b>${sub(t)}</div>`;
    const max = Math.max(1, ...u.dias.map(d => d.chamadas || 0));
    const hoje = u.dias[u.dias.length - 1].dia;
    if (!S.usoDia || !u.dias.some(d => d.dia === S.usoDia)) S.usoDia = hoje;
    const nomeDia = d => d === hoje ? 'hoje' : SEM[new Date(d + 'T12:00:00').getDay()];
    const diaLongo = d => d === hoje ? 'Hoje' : `${nomeDia(d)[0].toUpperCase() + nomeDia(d).slice(1)}, ${d.slice(8, 10)}/${d.slice(5, 7)}`;
    const resto = d => `${d.erros ? `, ${d.erros} com erro` : ''}${d.cota ? `, ${d.cota} ${d.cota > 1 ? 'recusados' : 'recusado'} pelo limite` : ''}`;
    const barras = u.dias.map(d => {
      const lab = `${diaLongo(d.dia)}: ${chamadas(d.chamadas || 0)}${resto(d)}`;
      return `<button class="uso-bar" data-a="uso-dia" data-v="${esc(d.dia)}" aria-pressed="${d.dia === S.usoDia}" aria-label="${esc(lab)}" title="${esc(lab)}"><i style="height:${d.chamadas ? Math.max(4, Math.round(d.chamadas / max * 100)) : 0}%"></i></button>`;
    }).join('');
    const sel = u.dias.find(d => d.dia === S.usoDia);
    const ult = (u.ultimas || []).map(c => `<li><b>${esc(nomeUso(c.tipo))}</b>${RES_USO[c.resultado] ? `<span class="r-erro">${RES_USO[c.resultado]}</span>` : ''}
        <span class="t">${c.ia ? `${esc(c.ia)} · ` : ''}${String(c.segundos).replace('.', ',')} s · ≈ ${mil(c.tokens)} tokens · ${esc(quandoCurto(c.quando))}</span>${c.erro ? `<span class="uso-motivo">${esc(c.erro)}</span>` : ''}</li>`).join('');
    // 1.135.0 (o dono: «últimas chamadas deixa abaixo do claude: consumo»): as notas do Gemini e do Claude antes das Últimas chamadas
    // 1.156.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em 2
    // colunas para melhor organização, vale para todos os apps"): no computador, o cartão na largura toda das Configurações,
    // o histórico (os números, as barras, o custo e as notas) à esquerda e os Últimos pedidos à direita, abertos de início
    const ultAberto = S.usoAberto ?? matchMedia('(min-width: 1000px)').matches;
    return `<section class="card" id="uso">${cab('chart', 'Uso da IA')}<p class="lead">Quantas vezes o app usou a IA, dia a dia.</p>
      <div class="uso-cols"><div class="uso-hist"><div class="uso-ts">${tile('Hoje', u.hoje)}${tile('7 dias', u.semana)}${tile('Este mês', u.mes)}</div>
      <div class="uso-chart" role="group" aria-label="Pedidos à IA nos últimos 7 dias">${barras}</div>
      <div class="uso-dias" aria-hidden="true">${u.dias.map(d => `<span>${nomeDia(d.dia)}</span>`).join('')}</div>
      ${/* 1.158.0: só do dia escolhido: os números de hoje já estão no quadrinho */ sel.dia === hoje ? '' : `<p class="uso-cap" aria-live="polite">${diaLongo(sel.dia)}: <b>${chamadas(sel.chamadas || 0)}</b>${resto(sel)}.</p>`}
      ${pedidoUso(e.uso_pedido, mil)}${custoUso(e.custo_ia, mil)}
      ${provedoresIA(e)}</div>
      <div class="uso-cons"><details class="uso-ult"${ultAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('clock', 'ic-s')}Últimos pedidos${(u.ultimas || []).length ? ` (${u.ultimas.length})` : ''}</summary><ul>${ult || '<li>Nenhum pedido.</li>'}</ul></details></div></div>
    </section>`;
  }
  // 1.126.0: o tamanho dos últimos pedidos à IA (vão só as ferramentas dos apps da pergunta), desde que o app ligou
  function pedidoUso(p, mil) {
    if (!p || !p.perguntas) return '';
    // 1.137.0 (CO2 da revisão de textos): sem as rodadas e as ferramentas, que são por dentro (o registro mostra)
    return `<p class="uso-nota uso-pedido">Cada pergunta gasta, em média, ≈ ${mil(p.tokens * (p.rodadas || 1))} tokens.</p>`;
  }
  // 14:32 hoje; 11/11 14:32 nos outros dias (como nos outros apps)
  function quandoCurto(iso) {
    const d = new Date(iso);
    if (isNaN(d)) return '';
    const hm = d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
    return d.toDateString() === new Date().toDateString() ? 'hoje ' + hm : `${d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })} ${hm}`;
  }

  /* ---------- 1.5.0: Configurações › Integrações › Casa: o Home Assistant como mais um app (o Assist liga e desliga o que está
     exposto a ele; ver como está, sem mexer), ligada de início; as mudanças, como as dos apps, depois do sim */
  function cardCasa(e) {
    const c = e.casa || {}, on = !!c.ligado;
    // 1.50.0 (o dono: "não precisa dessa info do preço kWh"): o preço é o da Conta de luz do GerencIA e não aparece aqui
    // 1.108.0 (o dono: "parece que elas se justificam"): o lead e a frase dizem o que a pessoa ganha; o «Cada mudança espera o
    // seu sim» estava errado desde a 1.69.0 (a casa faz na hora; só trancas, alarme e portões esperam, 1.74.0)
    return `<section class="card" id="casa">${cab('casa', 'Casa')}
      <div class="linha-sw"><div>${tituloLinha('luz', 'Mexer na casa')}<span>${!c.disponivel ? 'Só dentro do Home Assistant.' : 'Peça pela Conversa ou pelo WhatsApp, como "liga a luz da entrada": luzes, tomadas, cortinas, ar e cenas.'}</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="casa" role="switch" aria-checked="${on}" aria-label="Mexer na casa"></button></div>
      ${on ? `<div class="sub-op"><div class="sub-box"><p class="lead">Só o que está exposto ao Assist (no Home Assistant, <b>Configurações › Assistentes de voz › Expor</b>). Trancas, alarme e portões esperam o seu <b>sim</b>.</p></div></div>` : ''}</section>`;
  }

  /* ---------- 1.5.0: Configurações › Opções › Tela cheia: em quanto tempo sem uso a Conversa recolhe sozinha */
  /* ---------- Configurações › Opções › Conversas (1.7.0): as conversas paradas há mais de tantos dias saem sozinhas (as da
     tela e as mensagens do WhatsApp), para não ficarem guardadas para sempre */
  /* 1.159.0 (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a
     cada quantos dias ela quer fazer/ quantas horas"): as prontas e, no fim, o Outro (o lápis), que abre o número embaixo,
     como no prazo das rondas. Nada muda até o Salvar do lado dele (menos dias apagam conversas na hora). O guardado que não é
     uma das prontas abre com o Outro marcado. O servidor aceita a mesma faixa (APAGAR_MAX e RECOLHER_MAX) */
  const TEMPOS = {
    apagar_dias: { a: 'apagar-dias', nome: 'Guardar as conversas por', icone: 'calendar', prontas: [7, 30, 90, 0], inicio: 30, de: 0, max: 3650, un: 'dias', rotulo: 'Dias', uns: ['dia', 'dias'],
      dito: q => (q ? `As conversas sem uso por ${q} saem sozinhas` : 'As conversas ficam guardadas') },
    recolher: { a: 'recolher', nome: 'Recolher a Conversa sozinha', icone: 'hourglass', prontas: [1, 3, 5, 10], inicio: 3, de: 1, max: 120, un: 'min', rotulo: 'Minutos', uns: ['minuto', 'minutos'],
      dito: q => `Recolhe depois de ${q} sem uso` },
    // 1.169.0: as planilhas do Google (ler e gravar: fora do config; nomes e icones: os das prontas)
    google_cada: { a: 'google-cada', nome: 'Atualizar as planilhas', icone: 'calendar', prontas: [1, 7, 0], inicio: 1, de: 0, max: 365, rotulo: 'Dias', uns: ['dia', 'dias'],
      nomes: { 1: 'Todo dia', 7: 'Toda semana', 0: 'Só quando eu pedir' }, icones: { 0: 'user' }, ler: e => (e.google || {}).cada, gravar: (n, dito) => acao('google/quando', { cada: n }, dito),
      dito: q => (!q ? 'As listas atualizam só quando você pedir' : `As listas atualizam ${{ '1 dia': 'todo dia', '7 dias': 'toda semana' }[q] || `a cada ${q}`}`) },
    // 1.170.0: os e-mails do governo: guardado em minutos, com o Outro em horas (o vezes)
    gov_minutos: { a: 'gov-minutos', nome: 'Conferir a cada', icone: 'clock', prontas: [15, 30, 60, 360, 1440], inicio: 60, de: 15, max: 168, vezes: 60, rotulo: 'Horas', uns: ['hora', 'horas'],
      nomes: { 15: '15 min', 30: '30 min', 60: '1 hora', 360: '6 horas', 1440: '1 dia' }, ler: e => (e.emails || {}).minutos, gravar: (n, dito) => acao('emails/mudar', { minutos: n }, dito),
      dito: q => `Confere os e-mails a cada ${q}` },
  };
  const tempoDe = k => { const T = TEMPOS[k], n = T.ler ? T.ler(S.e || {}) : (S.e || {})[k]; return Number.isInteger(n) && n >= T.de && n <= T.max * (T.vezes || 1) ? n : T.inicio; };
  // o que se escreve no número fica no S.num: a tela redesenha sozinha a cada poucos segundos, e o campo nascia vazio de novo
  const digitado = (id, guardado) => esc(S.num[id] != null ? S.num[id] : guardado);
  function escolhaTempo(k) {
    const T = TEMPOS[k], n = tempoDe(k), id = 'tempo-' + k, outro = !!S.outro[k] || !T.prontas.includes(n);
    const chip = (v, txt, on, icone) => `<button role="radio" aria-checked="${on}" class="chip${on ? ' on' : ''}" data-a="${T.a}" data-k="${k}" data-v="${v}">${ic(icone, 'ic-s')}${txt}</button>`;
    return `<div class="chips-tempo" role="radiogroup" aria-label="${T.nome}">${T.prontas.map(v => chip(v, (T.nomes || {})[v] || (v ? `${v} ${T.un}` : 'Sempre'), !outro && n === v, (T.icones || {})[v] || (v ? T.icone : 'check'))).join('')}${chip('outro', 'Outro', outro, 'nova')}</div>
        ${outro ? `<div class="ch-ed-nova ronda-outro"><input id="${id}" class="inp" type="text" inputmode="numeric" data-digitos maxlength="${String(T.max).length}" autocomplete="off" aria-label="${T.rotulo}" placeholder="${T.rotulo}" value="${digitado(id, T.prontas.includes(n) ? '' : Math.round(n / (T.vezes || 1)))}">
          <button class="btn pri" id="${id}-ok" data-a="tempo-salvar" data-k="${k}">${ic('check', 'ic-s')}Salvar</button></div><span class="dica">De 1 a ${T.max} ${T.uns[1]}.</span>` : ''}`;
  }
  function cardConversas() {
    // 1.108.0 (o dono: "não entendi esse comentário lá embaixo, não é melhor dizer acima qual a função da opção?"): o que a
    // opção faz vai no lead, em cima do campo; embaixo, nada
    return `<section class="card" id="conversas-velhas">${cab('conversas', 'Conversas')}
      <p class="lead">Apaga sozinho as conversas paradas, da tela e do WhatsApp.</p>
      <div class="campo">${tituloLinha('clock', 'Guardar as conversas por')}
        ${escolhaTempo('apagar_dias')}</div></section>`;
  }
  /* ---------- Mais › Rondas (1.20.0; o dono: "como teremos várias rondas, cria uma aba chamada rondas que deve ficar junto de
     configurações e sobre"): um cartão por ronda (1.137.1, o dono: "tirar o botão começar daqui, para isto tem a outra aba": só o Editar; começar é em Roteiros), o aviso de cômodo sem ronda (uma chave, como
     nos outros apps, com o prazo num quadro embaixo: 15, 30, 45 ou Outro) e as últimas rondas */
  const RONDA_DIAS = [15, 30, 45];
  function carregarRondas() {
    return api.rondas().then(r => { S.rondas = r.rondas || []; S.avisoPessoas = r.aviso || null; guardarRondas(r); veio('rondas'); render(); }).catch(err => { S.rondas = S.rondas || []; FALTOU.rondas = err; if (S.rondas.length) toast(err.message); render(); });
  }
  // 1.21.0: o aviso no celular, como nos outros apps: o Horário (de meia em meia hora, sem AM/PM), o Quem recebe (um
  // botão por pessoa da casa; o app olha para a pessoa, nunca para um aparelho) e o Testar no meu celular
  const HORAS = Array.from({ length: 48 }, (_, i) => `${String(i >> 1).padStart(2, '0')}:${i % 2 ? '30' : '00'}`);
  function quemRecebe(R, aPessoa = 'ronda-pessoa', aTestar = 'ronda-testar', ninguem = '') {
    const P = S.avisoPessoas, para = new Set(R.para || []);
    const eu = P && P.pessoas ? P.pessoas.find(p => p.eu) : null;
    const porque = !P || !P.pessoas ? (P && P.erro) || '' : !eu ? 'Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas).' : !eu.celular ? 'Nenhum celular ligado a você no Home Assistant.' : '';
    let h = `<div class="campo">${tituloLinha('users', 'Quem recebe')}`;
    if (P === undefined) h += '<span class="dica">Procurando as pessoas da casa…</span>';
    else if (!P || !P.pessoas) h += `<span class="dica">${esc((P && P.erro) || 'Não consegui ver as pessoas da casa.')}</span>`;
    else if (!P.pessoas.length) h += '<span class="dica">Nenhuma pessoa da casa no Home Assistant.</span>';
    else {
      // 1.154.0: a pessoa com a cor da CronologIA (p.cor, achada pelo nome no servidor): o pontinho no lugar do ícone e,
      // marcada, o fundo com 18% da cor e a borda na cor (.quem-p.pcor); sem cor, como antes
      const corP = p => PALETA.find(c => c.id === p.cor);
      h += `<div class="quem">${P.pessoas.map(p => `<button class="quem-p${para.has(p.id) ? ' on' : ''}${corP(p) ? ' pcor' : ''}" data-a="${aPessoa}" data-v="${esc(p.id)}" aria-pressed="${para.has(p.id)}"${corP(p) ? ` style="--c:${corP(p).fill}"` : ''}>${corP(p) ? '<i class="pdot" aria-hidden="true"></i>' : ic('user', 'ic-s')}<b>${esc(p.nome)}</b>${p.celular ? '' : '<span>sem celular</span>'}</button>`).join('')}</div>`;
      const sem = P.pessoas.filter(p => para.has(p.id) && !p.celular).map(p => p.nome);
      if (ninguem && !P.pessoas.some(p => para.has(p.id))) h += `<span class="dica">${ninguem}</span>`;  // 1.170.0
      if (sem.length) h += `<span class="dica">Sem celular para ${esc(sem.join(', '))}: ligue o celular à pessoa no Home Assistant.</span>`;
    }
    return h + `</div><button class="btn out op-testar" data-a="${aTestar}"${eu && eu.celular ? '' : ' disabled'}>${ic('send', 'ic-s')}Testar no meu celular</button>${porque ? `<p class="dica op-porque">${esc(porque)}</p>` : ''}`;  // 1.137.0: o porquê na tela (no celular o title não aparece)
  }
  // 1.28.0 (o dono: "deve ficar dentro das opções, nas seções de integrações, chamando de Memória da IA"): o cartão em
  // Configurações › Integrações, depois do IA: o que a casa pediu para a IA lembrar, em toda conversa e em todos os apps
  function carregarLembrancas() {
    return pedir('lembrancas').then(r => { S.lembrancas = r.lembrancas || []; veio('memoria'); render(); }).catch(err => { S.lembrancas = S.lembrancas || []; FALTOU.memoria = err; render(); });
  }
  function cardMemoria() {
    if (!S.lembrancas && !S.lembPedidas) { S.lembPedidas = true; carregarLembrancas(); }
    const L = S.lembrancas;
    // 1.60.0 (o dono: "busca rápida de memórias cadastradas vale para todos os apps"): o campo no alto da lista filtra as frases
    return `<section class="card" id="memoria-ia">${cab('sparkles', 'Memória da IA')}
        <p class="lead">O que você escreve aqui a IA lembra em toda conversa, em todos os apps.</p>
        <div class="campo">${rotulo('lembrar-texto', 'nova', 'O que lembrar')}
          <textarea id="lembrar-texto" class="inp" rows="1" maxlength="240" placeholder="Creme é sempre da categoria Higiene"></textarea></div>
        <div class="dados-acoes mem-acoes"><button class="btn nova" data-a="lembrar-nova">${ic('plus', 'ic-s')}Adicionar na memória</button></div>
        ${FALTOU.memoria && !(L || []).length ? deNovo('memoria') : ''}${L && L.length > 1 ? campoBusca('mem', 'Procurar na memória') : ''}
        ${L && L.length ? `<ul class="lembrancas">${L.map(x => `<li${bqAttr('mem', x.texto, x.app || '', x.quem || '')}><span>${esc(x.texto)}<small>${esc([dataCurta(x.em), x.app, x.quem].filter(Boolean).join(' · '))}</small></span>
          <button class="bt-icone" data-a="lembrar-apagar" data-v="${esc(x.id)}" tabindex="-1" aria-label="Apagar">${ic('trash', 'ic-s')}</button></li>`).join('')}</ul>` : ''}</section>`;
  }
  /* ---------- 1.30.0: criar e mudar rondas (Mais › Rondas › Editar ou Nova ronda). No modo simples: o nome, se é por cômodo,
     quais etapas prontas entram, a ordem e a pergunta de cada uma. O modo avançado (uma chave na tela Rondas) deixa escrever o
     que a IA lê em cada etapa e criar etapas livres, com qualquer leitura dos apps ligados. */
  function carregarEditor() {
    return pedir('rondas/editor').then(r => { S.editor = r; render(); }).catch(err => { toast(err.message); render(); });
  }
  function abrirEditor(id) {
    const r = id && S.editor ? S.editor.rondas.find(x => x.id === id) : null;
    S.ed = r ? { id: r.id, nome: r.nome, resumo: r.resumo || '', onde: r.onde, minha: r.minha, mudada: r.mudada, etapas: r.etapas.map(e => ({ ...e })), add: false }
      : { id: '', nome: '', resumo: '', onde: false, minha: true, mudada: false, etapas: [], add: true };
    S.ed.orig = sigEd(S.ed);  // 1.60.0: o que era, para perguntar antes de fechar sem salvar
    S.confirma = '';
    abrirTela('ronda-editor');
  }
  const nomeEtapa = e => `${e.app} · ${e.grupo && e.grupo !== e.app ? e.grupo + ': ' : ''}${e.titulo}`;
  /* 1.32.0 (o dono: "para eu escrever algo como: não perguntar sobre pet shop no cômodo do quarto"): o Quando perguntar de
     cada etapa de uma ronda por cômodo. A mesma regra do rondas.quando_regra (quem decide é o servidor; aqui é só para
     mostrar, embaixo do campo, o que foi entendido): os nomes dos cômodos que estão na frase, o mais comprido primeiro, e se
     a frase nega (não, nunca, menos…) a pergunta não sai neles; senão, só sai neles. */
  const semAcento = t => String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').split(/\s+/).filter(Boolean).join(' ');
  // 1.160.1: as palavras em qualquer ordem («chave casa» acha «Chave da casa»), como nos outros apps; txt e q já sem acento nem maiúscula
  const temTudo = (txt, q) => q.split(' ').every(p => txt.includes(p));
  const NEGA_RE = /(^|[^a-z0-9])(nao|nunca|menos|exceto|sem|fora|pular|pule|tirar|tire)(?![a-z0-9])/;
  function quandoRegra(texto, comodos) {
    let t = ` ${semAcento(texto)} `;
    const achados = [];
    [...new Set((comodos || []).filter(c => semAcento(c)))].sort((a, b) => semAcento(b).length - semAcento(a).length || (a < b ? -1 : 1)).forEach(c => {
      const alvo = new RegExp('(^|[^a-z0-9])' + semAcento(c).replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![a-z0-9])', 'g');
      if (alvo.test(t)) { achados.push(c); t = t.replace(alvo, '$1 '); }
    });
    if (!achados.length) return null;
    const ordem = (comodos || []).filter(c => achados.includes(c));
    return NEGA_RE.test(semAcento(texto)) ? { fora: ordem } : { so: ordem };
  }
  function quandoDiz(texto, comodos) {
    if (!String(texto || '').trim()) return '';
    const r = quandoRegra(texto, comodos);
    return !r ? 'Nenhum cômodo reconhecido.' : r.fora ? `Não pergunta em: ${r.fora.join(', ')}.` : `Só pergunta em: ${r.so.join(', ')}.`;
  }
  /* 1.158.0: cada etapa da ronda é uma linha (o ícone do app dela, o nome e a pergunta; com um Quando perguntar, o que ele quer
     dizer), que abre os campos no toque: o roteiro inteiro à vista e curto para arrastar. A que o Salvar recusa abre sozinha
     (erroEtapa: o campo que falta, a pergunta ou o Quando perguntar; a pergunta em branco de uma etapa pronta é a da pronta). */
  const perguntaDe = e => String(e.pergunta || '').trim() || (((S.editor || {}).catalogo || []).find(c => c.de === e.de) || {}).pergunta || '';
  function erroEtapa(e, ed) {
    const p = perguntaDe(e);
    if (p.length < 5 || !p.endsWith('?') || p.split('?').length !== 2) return 'p';
    return ed.onde && String(e.quando || '').trim() && !quandoRegra(e.quando, S.editor.comodos) ? 'q' : '';
  }
  function telaEditor(naJanela) {
    const ed = S.ed, E = S.editor;
    if (!ed || !E) return naJanela ? '<p class="vazio">Carregando…</p>' : `${topoTela('Editar ronda', 'Rondas')}<section class="card"><p class="vazio">Carregando…</p></section>`;
    // 1.59.4 (o dono: "não mostrar de apps desativados, pq se ficar assim quando ninguém nunca vai usar aquele app, não faz
    // sentido"): as etapas de um app desligado ficam guardadas na ronda, sem aparecer; o app ligado de novo, elas voltam
    const av = E.avancado, vis = ed.etapas.map((e, i) => i).filter(i => ed.etapas[i].ligada !== false), n = vis.length;
    const etapas = vis.map((i, k) => [ed.etapas[i], i, k]).map(([e, i]) => `<li class="rd-etapa" data-ordem="${i}"${bqAttr('etapas', nomeEtapa(e), e.pergunta || '', e.quando || '')}>
        <div class="rd-cab"><button type="button" class="ch-ed-h ch-ed-dobra" id="rd-e-${i}" data-a="rd-etapa" data-i="${i}" aria-expanded="${!!e.aberta}">${ic(icApp(e.app), 'ic-s')}<span><b>${esc(nomeEtapa(e))}</b>${e.aberta ? '' : `<small>${esc(perguntaDe(e) || 'Falta a pergunta.')}</small>${ed.onde && e.quando ? `<small>${esc(quandoDiz(e.quando, E.comodos))}</small>` : ''}`}</span><span class="dobra-ic" aria-hidden="true">${ic('chev', 'ic-s')}</span></button>
          ${n > 1 ? alca('rd', nomeEtapa(e)) : ''}
          <button class="bt-icone" data-a="rd-tira" data-i="${i}" tabindex="-1" aria-label="Tirar da ronda">${ic('trash', 'ic-s')}</button></div>
        ${!e.aberta ? '' : `<div class="campo">${rotulo('rd-p-' + i, 'chat', 'Pergunta')}<textarea id="rd-p-${i}" class="inp umalinha" rows="1" maxlength="${E.max.pergunta}" data-rd-p="${i}">${esc(e.pergunta)}</textarea></div>
        ${ed.onde ? `<div class="campo">${rotulo('rd-q-' + i, 'casa', 'Quando perguntar')}<textarea id="rd-q-${i}" class="inp umalinha" rows="1" maxlength="${E.max.quando || 160}" data-rd-q="${i}" placeholder="Sempre">${esc(e.quando || '')}</textarea>
          <small class="dica rd-q-diz" data-rd-diz="${i}">${esc(quandoDiz(e.quando, E.comodos))}</small></div>` : ''}
        ${av ? `<div class="campo">${rotulo('rd-l-' + i, 'book', 'O que a IA lê')}<textarea id="rd-l-${i}" class="inp" rows="2" maxlength="${E.max.pedido}" data-rd-l="${i}" placeholder="${e.ferramenta ? 'O que a IA deve contar' : 'Em branco: o mesmo da etapa pronta'}">${esc(e.pedido || '')}</textarea></div>` : ''}`}</li>`).join('');
    // 1.59.3 (o dono: "sumir com as listas do app que está desativado a integração para não ocupar espaço se ninguém usa"):
    // só as etapas que valem agora (o app ligado e a opção ligada nele)
    const porApp = {};  // um laço, não o Object.groupBy: num WebView antigo ele não existe e a tela ficava em branco
    for (const c of E.catalogo) if (c.ligada) (porApp[c.nome_app] ||= []).push(c);
    // 1.60.0 (o dono: "e opção de retrair ali no app"; "pesquisa rápida aqui também"): cada app é um grupo que fecha pelo nome
    // (o aparelho lembra); a busca filtra as etapas de todos, também dos fechados
    const appsF = rdAppsFechados();
    const catalogo = Object.keys(porApp).length ? Object.keys(porApp).map(app => `<div class="rd-app${appsF.has(app) ? ' fechado' : ''}" data-bq-grupo="catalogo">
        <button type="button" class="rd-app-h" data-a="rd-app-dobra" tabindex="-1" data-v="${esc(app)}" aria-expanded="${!appsF.has(app)}"><span class="rd-app-ic">${ic(icApp(app), 'ic-s')}</span><b>${esc(app)}</b><small>${porApp[app].length}</small><span class="dobra-ic" aria-hidden="true">${ic('chev', 'ic-s')}</span></button>
        <div class="rd-app-lista sub-op"><div class="sub-box rd-lista">${porApp[app].map(c => (on => `<button class="btn out rd-pronta${on ? ' na-ronda' : ''}" data-resultado data-a="rd-add" data-v="${esc(c.de)}" aria-pressed="${on}"${bqAttr('catalogo', app, c.grupo, c.titulo, c.pergunta)}>${ic(on ? 'check' : 'plus', 'ic-s')}<span>${esc(c.grupo)}: ${esc(c.titulo)}<small>${esc(c.pergunta)}</small></span></button>`)(ed.etapas.some(x => x.de === c.de))).join('')}</div></div></div>`).join('') : '<p class="vazio">Nenhum app ligado.</p>';
    // 1.61.0 (o dono: "etapas livres também deve ficar retraível igual o CorrerIA ali em cima"): um grupo como os dos apps
    const LIVRE = ' livre', livreF = appsF.has(LIVRE);
    const livre = av ? `<div class="rd-app rd-livre${livreF ? ' fechado' : ''}">
        <button type="button" class="rd-app-h" data-a="rd-app-dobra" tabindex="-1" data-v="${LIVRE}" aria-expanded="${!livreF}"><span class="rd-app-ic">${ic('sparkles', 'ic-s')}</span><b>Etapa livre</b><span class="dobra-ic" aria-hidden="true">${ic('chev', 'ic-s')}</span></button>
        <div class="rd-app-lista sub-op"><div class="sub-box">${E.leituras.length ? `<div class="campo">${rotulo('rd-livre', 'book', 'O que a IA lê')}<select id="rd-livre" class="inp" aria-label="O que a IA lê">${E.leituras.map(f => `<option value="${esc(f.id)}">${esc(f.nome_app)} · ${esc(f.titulo)}</option>`).join('')}</select></div>
          <div class="dados-acoes"><button class="btn nova" data-a="rd-add-livre">${ic('plus', 'ic-s')}Adicionar etapa livre</button></div>` : '<p class="vazio">Nenhum app ligado.</p>'}</div></div></div>` : '';
    const fim = S.confirma === 'rd-fim'
      ? confirma('rd-apagar', ed.mudada ? 'Voltar esta ronda ao que era?' : 'Apagar esta ronda?', ed.mudada ? 'rotate-ccw' : 'trash', ed.mudada ? 'Voltar ao original' : 'Apagar')
      // 1.97.4 (o dono: "apagar quadro fora do padrão lá na esquerda sem lable"): o Apagar é só a lixeira, à esquerda do
      // Salvar (o apagarPe); 1.166.0: o Voltar ao original, que não apaga, fica antes do pé, com o nome
      : `${ed.erro ? `<div class="status erro rd-erro" role="alert"><span>${esc(ed.erro)}</span></div>` : ''}<div class="dados-acoes${ed.id && ed.minha && !ed.mudada ? ' pe-apagar' : ed.id ? '' : ' dois outro-pe'}">${ed.id && ed.minha && !ed.mudada ? apagarPe('rd-fim', 'Apagar ronda') : ''}${ed.id ? '' : `<button class="btn out outro" data-a="rd-outro">${ic('plus', 'ic-s')}Adicionar e abrir outro</button>`}<button class="btn pri" data-a="rd-salvar">${ed.id ? `${ic('check', 'ic-s')}Salvar` : `${ic('plus', 'ic-s')}Adicionar`}</button></div>`;
    return `${naJanela ? '' : topoTela(ed.id ? 'Editar ronda' : 'Nova ronda', 'Rondas')}
      ${/* 1.159.0 (o dono: "o que foi não deve ser retraivel, os nomes principais de algo nunca podem ser retraidos"): o
            cartão do Nome sem o título que fechava, que repetia o da janela */ ''}<section class="card" id="rd-ronda">
        <div class="campo">${rotulo('rd-nome', 'nova', 'Nome')}<textarea id="rd-nome" class="inp umalinha" rows="1" maxlength="40" aria-required="true"${ed.falta ? ' aria-invalid="true"' : ''} placeholder="Ronda da garagem">${esc(ed.nome)}</textarea></div>
        <div class="campo">${rotulo('rd-objetivo', 'info', 'Objetivo')}<textarea id="rd-objetivo" class="inp umalinha" rows="1" maxlength="200" placeholder="Para que serve esta ronda">${esc(ed.resumo || '')}</textarea></div></section>
      <section class="card" id="rd-etapas">${cab('layers', `Etapas${n ? ` (${n})` : ''}`)}
        ${n > 1 ? campoBusca('etapas', 'Procurar etapa', dobrarTudoB('.rd-cab > [aria-expanded]', '#rd-etapas')) : ''}
        <ul class="rd-etapas" data-resultados>${etapas || '<li class="vazio">Nenhuma etapa.</li>'}</ul>
        ${ed.add ? '' : `<div class="dados-acoes"><button class="btn nova" data-a="rd-abrir-add">${ic('plus', 'ic-s')}Adicionar etapa</button></div>`}</section>
      ${ed.add ? `<section class="card" id="rd-catalogo">${cab('plus', 'Adicionar etapa')}${Object.keys(porApp).length ? campoBusca('catalogo', 'Procurar etapa pronta', dobrarTudoB('.rd-app-h', '#rd-catalogo')) : ''}<div data-resultados>${catalogo}${livre}</div></section>` : ''}
      ${/* 1.159.0 (o dono: "colocar em um retraivel Opções no final da tela"; o PADROES.md, «As chaves de uma janela ficam em
            Opções»): fechado, o título diz as ligadas */ ''}<section class="card" id="rd-opcoes">${cab('toggle', `Opções<span class="fl-val"> · ${ed.onde ? 'Por cômodo' : 'Nenhuma'}</span>`, '', 'rd-opcoes')}
        <div class="linha-sw"><div>${tituloLinha('casa', 'Por cômodo')}<span>A ronda passa cômodo por cômodo: você escolhe qual ao começar.</span></div>
          <button class="sw${ed.onde ? ' on' : ''}" data-a="rd-onde" role="switch" aria-checked="${!!ed.onde}" aria-label="Por cômodo"></button></div></section>
      ${ed.id && ed.mudada ? `<div class="dados-acoes rd-fim"><button class="btn out" data-a="dados-pedir" data-v="rd-fim"${S.confirma === 'rd-fim' ? ' disabled' : ''}>${ic('rotate-ccw', 'ic-s')}Voltar ao original</button></div>` : ''}
      <div class="jn-pe" id="rd-acoes">${fim}</div>`;  // 1.33.0 (o dono: "o Salvar não faz sentido estar em um card retraído"): os botões soltos no fim, como nos outros apps; 1.166.0: presos no fim da janela
  }
  function telaRondas(e) {
    const R = e.rondas || {}, L = S.rondas;
    // 1.32.0 (o dono: "os dias de avisos devem estar configurados em cada ronda, dentro do grupo da ronda"): cada cartão tem
    // a chave do aviso e o prazo dela; o cartão Aviso fica com o que vale para todas (o horário, quem recebe e o Testar)
    const prazos = R.prazos || {}, algum = Object.values(prazos).some(n => n > 0);
    const aviso = r => {
      const d = prazos[r.id] || 0, on = d > 0, outro = on && (S.rondaOutro === r.id || !RONDA_DIAS.includes(d));
      const chip = (v, txt, ligado, icone) => `<button role="radio" aria-checked="${ligado}" class="chip${ligado ? ' on' : ''}" data-a="ronda-dias" data-r="${esc(r.id)}" data-v="${v}">${ic(icone, 'ic-s')}${txt}</button>`;
      const nome = r.sem_onde ? 'Lembrar desta ronda' : 'Lembrar de cada cômodo';
      return `<div class="linha-sw ronda-av"><div>${tituloLinha('bell', nome)}<span>Avisa quando passa do prazo.</span></div>
          <button class="sw${on ? ' on' : ''}" data-a="ronda-aviso" data-r="${esc(r.id)}" role="switch" aria-checked="${on}" aria-label="${nome}"></button></div>
        ${on ? `<div class="sub-op"><div class="sub-box"><div class="campo">${tituloLinha('calendar', 'Há mais de')}
          <div class="chips-tempo" role="radiogroup" aria-label="Há mais de">${RONDA_DIAS.map(n => chip(n, n + ' dias', !outro && d === n, 'calendar')).join('')}${chip('outro', 'Outro', !!outro, 'nova')}</div>
          ${outro ? `<div class="ch-ed-nova ronda-outro"><input id="ronda-outro-${esc(r.id)}" class="inp" type="text" inputmode="numeric" data-digitos maxlength="3" autocomplete="off" aria-label="Dias" placeholder="Dias" value="${digitado(`ronda-outro-${r.id}`, RONDA_DIAS.includes(d) ? '' : d)}">
            <button class="btn pri" data-a="ronda-outro" data-r="${esc(r.id)}">${ic('check', 'ic-s')}Salvar</button></div>` : ''}</div></div></div>` : ''}`;
    };
    const H = R.historico || [];
    const cartoes = !L ? '<section class="card"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:48%"></div><div class="skel-bar" style="width:88%"></div></div></section>'
      : !L.length && FALTOU.rondas ? cardDeNovo('rondas', 'Não consegui abrir as rondas. ')
      : !L.length ? `<section class="card"><p class="vazio">Nenhuma ronda disponível. ${LIGAR_APPS}</p></section>`
      : L.map(r => `<section class="card ronda-card" id="ronda-${esc(r.id)}"${bqAttr('rondas', r.nome, r.resumo || '', r.etapas.map(x => `${x.grupo} ${x.titulo || ''}`).join(' '))}>${cab('ronda', esc(r.nome))}
          ${r.resumo ? `<p class="lead">${esc(r.resumo)}</p>` : ''}
          <p class="ronda-grupos">${esc([...new Set(r.etapas.map(x => x.grupo))].join(' › '))} · ${r.etapas.length} ${r.etapas.length === 1 ? 'pergunta' : 'perguntas'}</p>
          <div class="dados-acoes"><button class="btn out" data-resultado data-a="rd-editar" data-v="${esc(r.id)}">${ic('nova', 'ic-s')}Editar</button></div>
          ${r.livre ? '' : aviso(r)}</section>`).join('');
    // 1.30.0: criar uma ronda (o modo avançado foi para Configurações › Opções, 1.36.0)
    // 1.61.1 (o dono: "gostei do padrão do ResolvIA, considera ele como o padrão"): a Nova ronda no fim da lista, com contorno
    // 1.109.0 (o dono: "se eu estar em rondas, o botão novo ronda deve sumir"): com o Adicionar do alto à vista, só com a
    // lista vazia (carregando, nada)
    const suas = (!L || L.length) && comAddAqui(e) ? '' : `<div class="dados-acoes nova-fim" id="ronda-suas"><button class="btn nova" data-a="rd-editar" data-v="">${ic('plus', 'ic-s')}Nova ronda</button></div>`;
    // 1.60.0 (o dono: "busca rápida de uma ronda"): o campo no alto filtra os cartões pelo nome, o objetivo e as etapas
    return `${topoTela('Rondas', 'Mais')}
      ${L && L.length > 1 ? campoBusca('rondas', 'Procurar ronda', dobrarTudoB('.card > .rot')) : dobrarTudoBt('.card > .rot')}
      ${L && L.length ? `<div class="ronda-cols" data-resultados>${cartoes}</div>` : cartoes}
      ${suas}`;
  }
  // 1.36.0 (o dono: "aviso e última ronda deve ficar em configurações, na parte de opções"; "e a opção de modo avançado
  // também deve ficar lá dentro"; "últimas rondas deve ficar num tamanho menor, igual o últimas chamadas do uso da IA"):
  // em Configurações › Opções, o cartão Rondas: o Modo avançado, o aviso (o que vale para todas: o horário, quem recebe e
  // o Testar; a chave e o prazo de cada uma ficam no cartão dela, em Mais › Rondas) e as Últimas rondas, recolhidas
  /* 1.42.0: o Resumo do dia e o da semana no celular (a IA lê os apps no horário); desligados de início */
  function cardResumo(e) {
    if (!e.apps.length) return '';
    if (S.rondas == null && !S.rondasPedidas) { S.rondasPedidas = true; carregarRondas(); }
    const R = e.resumo || {}, on = !!(R.dia || R.semana);
    return `<section class="card" id="resumo">${cab('sun', 'Resumo')}
      <div class="linha-sw"><div>${tituloLinha('sun', 'Resumo do dia')}<span>Todo dia, no celular: a agenda, as tarefas, as contas, o tempo e o que foge do costume.</span></div>
        <button class="sw${R.dia ? ' on' : ''}" data-a="resumo-dia" role="switch" aria-checked="${!!R.dia}" aria-label="Resumo do dia"></button></div>
      <div class="linha-sw"><div>${tituloLinha('calendar', 'Resumo da semana')}<span>Aos domingos: os gastos, o que ficou parado e a semana que vem.</span></div>
        <button class="sw${R.semana ? ' on' : ''}" data-a="resumo-semana" role="switch" aria-checked="${!!R.semana}" aria-label="Resumo da semana"></button></div>
      ${on ? `<div class="sub-op"><div class="sub-box" id="resumo-aviso">
        <div class="campo">${rotulo('resumo-hora', 'clock', 'Horário')}<select id="resumo-hora" class="inp" data-resumo-hora aria-label="Horário do resumo">${HORAS.map(h => `<option value="${h}"${h === R.hora ? ' selected' : ''}>${h}</option>`).join('')}</select></div>
        ${quemRecebe(R, 'resumo-pessoa', 'resumo-testar')}</div></div>` : ''}
    </section>`;
  }
  /* 1.167.0: o aviso no sino de um app que parou (CO-R46, ligado de início: avisa defeito) e o de um modelo novo no celular (CO-R47,
     desligado de início); cada um só com o que ele olha: um app ligado, a chave do Claude ou do Gemini */
  function cardAvisos(e) {
    const A = e.avisos || {}, ias = ['claude', 'gemini'].filter(p => ((e.central || {})[p] || {}).chave).map(p => CH[p].nome);
    if (!e.apps.length && !ias.length) return '';
    if (ias.length && S.rondas == null && !S.rondasPedidas) { S.rondasPedidas = true; carregarRondas(); }  // com as pessoas do Quem recebe
    const chave = (a, on, icone, nome, frase, rot) => `<div class="linha-sw"><div>${tituloLinha(icone, nome)}<span>${frase}</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="${a}" role="switch" aria-checked="${!!on}" aria-label="${rot}"></button></div>`;
    return `<section class="card" id="avisos">${cab('bell', 'Avisos')}
      ${e.apps.length ? chave('aviso-parado', A.parado, 'plug', 'App parado', 'Depois de 30 minutos sem resposta de um app, avisa no sino do Home Assistant.', 'Aviso de app parado') : ''}
      ${ias.length ? chave('aviso-modelo', A.modelo, 'sparkles', 'Modelo novo de IA', `Quando sai um modelo do ${ias.join(' ou do ')}, avisa no celular quem você escolher.`, 'Aviso de modelo novo de IA') : ''}
      ${ias.length && A.modelo ? `<div class="sub-op"><div class="sub-box" id="modelo-aviso">${quemRecebe(A, 'modelo-pessoa', 'modelo-testar')}</div></div>` : ''}
    </section>`;
  }
  function cardRondas(e) {
    if (!e.apps.length) return '';
    if (S.rondas == null && !S.rondasPedidas) { S.rondasPedidas = true; carregarRondas(); }
    if (!S.editor && !S.editorPedido) { S.editorPedido = true; carregarEditor(); }
    const R = e.rondas || {}, H = R.historico || [], av = !!(S.editor && S.editor.avancado);
    const algum = Object.values(R.prazos || {}).some(n => n > 0);
    const nome = id => ((S.rondas || []).find(r => r.id === id) || {}).nome || id;
    const ult = H.map(x => `<li><b>${esc(x.onde || nome(x.ronda))}</b><span>${esc(dataCurta(x.em))}${x.pessoa ? ' · ' + esc(x.pessoa) : ''}</span></li>`).join('');
    // 1.50.0 (o dono: "Rondas também deve virar opções liga desliga"; desligadas de início): desligadas, só a chave
    const chave = `<div class="linha-sw" id="rondas-chave"><div>${tituloLinha('ronda', 'Usar as Rondas')}<span>Um roteiro de perguntas pelos apps, para não esquecer nada da casa, na Conversa e no WhatsApp.</span></div>
        <button class="sw${R.escolha ? ' on' : ''}" data-a="rondas-ligar" role="switch" aria-checked="${!!R.escolha}" aria-label="Usar as Rondas"></button></div>`;
    if (!R.ligado) return `<section class="card" id="rondas">${cab('ronda', 'Rondas')}${chave}</section>`;
    return `<section class="card" id="rondas">${cab('ronda', 'Rondas')}${chave}
      <div class="linha-sw rd-av"><div>${tituloLinha('sparkles', 'Modo avançado')}<span>Você escreve o que a IA lê em cada etapa e cria etapas livres.</span></div>
        <button class="sw${av ? ' on' : ''}" data-a="rd-avancado" role="switch" aria-checked="${av}" aria-label="Modo avançado"></button></div>
      <div class="linha-sw" id="ronda-celular"><div>${tituloLinha('bell', 'Avisar no celular')}<span>Quando uma ronda passa do prazo dela, avisa quem você escolher.</span></div>
        <button class="sw${R.celular ? ' on' : ''}" data-a="ronda-celular" role="switch" aria-checked="${!!R.celular}" aria-label="Avisar no celular"></button></div>
      ${R.celular ? `<div class="sub-op"><div class="sub-box" id="ronda-aviso">${algum ? '' : `<p class="dica ronda-sem-aviso">${ic('alert', 'ic-s')}O prazo de cada ronda liga em Mais › Rondas.</p>`}
        <div class="campo">${rotulo('ronda-hora', 'clock', 'Horário')}<select id="ronda-hora" class="inp" data-ronda-hora aria-label="Horário do aviso">${HORAS.map(h => `<option value="${h}"${h === R.hora ? ' selected' : ''}>${h}</option>`).join('')}</select></div>
        ${quemRecebe(R)}</div></div>` : ''}
      <details class="uso-ult ronda-ult"${S.rondaUltAberta ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('clock', 'ic-s')}Últimas rondas${H.length ? ` (${H.length})` : ''}</summary><ul>${ult || '<li>Nenhuma ronda.</li>'}</ul></details>
    </section>`;
  }
  /* 1.168.0 (CO-R44): Configurações › Opções › IAs conectadas, com o conector MCP e a Casa ligados: o Aprovar no celular,
     desligado de início. Ligado, Quem aprova (sem ninguém marcado, quem conectou a IA que pede) e o Testar no meu celular */
  function cardAprovar(e) {
    if (!(e.mcp && e.mcp.ligado && e.casa && e.casa.ligado)) return '';
    if (S.rondas == null && !S.rondasPedidas) { S.rondasPedidas = true; carregarRondas(); }  // traz também as pessoas da casa
    const A = e.aprovar || {};
    return `<section class="card" id="aprovar">${cab('plug', 'IAs conectadas')}
      <div class="linha-sw" id="aprovar-chave"><div>${tituloLinha('lock', 'Aprovar no celular')}<span>Quando uma IA conectada pede para abrir uma porta ou mexer no alarme, o celular pergunta: Sim ou Não.</span></div>
        <button class="sw${A.ligado ? ' on' : ''}" data-a="aprovar-ligar" role="switch" aria-checked="${!!A.ligado}" aria-label="Aprovar no celular"></button></div>
      ${A.ligado ? `<div class="sub-op"><div class="sub-box" id="aprovar-quem">${quemAprova(e)}</div></div>` : ''}</section>`;
  }
  function quemAprova(e) {
    const P = S.avisoPessoas, G = P && P.pessoas, para = new Set((e.aprovar || {}).para || []), eu = G && G.find(p => p.eu);
    let h = `<div class="campo">${tituloLinha('users', 'Quem aprova')}`, porque = '';
    if (!G) h += `<span class="dica">${P === undefined ? 'Procurando as pessoas da casa…' : esc((P && P.erro) || 'Não consegui ver as pessoas da casa.')}</span>`;
    else {
      const corP = p => PALETA.find(c => c.id === p.cor), falta = p => (p.sem_login ? 'sem login' : p.celular ? '' : 'sem celular');
      const botao = (v, on, icone, nome, embaixo, cor) => `<button class="quem-p${on ? ' on' : ''}${cor ? ' pcor' : ''}" data-a="aprovar-pessoa" data-v="${esc(v)}" aria-pressed="${on}"${cor ? ` style="--c:${cor.fill}"` : ''}>${icone}<b>${esc(nome)}</b>${embaixo ? `<span>${embaixo}</span>` : ''}</button>`;
      h += `<div class="quem um">${botao('', !para.size, ic('plug', 'ic-s'), 'Quem conectou a IA')}</div><div class="quem">${G.map(p => botao(p.id, para.has(p.id), corP(p) ? '<i class="pdot" aria-hidden="true"></i>' : ic('user', 'ic-s'), p.nome, falta(p), corP(p))).join('')}</div>`;
      // o que falta para quem vai receber: as pessoas marcadas ou, sem nenhuma, quem conectou cada IA
      const recebem = G.filter(p => (para.size ? para.has(p.id) : (e.mcp.conexoes || []).some(c => c.pessoa === p.nome && !c.so_ver && !c.saiu)));
      const nomes = f => recebem.filter(p => falta(p) === f).map(p => p.nome).join(', ');
      if (nomes('sem login')) h += `<span class="dica">Sem login para ${esc(nomes('sem login'))}: ligue um usuário à pessoa no Home Assistant, em Configurações › Pessoas.</span>`;
      if (nomes('sem celular')) h += `<span class="dica">Sem celular para ${esc(nomes('sem celular'))}: ligue o celular à pessoa no Home Assistant.</span>`;
      if (para.size && !recebem.length) h += '<span class="dica">Quem aprovava saiu do Home Assistant. Escolha outra pessoa.</span>';
      porque = !eu ? 'Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas).' : !eu.celular ? 'Nenhum celular ligado a você no Home Assistant.' : '';
    }
    return h + `</div><button class="btn out op-testar" data-a="aprovar-testar"${eu && eu.celular ? '' : ' disabled'}>${ic('send', 'ic-s')}Testar no meu celular</button>${porque ? `<p class="dica op-porque">${esc(porque)}</p>` : ''}`;
  }
  const dataCurta = iso => { const m = /^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(String(iso || '')); return m ? `${m[3]}/${m[2]}/${m[1]} ${m[4]}:${m[5]}` : ''; };
  /* 1.50.0 (o dono: "Tela cheia deve virar uma opção liga desliga"; "por padrão o básico deve funcionar, qualquer coisa acima
     do básico precisa ser ativado"): a chave, desligada de início; ligada, o Recolher no quadro embaixo e o Quadro de sensores */
  function cardTelaCheia(e) {
    if (!e.painel) return '';
    const on = !!e.cheia, yt = !!(e.youtube && e.youtube.ligado);
    return `<section class="card" id="tela-cheia">${cab('maximize', 'Tela cheia')}
      <div class="linha-sw" id="cheia-chave"><div>${tituloLinha('maximize', 'Usar a Tela cheia')}<span>Num monitor, o painel do CronologIA fica sempre à vista, com a Conversa ao lado.</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="cheia-ligar" role="switch" aria-checked="${on}" aria-label="Usar a Tela cheia"></button></div>
      ${/* 1.108.0 (o dono: "pode tirar esse comentário inutil"): sem a dica embaixo do Recolher */ ''}
      ${on ? `<div class="sub-op"><div class="sub-box"><div class="campo" id="recolher">${tituloLinha('hourglass', 'Recolher a Conversa sozinha')}
        ${escolhaTempo('recolher')}</div>
        ${quadrosOn(e) ? `<div class="linha-sw" id="quadro-cheia"><div>${tituloLinha('gauge', 'Quadro no painel')}<span>Os seus quadros aparecem nos blocos do painel e se revezam sozinhos, para ver tudo de longe.</span></div>
          <button class="sw${e.quadro.ligado ? ' on' : ''}" data-a="qd-ligar" role="switch" aria-checked="${!!e.quadro.ligado}" aria-label="Quadro no painel"></button></div>` : ''}
        ${e.painel_cabecalho ? `<div class="linha-sw" id="yt-op"><div>${tituloLinha('youtube', 'YouTube')}<span>Um botão abre o YouTube no lugar da Conversa, para assistir sem sair da Tela cheia.</span></div>
          <button class="sw${yt ? ' on' : ''}" data-a="yt-ligar" role="switch" aria-checked="${yt}" aria-label="YouTube"></button></div>` : ''}
        ${e.painel_cabecalho && yt ? opChrome(e.chrome || {}) : ''}</div></div>` : ''}</section>`;
  }
  /* 1.122.0 (o dono: «2 tudo dentro do correria»): o Chrome virtual, embaixo do YouTube. Desligado (o padrão), nada dele
     roda; fora do amd64 não existe (a imagem do neko é só Intel/AMD). 1.137.0 (o dono, à revisão ux-copy: «ok, pode
     seguir»): aí a linha some, em vez de dizer o porquê (que fica no registro e na Documentação). */
  function opChrome(c) {
    if (!c.disponivel) return '';
    const on = !!c.ligado;
    return `<div class="linha-sw" id="chrome-op"><div>${tituloLinha('chrome', 'Chrome virtual')}<span>Veja o YouTube com a sua conta, as inscrições e o histórico, e qualquer outro site.</span></div>
      <button class="sw${on ? ' on' : ''}" data-a="chrome-ligar" role="switch" aria-checked="${on}" aria-label="Chrome virtual"></button></div>`;
  }
  /* 1.120.0: Configurações › Integrações › YouTube (com o YouTube da Tela cheia ligado): a chave grátis da YouTube Data API v3,
     para procurar pelo nome. Só o fim dela volta para a tela; Salvar e testar confere com o YouTube antes de guardar. */
  function cardYouTube(e) {
    const y = e.youtube || {};
    const c = y.chave && y.cota ? y.cota : null;
    const cota = c ? faixaCota('Usado hoje', c.usadas || 0, c.limite, 'buscas') : '';
    return `<section class="card" id="youtube">${cab('youtube', 'YouTube')}<p class="lead">Para procurar vídeos pelo nome na Tela cheia. Sem a chave, cole o link do vídeo.</p>
      ${y.chave ? `<div class="status">Chave ${esc(y.chave)} · funcionando</div>` : ''}
      ${cota}
      <div class="campo">${rotulo('f-yt-chave', 'key', 'Chave da API do YouTube')}
        <input id="f-yt-chave" class="inp" type="password" autocomplete="off" spellcheck="false" placeholder="${y.chave ? esc(y.chave) + ' · cole outra para trocar' : 'Cole aqui'}"></div>
      ${y.chave ? `<details class="uso-ult yt-como"${S.ytComoAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('key', 'ic-s')}Como criar outra chave</summary>${SAIBA.chave(true)}</details>` : SAIBA.chave(true)}
      <div class="dados-acoes${y.chave ? ' dois' : ''}">${y.chave ? `<button class="btn perigo" data-a="yt-chave-apagar">${ic('trash', 'ic-s')}Apagar</button>` : ''}<button class="btn pri" data-a="yt-chave-salvar">${ic('check', 'ic-s')}Salvar e testar</button></div></section>`;
  }
  /* 1.123.0 (o dono: "Faz a integração Gemini notebook no CorrerIA, sei que ele ainda não lê as coisas de lá, mas uma hora
     vai"): Configurações › Integrações › Gemini Notebook, desligado de início. Só manda: o Resumo do mês, o que a pessoa pede
     na Conversa e o que os apps deixam na pasta deles. O login é com o cliente do Google Cloud do próprio dono; do cliente só
     volta o fim (••••.com), e nenhum token. */
  const NB_ESTADO = { enviado: 'Enviado', repetido: 'Já estava', erro: 'Não enviado' };
  const NB_ORIGEM = o => (o === 'resumo' ? 'Resumo do mês' : String(o || '').startsWith('conversa') ? 'Conversa' : String(o || '').split('/')[0]);
  // 1.169.0: o Modo pessoal do Google em primeiro (uma página só cria o projeto e o ID, e o acesso não vence); o caminho de quem já
  // tem um projeto, numa frase embaixo. Os mesmos passos no Gemini Notebook e na Conta do Google
  const ativarApi = (api, nome) => site(`https://console.cloud.google.com/flows/enableapi?apiid=${api}.googleapis.com`, nome);
  const passosGoogle = (antes = '') => `<div class="yt-saiba"><p>Uma vez só, com a sua conta pessoal do Google:</p><ol>${antes}
      <li>No ${site('https://console.cloud.google.com/auth/overview/personal', 'Modo pessoal')} do Google Cloud, escolha <b>App para computador</b>, aceite os termos e toque em <b>Continuar</b>.</li>
      <li>Cole aqui o ID e a chave secreta que aparecem.</li></ol>
      <p>Já tem um projeto? Crie nele, em ${site('https://console.cloud.google.com/apis/credentials', 'Credenciais')}, um <b>ID do cliente OAuth</b> do tipo <b>App para computador</b>. Em ${site('https://console.cloud.google.com/auth/audience', 'Público-alvo')}, deixe o app <b>Em produção</b>: em <b>Teste</b>, o acesso vence em 7 dias.</p></div>`;
  const NB_PASSOS = () => passosGoogle(`
      <li>Abra o ${site('https://notebook.google.com', 'notebook.google.com')} uma vez, para a conta passar a ter o Gemini Notebook.</li>`);
  function cardNotebook(e) {
    const n = e.notebook || {}, on = !!n.ligado;
    const chave = `<div class="linha-sw" id="nb-chave"><div>${tituloLinha('notebook', 'Usar o Gemini Notebook')}<span>Um notebook seu do Google recebe o resumo do mês e o que você pedir.</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="nb-ligar" role="switch" aria-checked="${on}" aria-label="Usar o Gemini Notebook"></button></div>`;
    return `<section class="card" id="notebook">${cab('notebook', 'Gemini Notebook')}${chave}${on ? `<div class="sub-op"><div class="sub-box">${corpoNotebook(n)}</div></div>` : ''}</section>`;
  }
  function corpoNotebook(n) {
    if (!n.cliente) {
      return `${NB_PASSOS()}
        <div class="campo">${rotulo('f-nb-id', 'key', 'ID do cliente')}<input id="f-nb-id" class="inp" type="text" autocomplete="off" spellcheck="false" placeholder="…apps.googleusercontent.com"></div>
        <div class="campo">${rotulo('f-nb-seg', 'lock', 'Chave secreta do cliente')}<input id="f-nb-seg" class="inp" type="password" autocomplete="off" spellcheck="false" placeholder="Cole aqui"></div>
        <div class="dados-acoes"><button class="btn pri" data-a="nb-cliente">${ic('check', 'ic-s')}Salvar</button></div>`;
    }
    if (!n.conectado) {
      return `<div class="status manual">Falta entrar com o Google</div>
        <div class="yt-saiba"><ol><li>Ative a ${ativarApi('notebook', 'API do Gemini Notebook')} no mesmo projeto.</li>
          <li>Toque em <b>Entrar com o Google</b>, escolha a conta e toque em <b>Continuar</b>.</li>
          <li>No fim, a página não abre, e tudo bem: copie o endereço inteiro da barra (começa com http://127.0.0.1) e cole aqui.</li></ol>
          <p>Se aparecer <b>redirect_uri_mismatch</b>: o cliente não é do tipo App para computador. Toque em <b>Apagar o ID do cliente</b>, crie outro, do tipo <b>App para computador</b>, e cole o ID e a chave novos.</p></div>
        <div class="campo">${rotulo('f-nb-end', 'link', 'Endereço copiado')}<input id="f-nb-end" class="inp" type="text" autocomplete="off" spellcheck="false" placeholder="http://127.0.0.1…"></div>
        ${n.erro ? `<div class="status erro">${esc(n.erro)}</div>` : ''}
        <div class="dados-acoes dois"><button class="btn out" data-a="nb-login">${ic('external-link', 'ic-s')}Entrar com o Google</button><button class="btn pri" data-a="nb-concluir">${ic('check', 'ic-s')}Concluir</button></div>
        <div class="dados-acoes"><button class="btn perigo" data-a="nb-esquecer">${ic('trash', 'ic-s')}Apagar o ID do cliente</button></div>`;
    }
    const nb = n.notebook || {};
    const lista = S.nbLista ? `<div class="campo" id="nb-lista">${tituloLinha('notebook', 'Escolha o notebook')}
        <div class="chips-tempo" role="radiogroup" aria-label="Escolha o notebook">${S.nbLista.map(x => `<button role="radio" aria-checked="${x.id === nb.id}" class="chip${x.id === nb.id ? ' on' : ''}" data-a="nb-escolher" data-v="${esc(x.id)}">${ic('notebook', 'ic-s')}${esc(x.nome)}</button>`).join('')}</div>
        ${S.nbLista.length ? '' : '<p class="uso-nota">Nenhum notebook seu.</p>'}</div>` : '';
    if (!nb.id) {
      return `<div class="status">Conectado · escolha o notebook</div>${lista}
        ${S.nbNegou ? `<div class="yt-saiba"><ol><li>Ative a ${ativarApi('notebook', 'API do Gemini Notebook')} no mesmo projeto.</li><li>Toque em <b>Ver meus notebooks</b>.</li></ol></div>` : ''}
        <div class="dados-acoes dois"><button class="btn out" data-a="nb-lista">${ic('refresh', 'ic-s')}Ver meus notebooks</button><button class="btn nova" data-a="nb-criar" data-v="Casa">${ic('plus', 'ic-s')}Criar notebook</button></div>`;
    }
    const sw = (k, icone, t, sub) => `<div class="linha-sw" id="nb-${k}"><div>${tituloLinha(icone, t)}<span>${sub}</span></div>
        <button class="sw${n.enviar && n.enviar[k] ? ' on' : ''}" data-a="nb-enviar" data-v="${k}" role="switch" aria-checked="${!!(n.enviar && n.enviar[k])}" aria-label="${t}"></button></div>`;
    const ult = (n.ultimos || []).map(u => `<li><b>${esc(u.titulo)}</b>${u.estado === 'erro' ? `<span class="r-erro">${NB_ESTADO.erro}</span>` : `<span>${NB_ESTADO[u.estado] || ''}</span>`}
        <span class="t">${esc(NB_ORIGEM(u.origem))} · ${esc(quandoCurto(u.em))}</span>${u.estado === 'erro' && u.motivo ? `<span class="uso-motivo">${esc(u.motivo)}</span>` : ''}</li>`).join('');
    const novo = `Casa ${Math.max(2, (S.nbLista || []).length + 1)}`;
    /* 1.130.0 (o dono: «não faz sentido deixar clicar, e não faz sentido ter em forma de botão que confunde»): sem o Plano do
       Google; quem diz que está cheio é o Google, e o cartão diz com quantas fontes foi.
       1.146.0: faixa colorida de fontes no notebook (mesmo visual do YouTube; usa cheio_em quando o Google informou o teto,
       ou a referência padrão 50/300/600 conforme a quantidade de fontes já aceitas). */
    const nbFontes = Number(n.fontes) || 0;
    const nbLim = n.cheio_em > 0 ? n.cheio_em : (nbFontes > 300 ? 600 : nbFontes > 50 ? 300 : 50);
    const nbCota = faixaCota('Fontes no notebook', nbFontes, nbLim, 'fontes', n.cheio || nbFontes >= nbLim ? 'Cheio' : resta(nbLim - nbFontes), n.cheio ? 'erro' : '');
    return `<div class="status">Conectado · ${esc(nb.nome)} · ${n.fontes} ${n.fontes === 1 ? 'fonte' : 'fontes'}</div>
      ${nbCota}
      ${n.cheio ? `<div class="status erro">O notebook está cheio com ${n.cheio_em} ${n.cheio_em === 1 ? 'fonte' : 'fontes'}: apague fontes antigas em notebook.google.com ou crie um notebook novo.</div>` : ''}
      ${n.erro ? `<div class="status erro">${esc(n.erro)}</div>` : ''}
      ${n.cheio ? `<div class="dados-acoes"><button class="btn nova" data-a="nb-criar" data-v="${esc(novo)}">${ic('plus', 'ic-s')}Criar notebook novo</button></div>` : ''}
      ${lista}
      ${sw('resumo', 'calendar-days', 'Resumo do mês', 'Todo dia 1, manda o que aconteceu no mês nos apps.')}
      ${sw('guardar', 'chat', 'Guardar pela Conversa', 'Quando você pede, como "guarda isso no notebook".')}
      ${sw('pasta', 'inbox', 'O que os apps mandam', 'O que você manda ao notebook dentro de cada app, como os blocos do MemorIA.')}
      <details class="uso-ult nb-ult"${S.nbAberto ? ' open' : ''}><summary>${ic('chev', 'ic-s')}${ic('clock', 'ic-s')}Últimos envios${(n.ultimos || []).length ? ` (${n.ultimos.length})` : ''}</summary><ul>${ult || '<li>Nada enviado.</li>'}</ul></details>
      <div class="dados-acoes dois"><button class="btn out" data-a="nb-lista">${ic('notebook', 'ic-s')}Trocar notebook</button><button class="btn perigo" data-a="nb-desconectar">${ic('unlink', 'ic-s')}Desconectar</button></div>`;
  }
  /* 1.169.0: Configurações › Integrações › Conta do Google, desligada de início: cada lista que a pessoa escolher vira uma planilha no
     Google Drive dela, sempre a mesma, e o Resumo do mês e os blocos do MemorIA, documentos. O login é o do Gemini Notebook (com o ID
     do cliente que já está lá, se houver); da conta só vem o começo do e-mail; do cliente, o fim da chave; e nenhum token.
     1.170.0 (CO-R51): a segunda chave, os E-mails do governo, com a mesma conta: o login aparece uma vez, no quadro da primeira ligada, e
     quem já tinha entrado só para as planilhas permite o Gmail no quadro dos e-mails, sem perder as planilhas */
  const G_ICONES = { lancamentos: 'wallet', investimentos: 'trending-up', itens: 'package', compras: 'cart', tarefas: 'list-checks', agenda: 'calendar-days' };
  function carregarBlocosG() {
    return pedir('google/blocos').then(r => { S.gBlocos = r.blocos || []; veio('google_blocos'); render(); }).catch(err => { FALTOU.google_blocos = err; render(); });
  }
  function cardGoogle(e) {
    const g = e.google || {}, m = e.emails || {}, quadro = corpo => `<div class="sub-op"><div class="sub-box">${corpo}</div></div>`;
    const chave = (id, a, on, icone, nome, frase) => `<div class="linha-sw" id="${id}"><div>${tituloLinha(icone, nome)}<span>${frase}</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="${a}" role="switch" aria-checked="${!!on}" aria-label="${nome}"></button></div>`;
    return `<section class="card" id="google">${cab('cloud', 'Conta do Google')}
      ${chave('google-chave', 'google-ligar', g.ligado, 'sheet', 'Listas em planilhas', 'As listas da casa em planilhas do seu Google Drive, sempre em dia.')}
      ${g.ligado ? quadro(g.conta.conectado ? listasGoogle(g) : loginGoogle(e)) : ''}
      ${chave('emails-chave', 'emails-ligar', m.on, 'mail', 'E-mails do governo', `Os avisos do governo que chegam no seu Gmail viram mensagem ${iaOn(e) ? 'na Conversa' : 'nos Gráficos'} e no celular.`)}
      ${m.on ? quadro(emailsGov(e)) : ''}</section>`;
  }
  // falta: já entrou, e só o Gmail não foi permitido; a mesma conta entra de novo, e o que ela já tinha dado continua valendo
  function loginGoogle(e, falta = '') {
    const g = e.google.conta, c = { ...g, do_notebook: g.do_notebook && g.tem_notebook };  // o ID pode ter saído do Gemini Notebook depois: aí é uma cópia daqui
    const ativar = [...(e.google.ligado && !falta ? [['sheets', 'Google Planilhas'], ['drive', 'Google Drive']] : []), ...(e.emails.on ? [['gmail', 'Gmail']] : [])].map(x => 'o ' + ativarApi(...x));
    const campo = (id, icone, titulo, tipo, dica) => `<div class="campo">${rotulo('f-' + id, icone, titulo)}<input id="f-${id}" class="inp" type="${tipo}" data-f="${id}" value="${esc(S.form[id] || '')}" autocomplete="off" spellcheck="false" placeholder="${dica}"></div>`;
    if (!c.cliente) {
      return `${passosGoogle()}
        ${campo('g-id', 'key', 'ID do cliente', 'text', '…apps.googleusercontent.com')}
        ${campo('g-seg', 'lock', 'Chave secreta do cliente', 'password', 'Cole aqui')}
        <div class="dados-acoes${c.tem_notebook ? ' dois' : ''}">${c.tem_notebook ? `<button class="btn out" data-a="google-outro">${ic('notebook', 'ic-s')}Usar o do Gemini Notebook</button>` : ''}<button class="btn pri" data-a="google-cliente">${ic('check', 'ic-s')}Salvar</button></div>`;
    }
    return `<div class="status ${c.vencido ? 'erro' : 'manual'}">${esc(c.vencido || falta || 'Falta entrar com o Google')}</div>
        <div class="yt-saiba">${c.do_notebook && !falta ? '<p>Vale o ID do cliente que já está no Gemini Notebook.</p>' : ''}<ol>${c.vencido ? '' : `
          <li>Ative ${juntarE(ativar)} no mesmo projeto.</li>`}
          <li>Toque em <b>Entrar com o Google</b>, escolha a ${falta ? 'mesma ' : ''}conta, marque todas as caixas e toque em <b>Continuar</b>.</li>
          <li>No fim, a página não abre, e tudo bem: copie o endereço inteiro da barra (começa com http://127.0.0.1) e cole aqui.</li></ol>${c.vencido || c.do_notebook || falta ? '' : `
          <p>Se aparecer <b>redirect_uri_mismatch</b>: o cliente não é do tipo App para computador. Toque em <b>Apagar o ID do cliente</b> e crie outro.</p>`}</div>
        ${campo('g-end', 'link', 'Endereço copiado', 'text', 'http://127.0.0.1…')}
        <div class="dados-acoes dois"><button class="btn out" data-a="google-login">${ic('external-link', 'ic-s')}Entrar com o Google</button><button class="btn pri" data-a="google-concluir">${ic('check', 'ic-s')}Concluir</button></div>
        ${falta ? '' : `<div class="dados-acoes">${c.do_notebook ? `<button class="btn out" data-a="google-outro" data-v="1">${ic('key', 'ic-s')}Usar outro ID do cliente</button>` : `<button class="btn perigo" data-a="google-esquecer">${ic('trash', 'ic-s')}Apagar o ID do cliente</button>`}</div>`}`;
  }
  const SAIR_G = () => `<button class="btn perigo" data-a="google-sair">${ic('unlink', 'ic-s')}Sair da conta</button>`;
  // uma de cada: a última vez, o erro com o próximo passo e o Abrir
  const andandoG = x => x.fazendo || (x.espera && !x.erro);
  const doGoogle = g => (g && g.conta && g.ligado && g.conta.conectado ? [...g.listas.filter(x => x.on), ...(g.resumo.on ? [{ ...g.resumo, nome: 'Resumo do mês', doc: true }] : []), ...g.blocos.map(x => ({ ...x, doc: true }))] : []);
  function linhaDoGoogle(x) {
    const o = x.doc ? 'o' : 'a';
    return `<li><span><b>${esc(x.nome)}</b>${andandoG(x) ? '<small>Atualizando…</small>' : x.em ? `<small>Atualizad${o} ${esc(quandoCurto(x.em).replace(' ', ' às '))}</small>` : ''}
        ${x.erro && !x.fazendo ? `<small class="erro">${esc(x.erro)}${x.espera ? ' Tento de novo sozinho.' : ''}${x.link.length ? ` ${site(esc(x.link[1]), esc(x.link[0]))}` : ''}</small>` : ''}${x.nova ? `<small>${x.doc ? 'Não achei o documento de antes: este é novo.' : 'Não achei a planilha de antes: esta é nova.'}</small>` : ''}</span>
        ${x.abrir ? `<a class="btn out peq" href="${esc(x.abrir)}" target="_blank" rel="noopener noreferrer" aria-label="Abrir ${esc(x.nome)} no Google">${ic('external-link', 'ic-s')}Abrir</a>` : ''}</li>`;
  }
  function listasGoogle(g) {
    if (g.memoria && !S.gBlocosPedidos) { S.gBlocosPedidos = true; carregarBlocosG(); }
    const chip = (on, chave, icone, nome) => `<button class="chip${on ? ' on' : ''}" data-a="google-escolher" data-v="${esc(chave)}" data-nome="${esc(nome)}" aria-pressed="${!!on}">${ic(icone, 'ic-s')}${esc(nome)}</button>`;
    const grupo = (nome, chips) => `<div class="chips-tempo" role="group" aria-label="${nome}">${chips.join('')}</div>`;
    // os blocos do MemorIA, na ordem de lá; um marcado que saiu de lá (apagado, arquivado) fica no fim, para dar para desmarcar
    const marcados = new Set(g.blocos.map(b => b.id)), B = g.memoria && S.gBlocos || [], blocos = [...B, ...g.blocos.filter(b => !B.some(x => x.id === b.id))];
    const todas = doGoogle(g), andando = todas.some(andandoG), dia = quandoG(g.proxima);
    return `<div class="status">Conectado · ${esc(g.conta.email).replace('…', '…\u2060')}</div>
      <div class="campo">${tituloLinha('sheet', 'Quais listas')}
        ${g.listas.length ? `${grupo('Quais listas', g.listas.map(x => chip(x.on, x.id, G_ICONES[x.id], x.nome)))}<span class="dica">Uma planilha para cada. Telefones, IMEI e números de série ficam de fora.</span>` : '<span class="dica">Nenhum app ligado tem uma lista.</span>'}</div>
      <div class="linha-sw" id="google-resumo"><div>${tituloLinha('file-text', 'Resumo do mês')}<span>Um documento por mês, com o que aconteceu nos apps.</span></div>
        <button class="sw${g.resumo.on ? ' on' : ''}" data-a="google-escolher" data-v="resumo" role="switch" aria-checked="${!!g.resumo.on}" aria-label="Resumo do mês"></button></div>
      ${g.memoria || blocos.length ? `<div class="campo" id="google-blocos">${tituloLinha('notebook-text', 'Blocos do MemorIA')}
        ${blocos.length ? `${grupo('Blocos do MemorIA', blocos.map(b => chip(marcados.has(b.id), 'bloco:' + b.id, 'notebook-text', b.nome)))}${FALTOU.google_blocos ? deNovo('google_blocos') : '<span class="dica">Um documento para cada.</span>'}` : FALTOU.google_blocos ? deNovo('google_blocos') : `<span class="dica">${S.gBlocos ? 'Nenhum bloco.' : 'Procurando os blocos…'}</span>`}</div>` : ''}
      ${todas.length ? `<div class="campo">${tituloLinha('refresh', 'Atualizar')}${escolhaTempo('google_cada')}</div>
      ${g.cada ? `<div class="campo">${rotulo('google-hora', 'clock', 'Horário')}<select id="google-hora" class="inp" data-google-hora aria-label="Horário das planilhas">${HORAS.map(h => `<option value="${h}"${h === g.hora ? ' selected' : ''}>${h}</option>`).join('')}</select><span class="dica">Próxima vez: ${dia}.</span></div>` : ''}
      <div class="campo">${tituloLinha('cloud', 'No seu Google Drive')}<ul class="zips" id="google-arquivos">${todas.map(linhaDoGoogle).join('')}</ul></div>` : ''}
      <div class="dados-acoes${todas.length ? ' dois' : ''}">${SAIR_G()}${todas.length ? `<button class="btn out" data-a="google-atualizar"${andando ? ' disabled' : ''}>${ic('refresh', 'ic-s')}${andando ? 'Atualizando…' : 'Atualizar agora'}</button>` : ''}</div>`;
  }
  /* 1.170.0 (CO-R51): o quadro dos E-mails do governo: de quem, de quanto em quanto tempo e quem recebe. O que a tela promete é o que
     existe: a multa e a Carteira de Trabalho não mandam e-mail. O login fica aqui só com as planilhas desligadas */
  function emailsGov(e) {
    const g = e.google, m = e.emails, so = !g.ligado, outro = !!S.outro.gov;
    const topo = '<p class="lead">O pedágio eletrônico avisa por e-mail. A multa e a Carteira de Trabalho avisam pelo aplicativo.</p>';
    if (!g.conta.conectado) return topo + (so ? loginGoogle(e) : '<div class="status manual">Falta entrar com o Google</div>');
    if (!m.permitido) return `${topo}${loginGoogle(e, 'Falta permitir o Gmail')}${so ? `<div class="dados-acoes">${SAIR_G()}</div>` : ''}`;
    if (S.rondas == null && !S.rondasPedidas) { S.rondasPedidas = true; carregarRondas(); }  // traz também as pessoas da casa
    const chip = (on, v, icone, nome) => `<button class="chip${on ? ' on' : ''}" data-a="emails-de" data-v="${esc(v)}" aria-pressed="${on}">${ic(icone, 'ic-s')}${esc(nome)}</button>`;
    const veio = m.novos ? `${m.novos} ${m.novos === 1 ? 'novo' : 'novos'}` : 'nada novo';
    return `${topo}${so ? `<div class="status">Conectado · ${esc(g.conta.email).replace('…', '…\u2060')}</div>` : ''}
      ${m.erro ? `<div class="status erro"><span>${esc(m.erro.texto)}${m.erro.link ? ` ${site(esc(m.erro.link[1]), esc(m.erro.link[0]))}` : ''}</span></div>` : ''}
      <div class="campo">${tituloLinha('landmark', 'De quem')}
        <div class="chips-tempo um" role="group" aria-label="De quem">${chip(m.gov, 'gov.br', 'landmark', 'Todo endereço .gov.br')}${m.outros.map(r => chip(true, r, 'mail', r)).join('')}
          <button class="chip${outro ? ' on' : ''}" data-a="emails-outro" aria-expanded="${outro}">${ic('nova', 'ic-s')}Outro</button></div>
        ${outro ? `<div class="ch-ed-nova ronda-outro"><input id="f-gov-de" class="inp" type="text" inputmode="email" data-f="gov-de" value="${esc(S.form['gov-de'] || '')}" maxlength="190" autocomplete="off" autocapitalize="none" spellcheck="false" aria-label="Endereço" placeholder="Endereço">
          <button class="btn pri" id="gov-de-ok" data-a="emails-de-salvar">${ic('check', 'ic-s')}Salvar</button></div>` : ''}
        <span class="dica">${outro ? 'Um endereço, ou só o que vem depois do @.' : m.remetentes.length ? 'O app lê só os e-mails de quem está marcado.' : 'Escolha de quem são os e-mails.'}</span></div>
      <div class="campo">${tituloLinha('repeat', 'Conferir a cada')}${escolhaTempo('gov_minutos')}${m.ultima ? `<span class="dica" id="gov-ultima">Última vez: ${quandoG(m.ultima)}, ${veio}.</span>` : ''}</div>
      ${quemRecebe({ para: m.recebe }, 'emails-pessoa', 'emails-testar', 'Escolha quem recebe.')}
      <div class="dados-acoes${so ? ' dois' : ''}">${so ? SAIR_G() : ''}<button class="btn out" data-a="emails-conferir"${m.lendo || !m.remetentes.length || !m.recebe.length ? ' disabled' : ''}>${ic('refresh', 'ic-s')}${m.lendo ? 'Conferindo…' : 'Conferir agora'}</button></div>`;
  }
  /* os botões de um e-mail, embaixo da mensagem dele na Conversa (ou do resumo dele nos Gráficos, com a IA desligada). O mesmo botão põe e
     tira. Antes, a pergunta no lugar dos botões, com o Não e o Sim: nada vai para outro app só com o primeiro toque */
  const GOV_ONDE = { contas: { ic: 'wallet', por: 'Pôr nas contas', em: 'Nas contas', tirar: 'Tirar das contas' }, calendario: { ic: 'calendar-plus', por: 'Pôr no calendário', em: 'No calendário', tirar: 'Tirar do calendário' } };
  const itensGov = e => ((e || {}).emails || {}).itens || [];
  // «R$ 830,00, vence em 15/01/2027»; no prazo, «até 31/01/2027»
  const govMais = x => [x.valor ? x.valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' }) : '', x.vencimento ? `${x.valor ? 'vence em' : 'até'} ${diaBR(x.vencimento)}` : ''].filter(Boolean).join(', ');
  function botoesGov(id) {
    const x = itensGov(S.e).find(i => i.id === id), P = S.govPede;
    if (!x) return '';
    if (P && P.id === id) {
      const O = GOV_ONDE[P.onde], t = `<b>${esc(x.titulo)}</b>`, contas = P.onde === 'contas';
      const pergunta = !P.por ? `Tirar ${t} ${contas ? 'das contas do GerencIA' : 'do calendário do CronologIA'}?`
        : contas ? `Pôr ${t} nas contas do GerencIA: ${govMais(x)}${x.vencimento ? '' : ', com a data de hoje'}?` : `Pôr ${t} no calendário do CronologIA, em ${diaBR(x.vencimento)}?`;
      return `<div class="ch-outros"><span>${ic(O.ic, 'ic-s')}<span>${pergunta}</span></span>
        <button class="btn out" data-a="gov-nao" data-v="${esc(id)}"${P.indo ? ' disabled' : ''}>${ic('x', 'ic-s')}Não</button><button class="btn pri" data-a="gov-sim" data-v="${esc(id)}"${P.indo ? ' disabled' : ''}>${ic('check', 'ic-s')}${!P.indo ? 'Sim' : P.por ? 'Pondo…' : 'Tirando…'}</button></div>`;
    }
    const bts = x.botoes.map(k => { const O = GOV_ONDE[k], on = x.feito.includes(k); return `<button class="btn out" data-a="gov-pede" data-v="${esc(id)}" data-onde="${k}" aria-pressed="${on}"${on ? ` aria-label="${O.tirar}" title="${O.tirar}"` : ''}>${ic(on ? 'check' : O.ic, 'ic-s')}${on ? O.em : O.por}</button>`; });
    bts.push(`<button class="btn out" data-a="gov-dispensar" data-v="${esc(id)}">${ic('x', 'ic-s')}Dispensar</button>`);
    return `<div class="${bts.length > 1 ? 'ch-outros' : 'ch-desfazer'}">${bts.join('')}</div>`;
  }
  // a tela, ao ser redesenhada, vai para o fim da conversa: aqui, a mensagem tocada fica no mesmo lugar
  const govNoLugar = (id, fazer) => semPular(`[data-gov="${CSS.escape(id)}"]`, fazer);
  async function govMandar(rota, corpo) {
    let r = null;
    try { r = await api.post('emails/' + rota, corpo); } catch (err) { toast(err.message); }
    govNoLugar(corpo.id, () => { S.govPede = null; if (r) mudou(r); render(); });
    return r;
  }
  function cardGov(e) {
    const L = iaOn(e) ? [] : itensGov(e);
    return L.length ? `<section class="card" id="gov-emails">${cab('mail', 'E-mails do governo')}<ul class="zips">${L.map(x => `<li data-gov="${esc(x.id)}"><span><b>${esc(x.titulo)}</b><small>${esc([x.de, diaBR(x.dia)].filter(Boolean).join(' · '))}</small>
        <small>${esc([x.resumo, govMais(x) && maiuscula(govMais(x)) + '.', x.onde].filter(Boolean).join(' '))}</small></span><div class="dados-conf">${botoesGov(x.id)}</div></li>`).join('')}</ul></section>` : '';
  }
  // «hoje às 21:30», «amanhã às 06:00», «03/01 às 06:00»
  function quandoG(iso) {
    const d = new Date(iso), amanha = new Date();
    amanha.setDate(amanha.getDate() + 1);
    return (d.toDateString() === amanha.toDateString() ? `amanhã ${String(iso).slice(11, 16)}` : quandoCurto(iso)).replace(' ', ' às ');
  }
  // 1.52.0: os blocos (e o tempo de troca de cada um) só valem com a Tela cheia ligada e o Quadro no painel
  const comBlocos = e => !!(e && e.painel && e.cheia && e.quadro && e.quadro.ligado && e.quadro.usar);
  /* 1.60.0 (o dono: "nas configs a parte de quadro deve só indicar se usa ou não, a parte de quadros devem estar em nova aba,
     igual a ronda"): nas Opções, só a chave; os quadros ficam em Mais › Quadros */
  const quadrosOn = e => !!(e && e.quadro && e.quadro.disponivel && e.quadro.usar);
  function cardQuadro(e) {
    if (!e.quadro || !e.quadro.disponivel) return '';
    const on = !!e.quadro.usar;
    return `<section class="card" id="quadro">${cab('gauge', 'Quadros')}
      <div class="linha-sw" id="quadros-chave"><div>${tituloLinha('gauge', 'Usar os Quadros')}<span>Você monta quadros com os sensores, o tempo e o placar e acompanha nos Gráficos${e.painel ? ' e na Tela cheia' : ''}.</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="quadros-ligar" role="switch" aria-checked="${on}" aria-label="Usar os Quadros"></button></div></section>`;
  }
  function telaQuadros(e) {
    // 1.66.0 (o dono: "O fechar tudo serve para dentro das listas e não para a parte de fora, deixa esse fechar e abrir tudo
    // ao lado direito do título 'listas'"): só os blocos, no título do cartão
    // 1.93.0 (o dono, com o print dos Quadros: "criar campo de busca aqui"): o Procurar no alto, como nas Rondas; filtra
    // pelo nome e pelo que o quadro mostra, e um bloco fechado com o que casa abre enquanto se procura
    // 1.113.0 (o dono, com o print do cartão Listas: "tirar o card 'listas' e jogar os itens abaixo direto dentro da parte de
    // quadros, criando cards para cada uma delas, para deixar mais organizado, bem no padrão rondas"): um cartão por bloco, em
    // duas colunas no computador, como as Rondas; o Abrir tudo e o Fechar tudo dos cartões ao lado do Procurar ou, sem ele, na
    // linha fina do alto
    const nQd = (e.quadro && e.quadro.disponivel && e.quadro.listas.length) || 0;
    return `${topoTela('Quadros', 'Mais')}
      ${nQd > 1 ? campoBusca('quadros', 'Procurar quadro', dobrarTudoB('.card > .rot', '#quadro-listas')) : dobrarTudoBt('.card > .rot', '#quadro-listas')}
      ${blocoQuadro(e)}`;
  }
  /* 1.47.0 (o dono: "criar dinamicamente sensores que eu quero que apareçam"; "criar dinamicamente novas listas para alterar a
     cada x tempo"): o Quadro da Tela cheia. Listas de sensores do Home Assistant que se alternam num cartão do painel: as
     duas prontas (da energia) e as da pessoa. A tela manda o quadro inteiro (config {quadro}); o que se edita fica em S.qd. */
  const tempoTxt = s => (s < 60 ? `${s} s` : `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ''}`);
  /* 1.50.0 (o dono: "os dois blocos serão totalmente configuráveis, vou poder jogar o energia agora para rolar junto com o
     placar"): o bloco da esquerda e o do meio (onde fica o Placar da CronologIA), cada um com o seu tempo e as suas listas;
     o Placar é uma lista pronta; a Energia agora e a Energia por cômodo usam os aparelhos da Energia do Home Assistant
     (Automático) ou os sensores escolhidos. */
  // 1.76.0 (o dono: "criar também o bloco da direita"): o da direita, embaixo da folha do MemorIA (a CronologIA 1.145.0 desenha)
  // 1.76.0 (o dono: "quero que tudo da parte de tela cheia vire blocos… bloco inferior esquerdo, bloco superior esquerdo e por aí
  // vai"; "e também vamos ter bloco do meio esquerdo… e bloco do meio da direita"): três colunas, cada uma com o bloco de cima,
  // o do meio e o de baixo (quadro.BLOCOS); cada um com o seu tempo (Q.tempos)
  // 1.158.0: os da coluna do meio com nomes mais claros (eram «Superior do meio», «Meio do meio» e «Inferior do meio»)
  const BLOCOS_Q = [['esq_cima', 'Superior esquerdo'], ['esq_meio', 'Meio esquerdo'], ['esq_baixo', 'Inferior esquerdo'],
    ['meio_cima', 'No alto, no meio'], ['meio_meio', 'Centro'], ['meio_baixo', 'Embaixo, no meio'],
    ['dir_cima', 'Superior direito'], ['dir_meio', 'Meio direito'], ['dir_baixo', 'Inferior direito']];
  const BLOCOS_IDS = BLOCOS_Q.map(b => b[0]);
  // 1.158.0: o ícone de cada bloco marca o lugar dele na Tela cheia (lugar_esq_cima…)
  BLOCOS_IDS.forEach((b, i) => { IC['lugar_' + b] = `<rect width="18" height="18" x="3" y="3" rx="2"/><rect width="5" height="5" x="${[5, 9.5, 14][Math.floor(i / 3)]}" y="${[5, 9.5, 14][i % 3]}" rx="1" fill="currentColor" stroke="none"/>`; });
  const BLOCO_ANTIGO = { esquerda: 'esq_baixo', meio: 'meio_baixo', direita: 'dir_baixo' };
  const blocoDe = b => (BLOCOS_IDS.includes(b) ? b : BLOCO_ANTIGO[b] || 'esq_baixo');
  // 1.68.0 (o dono: "analisar nossos apps e deixar mais opções prontas para adicionar nos quadros"): os quadros prontos
  // (quadro.MODELOS no servidor, Q.modelos aqui), cada um com o seu ícone; entram pelo Novo quadro e se apagam
  const IC_MODELO = { clima: 'casa', luzes: 'luz', aberturas: 'lock', baterias: 'alert', tarefas: 'list-checks', agenda: 'calendar-days', anotacoes: 'book', contas: 'wallet', estoque: 'package', compras: 'cart', estreias: 'clapperboard',
    // 1.72.0: os quadros novos
    tocando: 'tv', ar: 'wind', seguranca: 'shield', sem_resposta: 'unlink', casa_em_dia: 'refresh', remedios: 'pill', atrasadas: 'hourglass', episodios: 'clapperboard', combustivel: 'fuel', saldo: 'chart',
    // 1.77.0: os quadros novos (o dono: "Todos")
    presenca: 'casa', movimento: 'gauge', ligados: 'zap', energia_hoje: 'chart', aspirador: 'refresh', despertadores: 'clock', aniversarios: 'calendar-days',
    manutencoes: 'alert', faturas: 'wallet', investimentos: 'chart', lista_compras: 'cart', continuar: 'clapperboard', garantias: 'package',
    metas: 'trofeu',  // 1.78.0
    // 1.79.0
    alertas: 'alert', ar_casa: 'wind', agua_hoje: 'droplet', energia_mes: 'zap', internet: 'gauge', celulares: 'battery', plantas: 'droplet',
    campainha: 'bell', sol: 'sun', cambio: 'wallet', milhas: 'trofeu', a_venda: 'wallet', quero_ver: 'clapperboard', amanha: 'calendar-days',
    gastos_mes: 'chart', assinaturas: 'tv', promocoes: 'cart', por_pessoa: 'list-checks', lembretes: 'book',
    // 1.81.0
    rondas: 'ronda', gas_hoje: 'fuel', solar: 'sun', beneficios: 'gift', fora_padrao: 'alert', cupons: 'receipt', comece: 'sparkles',
    semana: 'calendar-days', quero_jogar: 'gamepad', quero_ler: 'book-open',
    // 1.117.0
    horas: 'clock', contas_hoje: 'receipt',
    // 1.124.0 e 1.125.0: os dos números dos apps
    saude: 'activity', piorou: 'trending-up', acaba: 'hourglass', orcamento: 'wallet', pendencias: 'list-checks', paradas_mem: 'book',
    puladas: 'refresh', novidades_jogos: 'gamepad',
    // 1.128.0
    subiram: 'trending-up', precos: 'tag', compras_semana: 'cart', feriados: 'calendar-days',
    // 1.144.0 e 1.146.0
    cotas: 'gauge', voo: 'plane', atencao: 'alert', amados: 'heart',
    // 1.168.0
    por_fazer: 'list-checks' };
  const modeloDe = p => ((S.e && S.e.quadro && S.e.quadro.modelos) || []).find(m => m.tipo === p);
  const IC_FIXO = { aseguir: 'clock', depois: 'calendar-days', tarefasdia: 'list-checks', folha: 'book', agora: 'activity' };
  const SUB_FIXO = { aseguir: 'O próximo compromisso do CronologIA.', depois: 'O resto do dia, do CronologIA.', tarefasdia: 'As rotinas e tarefas de hoje, do CronologIA.', folha: 'A folha de agora do MemorIA.',
    agora: 'O que está acontecendo agora, do CronologIA. Aparece só quando há algo.' };
  /* 1.98.0 (o dono: "a prévia não mostra o exemplo real, igual a opção de NOVO QUADRO"): os quadros que vêm da CronologIA e
     do MemorIA não passam pelo servidor; a Prévia mostra um exemplo com uma casa inventada, no desenho de linhas */
  const EXEMPLO_FIXO = {
    agora: [{ nome: 'Aula de natação da Ana', valor: 'até 15:30', destaque: true }, { nome: 'Começou', valor: 'às 14:30' }],
    aseguir: [{ nome: 'Dentista do Beto', valor: '16:00 · em 1 h', destaque: true }, { nome: 'Onde', valor: 'Clínica do bairro' }],
    depois: [{ nome: 'Buscar a Ana na escola', valor: '18:00' }, { nome: 'Passear com o Rex', valor: '19:00' }, { nome: 'Jantar em família', valor: '20:00' }],
    tarefasdia: [{ nome: 'Regar as plantas', valor: 'Ana · +5' }, { nome: 'Dar ração ao Rex', valor: 'Beto · +3' }, { nome: 'Remédio da Aurora', valor: '21:00' }],
    folha: [{ nome: 'Ideias para o fim de semana', valor: 'Parque com o Rex, cinema com a Ana', destaque: true }, { nome: 'Bloco', valor: 'Casa' }],
  };
  const exemploFixo = qd => ({ id: qd.pronta, titulo: qd.nome || 'Novo quadro', linhas: EXEMPLO_FIXO[qd.pronta] || [] });
  const icLista = l => (IC_MODELO[l.pronta] || IC_FIXO[l.pronta] || (l.pronta === 'placar' ? 'trofeu' : l.pronta === 'tempo' ? 'sun' : l.pronta ? 'zap' : 'gauge'));
  // 1.55.0 (o dono: "não faz sentido mostrar cronologia ali se a integração com ele está desligada"): o Placar só com a
  // CronologIA ligada no CorrerIA (o Agora lê o placar por ela) ou nos blocos da Tela cheia (o painel dela desenha)
  const comPlacar = e => e.apps.some(a => a.app === 'cronologia') || comBlocos(e);
  // 1.76.0: os fixos da CronologIA (A seguir, Depois, Tarefas do dia, a folha) só valem nos blocos da Tela cheia
  const listasQuadro = (e, ls) => ls.filter(l => (l.pronta !== 'placar' || comPlacar(e)) && (!FIXOS_CR.includes(l.pronta) || comBlocos(e)));
  const nSens = k => `${k} ${k === 1 ? 'sensor' : 'sensores'}`;
  // o que a lista mostra (a linha de baixo do nome nos Quadros; 1.83.0: e na Prévia, quando agora não há nada)
  const subLista = (l, n = nSens) => (modeloDe(l.pronta) ? modeloDe(l.pronta).sub : SUB_FIXO[l.pronta] || (l.pronta === 'placar' ? 'O do CronologIA.' : l.pronta === 'tempo' ? 'A previsão do Home Assistant.'
    : l.pronta ? (l.sensores.length ? `${n(l.sensores.length)} escolhidos.` : 'Automático: a Energia do Home Assistant.')
      : `${n(l.sensores.length)}.`));
  // 1.121.0: a lista de um app desligado aqui, ou do que está desligado no app (as Recompensas da CronologIA, os Jogos do
  // OdisseIA…), fica no quadro e diz por quê no lugar da linha de baixo; ela não aparece nos Gráficos nem na Tela cheia
  const porqueLista = l => {
    const m = modeloDe(l.pronta);
    return m && !m.disponivel ? m.porque : l.pronta === 'placar' && S.e && S.e.quadro && S.e.quadro.placar_off ? 'Desligado no CronologIA.' : '';
  };
  function linhaQuadro(l, n, ordem, blocos) {
    const porque = porqueLista(l), sub = porque ? esc(porque) : subLista(l, n);
    // 1.52.0: o Tempo só tem o que editar com os blocos (em qual fica): sem eles, a linha não abre; 1.76.0: o Placar tem o tamanho
    const abre = blocos || (l.pronta !== 'tempo' && !FIXOS_CR.includes(l.pronta));
    const nome = `${tituloLinha(icLista(l), esc(l.nome))}<span${porque ? ' class="qd-porque"' : ''}>${sub}</span>`;
    return `<div class="linha-sw qd-lista" data-qd="${esc(l.id)}" data-ordem="${ordem}"${bqAttr('quadros', l.nome, sub)}>${abre ? `<button class="qd-abre" data-resultado data-a="qd-editar" data-v="${esc(l.id)}" aria-label="Editar ${esc(l.nome)}">${nome}</button>` : `<div class="qd-abre">${nome}</div>`}
        ${blocos ? alca('qd', l.nome) : ''}${/* 1.140.0: sem os blocos, a ordem fica na Ordem dos cartões dos Gráficos */ ''}
        <span class="abre-sep${abre ? '' : ' oculto'}" aria-hidden="true"></span>
        <button class="sw${l.ligada ? ' on' : ''}" data-a="qd-lista" data-v="${esc(l.id)}" role="switch" aria-checked="${!!l.ligada}" aria-label="Mostrar ${esc(l.nome)}"></button></div>`;
  }
  /* 1.168.0 (CO-R01: «ver de uma vez o que aparece em cada canto da TV»): o mapa da Tela cheia, no alto da tela Quadros: as três
     colunas com o nome dos quadros à vista de cada lugar. A Tela cheia não desenha um lugar vazio: quem fica com o espaço é o
     vizinho da coluna (a folha do MemorIA primeiro, que enche o que sobra; senão o de cima, ou o de baixo quando não há nenhum
     em cima); numa coluna sem nenhum quadro, os três lugares vazios. O toque leva ao cartão do lugar. */
  const juntarE = xs => (xs.length > 1 ? `${xs.slice(0, -1).join(', ')} e ${xs[xs.length - 1]}` : xs[0] || '');
  function lugaresQuadro(e) {
    const ls = listasQuadro(e, e.quadro.listas).filter(l => l.ligada && !porqueLista(l));
    return [0, 1, 2].flatMap(col => {
      const tr = [0, 1, 2].map(i => ({ b: BLOCOS_Q[col * 3 + i][0], nome: BLOCOS_Q[col * 3 + i][1], col, de: i, ate: i, tambem: [], ls: ls.filter(l => blocoDe(l.bloco) === BLOCOS_Q[col * 3 + i][0]) }));
      const cheios = tr.filter(x => x.ls.length);
      if (!cheios.length) return tr;
      tr.filter(x => !x.ls.length).forEach(v => {
        const cima = cheios.filter(x => x.de < v.de).pop(), baixo = cheios.find(x => x.de > v.de);
        const dono = [cima, baixo].find(x => x && x.ls.some(l => l.pronta === 'folha')) || cima || baixo;
        dono.tambem.push(v);
      });
      cheios.forEach(x => { x.ate = Math.max(x.de, ...x.tambem.map(v => v.de)); x.de = Math.min(x.de, ...x.tambem.map(v => v.de)); });
      return cheios;
    });
  }
  function mapaQuadros(e) {
    // na ordem das linhas (a seta para o lado vai ao lugar do lado); cada linha do mapa tem lugar para três linhas de texto:
    // três nomes, ou um só em até duas (um nome comprido aparece inteiro no celular)
    const lugar = x => {
      const nomes = x.ls.map(l => l.nome), cabem = 3 * (x.ate - x.de + 1), a = nomes.length > cabem ? nomes.slice(0, cabem - 1) : nomes;
      const onde = juntarE([x.nome, ...x.tambem.map(v => v.nome)]);
      return `<button type="button" class="qd-lugar${nomes.length ? '' : ' vazio'}${a.length * 2 <= cabem ? ' duas' : ''}" data-a="qd-mapa" data-v="${x.b}" style="grid-area:${x.de + 1} / ${x.col + 1} / ${x.ate + 2} / auto" aria-label="${esc(`${onde}: ${juntarE(nomes) || 'nenhum quadro'}`)}">${a.map(n => `<span>${esc(n)}</span>`).join('')}${a.length < nomes.length ? `<span class="qd-lugar-mais">mais ${nomes.length - a.length}</span>` : ''}</button>`;
    };
    return `<section class="card" id="qd-mapa" data-bq-grupo="quadros">${cab('maximize', 'Mapa da Tela cheia', '', 'qd-mapa')}
        <div class="qd-mapa" role="group" aria-label="Mapa da Tela cheia">${lugaresQuadro(e).sort((x, y) => x.de - y.de || x.col - y.col).map(lugar).join('')}</div></section>`;
  }
  // as setas no mapa vão ao vizinho na direção delas: os lugares têm alturas diferentes, e a conta do teclas.js, pelo meio de
  // cada botão, pulava de coluna. Sem vizinho ali, a página rola como sempre. (Antes do tecladoComputador, no mesmo window.)
  window.addEventListener('keydown', ev => {
    const a = ev.target, d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
    if (!d || !a.matches || !a.matches('.qd-lugar')) return;
    ev.stopImmediatePropagation();
    document.documentElement.setAttribute('data-foco', 'teclado');
    const L = lugaresQuadro(S.e), x = L.find(y => y.b === a.dataset.v);
    const v = d[0] ? L.find(y => y.col === x.col + d[0] && y.de <= x.de && y.ate >= x.de) : L.find(y => y.col === x.col && (d[1] > 0 ? y.de === x.ate + 1 : y.ate === x.de - 1));
    if (v) { ev.preventDefault(); $(`.qd-lugar[data-v="${v.b}"]`).focus(); }
  }, true);
  // do mapa ao cartão do lugar: aberto, no alto da tela e com o foco no título
  function irAoBloco(b) {
    const F = fechadas();
    if (F.delete('qd-bloco-' + b)) { guardar('correria-fechadas', JSON.stringify([...F])); render(); }
    const c = document.getElementById('qd-' + b);
    if (!c) return;
    c.scrollIntoView({ block: 'start' });
    c.querySelector('.rot').focus({ preventScroll: true });
  }
  function blocoQuadro(e) {
    const Q = e.quadro;
    if (!Q || !Q.disponivel) return '';
    const blocos = comBlocos(e), qd = S.qd;
    const n = nSens;
    const bloco = ([b, nome]) => {
      const ls = listasQuadro(e, Q.listas).filter(l => blocoDe(l.bloco) === b), seg = (Q.trocas || {})[b] || 60;
      // 1.56.0 (o dono: "3 de 3 colado ali com o texto, uma linha inteira só com um ícone"; "e claro as opções de retrair"): cada
      // bloco como os grupos da família, o ícone num quadrado, o nome, quantos aparecem e de quanto em quanto troca; fecha pelo
      // título, e o aparelho lembra
      // 1.113.0: o bloco é um cartão (o cab, a chave de sempre no aparelho), com quantos aparecem e o tempo embaixo do título
      const k = 'qd-bloco-' + b, vis = ls.filter(l => l.ligada && !porqueLista(l)).length;
      // 1.59.0 (o dono: "ali no tempo ter botão de colocar outro tempo"): o Outro, aberto quando o tempo não é um dos botões
      const outro = !!(S.qdOutro || {})[b] || !Q.tempos.includes(seg);
      // 1.158.0: o tempo só com dois quadros ou mais à vista (com um só, nada troca); sem nenhum, só a frase
      return `<section class="card qd-bloco" id="qd-${b}" data-bq-grupo="quadros">${cab('lugar_' + b, nome, '', k)}
        ${ls.length ? `<p class="lead qd-vis">${vis} de ${ls.length} à vista${vis > 1 ? ` · ${tempoTxt(seg)}` : ''}</p>` : ''}
        ${`<div class="qd-bloco-corpo">${vis > 1 ? `<div class="campo">${tituloLinha('clock', 'Trocar a cada')}
          <div class="chips-tempo tres" role="radiogroup" aria-label="${nome}: trocar a cada">${Q.tempos.map(t => `<button role="radio" aria-checked="${!outro && seg === t}" class="chip${!outro && seg === t ? ' on' : ''}" data-a="qd-tempo" data-b="${b}" data-v="${t}">${ic('clock', 'ic-s')}${tempoTxt(t)}</button>`).join('')}
            <button role="radio" aria-checked="${outro}" class="chip${outro ? ' on' : ''}" data-a="qd-tempo-outro" data-b="${b}">${ic('nova', 'ic-s')}Outro</button></div>
          ${outro ? `<div class="ch-ed-nova qd-outro"><input id="qd-outro-${b}" class="inp" type="text" inputmode="numeric" data-digitos maxlength="4" autocomplete="off" aria-label="Segundos" placeholder="Segundos" value="${digitado(`qd-outro-${b}`, Q.tempos.includes(seg) ? '' : seg)}">
            <button class="btn pri" data-a="qd-tempo-salvar" data-b="${b}">${ic('check', 'ic-s')}Salvar</button></div><span class="dica">Em segundos, de 5 a 3600.</span>` : ''}</div>` : ''}
        ${ls.map(l => linhaQuadro(l, n, Q.listas.indexOf(l), true)).join('') || '<p class="vazio">Nenhum quadro aqui.</p>'}</div>`}</section>`;
    };
    // sem os blocos (a Tela cheia ou o Quadro no painel desligados), um cartão só: os quadros dos Gráficos
    return `<div id="quadro-listas" class="${blocos ? 'qd-blocos' : 'qd-um'}" data-resultados>
        ${blocos ? mapaQuadros(e) + BLOCOS_Q.map(bloco).join('') : `<section class="card" id="quadro">${cab('chart', 'Nos Gráficos', '', 'qd-graficos')}<div class="qd-sem-blocos">${listasQuadro(e, Q.listas).map(l => linhaQuadro(l, n, Q.listas.indexOf(l), false)).join('')}</div></section>`}
          ${/* 1.109.0 (o dono: "o botão novo quadro, deve sumir lá de baixo e o adicionar deve abrir ela"): com o Adicionar do
              alto à vista, só sem nenhum quadro */ ''}${Q.listas.length < Q.max_listas && (!Q.listas.length || !comAddAqui(e)) ? `<div class="dados-acoes nova-fim"><button class="btn nova" data-a="qd-nova">${ic('plus', 'ic-s')}Novo quadro</button></div>` : ''}</div>`;
  }
  /* 1.83.0 (o dono: "como podemos criar um modo de prévisualização dos itens dos quadros? pq hoje para cada alteração que faço
     nos quadros, preciso fechar tudo e ir para tela cheia, só para ver o que é aquele item adicionado do quadro, deveria ter no
     lado direito uma pré-visualização, não do quadro inteiro, mas do item ali"; "como ele é em modo linha, como é em modo card?
     isso vale para todos os itens"): a Prévia da janela do quadro. A lista como a janela está agora (listaDoEditor, a mesma que
     o Salvar grava) vai para o POST /api/quadro/previa, que devolve a página sem gravar; o cartão é o dos Gráficos (o
     cardPagina, o cartoesQd, o cardPlacarAgora, o cardTempo, o cardEnergia). Cada mudança pede de novo, PREVIA_MS depois (não
     a cada letra do nome); a resposta de um pedido que já mudou fica de fora. O que só a Tela cheia da CronologIA desenha (A
     seguir, Depois, Tarefas do dia, a folha do MemorIA) mostra só a frase do que é (SUB_FIXO), sem pedir. No computador, a
     Prévia é a coluna da direita, parada enquanto a janela rola; no celular, o primeiro campo da janela, que fecha pelo título. */
  const PREVIA_MS = 300;
  // 1.88.0: com a janela aberta e sem mudança, a Prévia pede de novo de tempos em tempos (os sensores e os apps mudam com o tempo)
  const PREVIA_VIVA_MS = window.CORRERIA_PREVIA_VIVA || 30000;
  let previaViva = 0;
  const listaDoEditor = qd => ({ nome: String(qd.nome || '').trim(), ...(qd.pronta ? { pronta: qd.pronta } : {}),
    sensores: qd.pronta && qd.modo !== 'escolher' ? [] : qd.sensores.map(s => ({ id: s.id, ...(s.nome ? { nome: s.nome } : {}) })),
    ...(SEM_ESTILO.includes(qd.pronta) ? {} : { estilo: qd.estilo, colunas: qd.colunas }),  // 1.73.0 (o servidor guarda só o que não é o de início)
    ...(qd.pronta === 'placar' && qd.tamanho === 'compacto' ? { tamanho: 'compacto' } : {}) });  // 1.76.0
  let previaEspera = null;
  function agendarPrevia() {
    const qd = S.qd;
    if (!qd || FIXOS_CR.includes(qd.pronta)) return;
    const lista = listaDoEditor(qd), sig = JSON.stringify(lista), P = S.qdPrev && S.qdPrev.de === qd ? S.qdPrev : null;
    if (P && P.sig === sig) return;
    S.qdPrev = { ...(P || {}), de: qd, sig, lendo: true };
    clearTimeout(previaEspera);
    previaEspera = setTimeout(async () => {
      let r;
      try { r = paraVer(await api.post('quadro/previa', { lista })); } catch (err) { r = { erro: err.message }; }
      if (!S.qdPrev || S.qdPrev.de !== S.qd || S.qdPrev.sig !== sig) return;  // mudou de novo (ou fechou): vale o pedido seguinte
      // 1.89.0: exemplo, a página montada com a casa inventada (nada na casa para esse quadro ainda)
      S.qdPrev = { de: qd, sig, pagina: r.pagina || null, exemplo: !!r.exemplo, vazio: r.vazio || '', erro: r.erro || '' };
      pintarPrevia();
      clearTimeout(previaViva);
      previaViva = setTimeout(() => { if (S.qdVer && S.qd === qd && S.qdPrev && S.qdPrev.de === qd && S.qdPrev.sig === sig) { S.qdPrev.sig = ''; agendarPrevia(); } }, PREVIA_VIVA_MS);
    }, P ? PREVIA_MS : 0);
  }
  function cartaoPrevia(p) {
    semDobra = true;
    try { return p.placar ? cardPlacarAgora(p) : cardPagina(p); } finally { semDobra = false; }
  }
  function previaCorpo() {
    const qd = S.qd, P = S.qdPrev && S.qdPrev.de === qd ? S.qdPrev : null;
    const nada = (b, frase) => { semDobra = true; try { return `<section class="card ag-pag qp-nada">${cab(icLista(qd), esc(qd.nome || 'Novo quadro'))}<p class="qp-frase">${b ? `<b>${esc(b)}</b>` : ''}<span>${esc(frase)}</span></p></section>`; } finally { semDobra = false; } };
    if (FIXOS_CR.includes(qd.pronta)) return `<p class="qp-exemplo">${ic('info', 'ic-s')}<span>Exemplo. ${esc(SUB_FIXO[qd.pronta])}</span></p>${cartaoPrevia(exemploFixo(qd))}`;
    if (!P || (!P.pagina && !P.vazio && !P.erro)) return '<p class="vazio">Abrindo…</p>';
    if (P.erro) return `<p class="vazio qp-erro">${esc(P.erro)}</p>`;
    if (!P.pagina) return nada(P.vazio, qd.pronta ? subLista(qd) : 'Os sensores que você escolher.');
    // 1.89.0 (o dono: "você pode montar dados ficticios, para a prévia é o melhor do que só dizer que não tem nada"); 1.119.0
    // (o dono, com o print do Novo quadro: "Tira aquele texto: exemplo ainda não há nada"): o exemplo sem o aviso em cima; o
    // corpo leva a classe .exemplo (previaExemplo)
    return cartaoPrevia(P.pagina);
  }
  const previaExemplo = () => !!(S.qd && !FIXOS_CR.includes(S.qd.pronta) && S.qdPrev && S.qdPrev.de === S.qd && S.qdPrev.exemplo && S.qdPrev.pagina && !S.qdPrev.erro);
  const previaLendo = () => !!(S.qdPrev && S.qdPrev.de === S.qd && S.qdPrev.lendo && (S.qdPrev.pagina || S.qdPrev.vazio));
  function pintarPrevia() {
    const box = document.getElementById('qd-previa-corpo');
    if (!box || !S.qd) return;
    // a tela não pula (o dono, 1.79.0: "o scroll vai se alterando loucamente"): no celular, com a Prévia lá em cima, fora da
    // vista, o que muda de altura nela vai para a rolagem, e o campo que a pessoa está vendo fica no mesmo lugar (a janela
    // tem o overflow-anchor: none, então só esta conta vale)
    const jn = box.closest('.janela'), antes = box.offsetHeight, acima = !!jn && box.getBoundingClientRect().top < jn.getBoundingClientRect().top;
    box.innerHTML = previaCorpo();
    box.classList.toggle('lendo', previaLendo());
    box.classList.toggle('exemplo', previaExemplo());
    if (acima && box.offsetHeight !== antes) jn.scrollTop += box.offsetHeight - antes;
  }
  // 1.137.1: a janelinha da Prévia, por cima do editor (o corpo é inert: só para ver; o Tab e o toque passam por ele), com
  // Como mostrar, Colunas e Tamanho; o olho de cada opção de O que mostrar abre (e escolhe a opção), o X, o Esc, o Voltar e
  // o toque fora fecham
  const olhoQd = (v, nome) => `<button type="button" class="bt-icone qd-ver-ic" data-a="qd-ver" data-v="${esc(v)}" aria-label="Prévia de ${esc(nome)}" title="Prévia">${ic('eye', 'ic-s')}</button>`;
  const previaJanela = () => `<div class="qd-ver-fundo" id="qd-ver" data-a="qd-ver-fora"><div class="qd-ver-caixa" role="dialog" aria-modal="true" aria-labelledby="qd-ver-t" tabindex="-1">
      <div class="jn-cab"><span class="rot-ic">${ic('eye')}</span><h2 id="qd-ver-t">Prévia</h2>${dobrarTudoB('.dobra-campo', '#qd-ver .qd-ver-caixa').replace('class="dobrar-tudo"', 'class="dobrar-tudo dt-cab"')}<button class="bt-icone" data-a="qd-ver-fechar" tabindex="-1" aria-label="Fechar">${ic('x')}</button></div>
      ${visuaisQd(S.qd, 'qd-ver-')}
      <div class="campo" id="qd-ver-previa" data-sem-valor>${tituloLinha('eye', 'Prévia')}
      <div class="qd-previa" id="qd-previa"><div class="qp-corpo${previaLendo() ? ' lendo' : ''}${previaExemplo() ? ' exemplo' : ''}" id="qd-previa-corpo" inert>${previaCorpo()}</div></div></div></div></div>`;
  /* 1.137.1 (o dono, com o print do Novo quadro: "nao gostei da previa ao lado ali, coloca em cada botão do quadro no lado
     direito a opção de abrir a prévia e dai abre uma telinha com a prévia (lembrar de ter nessa telinha a opção 'Como
     Mostrar'…)"; "não transferida, mas digo, deve aparecer lá também"): Como mostrar, Colunas e Tamanho, no editor (p = 'qd-')
     e na janelinha da Prévia (p = 'qd-ver-'); os dois mudam o mesmo quadro */
  function visuaisQd(qd, p) {
    const pronta = qd.pronta || '';
    return `${SEM_ESTILO.includes(pronta) ? '' : `<div class="campo" id="${p}estilo">${tituloLinha('layers', 'Como mostrar')}
          <div class="chips-tempo${proprios().includes(pronta) ? ' tres' : ''}" role="radiogroup" aria-label="Como mostrar">${[...(proprios().includes(pronta) ? [['proprio', 'Próprio', 'sparkles']] : []), ['linhas', 'Linhas', 'list-checks'], ['cartoes', 'Cartões', 'colunas']].map(([v, t, i]) => `<button role="radio" aria-checked="${qd.estilo === v}" class="chip${qd.estilo === v ? ' on' : ''}" data-a="qd-estilo" data-v="${v}">${ic(i, 'ic-s')}${t}</button>`).join('')}</div></div>
        ${qd.estilo === 'proprio' && pronta !== 'ar' ? '' : `<div class="campo" id="${p}colunas">${tituloLinha('colunas', 'Colunas')}
          <div class="chips-tempo tres" role="radiogroup" aria-label="Colunas">${[1, 2, 3].map(n => `<button role="radio" aria-checked="${qd.colunas === n}" class="chip${qd.colunas === n ? ' on' : ''}" data-a="qd-colunas" data-v="${n}">${ic('colunas', 'ic-s')}${n}</button>`).join('')}</div></div>`}`}
        ${pronta === 'placar' ? `<div class="campo" id="${p}tamanho">${tituloLinha('layers', 'Tamanho')}
          <div class="chips-tempo" role="radiogroup" aria-label="Tamanho">${[['conforto', 'Confortável', 'list-checks'], ['compacto', 'Compacto', 'colunas']].map(([v, t, i]) => `<button role="radio" aria-checked="${(qd.tamanho || 'conforto') === v}" class="chip${(qd.tamanho || 'conforto') === v ? ' on' : ''}" data-a="qd-tamanho" data-v="${v}">${ic(i, 'ic-s')}${t}</button>`).join('')}</div>
          <span class="dica">O compacto cabe num quadro menor.</span></div>` : ''}`;
  }
  /* 1.158.0: em O que mostrar, os quadros prontos em grupos, pelo app de onde vêm (sem app, os da casa), que fecham pelo nome
     como os do Adicionar etapa, com a busca no alto. Escolhido um, a lista fecha (S.qd.lista) e o resto da janela aparece; o
     olho escolhe e deixa a lista aberta. */
  const GRUPOS_QD = [['Casa', 'casa'], ['Agenda', 'calendar-days'], ['Dinheiro', 'wallet'], ['Compras', 'cart'], ['Lazer', 'clapperboard']];
  const GRUPO_DO_APP = { cronologia: 'Agenda', resolvia: 'Agenda', memoria: 'Agenda', gerencia: 'Dinheiro', economia: 'Compras', inventario: 'Compras', odisseia: 'Lazer' };
  function escolhaQuadro(qd, livres) {
    const F = rdAppsFechados(), pode = m => m.disponivel !== false;
    const op = (v, icone, nome, sub, ok, busca) => `<div class="qd-pr-op"${busca}><button role="radio" aria-checked="${(qd.pronta || '') === v}" class="btn out rd-pronta${(qd.pronta || '') === v ? ' on' : ''}" data-resultado data-a="qd-modelo" data-v="${esc(v)}"${ok ? '' : ' disabled'}>${ic(icone, 'ic-s')}<span>${esc(nome)}<small>${esc(sub)}</small></span></button>${ok ? olhoQd(v, nome) : ''}</div>`;
    const grupo = ([g, icone]) => {
      const ms = livres.filter(m => (GRUPO_DO_APP[m.app] || 'Casa') === g), k = 'qd:' + g, fechado = F.has(k);
      return !ms.length ? '' : `<div class="rd-app${fechado ? ' fechado' : ''}" data-bq-grupo="modelos">
          <button type="button" class="rd-app-h" data-a="rd-app-dobra" tabindex="-1" data-v="${k}" aria-expanded="${!fechado}"><span class="rd-app-ic">${ic(icone, 'ic-s')}</span><b>${g}</b><small>${ms.length}</small><span class="dobra-ic" aria-hidden="true">${ic('chev', 'ic-s')}</span></button>
          <div class="rd-app-lista qd-prontos">${[...ms.filter(pode), ...ms.filter(m => !pode(m))].map(m => op(m.tipo, IC_MODELO[m.tipo] || 'gauge', m.nome, pode(m) ? m.sub : m.porque || 'Ligue a opção CorrerIA no app.', pode(m), bqAttr('modelos', g, m.nome, m.sub))).join('')}</div></div>`;
    };
    return `<div class="campo" id="qd-pronto">${tituloLinha('sparkles', 'O que mostrar')}
        ${campoBusca('modelos', 'Procurar quadro pronto', dobrarTudoB('.rd-app-h', '#qd-pronto'))}
        <div class="qd-escolha" role="radiogroup" aria-label="O que mostrar" data-resultados>
          <div class="qd-prontos">${op('', 'gauge', 'Meus sensores', 'Os sensores que você escolher.', true, bqAttr('modelos', 'Meus sensores', 'Os sensores que você escolher.'))}</div>
          ${GRUPOS_QD.map(grupo).join('')}</div></div>`;
  }
  // 1.54.0: o editor de uma lista do Quadro, na janela
  function editorQuadro(e) {
    const Q = e.quadro, qd = S.qd, blocos = comBlocos(e);
    if (S.qdVer) agendarPrevia();  // 1.83.0; 1.137.1: só com a janelinha da Prévia aberta
      const modelo = modeloDe(qd.pronta);
      const pronta = qd.pronta || '', auto = pronta && pronta !== 'placar' && !modelo && qd.modo !== 'escolher', teto = pronta ? Q.max_pronta : Q.max_sensores;
      // 1.68.0: no Novo quadro, primeiro o que mostrar: um quadro pronto (os que ainda não estão no quadro; o de um app só com
      // ele ligado aqui) ou Meus sensores (a lista da pessoa, como sempre)
      const livres = (Q.modelos || []).filter(m => !m.fora && !Q.listas.some(l => l.pronta === m.tipo));  // 1.168.0: fora, o InventarIA: por fazer sem os números
      const escolha = !qd.id && livres.length ? escolhaQuadro(qd, livres) : '';
      const achados = (S.qdAchados || []).filter(s => !qd.sensores.some(x => x.id === s.id));
      const lista = xs => `<ul class="qd-esc">${xs.map((s, i) => `<li data-ordem="${i}"><span class="qd-n"><b>${esc(s.nome || s.rotulo || s.id)}</b><small>${esc([s.valor, s.area].filter(Boolean).join(' · ') || s.id)}</small></span>
            ${auto ? '' : `${xs.length > 1 ? alca('qds', s.nome || s.rotulo || s.id) : ''}
            <button class="bt-icone" data-a="qd-tirar" data-v="${i}" aria-label="Tirar">${ic('x')}</button>`}</li>`).join('')}</ul>`;
      const autoLista = S.qdAuto || [];
      return `<div class="qd-editor" id="qd-editor">
        <div class="qd-campos">
        ${/* 1.159.0 (o dono: "deixar o nome por primeiro"): o de um quadro da pessoa; o de um pronto é fixo */ ''}${pronta ? '' : `<div class="campo">${rotulo('qd-nome', 'gauge', 'Nome do quadro')}<input id="qd-nome" class="inp" maxlength="40" aria-required="true"${qd.falta ? ' aria-invalid="true"' : ''} autocomplete="off" value="${esc(qd.nome)}"></div>`}
        ${escolha}${escolha && qd.lista ? '' : `<div class="campo qd-ver-linha"><button class="btn out" data-a="qd-ver">${ic('eye', 'ic-s')}Ver prévia</button></div>`}
        ${blocos ? `<div class="campo" id="qd-onde">${tituloLinha('colunas', 'Bloco na Tela cheia')}
          <div class="sub-op"><div class="sub-box"><div class="qd-grade" role="radiogroup" aria-label="Bloco na Tela cheia">${[['cima', 'Em cima'], ['meio', 'No meio'], ['baixo', 'Embaixo']].map(([r, rn]) => `<span class="qd-grade-l">${rn}</span>
            <div class="chips-tempo tres">${['esq', 'meio', 'dir'].map((c, k) => { const b = `${c}_${r}`, on = blocoDe(qd.bloco) === b; return `<button role="radio" aria-checked="${on}" class="chip${on ? ' on' : ''}" data-a="qd-bloco" data-v="${b}" aria-label="${BLOCOS_Q.find(x => x[0] === b)[1]}">${ic('lugar_' + b, 'ic-s')}${['Esquerda', 'Meio', 'Direita'][k]}</button>`; }).join('')}</div>`).join('')}</div></div></div></div>` : ''}
        ${visuaisQd(qd, 'qd-')}
        ${pronta === 'placar' || pronta === 'tempo' || FIXOS_CR.includes(pronta) || modelo ? '' : `${pronta ? `<div class="campo" id="qd-modo">${tituloLinha('layers', 'Sensores')}
          <div class="chips-tempo" role="radiogroup" aria-label="Sensores">${[['auto', 'Automático'], ['escolher', 'Escolher']].map(([m, t]) => `<button role="radio" aria-checked="${(m === 'auto') === !!auto}" class="chip${(m === 'auto') === !!auto ? ' on' : ''}" data-a="qd-modo" data-v="${m}">${ic(m === 'auto' ? 'zap' : 'check', 'ic-s')}${t}</button>`).join('')}</div>
          ${auto ? `<span class="dica">${autoLista.length ? 'Os aparelhos da Energia do Home Assistant, os mesmos do Energy flow:' : 'Todos os sensores de potência (a Energia do Home Assistant não tem aparelhos com potência).'}</span>${autoLista.length ? lista(autoLista) : ''}` : ''}</div>` : ''}
        ${auto ? '' : `<div class="campo">${tituloLinha('layers', `Sensores (${qd.sensores.length} de ${teto})`)}
          ${qd.sensores.length ? lista(qd.sensores) : '<p class="vazio">Nenhum sensor.</p>'}</div>
        ${qd.sensores.length < teto ? `<div class="campo">${rotulo('qd-busca', 'plus', 'Adicionar sensor')}<input id="qd-busca" class="inp" maxlength="80" autocomplete="off" placeholder="Nome, cômodo ou sensor" value="${esc(S.qdBusca || '')}">
          <div class="qd-achados" id="qd-achados">${achados.slice(0, 12).map(s => `<button class="btn out rd-pronta" data-a="qd-por" data-v="${esc(s.id)}">${ic('plus', 'ic-s')}<span>${esc(s.nome)}<small>${esc([s.valor, s.area].filter(Boolean).join(' · '))}</small></span></button>`).join('') || (!S.qdAchados || S.qdAchados.length ? '' : S.qdBusca ? `<div class="bq-vazio">${nadaAchado('sensores')}</div>` : '<p class="vazio">Nenhum sensor no Home Assistant.</p>')}</div></div>` : ''}`}`}
        </div></div>
      <div class="jn-pe" id="qd-acoes">${S.confirma === 'qd-fim' ? confirma('qd-apagar', 'Apagar este quadro?', 'trash', 'Apagar')
    : `<div class="dados-acoes${qd.id && (!pronta || modelo) ? ' pe-apagar' : qd.id ? '' : ' dois outro-pe'}">${qd.id && (!pronta || modelo) ? apagarPe('qd-fim', 'Apagar quadro') : ''}${qd.id ? '' : `<button class="btn out outro" data-a="qd-outro">${ic('plus', 'ic-s')}Adicionar e abrir outro</button>`}<button class="btn pri" data-a="qd-salvar">${qd.id ? `${ic('check', 'ic-s')}Salvar` : `${ic('plus', 'ic-s')}Adicionar`}</button></div>`}</div>`;
  }

  // 1.158.0: só o que mudou; o servidor aplica na lista de agora (a lista inteira apagava o quadro criado noutra tela)
  const mudarQuadro = (m, msg) => acao('config', { quadro_mudar: m }, msg);
  let qdEspera = null;
  function buscarSensores(q) {
    clearTimeout(qdEspera);
    qdEspera = setTimeout(async () => {
      try {
        const pot = S.qd && S.qd.pronta && S.qd.pronta !== 'placar' && S.qd.pronta !== 'tempo' && !FIXOS_CR.includes(S.qd.pronta);
        const r = await pedir('quadro/sensores?q=' + encodeURIComponent(q || '') + (pot ? '&tipo=potencia' : ''));
        if (!S.qd || (S.qdBusca || '') !== (q || '')) return;
        S.qdAchados = r.sensores || [];
        if (r.automatico) S.qdAuto = r.automatico;
        const box = $('#qd-achados') || (r.automatico && $('#qd-editor'));
        if (box) { const foco = document.activeElement && document.activeElement.id === 'qd-busca'; render(); if (foco) { const b = $('#qd-busca'); if (b) { b.focus(); b.setSelectionRange(b.value.length, b.value.length); } } }
      } catch (err) { toast(err.message); }
    }, 250);
  }
  /* Na Tela cheia: as páginas vêm do servidor a cada 20 s e a de agora vai para o painel da CronologIA ({quadro: {titulo, linhas,
     n, de}}; null tira o cartão), trocando no tempo escolhido. 1.50.0: com a CronologIA 1.124.0 ou mais nova (ela diz
     {painel: "pronto", blocos: 2}), os dois blocos de uma vez ({blocos: {esquerda, meio}}; o Placar vai como {placar: true};
     {blocos: null}, o quadro desligado: o painel de sempre), cada um no seu tempo; as setas do painel passam de lista
     ({painel: "quadro", bloco, passo}) e o Placar só entra quando a CronologIA tem um para mostrar ({painel: "placar", tem}). */
  // 1.76.0: os nove blocos só com a CronologIA que diz {blocos: 9} (blocos9; os fixos dela, A seguir, Depois, Tarefas do dia e a
  // folha, entram só quando ela diz que têm o que mostrar, tem); com uma de antes ({blocos: 2}), o de baixo da esquerda e o do meio
  const zeros = v => Object.fromEntries(BLOCOS_IDS.map(b => [b, v]));
  const QD = { paginas: [], ligado: false, i: zeros(0), seg: zeros(60), pede: null, troca: {}, blocos2: false, blocos9: false, placar: true, tem: {} };
  // 1.84.0: o Acontecendo agora só com a CronologIA 1.148.0 dizendo que há algo (tem.agora; uma de antes não diz, e o bloco
  // ficaria vazio)
  const doBloco = b => QD.paginas.filter(p => blocoDe(p.bloco) === b && (!p.placar || (QD.blocos2 && QD.placar))
    && (!p.fixo || (QD.blocos9 && (p.fixo === 'agora' ? QD.tem.agora === true : QD.tem[p.fixo] !== false))));
  function paginaDe(b) {
    const ps = doBloco(b);
    if (!ps.length) return null;
    const k = ((QD.i[b] % ps.length) + ps.length) % ps.length, p = ps[k];
    return { titulo: p.titulo, ...(p.fixo ? { fixo: p.fixo } : p.placar ? { placar: true, ...(p.tamanho === 'compacto' ? { tamanho: 'compacto' } : {}) } : { linhas: p.linhas }), ...(p.tempo ? { tempo: p.tempo } : {}), n: k + 1, de: ps.length,
      ...(p.estilo ? { estilo: p.estilo, ic: p.ic, ...(p.vis ? { vis: p.vis } : {}) } : {}), ...(p.colunas ? { colunas: p.colunas } : {}) };  // 1.97.0: o desenho próprio (vis)  // 1.73.0: o modo e as colunas, para a CronologIA
  }
  function mandarQuadro() {
    const q = $('#painel');
    if (!S.cheia || !q || !q.contentWindow) return;
    let msg;
    if (QD.blocos9) msg = { blocos: QD.ligado ? Object.fromEntries(BLOCOS_IDS.map(b => [b, paginaDe(b)])) : null };
    else if (QD.blocos2) msg = { blocos: QD.ligado ? { esquerda: paginaDe('esq_baixo'), meio: paginaDe('meio_baixo') } : null };
    else {  // uma CronologIA de antes: só o bloco da esquerda, sem o Placar
      const p = QD.ligado ? paginaDe('esq_baixo') : null;
      msg = { quadro: p && !p.placar ? p : null };
    }
    try { q.contentWindow.postMessage(msg, location.origin); } catch (err) { /* fechou */ }
  }
  async function pedirQuadro() {
    if (!S.cheia) return;
    try {
      const r = await pedir('quadro');
      QD.ligado = !!r.ligado; QD.paginas = r.ligado ? r.paginas || [] : [];
      const seg = Object.fromEntries(BLOCOS_IDS.map(b => [b, (r.trocas || {})[b] || 60]));
      if (BLOCOS_IDS.some(b => seg[b] !== QD.seg[b])) { QD.seg = seg; armarQuadro(); }
    } catch (err) { /* fica o de antes */ }
    mandarQuadro();
  }
  function armarBloco(b) {
    clearInterval(QD.troca[b]);
    QD.troca[b] = S.cheia ? setInterval(() => { QD.i[b] += 1; mandarQuadro(); }, QD.seg[b] * 1000) : null;
  }
  function armarQuadro() { BLOCOS_IDS.forEach(armarBloco); }
  function passarQuadro(b, passo) {  // as setas ‹ › do painel: a lista de antes ou a próxima, e o tempo conta de novo
    b = blocoDe(b);  // uma CronologIA de antes diz esquerda ou meio
    if (![1, -1].includes(passo)) return;
    QD.i[b] += passo;
    mandarQuadro(); armarBloco(b);
  }
  function quadroNaCheia(on) {
    clearInterval(QD.pede); Object.values(QD.troca).forEach(clearInterval);
    QD.pede = null; QD.troca = {}; QD.i = zeros(0);
    if (!on) { QD.blocos2 = false; QD.blocos9 = false; QD.tem = {}; return; }
    QD.pede = setInterval(pedirQuadro, 20000);
    armarQuadro(); pedirQuadro();
  }

  /* ---------- Configurações › Integrações › Sensores no Home Assistant (depois do Uso da IA, como nos outros apps) */
  // 1.56.0 (o dono: "sensor de whats não pode aparecer aqui se a integração whats era desligada"): só os que valem agora (o do
  // WhatsApp com o WhatsApp ligado; o do certificado com o WhatsApp ou o conector MCP); sem nenhum, o cartão some. 1.138.0: os
  // da casa com algum app ligado (o das rondas com as Rondas; o do resumo com o Resumo do dia)
  const SENSOR_DIZ = {
    'sensor.correria_certificado': 'os dias até o certificado vencer',
    'binary_sensor.correria_whatsapp': 'se o WhatsApp está conectado',
    // 1.138.0: os da casa
    'sensor.correria_hoje_nos_apps': 'quantas coisas dos apps pedem atenção hoje',
    'sensor.correria_saude_da_casa': 'a nota da casa, de 0 a 100',
    'sensor.correria_rondas_atrasadas': 'quantas rondas passaram do prazo',
    'sensor.correria_resumo_do_dia': 'a hora do último Resumo do dia',
  };
  function cardSensores(e) {
    const on = !!(e.sensores && e.sensores.ligado);
    const ids = (e.sensores && e.sensores.lista) || Object.keys(SENSOR_DIZ);
    if (!ids.length) return '';
    const lista = ids.filter(id => SENSOR_DIZ[id]).map(id => [id, SENSOR_DIZ[id]]);
    return `<section class="card" id="sensores">${cab('activity', 'Sensores no Home Assistant')}
      <div class="linha-sw"><div>${tituloLinha('activity', 'Criar sensores')}<span>O que o CorrerIA acompanha aparece no Home Assistant, para usar em painéis e automações.</span></div>
        <button class="sw${on ? ' on' : ''}" data-a="sensores" role="switch" aria-checked="${on}" aria-label="Criar sensores"></button></div>
      ${on ? `<div class="sub-op"><div class="sub-box sensor-list">${lista.map(([id, o]) => `<div class="sensor-row"><code>${id}</code><span>${o}</span></div>`).join('')}</div></div>` : ''}</section>`;
  }

  /* ---------- Sobre: quem faz os apps (CorrerIA Code), os apps da família e o GitHub (a mesma página dos outros apps) */
  const GITHUB = 'https://github.com/diegozapella63';
  const PRODUTOS = [
    ['CronologIA', 'cronologia-ha', 'calendar-days', 'Agenda da família, remédios, rotinas e placar.'],
    ['ResolvIA', 'resolvia-ha', 'list-checks', 'Listas de tarefas com prazos, pontos e repetição.'],
    ['GerencIA', 'gerencia-ha', 'wallet', 'Finanças da casa: caixa, cartões e investimentos.'],
    ['InventarIA', 'inventario-ha', 'package', 'Inventário da casa: cômodos, itens e valores.'],
    ['EconomIA', 'economia-ha', 'receipt', 'Lista de compras com o melhor preço perto de casa.'],
    ['MemorIA', 'memoria-ha', 'book-open', 'Cadernos de anotação que abrem na hora certa.'],
    ['OdisseIA', 'odisseia', 'clapperboard', 'Filmes, séries, jogos e livros da casa.'],
    ['CorrerIA', 'CorrerIA-ha', 'chat', 'Pergunte e peça a qualquer app, na Conversa ou no WhatsApp.'],
  ];
  const marcaNome = n => `<span class="sb-wm">${n.slice(0, -2)}<span>${n.slice(-2)}</span></span>`;
  const linkFora = (href, corpo, cls) => `<a class="${cls}" href="${href}" target="_blank" rel="noopener">${corpo}</a>`;
  const ICONE_TELA = { Quadros: 'gauge', Rondas: 'ronda', 'Editar ronda': 'nova', 'Nova ronda': 'plus', 'Configurações': 'gear', Mais: 'mais', Sobre: 'info', Conversas: 'conversas', Conversa: 'chat', 'Gráficos': 'chart', Roteiros: 'ronda', 'Relatório': 'relatorio' };
  // 1.57.0 (o PADROES.md: o alto das telas): o ícone do app ao lado do nome (o raio no quadrado inclinado), na cor do app
  const ICONE_APP = '<svg class="app-ic" viewBox="0 0 64 64" aria-hidden="true"><rect x="8" y="8" width="48" height="48" rx="13" transform="rotate(-8 32 32)" fill="var(--accent)"/><path d="M35 14 19 35h12l-2 15 16-21H33l2-15z" fill="#1a1206" stroke="#1a1206" stroke-width="2" stroke-linejoin="round"/></svg>';
  const tituloTela = titulo => `${ICONE_TELA[titulo] ? `<span class="rot-ic tela-ic" aria-hidden="true">${ic(ICONE_TELA[titulo])}</span>` : ''}${titulo}`;
  /* 1.91.0 (o dono: "quando eu clico em mais, ele some o cabeçalho do correria, nunca deve sumir"; "minhas rondas perdeu
     icone, não aparece cabeçalho"): toda tela tem o alto do app, como a Conversa e os Gráficos (o PADROES.md, «O alto das
     telas»): o ícone e o nome (no computador, na barra lateral) com o «Olá», o ‹ de voltar, o título com o ícone e, à
     direita, o Tela cheia e o Adicionar. */
  const eyebrowApp = () => `<p class="eyebrow"><button type="button" class="brand ir-inicio" data-a="lado-ir" data-v="" tabindex="-1" aria-label="Ir para o início" title="Início">${ICONE_APP}Correr<span>IA</span></button>${S.ch.ola ? `<span class="ola"><span class="ola-sep"> · </span>Olá, ${esc(S.ch.ola)}</span>` : ''}</p>`;
  const topoTela = (titulo, volta) => `<header class="cab cab-sub"><div class="cab-l">${eyebrowApp()}<div class="cab-tela">${volta ? `<button class="voltar" data-a="voltar">${ic('back', 'ic-s')}${volta}${volta === 'Conversa' && !lateral() ? novasB() : ''}</button>` : ''}<h1>${tituloTela(titulo)}</h1></div></div>
        <div class="cab-bts">${S.e ? botaoCheia(S.e) + botaoAdicionar(S.e) : ''}</div></header>`;
  /* 1.166.0 (o dono, com as notas da versão dentro do app: "importante… isso vale para todos os apps?"): o que mudou na versão que
     está rodando e, na linha que dobra, nas cinco de antes. O texto vem do CHANGELOG.md da imagem (o novidades.py) */
  function carregarNovidades() {
    S.novidades = [];
    pedir('novidades').then(r => { S.novidades = r.versoes || []; if (S.tela === 'sobre') render(); }).catch(() => { S.novidades = undefined; });
  }
  // «**Nome**: o que mudou», com o nome em negrito; um ** sem par sai como veio
  const negrito = t => { const p = esc(t).split('**'); return p.length % 2 ? p.map((x, i) => (i % 2 ? `<b>${x}</b>` : x)).join('') : esc(t); };
  const versaoNova = v => `<h3 class="nov-v">Versão ${esc(v.versao)}</h3><ul class="nov-l">${v.itens.map(t => `<li>${negrito(t)}</li>`).join('')}</ul>`;
  function cardNovidades() {
    if (S.novidades === undefined) carregarNovidades();
    const [esta, ...antes] = S.novidades, ab = !!S.novAntes;
    return !esta ? '' : `<section class="card" id="novidades">${cab('megaphone', 'Novidades da versão')}${versaoNova(esta)}
        ${antes.length ? `<div class="agrupar nov-antes${ab ? '' : ' fechado'}"><button type="button" class="agrupar-l" id="nov-antes" tabindex="-1" data-a="nov-antes" aria-expanded="${ab}">${ic('archive-restore', 'ic-s')}<span>Versões anteriores</span>${ic('chev', 'ic-s seta')}</button>
          ${ab ? `<div class="nov-velhas">${antes.map(versaoNova).join('')}</div>` : ''}</div>` : ''}</section>`;
  }
  function sobre(e) {
    const aqui = r => r === 'CorrerIA-ha';
    return `${topoTela('Sobre', 'Mais')}
      ${dobrarTudoBt('.card > .rot')}
      <div class="sobre-topo"><span class="sb-raio" aria-hidden="true">${ic('zap')}</span>
        <h2 class="sb-nome">Correr<span>IA</span> Code</h2><p class="sb-oque">desenvolvimento de softwares</p><p class="sb-lema">Feito na correria, rodado pela IA.</p></div>
      ${cardNovidades()}
      <section class="card">${cab('hourglass', 'Por que CorrerIA?')}
        <p class="sb-txt">Porque eu sou um programador sem tempo: vivo na correria. Então eu uso a IA para rodar tudo isso aqui. Ela escreve, testa e publica; eu dou as ideias e reclamo dos botões tortos.</p></section>
      <section class="card">${cab('layers', 'Os apps')}
        <ul class="sb-apps" aria-label="Os apps">${PRODUTOS.map(([n, repo, i, linha]) => `<li>${linkFora(`${GITHUB}/${repo}`,
          `<span class="rot-ic" aria-hidden="true">${ic(i)}</span><span class="mb"><b>${marcaNome(n)}${aqui(repo) ? `<em class="sb-aqui">Este app · v${esc(e.versao || '')}</em>` : ''}</b><span>${linha}</span></span>${ic('external-link', 'sb-ext')}`,
          `sb-app${aqui(repo) ? ' aqui' : ''}`)}</li>`).join('')}</ul></section>
      ${linkFora(GITHUB, `${ic('external-link', 'ic-s')}Meu GitHub`, 'btn pri larga sb-github')}`;
  }

  /* ---------- Conversar com a IA: a mesma ponte do WhatsApp, pela tela (texto, foto ou PDF; vai para o app do assunto) */
  function formatar(t) {  // o jeito do WhatsApp (*negrito*, _itálico_, listas com "- ") em HTML
    // 1.169.0: a planilha e o documento da casa abrem com um toque, com o nome no lugar do endereço
    const linha = l => esc(junto(l)).replace(/\*([^*\n]+)\*/g, '<b>$1</b>').replace(/(^|\s)_([^_\n]+)_(?=\s|$|[.,!?])/g, '$1<i>$2</i>')
      .replace(/https:\/\/docs\.google\.com\/(?:spreadsheets|document)\/d\/[\w-]+\/edit(?:#gid=\d+)?/g, u => site(u, 'Abrir no Google'));
    return String(t || '').split(/\n{2,}/).map(par => {
      const ls = par.split('\n');
      if (ls.every(l => /^\s*[-•]\s+/.test(l))) return `<ul>${ls.map(l => `<li>${linha(l.replace(/^\s*[-•]\s+/, ''))}</li>`).join('')}</ul>`;
      return `<p>${ls.map(linha).join('<br>')}</p>`;
    }).join('');
  }
  // 1.10.0: as perguntas de cada app; à vista ficam 6, uma de cada app por vez, e em Editar perguntas mais 20 modelos
  // 1.37.1 (o dono: "revisar as 20 perguntas padrões da IA, tem algumas muito específicas"): só perguntas que valem em
  // qualquer casa, sem valores, compromissos, itens ou cômodos inventados
  const SUGESTOES = {
    gerencia: ['Quanto gastei este mês?', 'O que vence esta semana?', 'Qual é o meu patrimônio hoje?', 'Quais contas faltam pagar este mês?', 'Quanto sobrou este mês?', 'Quanto rende a carteira por mês?'],
    cronologia: ['O que tem na agenda amanhã?', 'Quais remédios faltam hoje?', 'Quem está ganhando o placar?', 'O que tenho esta semana?', 'Quais rotinas estão atrasadas?'],
    resolvia: ['Quais tarefas vencem hoje?', 'Por onde eu começo hoje?', 'Quais tarefas estão sem prazo?', 'O que está atrasado?', 'Quantas tarefas eu tenho?'],
    inventario: ['Quanto valem os itens de cada cômodo?', 'Quais itens estão sem foto?', 'Quais cômodos valem mais?', 'Quantos itens tem cada categoria?', 'Quanto vale a casa toda?'],
    odisseia: ['O que a casa está vendo?', 'Que episódios saem esta semana?', 'O que está em alta para ver?', 'Onde assistir o que está na lista?'],
    memoria: ['O que eu anotei esta semana?', 'O que abre agora?', 'Qual foi a última coisa que eu anotei?', 'Quais blocos são meus?'],
    economia: ['Onde a compra fica mais barata?', 'Tem cupom bom agora?', 'O que está acabando?', 'Quanto vai dar a compra da lista?'],
    casa: ['Quais luzes estão acesas?', 'O que ficou ligado?', 'Tem alguma porta ou janela aberta?', 'Qual é a temperatura da casa?'],
  };
  const GERAIS = ['Resume o meu dia', 'O que eu tenho para fazer hoje?', 'O que vence nos próximos dias, em todos os apps?',
    'Faz uma análise da casa: como estamos?', 'O que piorou neste mês?'];  // 1.124.0: as análises (os indicadores da casa)
  function perguntasDosApps(e) {
    const ids = e.apps.map(a => a.app).concat(e.casa && e.casa.ligado && e.casa.disponivel ? ['casa'] : []);
    const filas = ids.map(id => (SUGESTOES[id] || []).slice()).filter(f => f.length), out = [];
    while (filas.some(f => f.length)) for (const f of filas) if (f.length) out.push(f.shift());  // uma de cada app por vez
    return ids.length ? [...new Set(out.concat(GERAIS))] : [];
  }
  /* 1.1.0: Perguntas prontas: as dos apps ligados até a pessoa editar (Editar perguntas, guardadas no aparelho em
     correria-perguntas); na conversa vazia ficam à vista, e o ✨ ao lado da caixa abre as mesmas a qualquer momento */
  const PERG = 'correria-perguntas';
  function perguntas(e) {
    const todas = perguntasDosApps(e), pad = todas.slice(0, 6), modelos = todas.slice(6, 26);
    try {
      const v = JSON.parse(localStorage.getItem(PERG) || 'null');
      if (Array.isArray(v)) return { lista: v.filter(x => typeof x === 'string' && x.trim()), pad, modelos };
    } catch (x) { /* sem o armazenamento do aparelho: as dos apps */ }
    return { lista: pad, pad, modelos };
  }
  function guardarPerguntas(lista) {
    try { if (lista == null) localStorage.removeItem(PERG); else localStorage.setItem(PERG, JSON.stringify(lista)); } catch (x) { /* modo privado */ }
  }
  function perguntaNova() {
    const ed = S.ch.editando, t = ed && (ed.rascunho || '').trim();
    if (!t) return;
    ed.lista.push(t); ed.rascunho = ''; render();
    const inp = $('#ch-ed-txt'); if (inp) inp.focus();
  }
  // 1.11.0: em Editar perguntas, Perguntas prontas e Mais perguntas fecham num toque no título, com a seta no canto (o
  // aparelho lembra, em correria-perguntas); de início, as duas abertas
  function edFechadas() {
    try { const o = JSON.parse(guardada('correria-perguntas') || '{}'); return o && typeof o === 'object' ? o : {}; } catch (_) { return {}; }
  }
  function edDobrar(k) {
    const o = edFechadas();
    o[k] = !o[k];
    guardar('correria-perguntas', JSON.stringify(o));
  }
  const edCab = (k, icone, titulo, fechada) => `<button type="button" class="ch-ed-h ch-ed-dobra${k === 'mais' ? ' ch-ed-mais' : ''}" data-a="ch-ed-dobra" tabindex="-1" data-v="${k}" aria-expanded="${!fechada}">${ic(icone, 'ic-s')}<span>${titulo}</span><span class="dobra-ic" aria-hidden="true">${ic('chev', 'ic-s')}</span></button>`;
  function blocoPerguntas(e) {
    const ed = S.ch.editando;
    const F = edFechadas();
    if (ed) return `<div class="ch-ed">${dobrarTudoBt('.ch-ed-dobra', '.ch-ed')}${edCab('prontas', 'nova', `Perguntas prontas (${ed.lista.length})`, F.prontas)}
        ${F.prontas ? '' : `${ed.lista.map((q, i) => `<div class="ch-ed-lin"><textarea id="ch-ed-q-${i}" class="ch-ed-txt" data-ed-i="${i}" rows="${Math.min(4, Math.max(1, Math.ceil(q.length / 32)))}" maxlength="120" enterkeyhint="done" data-size="off" aria-label="Mudar “${esc(q)}”">${esc(q)}</textarea><button class="ch-ed-x" data-a="ch-ed-tirar" data-v="${i}" aria-label="Tirar “${esc(q)}”" title="Tirar">${ic('x', 'ic-s')}</button></div>`).join('')}
        <div class="ch-ed-nova"><input id="ch-ed-txt" class="inp" maxlength="120" placeholder="Nova pergunta" aria-label="Nova pergunta" enterkeyhint="done" value="${esc(ed.rascunho || '')}">
          <button class="btn nova" data-a="ch-ed-add">${ic('plus', 'ic-s')}Adicionar</button></div>`}
        ${((mais) => mais.length ? `${edCab('mais', 'sparkles', `Mais perguntas (${mais.length})`, F.mais)}
          ${F.mais ? '' : mais.map(q => `<button class="ch-ed-lin ch-ed-modelo" data-a="ch-ed-por" data-v="${esc(q)}" aria-label="Pôr “${esc(q)}”"><span>${esc(q)}</span><span class="ch-ed-mais-ic">${ic('plus', 'ic-s')}</span></button>`).join('')}` : '')(
          perguntas(e).modelos.filter(q => !ed.lista.includes(q)))}
        <div class="ch-ed-bts"><button class="btn out" data-a="ch-ed-padrao">${ic('refresh', 'ic-s')}Padrão</button><button class="btn pri" data-a="ch-ed-pronto">${ic('check', 'ic-s')}Pronto</button></div></div>`;
    const { lista } = perguntas(e);
    return `${lista.length ? `<div class="ch-sug">${lista.map(t => `<button class="chip" data-a="ch-sug" data-v="${esc(t)}">${ic('sparkles', 'ic-s')}${esc(t)}</button>`).join('')}</div>` : ''}
      <button class="ch-ed-abrir" data-a="ch-ed-abrir">${ic('nova', 'ic-s')}Editar perguntas</button>`;
  }
  // 1.162.0 (o começo igual nos 8 apps): a casa nova. O passo certo é a IA, que sem ela ninguém responde; depois, o primeiro app
  const semNenhumaIA = e => !((e.ias || {}).lista || []).length && !(e.ia || {}).simulada;
  function comeco(e) {
    const passos = '<ol class="passos"><li>Abra o app.</li><li>Vá em <b>Mais › Configurações › Integrações</b>.</li><li>Ligue o <b>CorrerIA</b>.</li></ol>';
    semDobra = true;
    try {
      return `<section class="card comeco" id="comeco">${cab('flag', 'Vamos começar')}${semNenhumaIA(e)
        ? `<p class="lead">Escolha a IA que vai responder aqui.</p><div class="comeco-acts"><button class="btn pri" data-a="ir-ia">${ic('sparkles', 'ic-s')}Escolher a IA</button></div>`
        : `<p class="lead">Ligue um app da família para perguntar e pedir por aqui:</p>${passos}`}</section>`;
    } finally { semDobra = false; }
  }
  function conversa(e) {
    const c = S.ch, M = c.msgs;
    let corpo;
    const semIA = e.ia_on === false;  // 1.50.0: a IA desligada: a Conversa só mostra o que já houve, sem a caixa
    if (M === null) corpo = '<p class="vazio">Abrindo…</p>';
    else if (semIA && !M.length) corpo = '';
    else if (!M.length && !c.enviando && FALTOU.conversa) corpo = cardDeNovo('conversa');
    else if (!M.length && !c.enviando) {
      // 1.158.0: os passos para ligar um app (o botão Configurações abria as do próprio CorrerIA, onde não há o que ligar)
      // 1.162.0 (o começo igual nos 8 apps): sem IA ou sem app, o «Vamos começar»
      if (!e.apps.length || semNenhumaIA(e)) corpo = comeco(e);
      else {
        corpo = `<div class="ch-vazio"><p>Pergunte ou peça algo aos apps${e.apps.some(a => (a.anexos || []).length) ? ', ou mande uma foto ou um PDF' : e.apps.some(a => (a.guarda || []).length) ? ', ou mande uma foto' : ''}.</p>
          ${blocoPerguntas(e)}</div>`;
      }
    } else {
      // 1.22.0: uma etapa de ronda leva o link do app dela (m.abrir: {texto, href}, sempre /app/<slug>…)
      const abrirApp = m => m.abrir && /^\/app\/[a-z0-9_]+([/?][^"<>\s]*)?$/.test(m.abrir.href || '')
        ? `<a class="btn out ch-abrir" data-a="abrir-app" href="${esc(m.abrir.href)}" target="_top">${ic('link', 'ic-s')}${esc(m.abrir.texto || 'Abrir')}</a>` : '';
      // 1.170.0: a última, para o que vem embaixo dela: o e-mail do governo que chega depois não esconde o Sim de uma mudança que espera
      const fim = M.map(m => !m.gov).lastIndexOf(true);
      // 1.10.0: a mudança que espera o sim (a última mensagem): o Sim e o Não para tocar, embaixo
      // 1.25.0: o app que leu o arquivo pode não ser o do assunto: embaixo da resposta, um toque manda o mesmo arquivo a outro
      const outrosApps = (m, k) => k === fim && (m.outros || []).length && !c.enviando
        ? `<div class="ch-outros"><span>${ic('link', 'ic-s')}Era para outro app?</span>${m.outros.map(o => `<button class="btn out" data-a="ch-para" data-app="${esc(o.app)}" data-nome="${esc(o.nome)}">${ic('chev', 'ic-s')}${esc(o.nome)}</button>`).join('')}</div>` : '';
      // 1.26.0: a resposta que veio da leitura de um arquivo diz qual (a miniatura, quando a tela a fez)
      const leuArquivo = (m, k) => {
        if (!m.arquivo) return '';
        const de = M.slice(0, k).reverse().find(x => x.papel !== 'ia' && x.anexo === m.arquivo);
        return `<small class="ch-leu">${de && de.mini ? `<img class="ch-mini" src="${esc(de.mini)}" alt="" width="28" height="28" loading="lazy" decoding="async">` : ic('clip', 'ic-s')}${esc(m.arquivo)}</small>`;
      };
      // 1.27.0: o Desfazer embaixo do «Feito!», por 10 minutos
      const desfazer = (m, k) => k === fim && m.desfazer && !c.enviando && Date.now() - new Date(m.em).getTime() < 10 * 60 * 1000
        ? `<div class="ch-desfazer"><button class="btn out" data-a="ch-desfazer">${ic('voltar', 'ic-s')}Desfazer</button></div>` : '';
      const sim = k => k === fim && M[k].confirmar && !c.enviando
        ? `<div class="ch-sim"><button class="btn out" data-a="ch-resp" data-v="Não">${ic('x', 'ic-s')}Não</button><button class="btn pri" data-a="ch-resp" data-v="Sim">${ic('check', 'ic-s')}Sim</button></div>` : '';
      // 1.132.0: as fontes da busca na web do Claude direto: o nome de cada site, num link que abre fora
      const fontes = m => {
        const L = (m.fontes || []).filter(x => /^https?:\/\//.test(String(x.url || '')));
        return L.length ? `<div class="ch-fontes">${L.map(x => `<span>${ic('globe', 'ic-s')}${site(esc(x.url), esc(x.titulo || x.url))}</span>`).join('')}</div>` : '';  // 1.158.0: uma por linha
      };
      // 1.99.0: as miniaturas de todas as fotos da mensagem
      const minis = m => (m.minis || (m.mini ? [m.mini] : [])).map(x => `<img class="ch-mini" src="${esc(x)}" alt="" width="40" height="40" loading="lazy" decoding="async">`).join('');
      corpo = M.map((m, k) => `<div class="ch-msg ${m.papel === 'ia' ? 'ia' : 'eu'}${m.ronda ? ' ronda' : ''}"${m.gov ? ` data-gov="${esc(m.gov)}"` : ''}><div class="ch-bolha${m.falso ? ' falso' : ''}">${m.falso ? ic('alert', 'ic-s') : ''}${m.anexo ? `<span class="ch-anexo">${minis(m) || ic('clip', 'ic-s')}${esc(m.anexo)}</span>` : ''}${m.texto ? (m.papel === 'ia' ? formatar(m.texto) : `<p>${esc(m.texto)}</p>`) : ''}</div>${fontes(m)}${m.gov ? botoesGov(m.gov) : ''}${sim(k)}${desfazer(m, k)}${outrosApps(m, k)}${abrirApp(m)}${leuArquivo(m, k)}${m.app ? `<small class="ch-app">${esc(m.app)}</small>` : ''}</div>`).join('')
        + (c.enviando ? '<div class="ch-msg ia"><div class="ch-bolha ch-pensando" aria-label="Pensando"><span></span><span></span><span></span><em id="ch-passo">' + esc(c.passo || '') + '</em></div></div>' : '');
    }
    const le = e.apps.some(a => (a.anexos || []).length || (a.guarda || []).length), f = c.fala, ouvindo = f === 'ouvindo' || f === 'abrindo';
    const mudo = semQuemResponda(e), lugar = f === 'ouvindo' ? 'Ouvindo…' : f === 'abrindo' ? 'Abrindo o microfone…' : f === 'entendendo' ? 'Entendendo…' : mudo ? 'Ligue um app para perguntar' : 'Sua pergunta';
    // 1.1.0: um botão só para o anexo (Tirar foto, Escolher fotos, Escolher arquivo), e o ✨ das perguntas prontas
    const esquerda = ouvindo ? `<button class="ch-bt" data-a="ch-falar-x" aria-label="Cancelar" title="Cancelar">${ic('x')}<span class="ch-bt-n">Cancelar</span></button>`
      : le ? `<button class="ch-bt${c.menu ? ' on' : ''}" data-a="ch-menu" aria-label="Anexar" title="Anexar" aria-expanded="${c.menu ? 'true' : 'false'}"${f ? ' disabled' : ''}>${ic('clip')}<span class="ch-bt-n">Anexar</span></button>` : '';
    const rap = !ouvindo && M && M.length && e.apps.length && !c.anexos.length;  // 1.100.0: com um anexo, o Falar no lugar do ✨
    const aberto = rap && (c.rapidas || c.editando);
    const menu = le && c.menu && !ouvindo ? `<div class="ch-menu" role="menu">
        <button class="ch-op" role="menuitem" data-a="ch-camera">${ic('camera', 'ic-s')}Tirar foto</button>
        <button class="ch-op" role="menuitem" data-a="ch-galeria">${ic('image', 'ic-s')}Escolher fotos</button>
        <button class="ch-op" role="menuitem" data-a="ch-anexar">${ic('arquivo', 'ic-s')}Escolher arquivo</button></div>` : '';
    const temMsgs = !!(M && M.length) || c.enviando, aviso = (S.cheia ? '' : linhaGoogle(e) + linhasModelos(e)) + avisoDados(e);
    return `<header class="cab"><div class="cab-l">${eyebrowApp()}<h1>${tituloTela('Conversa')}</h1></div>
        <div class="cab-bts">${lateral() ? '' : `<button class="bt-icone aviso" data-a="conversas" data-novas-nome="Conversas" aria-label="${nomeNovas('Conversas')}" title="Conversas">${ic('conversas')}${novasB()}</button>
          ${M && M.length ? `<button class="bt-icone" data-a="ch-nova" aria-label="Nova conversa" title="Nova conversa">${ic('nova')}</button>` : ''}`}
          ${e.apps.length && rondasOn(e) && !lateral() ? `<button class="bt-icone${c.rondas || c.ronda ? ' on' : ''}${nAtras(e) ? ' aviso' : ''}" data-a="rondas" aria-label="${nAtras(e) ? `Roteiros: ${nAtras(e)} ${nAtras(e) === 1 ? 'ronda atrasada' : 'rondas atrasadas'}` : 'Roteiros'}" title="Roteiros" aria-expanded="${c.rondas ? 'true' : 'false'}">${ic('ronda')}${nAtrasB(nAtras(e))}</button>` : ''}
          ${botaoCheia(e)}${botaoAdicionar(e)}${lateral() || S.cheia ? '' : `<button class="bt-icone" data-a="mais" aria-label="Mais" title="Mais">${ic('mais')}</button>`}</div></header>
      ${temMsgs ? '' : pendentes(e) + aviso}
      <div class="ch-lista" id="ch-lista"${temMsgs ? ' data-rolagem="fim"' : ''}>${corpo}${temMsgs ? aviso + pendentes(e) : ''}</div>
      ${semIA ? `<div class="ch-pe"><div class="ch-vazio ch-sem-ia" id="ch-sem-ia"><p>${ic('sparkles', 'ic-s')}A IA do CorrerIA está desligada.</p><button class="btn out" data-a="ir-ia">${ic('gear', 'ic-s')}Ligar a IA</button></div></div>` : `<div class="ch-pe" data-rolagem-pe>
        ${faixaRonda()}
        ${aberto ? `<div class="ch-rapidas">${blocoPerguntas(e)}</div>` : ''}${menu}
        ${c.anexos.length ? `<div class="ch-prevs">${c.anexos.map((x, i) => `<div class="ch-prev">${/^data:image\//.test(x.b64 || '') ? `<img src="${x.b64}" alt="" width="40" height="40" decoding="async">` : ic('clip', 'ic-s')}<span>${esc(x.nome)}</span><button data-a="ch-anexo-rm" data-i="${i}" aria-label="Tirar ${esc(x.nome)}">${ic('x', 'ic-s')}</button></div>`).join('')}${c.anexos.length < MAX_ANEXOS && !f ? `<button class="ch-mais" data-a="ch-mais">${ic('plus', 'ic-s')}<span>Adicionar mais</span></button>` : ''}</div>` : ''}
        <div class="ch-barra${ouvindo ? ' ouvindo' : ''}">${esquerda}
          <textarea id="ch-txt" class="inp" rows="1" data-size="off" aria-label="Sua pergunta" placeholder="${lugar}" enterkeyhint="${matchMedia('(hover: none) and (pointer: coarse)').matches ? 'enter' : 'send'}"${f || mudo ? ' disabled' : ''}>${esc(c.texto)}</textarea>
          ${rap ? `<button class="ch-bt ch-qbt${aberto ? ' on' : ''}" data-a="ch-rapidas" aria-label="Perguntas prontas" title="Perguntas prontas" aria-expanded="${aberto ? 'true' : 'false'}">${ic('sparkles')}<span class="ch-bt-n">Perguntas prontas</span></button>` : ''}
          ${botaoFalar2(e)}${botaoPri(e)}</div>
      </div>`}`;
  }
  /* ---------- Tela cheia (1.2.0): numa tela grande (1100 px ou mais, como nos outros apps), o painel da CronologIA (o A
     seguir, as Tarefas do dia, o placar, a folha do MemorIA) toma a tela e a Conversa fica à direita, sempre à mão, para
     pedir qualquer coisa aos apps. O painel é a própria CronologIA (?painel=1), num quadro que não é redesenhado com a
     conversa. Sai pelo mesmo botão, pelo Esc, pelo Voltar do celular ou quando a tela fica estreita. */
  const LARGA = window.matchMedia ? matchMedia('(min-width: 1100px)') : null;
  const podeCheia = e => !!(e && e.painel && e.cheia && LARGA && LARGA.matches);
  function botaoCheia(e) {
    if (!podeCheia(e)) return '';
    // 1.69.1 (o dono: "no modo tela grande, o maximizar ali pode colocar o label, tela cheia"): o nome ao lado do ícone (o
    // botão só aparece com 1100 px ou mais), como o Conversar e o Falar dos outros apps no computador
    if (!S.cheia) return `<button class="bt-icone bt-nome" data-a="cheia" aria-label="Tela cheia" title="Tela cheia">${ic('maximize')}<span>Tela cheia</span></button>`;
    // 1.3.0: Fixar (a Conversa não recolhe mais) e Recolher (só solta)
    const f = fixa(), tf = f ? 'Soltar a Conversa' : 'Fixar a Conversa aberta';
    // 1.120.0: o YouTube no alto da Conversa, enquanto a CronologIA não tem o botão dele no alto do painel
    return (ytPode(e) && !YT.botaoPainel ? `<button class="bt-icone${YT.aberto ? ' on' : ''}" data-a="yt-abrir" aria-pressed="${YT.aberto}" aria-label="YouTube" title="YouTube">${ic('youtube')}</button>` : '')
      + `<button class="bt-icone${f ? ' on' : ''}" data-a="conversa-fixar" aria-pressed="${f}" aria-label="${tf}" title="${tf}">${ic('pin')}</button>`
      + (f ? '' : `<button class="bt-icone" data-a="conversa-recolher" aria-label="Recolher a Conversa" title="Recolher a Conversa">${ic('recolher')}</button>`)
      + (cabPainel() ? '' : `<button class="bt-icone on" data-a="cheia" aria-label="Sair da tela cheia" title="Sair da tela cheia">${ic('minimize')}</button>`);
  }
  /* ---------- 1.86.0 (o dono, com o print do Tela cheia: "do lado do tela cheia quero um adicionar (ele deve abrir um popup
     para mostrar todos os apps ativos, o app que estiver ativo ele mostra habilitado, eu passo com o mouse nesse popup e abre do
     lado o que pode inserir desse app… mas não queria escrever as telas do zero no correria para inserir, ele deveria abrir a
     tela do próprio app"; à proposta: "pode criar"): o Adicionar pelo CorrerIA. O botão laranja do alto (`botaoAdicionar`, ao
     lado do Tela cheia) abre o menu (`#nv-menu`, fora do `#app`) com os 7 apps da família (o `adicionar` do /api/estado): os
     ligados com o que criar, habilitados; os outros, apagados. Passar o mouse, o foco ou um toque num app mostra ao lado (no
     celular, embaixo) o que dá para criar nele; o clique abre a janela do próprio app (`#nv-janela`: o
     `<tela>/?novo=<tipo>&janela=1` num quadro) ou, sem a `tela`, leva ao app (`/app/<slug>/novo/<tipo>`, como o `abrir-app`). A
     janela avisa por postMessage (só do quadro e da mesma origem): `pronto` tira o «Abrindo…», `salvo` fecha com o «Salvo no
     <App>», `fechou` fecha. O Voltar, o Esc e o toque fora mandam {novo: 'fechar'} e esperam o `fechou` ou o `salvo` (o app
     pode perguntar «Salvar as mudanças?»); um app que não disse `pronto` (não abriu, de antes) fecha em 3 s. */
  const adApps = e => (e && e.adicionar) || [];
  const temAdicionar = e => adApps(e).some(a => a.ligado) || adCorrerIA(e).length > 0;
  // 1.138.0 (o dono: "faltou no adicionar no correria o proprio correria, faltou adicionar quadro e adicionar ronda"): o
  // próprio CorrerIA no menu, com o Quadro (enquanto cabe mais um) e a Ronda (com as Rondas ligadas); fora da Tela cheia e,
  // como o resto do Adicionar, com algum app ligado
  function adCorrerIA(e) {
    if (!e || S.cheia || !(e.apps || []).length) return [];
    const Q = e.quadro, out = [];
    if (Q && Q.disponivel && (Q.listas || []).length < Q.max_listas) out.push({ a: 'qd-nova', nome: 'Quadro', ic: 'gauge' });
    if (rondasOn(e)) out.push({ a: 'rd-editar', nome: 'Ronda', ic: 'ronda' });
    return out;
  }
  const adPode = a => !!(a.ligado && a.novos.length && (a.tela || a.painel));
  const adPorque = a => (!a.ligado ? 'Integração desligada' : !a.novos.length ? 'Atualize o app' : 'Abra pelo Home Assistant');
  /* 1.109.0 (o dono: "o adicionar deve ser o principal, então se eu estar em rondas, o botão novo ronda deve sumir e o
     adicionar deve abrir para criar nova ronda"; "mesma coisa o botão novo quadro, deve sumir lá de baixo e o adicionar deve
     abrir ela"; o PADROES.md, «O Adicionar sabe onde está»): nas Rondas, o Adicionar é a Nova ronda; nos Quadros, o Novo
     quadro (enquanto cabe mais um); nas outras telas, o menu dos apps. O `data-aqui` leva a ação (o clique e o F2). */
  function addAqui(e) {
    if (S.tela === 'rondas') return { a: 'rd-editar', nome: 'Nova ronda' };
    // 1.142.0 (o dono, com o print das Conversas: «Tirar o botão nova conversa»): o + do alto faz a Nova conversa
    if (S.tela === 'conversas') return { a: 'ch-nova', nome: 'Nova conversa' };
    const Q = e && e.quadro;
    if (S.tela === 'quadros' && Q && Q.disponivel && Q.listas.length < Q.max_listas) return { a: 'qd-nova', nome: 'Novo quadro' };
    return null;
  }
  // o Adicionar da tela à vista (fora da Tela cheia com o alto do painel): a Nova <coisa> do fim só com a lista vazia
  const comAddAqui = e => !cabPainel() && !!addAqui(e);
  function botaoAdicionar(e) {
    // 1.89.1 (o dono: "no conversa do modo full screen… mostra o + para adicionar de outros apps, o que não faz sentido"): na
    // Tela cheia com o alto do painel (cabPainel), o Adicionar é o dele (1.87.0), não o da Conversa
    if (cabPainel()) return '';
    const aq = addAqui(e);
    if (!aq && !temAdicionar(e)) return '';
    const nome = lateral();  // no computador, o + e o nome; no celular, só o +
    const faz = aq ? `data-aqui="${aq.a}" data-v="" aria-label="Adicionar: ${aq.nome.toLowerCase()}" title="${aq.nome}"`
      : `aria-haspopup="true" aria-expanded="${S.add ? 'true' : 'false'}" aria-label="Adicionar" title="Adicionar"`;
    return `<button class="bt-icone bt-add${nome ? ' bt-nome' : ''}" data-a="adicionar" ${faz}>${ic('plus')}${nome ? '<span>Adicionar</span>' : ''}</button>`;
  }
  function menuAdicionar(e) {
    const L = adApps(e);
    const linha = a => {
      const cara = `<span class="nv-ic">${ic(icApp(a.app))}</span>`;
      if (!adPode(a)) return `<button class="nv-app" data-a="nv-app" data-v="${esc(a.app)}" disabled>${cara}<span class="nv-t"><b>${marcaNome(a.nome)}</b><small>${adPorque(a)}</small></span></button>`;
      return `<button class="nv-app" data-a="nv-app" data-v="${esc(a.app)}" aria-expanded="false" aria-controls="nv-sub-${esc(a.app)}">${cara}<span class="nv-t"><b>${marcaNome(a.nome)}</b></span>${ic('chev', 'ic-s nv-seta')}</button>
        <div class="nv-sub" id="nv-sub-${esc(a.app)}" role="group" aria-label="Adicionar no ${esc(a.nome)}" hidden>${a.novos.map(n => `<button class="nv-op" data-a="ad-novo" data-v="${esc(a.app)}:${esc(n.tipo)}">${ic(IC[n.ic] ? n.ic : icApp(a.app), 'ic-s')}<span>${esc(n.nome)}</span></button>`).join('')}</div>`;
    };
    const cor = adCorrerIA(e), proprio = cor.length ? `<button class="nv-app" data-a="nv-app" data-v="correria" aria-expanded="false" aria-controls="nv-sub-correria"><span class="nv-ic">${ic(icApp('correria'))}</span><span class="nv-t"><b>${marcaNome('CorrerIA')}</b></span>${ic('chev', 'ic-s nv-seta')}</button>
        <div class="nv-sub" id="nv-sub-correria" role="group" aria-label="Adicionar no CorrerIA" hidden>${cor.map(n => `<button class="nv-op" data-a="nv-correria" data-v="${n.a}">${ic(n.ic, 'ic-s')}<span>${n.nome}</span></button>`).join('')}</div>` : '';
    return `<div class="nv-caixa" role="dialog" aria-label="Adicionar"><div class="nv-lista" role="group" aria-label="Apps">${proprio}${L.filter(adPode).map(linha).join('')}${L.filter(a => !adPode(a)).map(linha).join('')}</div></div>`;
  }
  function pintarAdd() {
    let el = document.getElementById('nv-menu');
    // 1.87.0: aberto pelo Adicionar do painel da Tela cheia (S.add.de, o lugar do botão de lá na tela), o menu vai embaixo dele
    const de = S.add && S.add.de && S.cheia && cabPainel() ? S.add.de : null;
    const b = S.add && !de && $('#app [data-a="adicionar"]');
    if (!b && !de) { S.add = null; if (el) el.remove(); return; }  // fechado (ou o botão saiu da tela: a Conversa recolheu)
    if (!el) { el = document.createElement('div'); el.id = 'nv-menu'; el.className = 'nv-fundo'; document.body.appendChild(el); }
    const html = menuAdicionar(S.e);
    if (el.desenho !== html) { const f = focoDe(el); el.innerHTML = html; el.desenho = html; if (f) voltarFoco(el, f); }
    const r = de ? { bottom: de.top + de.height, right: de.left + de.width } : b.getBoundingClientRect(), c = el.querySelector('.nv-caixa');
    c.style.top = `${Math.round(r.bottom + 8)}px`;
    c.style.right = `${Math.max(8, Math.round(innerWidth - r.right))}px`;
    mostrarSub();
  }
  // o app escolhido (o mouse, o foco ou o toque): o que dá para criar nele aparece ao lado (no celular, embaixo dele)
  function mostrarSub() {
    const el = document.getElementById('nv-menu');
    if (!el || !S.add) return;
    el.querySelectorAll('.nv-app[aria-controls]').forEach(b => {
      const on = b.dataset.v === S.add.app, sub = document.getElementById(b.getAttribute('aria-controls'));
      b.classList.toggle('on', on);
      b.setAttribute('aria-expanded', on ? 'true' : 'false');
      sub.hidden = !on;
      if (on && getComputedStyle(sub).position === 'absolute') {  // ao lado: na altura do app, sem passar do fim da tela
        const topo = el.querySelector('.nv-caixa').getBoundingClientRect().top;
        sub.style.top = `${Math.max(0, Math.min(b.offsetTop, innerHeight - topo - sub.offsetHeight - 12))}px`;
      }
    });
  }
  /* 1.87.0 (o dono, com o print do Tela cheia e do Adicionar: "o adicionar ficou lindo, deixa esse botão na tela cheia
     também"): na Tela cheia o alto é do painel da CronologIA; o Adicionar de lá manda {painel: "adicionar", x, y, w, h} (o
     lugar do botão no quadro) e o menu de sempre abre embaixo dele. Outro toque fecha. */
  function adicionarDoPainel(d, q) {
    if (S.add) { fecharMenu(); return; }
    if (!temAdicionar(S.e)) return;
    const f = q.getBoundingClientRect(), n = v => (Number.isFinite(+v) ? +v : 0);
    S.add = { app: null, de: { left: f.left + n(d.x), top: f.top + n(d.y), width: n(d.w), height: n(d.h) } };
    mudouMenu();
    // o toque foi dentro do quadro: o foco vem para o menu daqui (o Esc e as setas são deste documento)
    const c = document.querySelector('#nv-menu .nv-caixa');
    if (c) { c.tabIndex = -1; c.focus({ preventScroll: true }); }
  }
  function escolherApp(id) {
    if (!S.add || S.add.app === id) return;
    S.add.app = id;
    mostrarSub();
  }
  /* 1.89.2 (o dono: "pq ao clicar no adicionar do correria o scroll da conversa é alterado?"): o menu abre e fecha sem
     desenhar a tela de novo; o render da Conversa rola a lista até a última mensagem, e quem tinha subido para ler perdia o
     lugar. Muda só o aria-expanded do botão, a entrada do histórico e o menu. */
  function mudouMenu() {
    const b = $('#app [data-a="adicionar"]');
    if (b) b.setAttribute('aria-expanded', S.add ? 'true' : 'false');
    acertarHistorico();
    pintarAdd();
  }
  function fecharMenu(foco) {
    S.add = null;
    mudouMenu();
    const b = foco && $('#app [data-a="adicionar"]');
    if (b) b.focus();
  }
  // dentro do Home Assistant, o outro app abre sem recarregar (pushState e location-changed na página em volta, 1.22.0)
  function irNoHA(href) {
    try {
      const p = window.parent;
      if (p !== window && p.document) {
        p.history.pushState(null, '', href);
        p.dispatchEvent(new p.CustomEvent('location-changed', { detail: { replace: false } }));
        return true;
      }
    } catch (e) { /* outra origem em volta */ }
    return false;
  }
  function adNovo(v, solo) {
    const [app, tipo] = String(v).split(':'), a = adApps(S.e).find(x => x.app === app), n = a && a.novos.find(x => x.tipo === tipo);
    if (!n || !adPode(a)) return;
    if (a.tela) {
      // 1.97.3: volta, o menu de onde a janela saiu (o app aberto nele e, na Tela cheia, o lugar do botão do painel); 1.105.0:
      // aberta pelo Adicionar de uma linha do Hoje nos apps (solo), fecha sem abrir o menu
      const volta = solo ? null : { app: a.app, de: S.add && S.add.de };
      S.add = null;
      S.novo = { app: a.app, nome: a.nome, tipo, rotulo: n.nome, src: `${a.tela}/?novo=${encodeURIComponent(tipo)}&janela=1`, pronto: false, volta };
      pintarNovo();
      render();
      return;
    }
    // sem a tela (o app ainda não foi aberto desde que instalou): o próprio app, já com a janela do cadastro aberta. 1.155.0
    // (o dono: "Voltar aqui não deve sair da aplicação e sim voltar no app"): a entrada do menu fica, sem a marca dele (um
    // history.back() levaria a página em volta de volta para cá), e o app vai no mesmo toque; antes, ia depois do Voltar, sem
    // um toque, e o Chrome pulava essa entrada: o Voltar do outro app saía do CorrerIA
    const href = `${a.painel}/novo/${encodeURIComponent(tipo)}`;
    S.add = null;
    if (history.state && history.state.painel) {
      const { painel, ...resto } = history.state;
      history.replaceState(resto, '');
    }
    render();
    if (!irNoHA(href)) location.href = href;
  }
  // 1.112.1 (o dono, com a janela de uma tarefa: "pq esse espaço gigante aqui?"): a altura do que a janela do app tem dentro
  // (a .sheet dos apps em Lit, que ocupa a página toda): rolando, a altura toda; senão, até o fim do último filho. 0 quando
  // não dá para medir (outra página, outro desenho): o quadro fica como o CSS diz
  function alturaDentro(q) {
    let doc = null;
    try { doc = q.contentDocument; } catch (e) { /* outra origem */ }
    if (!doc || !doc.body) return 0;
    const host = [...doc.body.children].find(x => x.shadowRoot);
    const folhas = [...(host ? host.shadowRoot : doc).querySelectorAll('.sheet, .janela-vazia')].filter(x => x.getClientRects().length);
    const s = folhas[folhas.length - 1];
    if (!s) return 0;
    if (s.scrollHeight > s.clientHeight + 1) return s.scrollHeight;
    const r = s.getBoundingClientRect(), cs = getComputedStyle(s);
    let fundo = r.top;
    for (const k of s.children) { const b = k.getBoundingClientRect(); if (b.height) fundo = Math.max(fundo, b.bottom); }
    return Math.ceil(fundo - r.top + (parseFloat(cs.paddingBottom) || 0) + (parseFloat(cs.borderBottomWidth) || 0));
  }
  // no computador, o quadro na altura do que há dentro, a cada 250 ms depois do pronto (um campo que abre lá muda a altura
  // daqui); no celular, a tela toda
  function medirNovo() {
    const el = document.getElementById('nv-janela'), q = el && el.querySelector('iframe'), box = el && el.querySelector('.nv-quadro');
    if (!q || !box) return;
    const h = matchMedia('(min-width: 1000px)').matches ? alturaDentro(q) : 0;
    box.style.height = h > 0 ? `${h}px` : '';
  }
  /* 1.170.1 (achado com um app fechado): a janela do Adicionar ficava em «Abrindo…» para sempre, e a Tela cheia abria toda em
     branco, sem texto nem botão, e continuava assim depois de o CronologIA voltar. Por um app fechado responde o Home Assistant, com
     uma página de erro que chega no quadro como se fosse a dele; quem abriu de verdade diz «pronto». Sem o «pronto», pergunta-se */
  async function responde(url) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), 10000);
    // só a resposta interessa: o resto da página (mais de 1 MB no EconomIA) não vem
    try { return (await fetch(url, { cache: 'no-store', signal: c.signal })).ok; } catch (e) { return false; } finally { clearTimeout(t); c.abort(); }
  }
  const naoRespondeu = N => `O ${N.nome} não respondeu agora. Espere um pouco e tente de novo.`;
  // o app que não responde fecha a janela, com o aviso (e a volta ao menu); o que responde tem 30 s, depois de carregar, para abrir
  function vigiarNovo(N, q) {
    let carregou = 0;
    q.addEventListener('load', () => { carregou = carregou || Date.now(); ouvirEmBranco(q); });
    const olhar = async () => {
      if (S.novo !== N || N.pronto) return;
      const ok = await responde(N.src);
      if (S.novo !== N || N.pronto) return;
      if (ok && !(carregou && Date.now() - carregou > 30000)) { setTimeout(olhar, 5000); return; }
      fecharNovo();
      toast(naoRespondeu(N));
    };
    setTimeout(olhar, 3000);
  }
  function pintarNovo() {
    const N = S.novo;
    let el = document.getElementById('nv-janela');
    document.body.classList.toggle('com-novo', !!N);
    if (!N) { if (el) el.remove(); return; }
    if (!el || el.dataset.src !== N.src) {
      if (el) el.remove();
      el = document.createElement('div');
      el.id = 'nv-janela'; el.className = 'nv-jn'; el.dataset.src = N.src;
      el.innerHTML = `<div class="nv-quadro" role="dialog" aria-modal="true" tabindex="-1" aria-label="${esc(N.rotulo)} · ${esc(N.nome)}">
        <p class="nv-abrindo">${ic(icApp(N.app))}Abrindo…</p><iframe src="${esc(N.src)}" title="${esc(N.rotulo)} no ${esc(N.nome)}"></iframe></div>`;
      document.body.appendChild(el);
      if (teclado()) el.querySelector('.nv-quadro').focus({ preventScroll: true });
      vigiarNovo(N, el.querySelector('iframe'));
    }
    el.classList.toggle('pronto', !!N.pronto);
  }
  /* 1.97.3 (o dono, com o print do menu do Adicionar: "quando eu clico ali em folha por exemplo e eu abro a tela e fecho pelo
     voltar ele não volta para esse menu, ele fecha e volta pra tela principal"): fechada sem salvar (o Voltar, o X, o
     Cancelar, o toque fora), a janela do app volta para o menu de onde saiu, com o mesmo app aberto, como toda janela aberta
     de dentro de outra (o PADROES.md); salva (ou o app sem esse cadastro), fecha tudo. A entrada do menu no histórico ficou
     embaixo da janela, então o Voltar seguinte fecha o menu. */
  function fecharNovo(fim) {
    const N = S.novo;
    if (!N) return;
    clearTimeout(N.espera);
    clearInterval(N.mede);
    S.novo = null;
    pintarNovo();
    if (!fim && N.volta && temAdicionar(S.e)) S.add = { app: N.volta.app, de: N.volta.de };
    render();
    if (!teclado()) return;
    const b = S.add ? $(`#nv-menu .nv-app[data-v="${N.volta.app}"]`) : $('#app [data-a="adicionar"]');
    if (b) b.focus();
  }
  /* 1.170.2: o app caiu com a janela aberta, e ela ficou em branco por cima de tudo: não sobra botão nem campo à vista na página
     de lá (a janela viva tem sempre o X), ou o que está no quadro já nem é uma página daqui */
  function novoEmBranco(q) {
    let d = null;
    try { d = q.contentDocument; } catch (e) { /* outra origem */ }
    if (!d || !d.body) return true;
    const vive = r => [...r.querySelectorAll('*')].some(x => (x.shadowRoot && vive(x.shadowRoot))
      || (x.matches('button, input, textarea, select, a[href]') && x.getClientRects().length > 0 && getComputedStyle(x).visibility !== 'hidden'));
    return !vive(d);
  }
  // o Voltar, o Esc e o toque fora: a janela do app decide (pode perguntar se salva); quem não disse pronto fecha em 3 s, e a que
  // ficou em branco, em 4 s, com o aviso (o app que ainda grava manda em 3 s que não salvou)
  function pedirFecharNovo() {
    const N = S.novo, q = $('#nv-janela iframe');
    if (!N) return;
    try { q.contentWindow.postMessage({ novo: 'fechar' }, location.origin); } catch (e) { /* o quadro ainda não abriu */ }
    if (N.espera) return;
    N.espera = setTimeout(() => {
      N.espera = null;
      if (S.novo !== N || (N.pronto && !novoEmBranco(q))) return;
      fecharNovo();
      if (N.pronto) toast(naoRespondeu(N));
    }, N.pronto ? 4000 : 3000);
  }
  // 1.170.2: com o foco no quadro em branco, o Esc e o toque (no celular, ele é a tela toda) vão para lá, onde ninguém ouve
  const noEmBranco = ev => {
    const N = S.novo, q = $('#nv-janela iframe');
    if (N && N.pronto && q && (ev.type === 'click' || ev.key === 'Escape') && novoEmBranco(q)) pedirFecharNovo();
  };
  function ouvirEmBranco(q) {
    try { ['click', 'keydown'].forEach(t => q.contentWindow.addEventListener(t, noEmBranco, true)); } catch (e) { /* outra origem */ }
  }
  window.addEventListener('message', ev => {
    const N = S.novo, q = $('#nv-janela iframe'), d = ev.data;
    if (!N || !q || ev.source !== q.contentWindow || ev.origin !== location.origin || !d || typeof d !== 'object') return;
    if (d.novo === 'pronto') {
      N.pronto = true;
      clearTimeout(N.espera); N.espera = null;
      pintarNovo();
      medirNovo();
      clearInterval(N.mede);
      N.mede = setInterval(medirNovo, 250);
      // 1.170.1: o foco que o app já pôs num campo dele fica: o focus() no quadro tirava, e o Esc não chegava à janela de lá
      if (teclado() && document.activeElement !== q) q.focus();
    } else if (d.novo === 'salvo') {
      fecharNovo(true);
      toast(`Salvo no ${N.nome}`);
      if (naAgora()) carregarAgora(true);  // 1.105.0: o Hoje nos apps já com o que acabou de entrar
    } else if (d.novo === 'adicionado') {
      // 1.119.0 (o dono: "Cadê os adicionar e abrir outra? Tem um monte de lugar faltando"): o Adicionar e abrir outro do
      // app gravou um e a janela dele ficou aberta, limpa, para o próximo: o aviso e o Hoje de novo, sem fechar o quadro
      toast(`Adicionado no ${N.nome}`);
      if (naAgora()) carregarAgora(true);
    } else if (d.novo === 'fechou') {
      fecharNovo(d.erro === 'tipo');
      if (d.erro === 'tipo') toast(`O ${N.nome} não tem esse cadastro. Atualize o app.`);
      else if (d.erro === 'salvar') toast(`O ${N.nome} não salvou. Tente de novo.`);  // 1.170.2: a janela de lá fechou antes de gravar, e não gravou
    }
  });
  document.addEventListener('pointerover', ev => {
    const b = ev.pointerType === 'mouse' && ev.target.closest && ev.target.closest('#nv-menu .nv-app[aria-controls]');
    if (b && S.add && S.add.app !== b.dataset.v) { escolherApp(b.dataset.v); S.add.peloMouse = true; }
  });
  // o app aberto antes do toque (o foco do toque já abre o app, e o clique do mesmo toque não pode fechar); 1.99.1: o que o
  // mouse acabou de abrir ao passar (numa janela estreita, o que criar embaixo do app) também não fecha no primeiro clique
  document.addEventListener('pointerdown', ev => {
    const b = ev.target.closest && ev.target.closest('#nv-menu .nv-app[aria-controls]');
    if (b && S.add) { S.add.antes = S.add.peloMouse ? null : S.add.app; S.add.peloMouse = false; }
  }, true);
  document.addEventListener('focusin', ev => {
    const b = ev.target.closest && ev.target.closest('#nv-menu .nv-app[aria-controls]');
    if (b) escolherApp(b.dataset.v);
  });
  window.addEventListener('resize', () => { if (S.add) pintarAdd(); });
  // antes do teclas.js (registrado depois, no fim): o Esc fecha a janela do app (ou o menu), e as setas para o lado passam
  // do app para o que criar nele e de volta (para cima e para baixo, o teclas.js anda em cada lista)
  /* 1.162.0 (o dono, com a lista de ideias: "Os 8 juntos / Pode fazer essa sessão inteira"): a tecla «/» leva ao Procurar da tela, como no ResolvIA; sem ele, ao das conversas (com o menu recolhido,
     ele abre). Não vale com uma janela aberta nem enquanto se escreve. */
  document.addEventListener('keydown', ev => {
    if (ev.key !== '/' || ev.ctrlKey || ev.metaKey || ev.altKey || ev.defaultPrevented || S.novo || S.add || S.cheia || (window.__selectSheet && window.__selectSheet.isOpen())) return;
    if ((ev.target.closest && ev.target.closest('input, textarea, select, [contenteditable]')) || [...document.querySelectorAll('[role=dialog]')].some(d => d.offsetWidth)) return;
    ev.preventDefault();
    const campo = () => [...document.querySelectorAll('#app input[type=search]'), ...document.querySelectorAll('#lado input[type=search]')].find(i => i.offsetWidth);
    if (!campo() && CURTO && lateral()) dobrarLado();
    const c = campo(); if (c) { c.focus(); c.select(); }
  });
  window.addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && (S.novo || S.add)) {
      ev.preventDefault(); ev.stopImmediatePropagation();
      if (S.novo) pedirFecharNovo(); else fecharMenu(true);
      return;
    }
    if (!S.add || (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight')) return;
    const a = document.activeElement, sub = a && a.closest && a.closest('.nv-sub');
    const alvo = sub ? document.querySelector(`#nv-menu [aria-controls="${sub.id}"]`)
      : a && a.matches && a.matches('.nv-app[aria-controls]') ? document.querySelector(`#${a.getAttribute('aria-controls')} .nv-op`) : null;
    if (!alvo) return;
    ev.preventDefault(); ev.stopImmediatePropagation();
    document.documentElement.setAttribute('data-foco', 'teclado');
    alvo.focus();
  }, true);
  /* 1.4.0: com a CronologIA 1.97.0 ou mais nova (painel_cabecalho), os botões da Conversa e do Sair ficam no alto do
     painel, sem a faixa daqui: o painel fica com a tela toda e a Conversa aberta toma o lugar da folha (o painel diz onde,
     {painel: 'lugar', x, y, w, h}); ele avisa o toque nos botões ({painel: 'conversa' | 'sair'}) e aqui se conta se a
     Conversa está aberta ou tem resposta nova ({conversa: {aberta, novidade, novas: quantas}}). Só as mensagens do quadro, da
     mesma origem. */
  const cabPainel = () => !!(S.cheia && S.e && S.e.painel_cabecalho);
  let esperaLugar = null;
  function contarAoPainel() {
    const q = $('#painel');
    if (!cabPainel() || !q || !q.contentWindow) return;
    // 1.51.0: pedir, a linha de pedido rápido no alto do painel (só com a IA ligada); 1.85.0: recolher_ms, o Recolher daqui, que
    // as Anotações do painel usam (a CronologIA 1.150.0)
    // 1.87.0: adicionar, o Adicionar no alto do painel (algum app da família ligado aqui; a CronologIA 1.152.0 desenha)
    // 1.114.0: fixa, a Conversa fixada (o alfinete): as Anotações do painel abrem embaixo dela, sem fechá-la (a CronologIA 1.184.0)
    // 1.120.0: youtube (o YouTube ligado aqui) e youtube_aberto. A CronologIA que desenha o botão do YouTube diz no pronto
    // (youtube: true) e abre o lugar com qualquer um dos dois; para a de antes, o YouTube aberto conta como a Conversa aberta e
    // fixada (o lugar abre e as Anotações abrem embaixo dele, sem mandar fechar)
    const ytA = !!(S.cheia && YT.aberto), comoConversa = ytA && !YT.botaoPainel;
    try { q.contentWindow.postMessage({ conversa: { aberta: !!S.aberta || comoConversa, novidade: quantasNovas() > 0, novas: quantasNovas(), pedir: !!(S.e && S.e.ia_on !== false && S.e.apps.length), recolher_ms: recolheNoPainel(), adicionar: temAdicionar(S.e), fixa: fixa() || comoConversa, youtube: ytPode(S.e), youtube_aberto: ytA } }, location.origin); } catch (err) { /* fechou */ }
  }
  /* 1.51.0 (o dono: "no modo Full screen, algum lugar para eu falar com o chat, tipo uma linha no topo, para que ações rápidas
     possam ser feitas sem ter que abrir o chat, exemplo: ligar as luzes da sala"): o painel manda {painel: "pedir", texto};
     vai para a Conversa de sempre, sem abrir, e a resposta volta ao painel ({pedido: {enviando, resposta, confirmar, erro}}),
     com o Sim e o Não quando a IA espera a confirmação. */
  function contarPedido(p) {
    const q = $('#painel');
    if (!q || !q.contentWindow) return;
    try { q.contentWindow.postMessage({ pedido: p }, location.origin); } catch (err) { /* fechou */ }
  }
  function chaveNfceValida(ch) {
    if (!/^\d{44}$/.test(ch)) return false;
    const uf = Number(ch.slice(0, 2)), mes = Number(ch.slice(4, 6)), mod = ch.slice(20, 22);
    if (uf < 11 || uf > 53 || mes < 1 || mes > 12 || (mod !== '55' && mod !== '65')) return false;
    let soma = 0, peso = 2;
    for (let i = 42; i >= 0; i--) {
      soma += Number(ch[i]) * peso;
      peso = peso === 9 ? 2 : peso + 1;
    }
    const resto = soma % 11;
    return (resto < 2 ? 0 : 11 - resto) === Number(ch[43]);
  }
  function ehCupomNfce(texto) {
    const t = String(texto || '').trim();
    if (!t || /\n/.test(t)) return false;
    if (/^https?:\/\/\S+$/i.test(t)) {
      const m = t.match(/\d{44}/);
      if (m && chaveNfceValida(m[0])) return true;
      return /(?:sefaz|sef\.|fazenda|nfe|nfce|sat\.)/i.test(t) && /[?&](?:p|chNFe|chave)=/i.test(t);
    }
    return /^[\d\s.\-/]+$/.test(t) && chaveNfceValida(t.replace(/\D/g, ''));
  }
  function abrirCupomNfce(texto, daConversa) {
    const a = adApps(S.e).find(x => x.app === 'inventario'), n = a && a.novos.find(x => x.tipo === 'cupom');
    if (a && n && adPode(a)) {
      contarPedido(null);
      if (a.tela) {
        S.add = null;
        S.novo = { app: a.app, nome: a.nome, tipo: 'cupom', rotulo: n.nome, src: `${a.tela}/?novo=cupom&janela=1&nfce=${encodeURIComponent(texto)}`, pronto: false, volta: null };
        pintarNovo();
        render();
        return true;
      }
      const href = `${a.painel}/novo/cupom`;
      if (!irNoHA(href)) location.href = href;
      return true;
    }
    if (daConversa) toast('Ligue o InventarIA para lançar notas fiscais.');
    else contarPedido({ enviando: false, texto, erro: 'Ligue o InventarIA para lançar notas fiscais.' });
    return true;
  }
  async function pedirDoPainel(texto) {
    const c = S.ch;
    texto = String(texto || '').trim().slice(0, 2000);
    if (!texto || !S.cheia || !S.e) return;
    if (ehCupomNfce(texto)) { abrirCupomNfce(texto, false); return; }
    if (S.e.ia_on === false) return;
    if (c.enviando) { contarPedido({ enviando: false, erro: 'Espere a resposta chegar.' }); return; }
    c.enviando = true;
    c.msgs = (c.msgs || []).concat([{ papel: 'eu', texto }]);
    const troca = c.troca;
    contarPedido({ enviando: true, texto });
    render();
    let pedido;
    try {
      const r = await chMandar('conversa', { texto });
      if (c.troca === troca) {
        c.msgs = r.mensagens || [];
        c.conversa = r.conversa || null;
        if (r.ronda) c.ronda = r.ronda.ativa || null;
      }
      c.lista = undefined;
      const m = (r.mensagens || []).findLast(x => x.papel === 'ia') || {};
      if (m.nova) { const vista = m.nova; delete m.nova; contarNovas(r); lida(r.conversa, [vista]); }  // 1.158.0: a resposta aparece no painel: já está lida
      pedido = { enviando: false, texto, resposta: String(m.texto || ''), confirmar: !!m.confirmar && c.troca === troca };
    } catch (err) {
      if (c.troca === troca) c.msgs = c.msgs.slice(0, -1);
      pedido = { enviando: false, texto, erro: err.message };
    }
    c.enviando = false;
    render();
    contarPedido(pedido);
    ytPedido();  // 1.120.0: «toca no YouTube…» abre na hora
  }
  function aplicarLugar(l) {
    const st = document.body.style, q = $('#painel'), r = q ? q.getBoundingClientRect() : { left: 0, top: 0 };
    if (l && l.w > 0 && l.h > 0) {
      st.setProperty('--lx', Math.round(r.left + l.x) + 'px'); st.setProperty('--ly', Math.round(r.top + l.y) + 'px');
      st.setProperty('--lw', Math.round(l.w) + 'px'); st.setProperty('--lh', Math.round(l.h) + 'px');
    } else ['--lx', '--ly', '--lw', '--lh'].forEach(k => st.removeProperty(k));
    if (l && l.w > 0) {
      clearTimeout(esperaLugar);
      document.body.classList.remove('espera-lugar');
    }
    ytMedir();
  }
  // 1.169.0: na Tela cheia, a lista da Conversa muda de altura sozinha (o lugar do painel chega depois, o YouTube divide o
  // quadro, a folha encolhe): quem estava no fim continua no fim, com a última linha à vista; quem subiu para ler, onde estava
  let olhoLista = null;
  function segurarFim(l) {
    let alto = l.clientHeight, noFim = true;
    l.scrollTop = l.scrollHeight;
    if (olhoLista) olhoLista.disconnect();
    l.addEventListener('scroll', () => { if (l.clientHeight === alto) noFim = l.scrollHeight - alto - l.scrollTop < 8; }, { passive: true });
    olhoLista = new ResizeObserver(() => { alto = l.clientHeight; if (noFim) l.scrollTop = l.scrollHeight; });
    olhoLista.observe(l);
  }
  // 1.120.0: com a Conversa e o YouTube abertos, o YouTube fica em cima (o vídeo inteiro na largura) e a Conversa embaixo
  function ytMedir() {
    const cs = getComputedStyle(document.body), lw = parseFloat(cs.getPropertyValue('--lw')) || 536, lh = parseFloat(cs.getPropertyValue('--lh')) || (innerHeight - 40);
    document.body.style.setProperty('--yh', Math.round(Math.min(lw * 9 / 16 + (ytNv() ? 128 : 66), lh * 0.62)) + 'px');
  }
  function esperarLugar() {  // abrindo: a Conversa aparece já no lugar da folha (ou, sem resposta, à direita)
    if (!cabPainel()) return;
    document.body.classList.add('espera-lugar');
    clearTimeout(esperaLugar);
    esperaLugar = setTimeout(() => document.body.classList.remove('espera-lugar'), 700);
  }
  function alternarConversa() {
    if (!S.cheia) return;
    if (S.aberta && S.tela) { abrirTela(''); armarRecolher(); return; }  // 1.135.0: aberta noutra tela, o Conversar mostra o chat
    if (S.aberta) recolher(); else abrirConversa();
  }
  window.addEventListener('message', ev => {
    const q = $('#painel'), d = ev.data;
    if (!S.cheia || !q || ev.source !== q.contentWindow || ev.origin !== location.origin || !d || typeof d !== 'object') return;
    if (d.painel === 'conversa') alternarConversa();
    else if (d.painel === 'youtube') ytAlternar();  // 1.120.0: o botão do YouTube no alto do painel
    else if (d.painel === 'sair') cheia(false);
    else if (d.painel === 'adicionar') adicionarDoPainel(d, q);  // 1.87.0
    else if (d.painel === 'pronto') {
      q.dataset.pronto = '1'; semPainel(false);  // 1.170.1
      if (d.blocos >= 2) { QD.blocos2 = true; QD.blocos9 = d.blocos >= 9; QD.placar = d.placar !== false; QD.tem = d.tem && typeof d.tem === 'object' ? d.tem : {}; }
      contarAoPainel(); mandarQuadro();
      if (YT.botaoPainel !== (d.youtube === true)) { YT.botaoPainel = d.youtube === true; render(); }  // 1.120.0: a CronologIA desenha o botão do YouTube
    } else if (d.painel === 'placar') { QD.placar = !!d.tem; mandarQuadro(); }
    else if (d.painel === 'fixos') { QD.tem = d.tem && typeof d.tem === 'object' ? d.tem : {}; mandarQuadro(); }  // 1.76.0
    // 1.82.1: as setas ‹ › de um bloco do painel (na 1.76.0 esta linha tinha ido parar dentro do comentário de cima)
    else if (d.painel === 'quadro') passarQuadro(d.bloco, d.passo);
    else if (d.painel === 'lugar') aplicarLugar(d);
    else if (d.painel === 'pedir') pedirDoPainel(d.texto);
    else if (d.painel === 'nfce' && d.texto) {
      const t = String(d.texto).trim();
      if (ehCupomNfce(t)) abrirCupomNfce(t, false);
    }
  });
  /* 1.150.0 (o dono: "no modo tela cheia, tem como ao bipar um nfce, independente de onde estiver o foco, ele entender o
     que foi bipado para abrir a tela da nfce"): captura global de leitor USB/Bluetooth na Tela cheia, mesmo sem campo focado */
  (() => {
    let buf = '', ult = 0, fimT = 0;
    const limpa = () => { buf = ''; ult = 0; clearTimeout(fimT); fimT = 0; };
    const dispara = () => {
      const t = buf.trim();
      limpa();
      if (S.cheia && !S.novo && S.e && ehCupomNfce(t)) abrirCupomNfce(t, false);
    };
    window.addEventListener('keydown', ev => {
      if (!S.cheia || S.novo || !S.e) { if (buf) limpa(); return; }
      const el = (ev.composedPath && ev.composedPath()[0]) || ev.target;
      if (el && el.closest && el.closest('input, textarea, select, [contenteditable]')) { if (buf) limpa(); return; }
      if (ev.key === 'Shift' || ev.key === 'AltGraph' || ev.key === 'CapsLock' || ev.key === 'Dead') return;
      if (ev.ctrlKey || ev.altKey || ev.metaKey) { if (buf) limpa(); return; }
      const agora = Date.now();
      if (buf && agora - ult > 180) limpa();
      if (ev.key === 'Enter' || ev.key === 'Tab') {
        if (buf.length >= 10 && ehCupomNfce(buf)) {
          ev.preventDefault();
          ev.stopPropagation();
          dispara();
          return;
        }
        limpa();
        return;
      }
      if (ev.key.length === 1) {
        buf += ev.key;
        ult = agora;
        if (buf.length > 500) { limpa(); return; }
        if (buf.length >= 8 && (/^https?:/i.test(buf) || /^\d{8,}$/.test(buf))) {
          if (ev.key === ' ' || ev.key === '/') ev.preventDefault();
        }
        clearTimeout(fimT);
        if (buf.length >= 44) fimT = setTimeout(dispara, 260);
      } else {
        limpa();
      }
    }, true);
  })();
  /* 1.3.0: na Tela cheia, a Conversa começa recolhida (uma faixa fina à direita, com o botão de abrir) e o painel fica com
     quase a tela toda; aberta, recolhe sozinha depois de 5 minutos sem uso, ou no Recolher. Fixada (o alfinete, guardado
     no aparelho), fica aberta e nunca recolhe. */
  // 1.5.0: 3 minutos de início; Configurações › Opções › Tela cheia muda (1, 3, 5, 10 ou, 1.159.0, o Outro: até 120)
  const recolheMs = () => tempoDe('recolher') * 60 * 1000;
  // o mesmo tempo vale para as Anotações da CronologIA, que aceita até uma hora (com mais, voltava aos 3 minutos dela)
  const recolheNoPainel = () => Math.min(recolheMs(), 60 * 60 * 1000);
  const fixa = () => guardada('correria-conversa-fixa') === '1';
  let timerRecolhe = null;
  function armarRecolher() {
    clearTimeout(timerRecolhe);
    if (!S.cheia || !S.aberta || fixa()) return;
    timerRecolhe = setTimeout(() => {
      if (!S.cheia || !S.aberta || fixa()) return;
      if (S.ch.enviando || S.ch.fala || CAM) return armarRecolher();  // no meio de algo: espera mais
      recolher();
    }, recolheMs());
  }
  function abrirConversa() {
    const tinhaLugar = !!(S.cheia && YT.aberto);  // 1.120.0: o YouTube já tem o lugar
    if (tinhaLugar && !ytFixo()) ytFechar();
    // 1.135.0 (o dono, com o print do Relatório de rondas: "no tela cheia quando clico em conversar ele aparece isso, deve
    // sempre aparecer o chat"): a tela que ficou aberta no painel (o Mais, o Relatório, as Configurações) sai pelo abrirTela,
    // que acerta o histórico
    if (S.tela) abrirTela('');
    S.aberta = true;
    if (!tinhaLugar) esperarLugar();
    document.body.classList.remove('recolhida');
    render();
    armarRecolher();
    setTimeout(() => { const t = $('#ch-txt'); if (t) t.focus(); }, 60);
  }
  function recolher() {
    clearTimeout(timerRecolhe);
    pararFala();
    S.aberta = false;
    S.ch.menu = false;
    document.body.classList.add('recolhida');
    render();
  }
  function trilho() {
    return `<div class="trilho">
      <button class="tr-bt pri" data-a="conversa-abrir" data-novas-nome="Abrir a Conversa" aria-label="${nomeNovas('Abrir a Conversa')}" title="Abrir a Conversa">${ic('chat')}${novasB()}</button>
      <span class="tr-nome" aria-hidden="true">Conversa</span><span class="tr-esp"></span>
      <button class="tr-bt" data-a="cheia" aria-label="Sair da tela cheia" title="Sair da tela cheia">${ic('minimize')}</button></div>`;
  }
  /* ---------- 1.120.0 (o dono: "Deixa as duas opções funcionais, o embutido e com o Chrome virtual"): o YouTube da Tela
     cheia, no lugar da Conversa (o que o painel da CronologIA diz: --lx, --ly, --lw, --lh), num #yt fora do #app (o player
     não recarrega a cada render). Embutido: o player normal do YouTube (www.youtube.com/embed: vale a conta do Google do
     navegador da TV, com o Premium e o histórico), pelo link colado, pela busca (a chave grátis de Integrações › YouTube) ou
     pelos Recentes; o vídeo que não deixa tocar fora do YouTube (erro 101 ou 150) mostra o Assistir no YouTube. Chrome
     virtual (1.122.0: dentro do CorrerIA, com a opção ligada, no amd64): o Chrome inteiro do neko, pela tela chrome/ daqui
     (o api/chrome/ligar liga; a tela pergunta o api/chrome até ficar pronto). Fixar (como a
     Conversa), Ampliar (a tela toda, com o Voltar discreto; o Esc e o Voltar do navegador também) e Fechar. Com a Conversa:
     abrir um fecha o outro, menos o fixado (os dois ficam, o YouTube em cima). A CronologIA que tem o botão no alto diz no
     pronto (youtube: true) e manda {painel: 'youtube'}; com a de antes, o botão fica no alto da Conversa, e a IA abre
     (youtube_tocar) pelo Pedir algo e pela voz. */
  const YT = { aberto: false, amplo: false, video: null, erro: 0, q: '', res: null, buscando: false, msg: '', dados: null,
    nv: null, visto: null, botaoPainel: false, saiba: '', agora: '', pos: null, pulos: 0, modo: guardada('correria-youtube-modo') === 'chrome' ? 'chrome' : 'embutido' };
  const ytFixo = () => guardada('correria-youtube-fixo') === '1';
  const ytPode = e => !!(e && e.youtube && e.youtube.ligado && e.painel_cabecalho);
  // o botão de tela toda do próprio player só funciona se o quadro do Home Assistant deixar (allow="fullscreen" em toda a
  // volta); sem isso, ele sai (fs=0) e o Ampliar daqui faz o papel
  const ytFs = () => !!document.fullscreenEnabled;
  const ytNv = () => !!(S.e && S.e.chrome && S.e.chrome.ligado);
  const ytChrome = () => YT.modo === 'chrome' && ytNv();
  const ytEhLink = t => /youtu\.?be|^[A-Za-z0-9_-]{11}$/i.test(String(t || '').trim());
  const espera = ms => new Promise(r => setTimeout(r, ms));
  function ytSrc(v) {
    const p = new URLSearchParams({ autoplay: '1', playsinline: '1', rel: '0', enablejsapi: '1', origin: location.origin, fs: ytFs() ? '1' : '0' });
    if (v.lista) p.set('list', v.lista);
    else if (v.fila && v.fila.length) p.set('playlist', v.fila.join(','));  // 1.157.0: os seguintes da busca ou dos Recentes, a fila do player
    if (v.inicio) p.set('start', String(v.inicio));
    return `https://www.youtube.com/embed/${v.id ? encodeURIComponent(v.id) : 'videoseries'}?${p}`;
  }
  const YT_ERRO = { 100: 'Este vídeo não existe mais ou é privado.', 2: 'Este vídeo não abriu aqui.', 5: 'Este vídeo não abriu aqui.' };
  const SAIBA = {
    /* 1.130.0 (o dono: «colocar aqui igual os outros, orientações e links para criação da chave»): os mesmos passos no cartão
       (aqui) e no Saiba mais da Tela cheia */
    // 1.157.0 (o dono: «no modo embedeed ele nunca poderia sair do modo tela cheia do agora»): na Tela cheia, os nomes sem o
    // link, que abriria o navegador; a chave se cola fora dela
    chave: aqui => { const site = aqui ? siteFora : (h, t) => `<b>${t}</b>`; return `<div class="yt-saiba"><p>A chave é grátis e vale até 100 buscas por dia.</p><ol>
      <li>Entre no ${site('https://console.cloud.google.com/projectcreate', 'Google Cloud')} com a sua conta do Google e crie um projeto (qualquer nome; pode ser o mesmo do Gemini Notebook).</li>
      <li>Ative a ${site('https://console.cloud.google.com/apis/library/youtube.googleapis.com', 'YouTube Data API v3')} nele.</li>
      <li>Em ${site('https://console.cloud.google.com/apis/credentials', 'Credenciais')}, toque em <b>Criar credenciais › Chave de API</b>.</li>
      <li>Em <b>Editar chave de API › Restrições de API</b>, escolha só a <b>YouTube Data API v3</b> e salve. A restrição de aplicativo não precisa.</li>
      <li>${aqui ? 'Cole aqui e toque em <b>Salvar e testar</b>.' : 'Cole a chave em <b>Configurações › Integrações › YouTube</b>, fora da Tela cheia, e toque em <b>Salvar e testar</b>.'}</li></ol></div>`; },
    nv: () => `<div class="yt-saiba"><p>O Chrome virtual é um navegador completo, com a sua conta do Google, as inscrições, o mouse e o teclado daqui.</p><ol>
      <li>Fora da Tela cheia, abra <b>Configurações › Opções › Tela cheia</b>.</li>
      <li>Ligue <b>Chrome virtual</b>, embaixo do YouTube. Ele só roda quando você abre e fecha sozinho depois de 20 minutos sem uso. Um vídeo tocando conta como uso.</li>
      <li>Volte aqui: o botão do Chrome virtual aparece no alto do YouTube.</li></ol>
      <p>Só na rede de casa. Netflix, Prime Video e Disney+ não tocam nele.</p></div>`,
  };
  function ytEl() {
    let el = $('#yt');
    if (!el) {
      el = document.createElement('section');
      el.id = 'yt';
      el.setAttribute('aria-label', 'YouTube');
      el.innerHTML = `<div class="yt-cab"></div><div class="yt-tela" hidden><div class="yt-erro" hidden></div></div>
        <div class="yt-escolha"></div><button type="button" class="yt-voltar" data-a="yt-amplo" aria-label="Voltar" title="Voltar">${ic('voltar', 'ic-s')}<span>Voltar</span></button>`;
      el.addEventListener('mousemove', ytVoltarMostra, { passive: true });
      document.body.insertBefore(el, $('#app'));
    }
    return el;
  }
  const ytItem = (v, rec) => `<div class="yt-item"><button type="button" class="yt-ir" data-a="yt-video" data-id="${esc(v.id)}" data-lista="${esc(v.lista || '')}" data-titulo="${esc(v.titulo || '')}" data-canal="${esc(v.canal || '')}">
      ${v.id ? `<img src="https://i.ytimg.com/vi/${encodeURIComponent(v.id)}/mqdefault.jpg" alt="" width="112" height="63" loading="lazy" decoding="async">` : `<span class="yt-sem">${ic('list-checks')}</span>`}
      <span class="yt-txt"><b>${esc(v.titulo || 'Vídeo do YouTube')}</b>${v.canal ? `<small>${esc(v.canal)}</small>` : ''}</span></button>
      ${rec ? `<button type="button" class="bt-icone peq" data-a="yt-esquecer" data-id="${esc(v.id)}" data-lista="${esc(v.lista || '')}" aria-label="Tirar dos Recentes" title="Tirar dos Recentes">${ic('x', 'ic-s')}</button>` : ''}</div>`;
  function ytEscolha() {
    if (ytChrome()) {
      const n = YT.nv || {};
      if (n.fase === 'erro') return `<div class="yt-carrega"><p>${esc(n.msg || 'O Chrome virtual não abriu.')}</p><button type="button" class="btn out" data-a="yt-nv-tentar">${ic('refresh', 'ic-s')}Tentar de novo</button></div>`;
      return `<div class="yt-carrega" role="status"><div class="ch-pensando" aria-hidden="true"><span></span><span></span><span></span></div><p>Ligando o Chrome virtual…</p><small>Leva alguns segundos na primeira vez.</small></div>`;
    }
    const chave = !!(YT.dados && YT.dados.chave), rec = (YT.dados && YT.dados.recentes) || [];
    return `<div class="yt-busca"><div class="busca-rapida"><span class="br-ic" aria-hidden="true">${ic(chave ? 'busca' : 'link', 'ic-s')}</span>
        <input id="yt-q" class="inp" type="text" autocomplete="off" spellcheck="false" enterkeyhint="go" placeholder="${chave ? 'Cole o link ou procure' : 'Cole o link do vídeo'}" aria-label="${chave ? 'Link do vídeo ou o que procurar' : 'Link do vídeo'}" value="${esc(YT.q)}">
        <button type="button" class="busca-x" data-a="yt-limpar" aria-label="Limpar"${YT.q ? '' : ' hidden'}>${ic('x', 'ic-s')}</button></div>
        <button type="button" class="btn pri" data-a="yt-ir">${ic('chev', 'ic-s')}<span id="yt-ir-n">${!chave || ytEhLink(YT.q) ? 'Abrir' : 'Procurar'}</span></button></div>
      ${chave ? '' : `<p class="dica">Para procurar pelo nome, falta a chave grátis do YouTube. <button type="button" class="yt-link" data-a="yt-saiba" data-v="chave" aria-expanded="${YT.saiba === 'chave'}">Saiba mais</button></p>${YT.saiba === 'chave' ? SAIBA.chave() : ''}`}
      ${YT.msg ? `<p class="vazio yt-msg">${esc(YT.msg)}</p>` : ''}
      ${YT.buscando ? '<p class="vazio yt-msg">Procurando…</p>' : ''}
      ${YT.res && YT.res.length ? `<h3 class="yt-sub">${ic('busca', 'ic-s')}Resultados</h3><div class="yt-lista">${YT.res.map(v => ytItem(v, false)).join('')}</div>` : ''}
      ${rec.length ? `<h3 class="yt-sub">${ic('clock', 'ic-s')}Recentes</h3><div class="yt-lista">${rec.map(v => ytItem(v, true)).join('')}</div>`
        : YT.dados && !YT.res ? '<p class="vazio">Os vídeos que você abrir aqui ficam em Recentes.</p>' : ''}
      ${YT.dados && !ytNv() && S.e && S.e.chrome && S.e.chrome.disponivel ? `<p class="dica yt-nv-dica">${ic('chrome', 'ic-s')}Também dá para assistir num Chrome virtual. <button type="button" class="yt-link" data-a="yt-saiba" data-v="nv" aria-expanded="${YT.saiba === 'nv'}">Saiba mais</button></p>${YT.saiba === 'nv' ? SAIBA.nv() : ''}` : ''}`;
  }
  function ytDesenhar() {
    const on = !!(S.cheia && YT.aberto);
    document.body.classList.toggle('yt-on', on);
    document.body.classList.toggle('yt-junto', on && !!S.aberta);
    document.body.classList.toggle('yt-amplo', on && YT.amplo);
    const el = $('#yt');
    if (!el) return;
    const chrome = ytChrome(), src = chrome ? (YT.nv && YT.nv.fase === 'pronto' ? YT.nv.tela : '') : YT.video ? ytSrc(YT.video) : '';
    const tit = chrome ? 'Chrome virtual' : YT.video ? YT.agora || YT.video.titulo : 'YouTube', f = ytFixo(), tf = f ? 'Soltar o YouTube' : 'Fixar o YouTube aberto';
    const cab0 = el.querySelector('.yt-cab');
    // 1.137.0 (o dono, com o print do alto do YouTube: "botão embuttido ou chrome deixa no cabeçalho ao lado do pin, da tela
    // cheia e do pesquisar, o botão X troca pelo mesmo botão de retrair do conversar"): o Chrome virtual é um botão do alto,
    // aceso quando está nele (o Embutido e o Chrome virtual de baixo saíram), e o fechar tem o ícone do Recolher a Conversa
    const nv = ytNv(), tnv = chrome ? 'Voltar ao player do YouTube' : 'Assistir no Chrome virtual';
    const hCab = `<h2 class="yt-tit">${ic('youtube')}<span>${esc(tit || 'YouTube')}</span></h2>
      ${nv ? `<button type="button" class="bt-icone${chrome ? ' on' : ''}" data-a="yt-modo" data-v="${chrome ? 'embutido' : 'chrome'}" aria-pressed="${chrome}" aria-label="${tnv}" title="${tnv}">${ic('chrome')}</button>` : ''}
      ${!chrome && ytTemProxima() ? '<button type="button" class="bt-icone" data-a="yt-proxima" aria-label="Próxima" title="Próxima">' + ic('skip-forward') + '</button>' : ''}
      ${!chrome && YT.video ? `<button type="button" class="bt-icone" data-a="yt-outro" aria-label="Outro vídeo" title="Outro vídeo">${ic('busca')}</button>` : ''}
      <button type="button" class="bt-icone${f ? ' on' : ''}" data-a="yt-fixar" aria-pressed="${f}" aria-label="${tf}" title="${tf}">${ic('pin')}</button>
      ${src ? `<button type="button" class="bt-icone" data-a="yt-amplo" aria-label="Ampliar" title="Ampliar">${ic('maximize')}</button>` : ''}
      <button type="button" class="bt-icone" data-a="yt-fechar" aria-label="Recolher o YouTube" title="Recolher o YouTube">${ic('recolher')}</button>`;
    if (cab0._h !== hCab) { cab0.innerHTML = hCab; cab0._h = hCab; }
    const tela = el.querySelector('.yt-tela');
    let q = tela.querySelector('iframe');
    if (q && q.dataset.src !== src) { q.remove(); q = null; }
    if (src && !q) {
      q = document.createElement('iframe');
      q.dataset.src = src;
      q.title = chrome ? 'Chrome virtual' : 'YouTube';
      q.setAttribute('allow', chrome ? 'autoplay; fullscreen; clipboard-read; clipboard-write' : 'autoplay; encrypted-media; fullscreen; picture-in-picture');
      if (ytFs()) q.setAttribute('allowfullscreen', '');
      if (!chrome) {
        // 1.157.0 (o dono: «quando clicamos nele ele abre o navegador, o que não poderia»): o quadro fechado; o título, o logo e
        // o Assistir no YouTube do player não abrem aba nem trocam a página, e a Tela cheia continua
        q.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-presentation');
        // sem o Referer, o player do YouTube recusa (erro 153); a página daqui manda só a origem (Referrer-Policy same-origin)
        q.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
        q.addEventListener('load', ytOuvir);
      } else q.addEventListener('load', () => { nvOuvir(q); try { q.focus(); } catch (err) { /* fechou */ } });
      q.src = src;
      tela.insertBefore(q, tela.firstChild);
      if (chrome) nvTela(q);
    }
    tela.hidden = !src;
    const erro = !chrome && YT.video && YT.erro ? YT.erro : 0, ce = tela.querySelector('.yt-erro');
    ce.hidden = !erro;
    // 1.157.0: sem o Assistir no YouTube, que saía da Tela cheia; com o Chrome virtual ligado, assistir nele
    ce.innerHTML = erro ? `<p>${YT_ERRO[erro] || 'Este vídeo não toca fora do YouTube.'}</p><div class="yt-erro-acoes">${ytNv() ? `<button type="button" class="btn pri" data-a="yt-modo" data-v="chrome">${ic('chrome', 'ic-s')}Assistir no Chrome virtual</button>` : ''}<button type="button" class="btn${ytNv() ? ' out' : ' pri'}" data-a="yt-outro">${ic('busca', 'ic-s')}Outro vídeo</button></div>` : '';
    const esc0 = el.querySelector('.yt-escolha'), foco = document.activeElement && document.activeElement.id === 'yt-q';
    const ini = foco ? document.activeElement.selectionStart : null;
    esc0.hidden = !!src;
    const hEsc = src ? '' : ytEscolha();
    if (esc0._h === hEsc) return;
    const topo = esc0.scrollTop;
    esc0.innerHTML = hEsc;
    esc0._h = hEsc;
    esc0.scrollTop = topo;
    if (foco && $('#yt-q')) { const i = $('#yt-q'); i.focus(); try { i.setSelectionRange(ini, ini); } catch (err) { /* o navegador sem seleção */ } }
  }
  /* o player conta o erro pela API do iframe (postMessage, sem o script do YouTube, que a CSP não deixa): aqui se diz que
     escuta ({event: 'listening'}) e ele manda {event: 'onError', info: 101 | 150 | …} */
  function ytOuvir(ev) {
    const q = ev && ev.target, w = q && q.contentWindow;
    let n = 0;
    const dizer = () => {
      if (!q.isConnected || YT.ouviu === q || n++ > 10) return;
      try { w.postMessage(JSON.stringify({ event: 'listening', id: 1, channel: 'widget' }), 'https://www.youtube.com'); } catch (err) { /* fechou */ }
      setTimeout(dizer, 500);
    };
    YT.ouviu = null;
    dizer();
  }
  window.addEventListener('message', ev => {
    const q = $('#yt .yt-tela iframe');
    if (ev.origin !== 'https://www.youtube.com' || !q || ev.source !== q.contentWindow) return;
    let d = ev.data;
    try { if (typeof d === 'string') d = JSON.parse(d); } catch (err) { return; }
    if (!d || typeof d !== 'object') return;
    YT.ouviu = q;
    if (d.event === 'onError' && YT.video) {
      // 1.157.0: na fila, o vídeo que não toca aqui dá a vez ao seguinte
      if (ytTemProxima() && YT.pulos < 10) { YT.pulos++; ytComando('nextVideo'); return; }
      YT.erro = Number(d.info) || 150; ytDesenhar();
    }
    const info = d.event === 'infoDelivery' || d.event === 'initialDelivery' ? d.info || {} : null;
    if (info && YT.video) {  // 1.157.0: o título do vídeo da vez e o lugar dele na fila
      const vd = info.videoData, antes = [YT.agora, YT.pos && YT.pos.i];
      if (vd && typeof vd.title === 'string' && vd.title) YT.agora = vd.title.slice(0, 200);
      if (Array.isArray(info.playlist) && Number.isInteger(info.playlistIndex)) YT.pos = { i: info.playlistIndex, n: info.playlist.length };
      if (info.playerState === 1) YT.pulos = 0;
      if (antes[0] !== YT.agora || antes[1] !== (YT.pos && YT.pos.i)) ytDesenhar();
    }
  });
  function ytComando(func) {  // a API do iframe, por postMessage
    const q = $('#yt .yt-tela iframe');
    try { if (q) q.contentWindow.postMessage(JSON.stringify({ event: 'command', func, args: [], id: 1, channel: 'widget' }), 'https://www.youtube.com'); } catch (err) { /* fechou */ }
  }
  function ytTemProxima() {
    const v = YT.video;
    if (!v || YT.erro || !(v.lista || (v.fila && v.fila.length))) return false;
    return !(YT.pos && YT.pos.n && YT.pos.i >= YT.pos.n - 1);
  }
  async function ytCarregar() {
    try { YT.dados = await pedir('youtube'); } catch (err) { YT.msg = err.message; }
    if (YT.aberto && ytChrome() && !YT.nv) nvAbrir();
    ytDesenhar();
  }
  function ytAbrir() {
    if (!S.cheia || !ytPode(S.e)) return;
    if (!YT.aberto) {
      if (S.aberta && !fixa()) recolher();
      if (!S.aberta) esperarLugar();  // a folha do painel dá o lugar (a CronologIA abre o lugar com a conversa aberta)
      YT.aberto = true;
      YT.amplo = false;
    }
    ytEl();
    ytDesenhar();
    contarAoPainel();
    ytCarregar();
  }
  function ytFechar() {
    if (YT.amplo) ytAmplo(false);
    Object.assign(YT, { aberto: false, video: null, erro: 0, nv: null, res: null, msg: '', saiba: '', agora: '', pos: null });
    ytDesenhar();
    contarAoPainel();
  }
  function ytAlternar() { if (YT.aberto) ytFechar(); else ytAbrir(); }
  async function ytTocar(corpo, fila) {
    YT.msg = '';
    try {
      const r = await api.post('youtube/abrir', corpo);
      YT.video = r.video;
      if (fila && fila.length && !r.video.lista) YT.video.fila = fila.filter(id => id !== r.video.id);
      Object.assign(YT, { agora: '', pos: null, pulos: 0 });
      YT.erro = r.video.embutivel === false ? 150 : 0;
      if (YT.dados) YT.dados.recentes = r.recentes;
      if (YT.modo === 'chrome') { YT.modo = 'embutido'; guardar('correria-youtube-modo', 'embutido'); }
      YT.q = ''; YT.res = null;
    } catch (err) { YT.msg = err.message; }
    ytDesenhar();
  }
  async function ytIr() {
    const t = YT.q.trim();
    if (!t) return;
    if (ytEhLink(t) || !(YT.dados && YT.dados.chave)) return ytTocar({ link: t });
    Object.assign(YT, { buscando: true, msg: '', res: null });
    ytDesenhar();
    try {
      YT.res = (await pedir('youtube/buscar?q=' + encodeURIComponent(t))).resultados || [];
      if (!YT.res.length) YT.msg = 'Nada com esse nome no YouTube.';
    } catch (err) { YT.msg = err.message; }
    YT.buscando = false;
    ytDesenhar();
  }
  function ytAmplo(on, voltou) {
    if (!!YT.amplo === on || (on && !YT.aberto)) return;
    YT.amplo = on;
    if (on) history.pushState({ ...(history.state || {}), ytAmplo: 1 }, '');
    else if (!voltou && history.state && history.state.ytAmplo) history.back();
    ytDesenhar();
    if (on) ytVoltarMostra();
  }
  let ytVoltarT = null;
  function ytVoltarMostra() {  // o Voltar discreto do Ampliar: aparece com o mouse e some sozinho
    const b = $('#yt .yt-voltar');
    if (!b || !YT.amplo) return;
    b.classList.add('mostra');
    clearTimeout(ytVoltarT);
    ytVoltarT = setTimeout(() => b.classList.remove('mostra'), 2500);
  }
  /* 1.136.0 (o dono: "não tem como o chrome ficar na tela cheia ali?", "ou seja, ocupar o card do chrome virtual inteiro?"): a tela virtual do neko no
     formato do lugar dela (o tamanho do quadro, em px da tela) e de novo quando ele muda (o Ampliar, a janela, a TV). Ela
     sai deitada (1920 x 1080) e o lugar na Tela cheia é em pé: sobravam as faixas pretas */
  let nvObs = null, nvTam = '', nvEspera = null;
  function nvTela(q) {
    if (nvObs) nvObs.disconnect();
    nvTam = '';
    nvObs = typeof ResizeObserver === 'function' ? new ResizeObserver(() => {
      clearTimeout(nvEspera);
      nvEspera = setTimeout(() => {
        const l = Math.round(q.clientWidth), a = Math.round(q.clientHeight), k = `${l}x${a}`;
        if (!q.isConnected || l < 100 || a < 100 || k === nvTam) return;
        nvTam = k;
        api.post('chrome/tela', { largura: l, altura: a }).catch(() => { nvTam = ''; });
      }, 400);
    }) : null;
    if (nvObs) nvObs.observe(q);
  }
  async function nvAbrir() {
    if (YT.nv && YT.nv.fase !== 'erro') return;
    const nv = YT.nv = { fase: 'ligando', desde: Date.now() };
    const vale = () => YT.nv === nv && YT.aberto && ytChrome();
    ytDesenhar();
    try {
      // 1.122.0: o CorrerIA liga o neko (a tela virtual, o som, o Chrome) e diz pronto quando a tela dele responde
      let r = await api.post('chrome/ligar');
      while (vale() && !r.pronto) {
        if (r.erro) throw new Error(r.erro);
        if (Date.now() - nv.desde > 150000) throw new Error('O Chrome virtual não respondeu.');
        await espera(1500);
        r = await pedir('chrome');
      }
      if (vale()) { YT.nv = { fase: 'pronto', tela: 'chrome/?embed=1' }; nvMexer(); }  // 1.136.0: o embed tira a barra do neko e o painel do lado
    } catch (err) { if (vale()) YT.nv = { fase: 'erro', msg: err.message }; }
    ytDesenhar();
  }
  /* 1.155.0 (o dono: "o chrome virtual ocupa CPU, e ele pode ficar em desuso um tempão, então o correria deve respeitar
     aquele tempo para retrair automaticamente… se ngm está mexendo na máquina faz tempo"; "caso eu tenha dockado e fixado
     essa aba, depois de X tempo sem uso deveria voltar a aba do youtube"): o mouse, o teclado e o toque, aqui e dentro do
     Chrome virtual, contam como uso; um vídeo tocando nele também (o api/chrome?tocando=1). Depois dos minutos do
     servidor sem nada, o YouTube fixado volta ao player e o solto recolhe; o servidor desliga na hora (api/chrome/parar) */
  const NV_USO = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart'];
  let nvMexeu = Date.now();
  function nvMexer() { nvMexeu = Date.now(); }
  NV_USO.forEach(t => window.addEventListener(t, nvMexer, { capture: true, passive: true }));
  function nvOuvir(q) {
    try { NV_USO.forEach(t => q.contentWindow.addEventListener(t, nvMexer, { capture: true, passive: true })); } catch (err) { /* fechou */ }
  }
  async function nvConferir() {
    const min = (S.e && S.e.chrome && S.e.chrome.minutos) || 20, vale = () => YT.aberto && ytChrome() && YT.nv && YT.nv.fase === 'pronto';
    if (!vale() || Date.now() - nvMexeu < min * 60000) return;
    let r;
    try { r = await pedir('chrome?tocando=1'); } catch (err) { return; }
    if (r.tocando) return nvMexer();
    if (!vale()) return;
    YT.modo = 'embutido';
    guardar('correria-youtube-modo', 'embutido');
    YT.nv = null;
    api.post('chrome/parar').catch(() => {});
    if (ytFixo()) { ytMedir(); ytDesenhar(); } else ytFechar();
    toast(`Chrome virtual fechado depois de ${min} minutos sem uso.`);
  }
  setInterval(nvConferir, 30000);
  // o youtube_tocar da IA (pelo Pedir algo, pela voz, pelo WhatsApp ou por um conector MCP): a Tela cheia pergunta a cada 3 s
  let ytPede = null;
  function ytVigiar(on) {
    clearInterval(ytPede);
    ytPede = null;
    if (on) { ytPedido(); ytPede = setInterval(ytPedido, 3000); }
  }
  async function ytPedido() {
    if (!S.cheia || !ytPode(S.e) || document.hidden) return;
    let r;
    try { r = await pedir('youtube/pedido'); } catch (err) { return; }
    const novo = (YT.visto === null || r.n !== YT.visto) && !!(r.video || r.abrir);
    YT.visto = r.n;
    if (!novo || !S.cheia) return;
    if (r.video) Object.assign(YT, { video: r.video, erro: r.video.embutivel === false ? 150 : 0, res: null, msg: '' });
    if (r.video && YT.modo === 'chrome') YT.modo = 'embutido';
    if (!YT.aberto) ytAbrir(); else { ytDesenhar(); ytCarregar(); }
  }

  // usar a Conversa (tocar, escrever, rolar) conta o tempo de novo
  ['pointerdown', 'keydown', 'input', 'wheel', 'touchstart'].forEach(t => document.addEventListener(t, ev => { if (S.cheia && S.aberta && ev.target && ev.target.closest && ev.target.closest('#app')) armarRecolher(); }, { passive: true }));
  window.addEventListener('scroll', () => { if (S.cheia && S.aberta) armarRecolher(); }, { passive: true });
  let fsDoc = null, fsLigada = false, voltouNaCheia = 0;
  /* 1.135.0 (o dono: "se eu entro em tela cheia no youtube quando aperto para sair da tela cheia ou aperto esc ele sai da
     tela cheia do correria"): o vídeo em tela toda (o botão do próprio player) fica por cima da Tela cheia; o Esc do navegador
     tira as duas. ytTodaEm: -1 com o player em tela toda; ao sair, a hora; logo depois, a saída é a do vídeo, e a Tela cheia
     fica: o monitor todo volta na hora (o toque no botão do player vale) ou no próximo toque (o Esc não vale como toque) */
  let ytTodaEm = 0;
  document.addEventListener('fullscreenchange', () => {
    const f = document.fullscreenElement, y = $('#yt');
    if (f && y && y.contains(f)) ytTodaEm = -1;
    else if (ytTodaEm === -1) ytTodaEm = Date.now();
  });
  const ytSaiuDaTelaToda = () => ytTodaEm === -1 || (ytTodaEm > 0 && Date.now() - ytTodaEm < 1500);
  function aoTelaCheiaDoNavegador() {  // saiu da tela cheia do navegador (o Esc dele): sai daqui também
    if (fsDoc && fsDoc.fullscreenElement) { fsLigada = true; return; }
    if (!fsLigada) return;
    fsLigada = false;
    if (!S.cheia) return;
    if (ytSaiuDaTelaToda()) { ytTodaEm = 0; monitorTodo(true, true); return; }
    // 1.137.2: o navegador que sai do monitor todo no Voltar (o botão do mouse) não tira a Tela cheia: o monitor todo volta
    if (Date.now() - voltouNaCheia < 1500) { monitorTodo(true, true); return; }
    cheia(false);
  }
  // o quadro do Home Assistant (a mesma origem) ocupa o monitor todo, quando o navegador deixa
  function monitorTodo(on, deNovo) {
    let el = document.documentElement;
    try { if (window.frameElement) el = window.frameElement; } catch (err) { /* outra origem: só esta página */ }
    const doc = el.ownerDocument;
    if (fsDoc !== doc) {
      if (fsDoc) fsDoc.removeEventListener('fullscreenchange', aoTelaCheiaDoNavegador);
      fsDoc = doc;
      doc.addEventListener('fullscreenchange', aoTelaCheiaDoNavegador);
    }
    try {
      if (on && !doc.fullscreenElement && el.requestFullscreen) {
        el.requestFullscreen().catch(() => {
          if (!deNovo) return;  // a volta depois do vídeo sem um toque: no próximo toque nesta página
          const deVolta = () => { if (S.cheia && !doc.fullscreenElement) monitorTodo(true); };
          document.addEventListener('pointerdown', deVolta, { once: true, capture: true });
        });
      }
      if (!on && doc.fullscreenElement && doc.exitFullscreen) doc.exitFullscreen().catch(() => {});
    } catch (err) { /* o navegador não deixa: o painel e a conversa, sem o monitor todo */ }
  }
  // 1.170.1: o painel que não abriu (o vigiarPainel): a frase e o Sair no meio da tela
  function semPainel(on) {
    let el = $('#sem-painel');
    if (!on || el) { if (!on && el) el.remove(); return; }
    el = document.createElement('div');
    el.id = 'sem-painel';
    el.setAttribute('role', 'status');
    el.innerHTML = `<p class="vazio">O CronologIA não respondeu agora. Tentando de novo…</p><button type="button" class="btn out" data-a="cheia">${ic('minimize', 'ic-s')}Sair da tela cheia</button>`;
    document.body.appendChild(el);
  }
  // o painel com os botões no alto (o CronologIA 1.97.0 ou mais novo) diz «pronto» quando abre. O que carregou e não disse: fechado, a
  // frase, e a pergunta a cada 5 s; de volta, o quadro abre de novo (cada vez com mais espera, se ele responde e não abre), sem pôr uma
  // entrada no histórico (o Sair volta só uma). O que está carregando não recomeça
  function vigiarPainel(q) {
    let parou = false, voltas = 0, relogio = 0;
    const daqui = ms => { clearTimeout(relogio); relogio = setTimeout(olhar, ms); };
    const acabou = () => q !== $('#painel') || !!q.dataset.pronto;
    const olhar = async () => {
      if (acabou()) return;
      const url = S.e.painel, ok = !!url && await responde(url);
      if (acabou()) return;
      semPainel(!ok);
      if (!ok) { parou = true; voltas = 0; }
      else if (parou) { parou = false; voltas++; q.contentWindow.location.replace(url); }
      daqui(ok ? 15000 : 5000);
    };
    q.addEventListener('load', () => { parou = true; daqui(Math.min(60000, 1500 * 4 ** voltas)); });
    daqui(10000);
  }
  function cheia(on, voltou) {
    if (!!S.cheia === on || (on && !podeCheia(S.e))) return;
    S.cheia = on;
    S.aberta = on && fixa();
    // 1.120.0: o YouTube fixado abre junto (sem vídeo); saindo, ele fecha (e o Ampliar sai do histórico junto)
    const amplo = YT.amplo;
    Object.assign(YT, { aberto: on && ytFixo() && ytPode(S.e), amplo: false, video: null, erro: 0, nv: null, res: null, msg: '' });
    clearTimeout(timerRecolhe);
    document.body.classList.toggle('cheia', on);
    document.body.classList.toggle('recolhida', on && !S.aberta);
    document.body.classList.toggle('cab-painel', cabPainel());
    if (on && (S.aberta || YT.aberto)) esperarLugar();
    if (!on) { aplicarLugar(null); document.body.classList.remove('espera-lugar'); }
    if (on && YT.aberto) { ytEl(); ytCarregar(); }
    else if (!on && $('#yt')) $('#yt').remove();
    ytVigiar(on && ytPode(S.e));
    ytDesenhar();
    quadroNaCheia(on);  // 1.47.0: o Quadro de sensores do painel
    let quadro = $('#painel');
    if (on && !quadro) {
      quadro = document.createElement('iframe');
      quadro.id = 'painel';
      quadro.title = 'Painel do CronologIA';
      quadro.src = S.e.painel;
      quadro.addEventListener('load', contarAoPainel);
      document.body.insertBefore(quadro, $('#app'));
      if (cabPainel()) vigiarPainel(quadro);
    } else if (!on && quadro) { quadro.remove(); semPainel(false); }
    if (on) history.pushState({ ...(history.state || {}), cheia: 1 }, '');
    else if (!voltou && history.state && history.state.cheia) history.go(amplo && history.state.ytAmplo ? -2 : -1);
    monitorTodo(on);
    render();
  }
  if (LARGA) {
    try { LARGA.addEventListener('change', () => { if (!LARGA.matches && S.cheia) cheia(false); else render(); }); } catch (err) { /* antigo */ }
  }
  if (DESK) {
    try { DESK.addEventListener('change', () => render()); } catch (err) { /* antigo */ }
  }

  // o botão redondo da conversa: com a caixa vazia, o microfone (Falar); ouvindo, o Pronto; com texto ou arquivo, o Enviar
  // 1.100.0 (o dono: "se eu coloco uma foto mesmo assim puder mandar um áudio junto?"): com um anexo e a caixa vazia, o
  // Falar fica ao lado do Enviar; o que falou vai com os anexos (o enviarConversa leva os dois)
  function botaoFalar2(e) {
    const c = S.ch;
    return !c.fala && (e.fala_tela || {}).pronta && c.anexos.length && !c.texto.trim()
      ? `<button class="ch-bt ch-falar2" data-a="ch-falar" aria-label="Falar: a legenda do anexo" title="Falar"${c.enviando ? ' disabled' : ''}>${ic('mic')}<span class="ch-bt-n">Falar</span></button>` : '';
  }
  // 1.158.0: sem nenhum app ligado nem a casa do Home Assistant, ninguém responde: a caixa, o Falar e o Enviar ficam apagados
  const semQuemResponda = e => !e.apps.length && !(e.casa && e.casa.ligado && e.casa.disponivel);
  function botaoPri(e) {
    const c = S.ch, f = c.fala, mudo = semQuemResponda(e);
    if (f === 'ouvindo' || f === 'abrindo')
      return `<button id="ch-pri" class="ch-bt pri gravando" data-a="ch-falar" aria-label="Pronto: enviar o que falei" title="Pronto: enviar o que falei"${f === 'abrindo' ? ' disabled' : ''}>${ic('check')}<span class="ch-bt-n">Pronto</span></button>`;
    if (!f && (e.fala_tela || {}).pronta && !c.texto.trim() && !c.anexos.length)
      return `<button id="ch-pri" class="ch-bt pri" data-a="ch-falar" aria-label="Falar" title="Falar"${c.enviando || mudo ? ' disabled' : ''}>${ic('mic')}<span class="ch-bt-n">Falar</span></button>`;
    return `<button id="ch-pri" class="ch-bt pri" data-a="ch-enviar" aria-label="Enviar"${c.enviando || f || mudo ? ' disabled' : ''}>${ic('send')}<span class="ch-bt-n">Enviar</span></button>`;
  }

  /* ---------- Falar na conversa: o microfone em PCM de 16 kHz, 16 bits, mono (o que a fala para texto do Home Assistant
     recebe, como o Assist; o mesmo do Falar dos outros apps), com o nível para o botão. Pronto: vira texto no servidor
     (/api/fala) e vai como a pergunta. Até 2 minutos; sair da conversa ou do app cancela. */
  const TAXA = 16000, MAX_FALA = 120;
  function Gravador(nivel) {
    let pedacos = [], total = 0, taxa = TAXA, fluxo = null, ctx = null, fonte = null, no = null;
    const fechar = () => {
      try { if (no) no.onaudioprocess = null; if (fonte) fonte.disconnect(); if (no) no.disconnect(); } catch (e) { /* já fechado */ }
      if (fluxo) fluxo.getTracks().forEach(t => t.stop());
      if (ctx && ctx.state !== 'closed') ctx.close().catch(() => {});
      fluxo = ctx = fonte = no = null;
    };
    this.iniciar = async () => {
      const md = navigator.mediaDevices;
      if (!md || !md.getUserMedia) throw Object.assign(new Error('sem_api'), { name: 'NoApi' });
      fluxo = await md.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      const AC = window.AudioContext || window.webkitAudioContext;
      try { ctx = new AC({ sampleRate: TAXA }); } catch (e) { ctx = new AC(); }  // alguns só gravam na taxa deles: convertida no fim
      if (ctx.state === 'suspended') await ctx.resume().catch(() => {});
      taxa = ctx.sampleRate;
      fonte = ctx.createMediaStreamSource(fluxo);
      no = ctx.createScriptProcessor(4096, 1, 1);
      no.onaudioprocess = ev => {
        const d = ev.inputBuffer.getChannelData(0);
        pedacos.push(new Float32Array(d)); total += d.length;
        let soma = 0;
        for (let i = 0; i < d.length; i += 4) soma += d[i] * d[i];
        if (nivel) nivel(Math.min(1, Math.sqrt(soma / (d.length / 4)) * 5));
      };
      fonte.connect(no); no.connect(ctx.destination);  // a saída fica muda; só mantém o nó andando
    };
    this.parar = () => {  // o áudio em Int16 a 16 kHz
      fechar();
      const tudo = new Float32Array(total);
      let o = 0;
      for (const p of pedacos) { tudo.set(p, o); o += p.length; }
      pedacos = [];
      const r = taxa / TAXA, n = Math.floor(tudo.length / r), out = new Int16Array(n);
      for (let i = 0; i < n; i++) {  // a média de cada janela: um filtro simples quando gravou a 44,1/48 kHz
        const a = Math.floor(i * r), b = Math.max(a + 1, Math.min(tudo.length, Math.floor((i + 1) * r)));
        let s2 = 0;
        for (let j = a; j < b; j++) s2 += tudo[j];
        const v = Math.max(-1, Math.min(1, s2 / (b - a)));
        out[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
      }
      return out;
    };
    this.cancelar = () => { fechar(); pedacos = []; total = 0; };
  }
  function erroMicrofone(err) {
    const n = (err && err.name) || '';
    if (n === 'NotAllowedError' || n === 'SecurityError') return 'O microfone está bloqueado para o Home Assistant. Libere no cadeado ao lado do endereço ou, no celular, nas permissões do app.';
    if (n === 'NotFoundError' || n === 'OverconstrainedError') return 'Não achei um microfone neste aparelho.';
    if (n === 'NotReadableError') return 'O microfone está sendo usado por outro app. Feche o outro e tente de novo.';
    if (n === 'NoApi') return window.isSecureContext === false
      ? 'O microfone só funciona com o Home Assistant num endereço seguro (https), como o do Home Assistant Cloud.'
      : 'Este navegador não deixa usar o microfone aqui.';
    console.error('Microfone:', err);  // 1.158.0: a frase do navegador vem em inglês: fica no registro da tela
    return 'Não consegui abrir o microfone. Tente de novo.';
  }
  let GRAV = null;
  async function falar() {
    const c = S.ch;
    if (c.fala === 'ouvindo') {  // Pronto: o que falou vira texto e vai
      const g = GRAV;
      GRAV = null; clearTimeout(falar.t);
      if (!g) { c.fala = ''; return render(); }
      const pcm = g.parar();
      if (pcm.length < TAXA * 0.4) { c.fala = ''; render(); return toast('Não ouvi nada. Toque no microfone e fale.'); }
      c.fala = 'entendendo'; render();
      try {
        const r = await pedir('fala', { method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: pcm.buffer });
        if (c.fala !== 'entendendo') return;  // saiu da conversa enquanto entendia
        c.fala = '';
        if (r && r.texto) return enviarConversa(r.texto);
        render();
      } catch (err) {
        if (c.fala === 'entendendo') { c.fala = ''; render(); }
        toast(err.message);
      }
      return;
    }
    if (c.fala || c.enviando) return;
    const g = new Gravador(nv => { const b = $('#ch-pri'); if (b) b.style.setProperty('--nivel', nv.toFixed(2)); });
    GRAV = g; c.fala = 'abrindo'; render();
    try {
      await g.iniciar();
    } catch (err) {
      g.cancelar();
      if (GRAV === g) { GRAV = null; c.fala = ''; render(); toast(erroMicrofone(err)); }
      return;
    }
    if (GRAV !== g) return g.cancelar();
    c.fala = 'ouvindo'; render();
    falar.t = setTimeout(() => S.ch.fala === 'ouvindo' && falar(), MAX_FALA * 1000);
  }
  function pararFala() {  // Cancelar, sair da conversa ou do app: o que estava ouvindo some
    clearTimeout(falar.t);
    if (GRAV) GRAV.cancelar();
    GRAV = null;
    if (S.ch.fala) S.ch.fala = '';
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden && S.ch.fala) { pararFala(); render(); } });

  /* ---------- Conversas: a lista das conversas com a IA, como nos chats de sempre (a mais recente primeiro) */
  function quando(iso) {
    const d = new Date(iso);
    if (isNaN(d)) return '';
    const hoje = new Date(), ontem = new Date(Date.now() - 864e5), hm = d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
    const dia = x => x.toDateString();
    return dia(d) === dia(hoje) ? `hoje às ${hm}` : dia(d) === dia(ontem) ? `ontem às ${hm}` : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }) + ` às ${hm}`;
  }
  function listaConversas() {
    // 1.61.0 (o dono: "opção de buscar aqui para encontrar algum chat que foi discutido sobre algum tema"): com algo escrito,
    // as que o servidor achou no nome ou nas mensagens, com o trecho da mensagem
    const q = semAcento(buscaTxt('conv')), achadas = q && S.convAchadas && S.convAchadas.q === q ? S.convAchadas.lista : null;
    if (q) {
      if (!achadas) return '<p class="vazio">Procurando…</p>';
      if (!achadas.length) return `<div class="bq-vazio">${nadaAchado('conv')}</div>`;
    }
    const L = achadas || S.ch.lista;
    return L === undefined ? '<p class="vazio">Carregando…</p>' : !L.length && FALTOU.conversas ? cardDeNovo('conversas') : !L.length ? '<p class="vazio">Nenhuma conversa.</p>'
      : `<ul class="conv-lista" data-resultados>${L.map(x => `<li class="conv${x.aberta ? ' aberta' : ''}"><button class="conv-abrir" data-a="conv-abrir" data-v="${esc(x.id)}"${x.aberta ? ' aria-current="true"' : ''}>
          <b><i>${esc(x.titulo)}</i>${novasB(x.id)}</b>${x.trecho ? `<i class="conv-trecho">${esc(x.trecho)}</i>` : ''}<span>${esc(quando(x.atualizada))} · ${x.mensagens} ${x.mensagens === 1 ? 'mensagem' : 'mensagens'}${x.aberta ? ' · aberta' : ''}</span></button>
          <button class="bt-icone peq perigo" data-a="conv-apagar" data-v="${esc(x.id)}" tabindex="-1" aria-label="Apagar ${esc(x.titulo)}" title="Apagar">${ic('trash', 'ic-s')}</button></li>`).join('')}</ul>
        ${achadas ? '' : S.confirma === 'conv-todas' ? confirma('conv-apagar-todas', `Apagar ${L.length === 1 ? 'a conversa' : `as ${L.length} conversas`}?`, 'trash', 'Apagar todas')
          : `<div class="dados-acoes conv-todas"><button class="btn perigo" data-a="dados-pedir" data-v="conv-todas">${ic('trash', 'ic-s')}Apagar todas</button></div>`}`;
  }
  // 1.74.1 (o dono, com o print da lateral com uma conversa só: "a opção de busca aqui deve estar sempre visivel"): o Procurar
  // das conversas fica à vista com qualquer número delas, aqui e na barra lateral
  function telaConversas() {
    const L = S.ch.lista, q = semAcento(buscaTxt('conv'));
    if (q && !(S.convAchadas && S.convAchadas.q === q)) setTimeout(procurarConversas, 0);  // voltou à tela com algo escrito
    return `${topoTela('Conversas', 'Conversa')}<div class="conv-pag">
      ${L && !lateral() ? campoBusca('conv', 'Procurar nas conversas') : ''}<div id="conv-corpo">${listaConversas()}</div></div>`;
  }
  // 1.61.0: só a lista é desenhada de novo (o campo da busca fica, com o teclado aberto)
  function pintarConversas() {
    const c = document.getElementById('conv-corpo');
    if (c) c.innerHTML = listaConversas();
    const l = document.getElementById('lado-corpo');  // 1.62.0: a lista da barra lateral também
    if (l && lateral()) l.innerHTML = ladoLista(!S.tela || S.tela === 'conversas');
  }
  let convTimer = 0;
  function procurarConversas() {
    clearTimeout(convTimer);
    const q = semAcento(buscaTxt('conv'));
    if (!q) { S.convAchadas = null; pintarConversas(); return; }
    convTimer = setTimeout(() => {
      pedir('conversas?q=' + encodeURIComponent(q))
        .then(r => { if (semAcento(buscaTxt('conv')) === q) { S.convAchadas = { q, lista: r.conversas || [] }; pintarConversas(); } })
        .catch(err => toast(err.message));
    }, 250);
    pintarConversas();
  }
  // 1.61.0: o que se escreve num campo de busca rápida. Nas Configurações, o primeiro caractere (e o campo vazio de novo) troca
  // a aba pelos cartões de todas: a tela é desenhada de novo e o campo volta com o cursor onde estava
  function buscaMudou(el) {
    const k = el.dataset.busca, antes = !!semAcento(buscaTxt(k));
    S.busca[k] = el.value;
    if (k === 'conv') { aplicarBuscas(); procurarConversas(); return; }
    if (k === 'config' && antes !== !!semAcento(el.value)) {
      const pos = el.selectionStart;
      render();
      const i = document.getElementById('busca-config');
      if (i) { i.focus(); try { i.setSelectionRange(pos, pos); } catch (e) { /* um campo de busca sem cursor */ } }
      return;
    }
    aplicarBuscas();
  }
  /* 1.161.0 (o dono: "os menus dos 8 apps com opção de retrair o menu da direita quando aberto em tela grande"): o botão ao lado do
     nome recolhe a barra para só os ícones das telas e o de Nova conversa, e a tela ganha a largura; o aparelho lembra */
  const LADO_CURTO = 'correria.ladoCurto';
  let CURTO = guardada(LADO_CURTO) === '1';
  const dicaLado = nome => (CURTO ? ` title="${nome}"` : '');
  const dobraLado = () => { const n = CURTO ? 'Abrir o menu' : 'Recolher o menu'; return `<button type="button" class="side-dobra" data-a="lado-dobrar" tabindex="-1" aria-label="${n}" title="${n}">${ic(CURTO ? 'panel-left-open' : 'panel-left-close')}</button>`; };
  function dobrarLado() {
    CURTO = !CURTO;
    guardar(LADO_CURTO, CURTO ? '1' : '0');
    pintarLado();
    window.dispatchEvent(new Event('resize'));  // o mosaico, as abas e os gráficos na largura nova
  }
  function pintarLado() {
    let el = document.getElementById('lado');
    document.body.classList.toggle('lado-curto', CURTO && lateral());
    if (!lateral()) { if (el) el.remove(); return; }
    if (!el) { el = document.createElement('aside'); el.id = 'lado'; el.setAttribute('aria-label', 'Menu'); document.body.prepend(el); }
    const comIA = iaOn(S.e);  // 1.52.0: sem a IA, o Agora no lugar da Conversa, e sem a lista das conversas
    if (comIA && S.ch.lista === undefined && !carregandoLista) carregarLista();
    const t = S.tela, naConversa = !t || t === 'conversas', L = S.ch.lista || [];
    // 1.65.0 (o dono: "Só pressionar Scroll do meio no menu lateral deveria abrir uma nova página"): o data-caminho do abanova.js
    const link = (k, n, i, on, num = '') => `<button class="side-link" data-a="lado-ir" data-v="${k}" data-caminho="/${k}"${on ? ' aria-current="page"' : ''}${dicaLado(n)}>${ic(i)}<span>${n}</span>${num}</button>`;
    // 1.62.0 (o dono: "no caso do correria o ronda que é para deixar na lateral em telas grandes é esse aqui", a escolha da ronda)
    const comRondas = comIA && S.e && (S.e.apps || []).length && rondasOn(S.e), naEscolha = t === 'ronda-escolha';
    // 1.63.2 (o dono: "No modo grande já aparece na barra lateral a rondas então pode tirar do topo da tela na direita"): o ponto dos atrasados vem para cá
    const rondas = comRondas ? `<button class="side-link${nAtras(S.e) ? ' aviso' : ''}" data-a="rondas-lado" data-caminho="/rondas"${naEscolha ? ' aria-current="page"' : ''}${nAtras(S.e) ? ` aria-label="Roteiros: ${nAtras(S.e)} ${nAtras(S.e) === 1 ? 'ronda atrasada' : 'rondas atrasadas'}"` : ''}${dicaLado('Roteiros')}>${ic('ronda')}<span>Roteiros</span>${nAtrasB(nAtras(S.e))}</button>` : '';
    const rel = comRondas ? link('relatorio', 'Relatório', 'relatorio', t === 'relatorio') : '';
    // o campo que está com o foco (a busca das conversas) volta com o cursor onde estava
    const foco = document.activeElement && el.contains(document.activeElement) ? document.activeElement : null;
    const fid = foco && foco.id, pos = foco && foco.selectionStart;
    el.innerHTML = `<div class="side-alto"><button type="button" class="side-brand ir-inicio" data-a="lado-ir" data-v="" tabindex="-1" aria-label="Ir para o início" title="Início"><span class="side-raio" aria-hidden="true">${ic('zap')}</span>${CURTO ? '' : '<span>Correr<b>IA</b></span>'}</button>${dobraLado()}</div>
      <nav class="side-nav" aria-label="Seções">${comIA ? link('', 'Conversa', 'chat', naConversa, novasB()) + rondas + link('agora', 'Gráficos', 'chart', t === 'agora') : link('', 'Gráficos', 'chart', !t)}${rel}${link('mais', 'Mais', 'mais', comIA ? !naConversa && t !== 'agora' && !naEscolha && t !== 'relatorio' : !!t && t !== 'relatorio')}${CURTO && comIA ? `<button class="side-link" data-a="ch-nova" title="Nova conversa">${ic('nova')}<span>Nova conversa</span></button>` : ''}</nav>
      ${comIA ? `<div class="side-h"><span>Conversas</span><button class="side-nova" data-a="ch-nova" aria-label="Nova conversa" title="Nova conversa">${ic('nova', 'ic-s')}</button></div>
      <div class="side-busca">${campoBusca('conv', 'Procurar nas conversas')}</div>
      <div class="side-lista" id="lado-corpo" data-resultados>${ladoLista(naConversa)}</div>` : '<div class="side-lista"></div>'}
      <p class="side-foot">CorrerIA ${esc((S.e && S.e.versao) || '')}</p>`;
    if (fid) { const i = document.getElementById(fid); if (i) { i.focus(); try { i.setSelectionRange(pos, pos); } catch (e) { /* sem cursor */ } } }
  }
  /* 1.62.0 (o dono: "em tela cheia o apagar todas abriu a tela de conversas, em tela cheia ele não deve abrir a tela de
     conversas e só perguntar se quer apagar, e o campo de procurar nas conversas deve estar direto no [bloco] da esquerda
     na parte de conversas"): a lista da barra lateral, com a busca (as achadas pelo servidor) e a pergunta do Apagar todas */
  function ladoLista(naConversa) {
    const q = semAcento(buscaTxt('conv')), achadas = q && S.convAchadas && S.convAchadas.q === q ? S.convAchadas.lista : null;
    if (q && !achadas) return '<p class="side-vazio">Procurando…</p>';
    if (q && !achadas.length) return `<p class="side-vazio">${NADA_ACHADO}</p>${limparBusca('conv')}`;
    const L = achadas || S.ch.lista;
    if (L === undefined) return '<p class="side-vazio">Carregando…</p>';
    if (!L.length && FALTOU.conversas) return `<p class="side-vazio">${porque('conversas')}</p>${tentar('conversas')}`;
    if (!L.length) return '<p class="side-vazio">Nenhuma conversa.</p>';
    const itens = L.map(x => { const on = x.aberta && naConversa; return `<div class="side-conv${on ? ' on' : ''}"><button class="side-item" data-resultado data-a="conv-abrir" data-v="${esc(x.id)}" data-caminho="/conversa/${esc(encodeURIComponent(x.id))}"${on ? ' aria-current="page"' : ''}>
          <span class="sl-l"><span class="sl-nome">${esc(x.titulo)}</span>${novasB(x.id)}</span>${x.trecho ? `<i class="sl-trecho">${esc(x.trecho)}</i>` : ''}<small>${esc(quando(x.atualizada))}</small></button>
          <button class="side-x" data-a="conv-apagar" data-v="${esc(x.id)}" tabindex="-1" aria-label="Apagar ${esc(x.titulo)}" title="Apagar">${ic('trash', 'ic-s')}</button></div>`; }).join('');
    if (achadas) return itens;
    const n = L.length;
    return itens + (S.ladoTodas
      ? `<div class="side-conf"><p>Apagar ${n === 1 ? 'a conversa' : `as ${n} conversas`}?</p>
          <div class="side-conf-bts"><button class="btn out" data-a="lado-todas-nao">${ic('x', 'ic-s')}Cancelar</button>
          <button class="btn perigo" data-a="conv-apagar-todas">${ic('trash', 'ic-s')}Apagar</button></div></div>`
      : `<button class="side-todas" data-a="conv-todas-lado">${ic('trash', 'ic-s')}<span>Apagar todas</span></button>`);
  }
  function carregarLista() {
    carregandoLista = true;
    const pinta = () => { carregandoLista = false; if (S.tela === 'conversas' || lateral()) render(); };
    return api.conversas().then(r => { S.ch.lista = r.conversas || []; veio('conversas'); pinta(); })
      .catch(err => { S.ch.lista = S.ch.lista || []; FALTOU.conversas = err; if (S.ch.lista.length) toast(err.message); pinta(); });
  }

  /* ---------- Tirar foto: a câmera aqui dentro, como nos outros apps (em http não abre: dá para escolher a foto) */
  let CAM = null;
  const camOk = () => !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  async function abrirCamera() {
    fecharCamera(true);
    CAM = { status: 'abrindo' };
    history.pushState({ tela: S.tela || '', cam: true, ...(S.cheia ? { cheia: 1 } : {}) }, '');
    pintarCamera();
    if (!camOk()) {
      CAM.status = 'erro';
      CAM.erro = window.isSecureContext === false
        ? 'A câmera não abre aqui. Escolha uma foto.'
        : 'Este navegador não deixa usar a câmera aqui. Dá para tirar a foto pelo celular e escolher.';
      return pintarCamera();
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 }, height: { ideal: 1440 } } });
      if (!CAM) { stream.getTracks().forEach(t => t.stop()); return; }
      Object.assign(CAM, { stream, status: 'ao-vivo' });
      pintarCamera();
      const v = $('#camera video');
      if (v) { v.srcObject = stream; v.play().catch(() => {}); }
    } catch (err) {
      if (!CAM) return;
      const negado = err && (err.name === 'NotAllowedError' || err.name === 'SecurityError');
      CAM.status = 'erro';
      CAM.erro = negado ? 'Sem permissão para usar a câmera. Libere a câmera para o app do Home Assistant nas configurações do celular, ou escolha uma foto.'
        : 'Não consegui abrir a câmera. Você pode escolher uma foto.';
      pintarCamera();
    }
  }
  function pintarCamera() {
    let el = $('#camera');
    if (!CAM) { if (el) el.remove(); return; }
    if (!el) {
      el = document.createElement('div');
      el.id = 'camera'; el.className = 'cam'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Tirar foto');
      el.innerHTML = '<video playsinline muted autoplay></video><div class="cam-ui"></div>';
      document.body.appendChild(el);
    }
    $('.cam-ui', el).innerHTML = `<div class="cam-top"><button class="cam-btn" data-a="cam-fechar" aria-label="Fechar">${ic('x')}</button><span class="cam-titulo">Tirar foto</span><span class="cam-btn vazio"></span></div>
      ${CAM.status === 'erro' ? `<div class="cam-msg">${ic('camera')}<p>${esc(CAM.erro)}</p><button class="btn pri" data-a="cam-galeria">${ic('image', 'ic-s')}Tirar ou escolher foto</button></div>`
        : `<div class="cam-meio"></div><p class="cam-dica">${CAM.status === 'abrindo' ? 'Abrindo a câmera…' : CAM.n ? `${CAM.n} ${CAM.n === 1 ? 'foto' : 'fotos'}. Tire outra ou toque em Pronto` : 'Enquadre e toque no botão'}</p>
      <div class="cam-baixo"><span class="cam-lado">${CAM.ult ? `<img class="cam-ult" src="${CAM.ult}" alt="" width="52" height="52" decoding="async"><b class="cam-n">${CAM.n}</b>` : ''}</span><button class="cam-disparo" data-a="cam-foto" aria-label="Fotografar"${CAM.status !== 'ao-vivo' ? ' disabled' : ''}><span></span></button>
        <span class="cam-lado">${CAM.n ? `<button class="cam-pronto" data-a="cam-fechar">${ic('check', 'ic-s')}Pronto</button>` : ''}</span></div>`}`;
  }
  function fecharCamera(semHistorico) {
    if (!CAM) return;
    if (CAM.stream) CAM.stream.getTracks().forEach(t => t.stop());
    CAM = null;
    pintarCamera();
    if (!semHistorico && history.state && history.state.cam) history.back();
  }
  function camFoto() {
    const v = $('#camera video');
    if (!CAM || !v || !v.videoWidth) return;
    const k = Math.min(1, 1600 / Math.max(v.videoWidth, v.videoHeight));
    const cv = document.createElement('canvas');
    cv.width = Math.round(v.videoWidth * k); cv.height = Math.round(v.videoHeight * k);
    cv.getContext('2d').drawImage(v, 0, 0, cv.width, cv.height);
    try { if (navigator.vibrate) navigator.vibrate(15); } catch (e) { /* ok */ }
    const agora = new Date(), b64 = cv.toDataURL('image/jpeg', 0.86);
    // 1.100.0 (o dono: "Não tem como no chat mandar várias fotos de uma vez?"): a câmera fica aberta para a próxima; o
    // Pronto (ou o X, ou o Voltar) fecha com as fotos tiradas
    if (!poeAnexo({ nome: `Foto ${agora.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}`, b64 })) return camPronto();
    CAM.n = (CAM.n || 0) + 1; CAM.ult = b64;
    render();
    if (S.ch.anexos.length >= MAX_ANEXOS) { toast(`Até ${MAX_ANEXOS} arquivos por mensagem.`); return camPronto(); }
    pintarCamera();
  }
  function camPronto() {
    fecharCamera();
    render();
    if (!noCelular()) setTimeout(() => { const t = $('#ch-txt'); if (t) t.focus(); }, 60);
  }

  function render() {
    const e = S.e;
    if (!e) return;
    refazer = folhaAberta();  // 1.167.0
    if (refazer) return;
    const ativo = document.activeElement && document.activeElement.id;
    const sel = ativo && 'selectionStart' in document.activeElement ? [document.activeElement.selectionStart, document.activeElement.selectionEnd] : null;
    // 1.61.1 (o dono: "quando clico em editar perguntas ele vai lá para o final; não deveria abrir no começo?"): editando as
    // perguntas, a tela fica onde está (cada toque redesenha); ao abrir, o começo do Editar perguntas
    const rapAntes = document.querySelector('.ch-rapidas'), rapTopo = rapAntes ? rapAntes.scrollTop : 0, yAntes = window.scrollY;
    const comMsgs = () => !!document.querySelector('#ch-lista .ch-msg'), tinhaMsgs = comMsgs();
    if (!iaOn(e) && S.tela === 'conversas') S.tela = '';  // 1.52.0: sem a IA, não há conversas
    document.body.dataset.tela = S.tela || (iaOn(e) ? 'conversa' : 'agora');
    acertarHistorico();
    document.body.classList.toggle('lado', lateral());
    pintarLado();
    aplicarCor();
    if (S.tela) $('#app').style.paddingBottom = '';
    const focoApp = !ativo && teclado() ? focoDe($('#app')) : null;  // 1.63.0: um botão com o foco do teclado continua com ele
    $('#app').innerHTML = S.cheia && !S.aberta ? (cabPainel() ? '' : trilho()) : S.tela === 'opcoes' ? opcoes(e) : S.tela === 'sobre' ? sobre(e) : S.tela === 'rondas' ? telaRondas(e) : S.tela === 'relatorio' ? telaRelatorio() : S.tela === 'quadros' ? telaQuadros(e) : S.tela === 'ronda-escolha' ? telaEscolhaRonda() : S.tela === 'ronda-editor' ? telaRondas(e) : S.tela === 'mais' ? telaMais() : S.tela === 'agora' ? telaAgora(e, false) : !iaOn(e) ? telaAgora(e, true) : S.tela === 'conversas' ? telaConversas() : conversa(e);
    pintarJanela(e);  // 1.54.0: a janela por cima da tela
    pintarAdd();  // 1.86.0: o menu do Adicionar (fora do #app)
    aplicarBuscas();  // 1.60.0: a busca rápida filtra o que acabou de ser desenhado
    if (focoApp && !document.querySelector('#janela')) voltarFoco($('#app'), focoApp);
    if (ativo) {
      const el = document.getElementById(ativo);
      if (el && el.focus) el.focus();
      try { if (el && sel && sel[0] != null) el.setSelectionRange(sel[0], sel[1]); } catch (_) { /* um campo sem cursor */ }
    }
    if (!S.tela && iaOn(e)) {
      // 1.19.0: o pé da Conversa cresce (a faixa da ronda, a escolha do cômodo, as perguntas prontas): a lista ganha o
      // espaço dele, para a última mensagem não ficar atrás
      const pe = document.querySelector('.ch-pe'), app = $('#app');
      app.style.paddingBottom = pe && getComputedStyle(pe).position === 'fixed' && pe.offsetHeight > 130 ? (pe.offsetHeight + 20) + 'px' : '';
      const ed = S.ch.editando && document.querySelector('.ch-ed'), rap = document.querySelector('.ch-rapidas');
      if (ed && S.ch.edTopo) {  // acabou de abrir: o começo dele
        S.ch.edTopo = false;
        if (rap && rap.contains(ed)) rap.scrollTop = 0;
        else {  // embaixo do alto da tela, que fica parado
          const cab = document.querySelector('#app > .cab'), alto = cab && getComputedStyle(cab).position === 'sticky' ? cab.getBoundingClientRect().bottom : 0;
          window.scrollTo(0, Math.max(0, ed.getBoundingClientRect().top + window.scrollY - alto - 12));
        }
      } else if (ed) {  // editando: fica onde estava
        if (rap) rap.scrollTop = rapTopo;
        window.scrollTo(0, yAntes);
      } else if (!comMsgs()) {
        // 1.167.0: sem mensagens, o começo: num celular pequeno, a tela ia para o fim das perguntas prontas, com a saudação e
        // os avisos do alto fora da vista
        window.scrollTo(0, tinhaMsgs ? 0 : yAntes);
      } else {
        window.scrollTo(0, document.body.scrollHeight);
        const l = cabPainel() && $('#ch-lista');  // 1.4.0: no lugar da folha, a lista rola dentro do quadro
        if (l) segurarFim(l);
      }
    }
    contarAoPainel();
    lerNovas();  // 1.158.0
    if (S.cheia) ytDesenhar();  // 1.120.0: a Conversa abriu ou recolheu: o YouTube divide o lugar ou fica com ele
    // as abas não cabem num celular estreito e rolam para o lado: a escolhida fica à vista (a tela é redesenhada)
    const aba = document.querySelector('.abas .on');
    if (aba && aba.parentElement) {
      const nav = aba.parentElement, x = aba.offsetLeft - nav.offsetLeft;
      if (x < nav.scrollLeft || x + aba.offsetWidth > nav.scrollLeft + nav.clientWidth) nav.scrollLeft = Math.max(0, x - (nav.clientWidth - aba.offsetWidth) / 2);
    }
    marcarAbas();
    const F = fechadas();
    document.querySelectorAll('#app section.card > .rot[data-dobra]').forEach(r => r.parentElement.classList.toggle('fechada', F.has(r.dataset.dobra)));
    mosaico();  // 1.79.0: os Gráficos no computador
  }
  // 0.16.1 (padrão da família): quando as abas não cabem, a ponta de onde há mais some aos poucos, com uma seta
  // (0.16.2) as abas mudam de largura quando a fonte do app termina de carregar: o tamanho de cada uma é acompanhado
  let olhoAbas = null;
  function marcarAbas() {
    const nav = document.querySelector('.abas-wrap > .abas');
    if (!nav) return;
    const w = nav.parentElement;
    w.classList.toggle('tem-esq', nav.scrollLeft > 2);
    w.classList.toggle('tem-dir', nav.scrollLeft + nav.clientWidth < nav.scrollWidth - 2);
    if (window.ResizeObserver && (!olhoAbas || olhoAbas.nav !== nav)) {
      if (olhoAbas) olhoAbas.ro.disconnect();
      const ro = new ResizeObserver(() => marcarAbas());
      ro.observe(nav);
      nav.querySelectorAll('button').forEach(b => ro.observe(b));
      olhoAbas = { nav, ro };
    }
  }
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => marcarAbas());
  document.addEventListener('scroll', ev => { if (ev.target.classList && ev.target.classList.contains('abas')) marcarAbas(); }, true);
  window.addEventListener('resize', marcarAbas);

  /* ---------- telas: as Opções e o Sobre ocupam uma entrada no histórico cada (o Voltar do celular volta um passo) */
  function abrirTela(t) {
    if (S.tela === t) return;
    pararFala();
    S.busca = {}; S.convAchadas = null;  // 1.60.0: a busca rápida é da tela de onde se saiu
    S.outro = {}; S.num = {};  // 1.159.0: o Outro que não foi salvo também
    S.dadosPedidos = false; S.gBlocosPedidos = false;
    // 1.31.4: a Conversa abre sempre no chat: o que ficou aberto nela (perguntas prontas, Editar perguntas, o menu do clipe) fecha ao sair
    if (t || S.tela === 'ronda-escolha') Object.assign(S.ch, { rondas: null, rapidas: false, editando: null, menu: false });
    S.tela = t;
    // o que a tela nova já abre por cima (a escolha da ronda, vindo do Começar) vai na mesma entrada: um Voltar só
    // 1.31.5: a entrada do painel que acabou de fechar vira a da tela nova (senão sobrava uma entrada vazia no caminho da volta)
    const novo = { tela: t, ...(S.cheia ? { cheia: 1 } : {}), ...(temPainel() ? { painel: 1 } : {}) };
    if (history.state && history.state.painel && !temPainel()) history.replaceState(novo, '');
    else history.pushState(novo, '');
    window.scrollTo(0, 0);
    render();
  }
  /* 1.31.3 (o dono: "algumas telas o voltar volta e outras ele sai do app... o voltar não deveria voltar para a última
     ação?"): tudo que abre por cima da tela (a escolha da ronda, as perguntas prontas, o menu do clipe, uma confirmação)
     ocupa uma entrada do histórico enquanto está aberto; o Voltar do celular fecha isso, em vez de sair do app. A cada
     render o histórico é acertado com o que está aberto: abriu, entra a entrada; fechou pelo botão, ela sai. */
  let VOLTANDO = false;
  let PULAR = false;  // 1.60.0: o history.forward() que o próprio app pediu (a pergunta de sair sem salvar)
  // 1.59.0 (o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de gravar"): o Falar
  // ouvindo (ou entendendo) também ocupa uma entrada; o Voltar para a gravação e joga fora o que foi gravado
  const gravando = () => ['abrindo', 'ouvindo', 'entendendo'].includes(S.ch.fala);
  const temPainel = () => !!((!S.tela && (S.ch.rondas || S.ch.rapidas || S.ch.editando || S.ch.menu)) || S.confirma || S.janela || (S.qd && S.tela === 'quadros') || gravando() || !!S.add || !!S.novo);
  function fecharPaineis() {
    if (gravando()) pararFala();
    Object.assign(S.ch, { rondas: null, rapidas: false, editando: null, menu: false });
    S.confirma = ''; S.importar = null; S.janela = null; S.qd = null;
    S.add = null;  // 1.86.0: o menu do Adicionar (a janela do app decide sozinha: o popstate manda o fechar)
  }
  function acertarHistorico() {
    // 1.97.3: no meio do history.forward() que o próprio app pediu, nada: a entrada de agora ainda é a de baixo, e uma posta
    // sem um toque o Chrome pula no Voltar seguinte. O popstate do forward desenha de novo e acerta
    if (PULAR) return;
    const st = history.state || {};
    if (temPainel() && !st.painel) history.pushState({ ...st, painel: 1 }, '');
    else if (!temPainel() && st.painel && !VOLTANDO) {
      // fechou pelo botão: a entrada sai, mas só depois deste toque, porque ele pode abrir outra coisa com a entrada dela
      // (a câmera, uma tela): aí a de cima fica, e esta sai quando se voltar a ela
      VOLTANDO = true;
      setTimeout(() => {
        if (!temPainel() && history.state && history.state.painel) history.back();
        else VOLTANDO = false;
      }, 0);
    }
  }
  function voltar() {
    // 1.60.0: com um painel aberto por cima da tela, a entrada dele sai junto
    if (S.tela && history.state && history.state.tela) {
      const n = history.state.painel && history.state.tela === S.tela ? 2 : 1;
      if (n === 2) fecharPaineis();
      history.go(-n);
    } else { S.tela = ''; render(); }
  }
  window.addEventListener('popstate', () => {
    if (PULAR) { PULAR = false; render(); return; }  // de volta à entrada do editor: a pergunta aparece (ou some)
    // 1.86.0: o Voltar com a janela de um app aberta: a entrada dela volta (o app pode perguntar se salva) e o app decide; com
    // a pergunta aberta, o Voltar seguinte manda o fechar de novo e o app fecha sem salvar
    if (S.novo && !VOLTANDO && !(history.state && history.state.painel)) {
      PULAR = true;
      history.forward();
      setTimeout(() => { if (PULAR) { PULAR = false; render(); } }, 800);
      pedirFecharNovo();
      return;
    }
    // 1.137.1: com a Prévia do quadro aberta, o Voltar fecha só ela (a entrada do editor volta, como na pergunta de salvar)
    if (S.qdVer && S.qd && !VOLTANDO && !(history.state && history.state.painel)) {
      S.qdVer = false;
      PULAR = true;
      history.forward();
      setTimeout(() => { if (PULAR) { PULAR = false; render(); } }, 800);
      return;
    }
    const st0 = history.state || {};
    if (!VOLTANDO && mudouEditor() && (S.tela === 'ronda-editor' ? st0.tela !== 'ronda-editor' : !st0.painel)) {
      // 1.60.0: saiu do editor com mudanças: volta para a entrada dele e pergunta; 1.66.0 (o dono: "O voltar deve fechar a
      // tela"): com a pergunta aberta, o Voltar fecha o editor sem salvar
      if (S.sair) { descartarEditor(); return; }
      PULAR = true;
      S.sair = true;
      history.forward();
      setTimeout(() => { if (PULAR) { PULAR = false; render(); } }, 800);
      return;
    }
    const meu = VOLTANDO;  // o Voltar que o próprio app pediu (a entrada de um painel já fechado) não fecha o que abriu depois
    VOLTANDO = false;
    if (!meu && S.add && !(history.state && history.state.painel)) {
      // 1.89.2: o Voltar com só o menu do Adicionar aberto fecha o menu, sem desenhar a tela (a Conversa fica onde estava)
      S.add = null;
      const st = history.state || {};
      if (!temPainel() && (st.tela || '') === S.tela && !(CAM && !st.cam) && !(S.cheia && !st.cheia)) { mudouMenu(); return; }
    }
    if (!meu && !(history.state && history.state.painel) && temPainel()) fecharPaineis();  // o Voltar do celular fecha o que estava aberto por cima
    if (CAM && !(history.state && history.state.cam)) { fecharCamera(true); return; }  // o Voltar do celular fecha a câmera
    if (YT.amplo && !(history.state && history.state.ytAmplo)) { ytAmplo(false, true); return; }  // 1.120.0: e volta do Ampliar
    // 1.137.2 (o dono: "o botão voltar não deveria sair da tela cheia, só o esc, pq dai aperto o mouse o botão voltar e ele
    // sai da tela cheia"): o Voltar fica na Tela cheia (a entrada dela volta); sair é pelo Esc e pelo Sair da tela cheia
    if (S.cheia && !(history.state && history.state.cheia)) { voltouNaCheia = Date.now(); history.pushState({ ...(history.state || {}), cheia: 1 }, ''); return; }
    const antes = S.tela;
    S.tela = (history.state && history.state.tela) || '';
    // 1.97.3 (o dono: "quando clico em rondas e fecho ele fica com a cor do ícone como se estivesse com foco ainda"): saindo
    // da escolha da ronda pelo Voltar, a escolha acaba (o botão das Rondas no alto da Conversa ficava aceso)
    if (antes === 'ronda-escolha' && S.tela !== 'ronda-escolha') S.ch.rondas = null;
    window.scrollTo(0, 0);
    render();
    if (S.tela === 'rondas' && !S.rondas) carregarRondas();
    if (S.tela === 'ronda-editor' && !S.ed) { S.tela = 'rondas'; render(); }
    if (S.tela === 'ronda-escolha' && !S.ch.rondas) { S.tela = ''; render(); }  // a escolha não volta pelo Avançar do navegador
    if (!S.tela) S.rondaDaConversa = false;
  });
  function carregarConversa(como = f => f()) {  // como: o semDescer, na leitura que a tela faz sozinha
    return api.conversa().then(r => { veio('conversa'); S.ch.msgs = r.mensagens || []; S.ch.pessoa = r.pessoa || ''; S.ch.ola = r.ola || ''; S.ch.conversa = r.conversa || null; S.ch.ronda = (r.ronda && r.ronda.ativa) || null; S.ch.rondaFeitos = (r.ronda && r.ronda.feitos) || []; como(render); })
      .catch(err => { S.ch.msgs = S.ch.msgs || []; FALTOU.conversa = err; if (S.ch.msgs.length) toast(err.message); como(render); });
  }
  /* ---------- Rondas (1.18.0): um roteiro fixo pelos apps, uma etapa de cada vez, dentro da Conversa. O botão no alto
     abre a escolha (a ronda e o cômodo); em andamento, a faixa em cima da caixa diz a etapa e tem Voltar, Próxima e Sair.
     Cada etapa chega como uma mensagem da IA, que leu o app e faz a pergunta; a resposta segue pela Conversa de sempre. */
  const nAtras = e => ((e.rondas || {}).atrasados || []).length;
  // 1.137.1 (o dono: "deixa igual ao agora do resolvia que mostra a quantidade, dai voce mostra a quantidade de rondas
  // atrasadas"): o número no lugar do ponto, no menu, no botão de cima e no cartão de cada ronda atrasada
  const nAtrasB = n => n ? `<span class="n-atras" aria-hidden="true">${n > 99 ? '99+' : n}</span>` : '';
  /* 1.50.0 (o dono: "não gostei da ideia da ronda abrir na mesma tela do chat, acho que deveria abrir uma tela e daí sim ao
     selecionar a ronda voltar para o chat"): a escolha da ronda é uma tela (Roteiros, 1.158.0 também no celular, com o Voltar para a Conversa); escolhida a
     ronda (ou o cômodo), a Conversa, com a ronda começando. */
  function paraConversa() {
    if (S.tela !== 'ronda-escolha') return;
    // da Conversa: a entrada da escolha sai (o Voltar seguinte não volta para ela); do Mais › Rondas: vira a da Conversa
    const st = history.state || {};
    if (S.rondaDaConversa && st.tela === 'ronda-escolha') history.back();
    else history.replaceState(S.cheia ? { cheia: 1 } : null, '');
    S.tela = '';
  }
  function telaEscolhaRonda() {
    return `${topoTela('Roteiros', S.rondaDoLado && lateral() ? '' : 'Conversa')}${S.ch.rondas ? blocoRondas(true) : ''}`;
  }
  async function abrirRondas(de) {
    const c = S.ch;
    S.rondaDaConversa = de === 'lado' ? false : true;  // 1.62.0: da barra lateral, escolhida a ronda, a entrada vira a da Conversa
    S.rondaDoLado = de === 'lado';
    abrirTela('ronda-escolha');
    Object.assign(c, { rondas: { aberto: true, lista: null, livre: '' }, rapidas: false, editando: null, menu: false });
    veio('escolha');
    render();
    await lerEscolhaRondas();
  }
  // 1.57.0: a lista das rondas (e os apps ligados que não responderam agora); o Tentar de novo lê outra vez
  async function lerEscolhaRondas() {
    const c = S.ch;
    try { const r = await api.rondas(); veio('escolha'); if (c.rondas) { c.rondas.lista = r.rondas || []; c.rondas.mudos = r.sem_resposta || []; guardarRondas(r); } }
    catch (err) { if (c.rondas) { c.rondas.lista = []; FALTOU.escolha = err; } }  // 1.158.0: a tela ficava vazia, só com o título
    render();
  }
  async function rondaPasso(corpo) {
    const c = S.ch;
    if (c.enviando) return;
    c.rondas = null; c.enviando = true;
    if (corpo.acao !== 'sair') c.msgs = (c.msgs || []).concat([{ papel: 'eu', texto: corpo.rotulo || 'Ronda', ronda: true }]);
    const troca = c.troca;
    render();
    try {
      const r = await chMandar('ronda', { acao: corpo.acao, ronda: corpo.ronda, onde: corpo.onde });
      if (c.troca === troca) {
        c.msgs = r.mensagens || [];
        c.conversa = r.conversa || null;
      }
      c.ronda = (r.ronda && r.ronda.ativa) || null;
      guardarRondas(r.ronda);
      c.lista = undefined;
      // 1.50.0: concluída, a conversa fica com a conclusão; o próximo cômodo, pelo botão das Rondas (a escolha é uma tela)
    } catch (err) {
      if (corpo.acao !== 'sair' && c.troca === troca) c.msgs = c.msgs.slice(0, -1);
      toast(err.message);
    }
    c.enviando = false;
    render();
    armarRecolher();
  }
  function guardarRondas(r) {
    if (!r) return;
    const c = S.ch;
    c.rondaFeitos = r.feitos || c.rondaFeitos || [];
    if (r.ultimas) c.rondaUltimas = r.ultimas;
    if (r.ultimas_de) c.rondaUltimasDe = r.ultimas_de;
    if (r.pulos) c.rondaPulos = r.pulos;  // 1.138.0
    if (r.prazos && S.e && S.e.rondas) S.e.rondas.prazos = r.prazos;
    if (r.atrasados) { c.rondaAtrasados = r.atrasados; if (S.e && S.e.rondas) Object.assign(S.e.rondas, { atrasados: r.atrasados, atrasados_de: r.atrasados_de || [] }); }
  }
  const rondasOn = e => !!(e && e.rondas && e.rondas.ligado);
  const iaOn = e => !!e && e.ia_on !== false;  // 1.52.0: sem a IA, some a Conversa (o app abre no Agora)
  const haDias = d => d == null ? 'nunca' : d === 0 ? 'hoje' : d === 1 ? 'ontem' : `há ${d} dias`;
  function blocoRondas(tela) {
    const R = S.ch.rondas, E = (S.e && S.e.rondas) || {};
    if (!R.lista) return `<section class="card"><p class="vazio">Carregando…</p></section>`;
    if (FALTOU.escolha) return cardDeNovo('escolha', 'Não consegui abrir as rondas. ');
    if (!R.lista.length) return `<section class="card"><p class="vazio">Nenhuma ronda disponível. ${LIGAR_APPS}</p></section>`;
    // 1.32.0: cada ronda com as últimas vezes, o prazo e os atrasados dela. Verde é o que está em dia: feito hoje ou, com o
    // aviso ligado, dentro do prazo (1.31.5: feito há 2 dias num prazo de 30)
    const lado = (r, n) => {
      const ult = (S.ch.rondaUltimasDe || {})[r.id] || {}, prazo = (E.prazos || {})[r.id] || 0, d = ult[n];
      // 1.138.0: a ronda pulada conta o prazo do dia do pulo; o «feita há…» continua o da última vez feita
      const pul = ((S.ch.rondaPulos || {})[r.id] || {})[n], pulou = pul != null && (d == null || pul < d), de = pulou ? pul : d;
      const emDia = de === 0 || (prazo > 0 && de != null && de <= prazo);
      const atras = (E.atrasados_de || []).some(a => a.ronda === r.id && a.onde === n);
      return { cls: `${emDia ? ' feito' : ''}${atras ? ' atrasado' : ''}`, icone: emDia ? ic('check', 'ic-s') : atras ? ic('alert', 'ic-s') : '',
        // 1.57.3 (o dono: "botão verde escrito começar e hoje não quer dizer nada"): «feita hoje», «feita há 3 dias»
        quando: Object.keys(ult).length || pulou ? `<small>${pulou ? 'pulada ' + haDias(pul) : d == null ? 'nunca feita' : 'feita ' + haDias(d)}</small>` : '',
        hoje: d === 0, vence: prazo > 0 && de === prazo && d !== 0 };
    };
    // 1.138.0 (o dono: "ter a opção de pular uma ronda quando ela vence no dia de hoje"): o prazo volta a contar de hoje, sem
    // fazer a ronda; numa ronda por cômodo, os cômodos que vencem hoje
    const pular = r => {
      const vencem = r.livre ? [] : r.sem_onde ? (lado(r, '').vence ? [''] : []) : r.onde.filter(n => lado(r, n).vence);
      if (!vencem.length) return '';
      const rot = r.sem_onde ? 'Pular esta vez' : vencem.length === 1 ? `Pular ${esc(vencem[0])} desta vez` : `Pular os ${vencem.length} cômodos desta vez`;
      return `<div class="dados-acoes ronda-pular"><button class="btn out" data-a="ronda-pular" data-v="${esc(r.id)}" data-onde="${esc(JSON.stringify(vencem))}">${ic('calendar', 'ic-s')}${rot}</button></div>`;
    };
    // 1.57.0 (o dono: "cadê a seleção dos cômodos?"): um app ligado que não respondeu agora fica dito, com o Tentar de novo
    const mudos = R.mudos || [];
    const aviso = mudos.length ? `<div class="card ronda-mudos"><p>${ic('alert', 'ic-s')}<span>${esc(mudos.join(', ').replace(/, ([^,]*)$/, ' e $1'))} ${mudos.length > 1 ? 'não responderam' : 'não respondeu'} agora: as perguntas ${mudos.length > 1 ? 'deles' : 'dele'} ficam de fora.</span></p>
        <button class="btn out" data-a="rondas-de-novo">${ic('refresh', 'ic-s')}Tentar de novo</button></div>` : '';
    // 1.61.0 (o dono: "opção de busca aqui também"): o campo no alto procura pelo nome da ronda e do cômodo
    const nOps = R.lista.reduce((n, r) => n + (r.sem_onde || r.livre ? 1 : r.onde.length), 0);
    // 1.66.1 (o dono: "Cadê a opção de abrir e fechar tudo?"): ao lado da busca; sem ela, no fim de uma linha
    const dobrar = dobrarTudoB('.ch-ronda-op > .rot', '.ch-ronda-esc.tela');
    // 1.158.0: na tela, o aviso e a busca ficam antes da lista (a seta para baixo vai da busca aos roteiros)
    const alto = `${aviso}${tela && nOps > 3 ? campoBusca('escolha', 'Procurar ronda ou cômodo', dobrar) : tela ? `<div class="dobrar-linha">${dobrar}</div>` : ''}`;
    return `${tela ? alto : ''}<div class="ch-ronda-esc${tela ? ' tela" data-resultados' : '"'}>${tela ? '' : alto}${R.lista.map(r => `<section class="card ch-ronda-op${r.sem_onde || r.livre ? '' : ' com-onde'}" id="esc-${esc(r.id)}" data-bq-grupo="escolha">
        ${(n => cab('ronda', esc(r.nome), n ? `<span class="n-atras" role="img" aria-label="${r.sem_onde ? 'Atrasada' : `${n} ${n === 1 ? 'cômodo atrasado' : 'cômodos atrasados'}`}" title="${r.sem_onde ? 'Atrasada' : `${n} ${n === 1 ? 'cômodo atrasado' : 'cômodos atrasados'}`}">${n}</span>` : '', esc(r.nome)))((E.atrasados_de || []).filter(a => a.ronda === r.id).length)}${r.resumo ? `<p class="lead ch-ronda-obj">${esc(r.resumo)}</p>` : ''}<p class="ch-ronda-res">${esc([...new Set(r.etapas.map(x => x.grupo))].join(' › '))} · ${r.etapas.length} ${r.etapas.length === 1 ? 'pergunta' : 'perguntas'}</p>
        ${r.sem_onde ? (L => `<div class="ch-ronda-onde um"><button class="btn out${L.cls}" data-resultado data-a="ronda-ir" data-v="${esc(r.id)}" data-sem="1"${bqAttr('escolha', r.nome, r.resumo || '')}>${L.icone || ic('chev', 'ic-s')}<span>${L.hoje ? 'Fazer de novo' : 'Começar'}${L.quando}</span></button></div>`)(lado(r, ''))
          : r.livre ? `<div class="ch-ed-nova"${bqAttr('escolha', r.nome)}><input id="ch-ronda-onde" class="inp" maxlength="60" placeholder="Qual cômodo?" aria-label="Cômodo" enterkeyhint="done" value="${esc(R.livre || '')}">
            <button class="btn pri" data-resultado data-a="ronda-ir" data-v="${esc(r.id)}">${ic('check', 'ic-s')}Começar</button></div>`
          : `<div class="ch-ronda-onde">${r.onde.map(n => (L => `<button class="btn out${L.cls}" data-resultado data-a="ronda-ir" data-v="${esc(r.id)}" data-onde="${esc(n)}"${bqAttr('escolha', r.nome, n)}>${L.icone}<span>${esc(n)}${L.quando}</span></button>`)(lado(r, n))).join('')}</div>`}${pular(r)}
      </section>`).join('')}</div>`;
  }
  // 1.111.0 (o dono, com a Rotina da casa da CronologIA: "deixa aquela mesma vibe ali do 3/5 do remédios… isso vale para
  // todos esses cards que tem quantidade X de X"): o anel dos Remédios de hoje, com «n/total» no meio
  function anel(feitos, total, tom = '') {
    const c = 2 * Math.PI * 15, v = total ? Math.min(1, feitos / total) : 1, rot = `${feitos}/${total}`;
    return `<span class="anel${tom ? ' ' + tom : v >= 1 ? ' ok' : ''}${rot.length > 5 ? ' longo' : ''}" role="img" aria-label="${feitos} de ${total}"><svg viewBox="0 0 36 36" aria-hidden="true"><circle class="a-bg" cx="18" cy="18" r="15"/>${v > 0 ? `<circle class="a-fg" cx="18" cy="18" r="15" stroke-dasharray="${(v * c).toFixed(2)} ${c.toFixed(2)}"/>` : ''}</svg><b>${rot}</b></span>`;
  }
  function faixaRonda() {
    const r = S.ch.ronda;
    if (!r) return '';
    const ult = r.n >= r.total;
    return `<div class="ch-ronda" role="group" aria-label="${esc(r.nome)}">
        <p class="ch-ronda-t">${anel(r.n, r.total)}<b>${esc(r.onde || r.nome.replace(/^Ronda d[aeo] /, ''))}</b><span>${esc(r.grupo)}: ${esc(r.etapa)}</span>
          <button class="bt-icone" data-a="ronda-sair" aria-label="Sair da ronda" title="Sair da ronda">${ic('x', 'ic-s')}</button></p>
        <div class="ch-ronda-bts"><button class="btn out" data-a="ronda-voltar"${r.n <= 1 || S.ch.enviando ? ' disabled' : ''}>${ic('back', 'ic-s')}Voltar</button>
          <button class="btn pri" data-a="ronda-proxima"${S.ch.enviando ? ' disabled' : ''}>${ic(ult ? 'check' : 'chev', 'ic-s')}${ult ? 'Concluir' : 'Próxima'}</button></div></div>`;
  }
  // 1.99.0: no app do Home Assistant no Android, o Escolher fotos é de uma em uma (escolhendo várias, ele não entrega nenhuma)
  // 1.100.0: o Escolher arquivo também escolhe vários; no app do Android, os dois de um em um, com o Adicionar mais embaixo
  if (/Home Assistant\//.test(navigator.userAgent) && /Android/.test(navigator.userAgent)) ['ch-galeria', 'ch-arquivo'].forEach(id => { const g = document.getElementById(id); if (g) g.multiple = false; });
  // 1.99.0 (o dono: "as imagens que eu mando no correria não podem ir para os apps?"): até 6 fotos (ou arquivos) por mensagem
  const MAX_ANEXOS = 6;
  function poeAnexo(a) {
    if (S.ch.anexos.length >= MAX_ANEXOS) { toast(`Até ${MAX_ANEXOS} arquivos por mensagem.`); return false; }
    S.ch.anexos.push(a);
    return true;
  }
  // a foto com até 1600 px, em JPEG (como a da câmera); a que não abre fica como veio
  function encolher(b64) {
    return new Promise(ok2 => {
      const im = new Image();
      im.onload = () => {
        try {
          const e = Math.min(1, 1600 / Math.max(im.naturalWidth, im.naturalHeight));
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(im.naturalWidth * e)); cv.height = Math.max(1, Math.round(im.naturalHeight * e));
          cv.getContext('2d').drawImage(im, 0, 0, cv.width, cv.height);
          ok2(cv.toDataURL('image/jpeg', 0.86));
        } catch (err) { ok2(b64); }
      };
      im.onerror = () => ok2(b64);
      im.src = b64;
    });
  }
  // 1.26.0: a miniatura da foto (96 px, JPEG), para a conversa mostrar qual foto foi; um PDF ou uma foto que não abre: nenhuma
  function miniatura(b64) {
    return new Promise(ok2 => {
      if (!/^data:image\//.test(String(b64 || ''))) return ok2('');
      const im = new Image();
      im.onload = () => {
        try {
          const l = 96, e = Math.min(1, l / Math.max(im.naturalWidth, im.naturalHeight));
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(im.naturalWidth * e)); cv.height = Math.max(1, Math.round(im.naturalHeight * e));
          cv.getContext('2d').drawImage(im, 0, 0, cv.width, cv.height);
          ok2(cv.toDataURL('image/jpeg', 0.7));
        } catch (err) { ok2(''); }
      };
      im.onerror = () => ok2('');
      im.src = b64;
    });
  }

  // 1.27.0: enquanto a IA trabalha, a tela pergunta o passo de agora («Consultando o InventarIA…») e escreve ao lado dos pontos
  let relogioPasso = 0;
  function seguirPasso(liga) {
    clearInterval(relogioPasso);
    S.ch.passo = '';
    if (!liga) return;
    relogioPasso = setInterval(() => {
      pedir('conversa/passo', { cache: 'no-store', priority: 'low' }).then(r => {
        if (!S.ch.enviando) return;
        S.ch.passo = r.passo || '';
        const e = $('#ch-passo');
        if (e) e.textContent = S.ch.passo;
      }).catch(() => {});
    }, 900);
  }

  // A revisão: a conversa da tela mudou (Nova conversa, abrir, apagar) com uma resposta a caminho: o servidor grava a resposta na
  // conversa em que a pergunta foi feita, e a tela não a desenha por cima da que está aberta agora
  function trocou() { S.ch.troca = (S.ch.troca || 0) + 1; }

  /* 1.160.2 (a revisão final): a resposta que se perde no caminho (o celular bloqueou com a IA pensando, a rede trocou, o túnel cortou
     a espera): o servidor já fez o que foi pedido e guardou. A tela manda de novo, com o mesmo número, e ele faz uma vez só (o
     uma_vez.py): a mensagem não entra em dobro, e a ronda não pula etapa. Se nem assim vier, o texto volta para o campo, e o Enviar
     leva o mesmo número. Trocou de conversa no meio: não manda mais (iria para a conversa nova) */
  const CH_ESPERAS = [600, 1800, 4000];
  let chPerdida = null;  // {oQue, pedido}: o que ficou sem resposta
  async function chMandar(rota, corpo) {
    const c = S.ch, troca = c.troca;
    const oQue = JSON.stringify([rota, c.conversa, corpo], (k, v) => (typeof v === 'string' && v.length > 4000 ? v.length + v.slice(-80) : v));  // um arquivo, pelo tamanho e o fim
    const pedido = chPerdida && chPerdida.oQue === oQue ? chPerdida.pedido : Date.now().toString(36) + Math.random().toString(36).slice(2);
    for (let i = 0; ; i++) {
      try {
        const r = await api.post(rota, { ...corpo, pedido });
        chPerdida = null;
        return r;
      } catch (err) {
        chPerdida = err.caiu ? { oQue, pedido } : null;
        if (!err.caiu || err.message === SEM_SESSAO || i >= CH_ESPERAS.length || c.troca !== troca) throw err;
        await new Promise(foi => setTimeout(foi, CH_ESPERAS[i]));
      }
    }
  }

  async function enviarConversa(texto, para, desfazer) {
    const c = S.ch;
    texto = String(texto == null ? c.texto : texto).trim();
    if ((!texto && !c.anexos.length) || c.enviando) return;
    if (S.cheia && !c.anexos.length && ehCupomNfce(texto)) {
      c.texto = '';
      render();
      abrirCupomNfce(texto, true);
      return;
    }
    const anexos = c.anexos, ult = (c.msgs || []).filter(m => !m.gov).pop();  // 1.170.0: o e-mail que chegou depois não tira o código
    const mudanca = ult && ult.confirmar && ult.mudanca;  // 1.158.0: o Sim diz de qual mudança é (a mesma pessoa em duas telas)
    c.enviando = true;
    for (const a of anexos) if (!a.mini) a.mini = await miniatura(a.b64);
    const nome = anexos.length === 1 ? anexos[0].nome : anexos.length ? `${anexos.length} ${anexos.every(a => /^data:image\//.test(a.b64)) ? 'fotos' : 'arquivos'}` : '';
    c.msgs = (c.msgs || []).concat([{ papel: 'eu', texto, anexo: nome, mini: anexos.length ? anexos[0].mini : '', ...(anexos.length > 1 ? { minis: anexos.map(a => a.mini).filter(Boolean) } : {}) }]);
    c.texto = ''; c.anexos = []; c.enviando = true;
    const troca = c.troca;  // a revisão: trocou de conversa no meio, a resposta fica na de antes (o servidor) e não vem para esta
    render();
    try {
      seguirPasso(true);
      // 1.99.0: as fotos vão todas juntas (até 6); uma só continua como antes
      const r = await chMandar('conversa', { texto, ...(anexos.length === 1 ? { anexo: anexos[0] } : anexos.length ? { anexos } : {}), ...(para ? { para } : {}), ...(desfazer ? { desfazer: true } : {}), ...(mudanca ? { mudanca } : {}) });
      if (r.aviso) toast(r.aviso);
      if (c.troca === troca) {
        c.msgs = r.mensagens || [];
        c.conversa = r.conversa || null;
        if (r.ronda) c.ronda = r.ronda.ativa || null;
      }
      c.lista = undefined;  // a lista muda (a conversa nova entra, a de agora sobe)
    } catch (err) {
      if (c.troca === troca) { c.msgs = c.msgs.slice(0, -1); c.texto = texto; c.anexos = anexos; }
      toast(err.message);
    }
    c.enviando = false;
    if (c.troca === troca) lerNovas(true);  // 1.158.0: a pessoa viu a resposta chegar: lida, mesmo que saia na hora
    seguirPasso(false);
    render();
    armarRecolher();
    ytPedido();  // 1.120.0: «toca no YouTube…» abre na hora
  }

  // na conversa, só redesenha quando muda o que ela mostra (um pedido para conectar, os apps): assim a lista não pula
  const assinatura = e => (S.tela ? JSON.stringify(e) : JSON.stringify([(e.mcp || {}).pedidos, e.apps.map(a => [a.app, a.anexos, a.guarda]), e.painel, e.dados, linhaGoogle(e), itensGov(e)]));
  /* 1.167.0: a leitura de cada poucos segundos que saiu antes de uma mudança e chegou depois traz o que havia antes dela: a chave que
     a pessoa acabou de ligar voltava atrás até a leitura seguinte. Essa não vale, e a tela lê de novo */
  let mudouEm = 0;
  // 1.170.0: os e-mails do governo que chegaram só vêm na leitura e nos botões deles: na resposta de uma chave, valem os de antes
  const mudou = e => { if (e.emails && !e.emails.itens) e.emails.itens = itensGov(S.e); S.e = e; mudouEm = Date.now(); };
  async function carregar() {
    const saiu = Date.now(), c = S.ch;
    try {
      const { nao_lidas: novas = {}, ...e } = await api.get();
      if (saiu < mudouEm) return carregar();
      const outro = !S.e || assinatura(e) !== assinatura(S.e);
      // 1.158.0: o que a pessoa não leu; a leitura que saiu antes de a tela marcar uma mensagem como lida não vale
      const mudaram = !c.lendo && saiu >= (c.lidaEm || 0) && JSON.stringify(novas) !== JSON.stringify(c.novas);
      if (mudaram) c.novas = novas;
      // o que chegou embaixo da última mensagem (um pedido de conexão, os dados que não abriram) é para ver já: a tela vai até lá
      const noFim = x => pendentes(x) + avisoDados(x), parada = !!S.e && (!noFim(e) || noFim(e) === noFim(S.e));
      S.e = e; veio('abertura');
      if (outro) (parada ? semDescer : f => f())(render);
      if (mudaram) { pintarNovas(); lerNovas(); }
      religar();
    } catch (err) {
      if (S.e) return;
      FALTOU.abertura = err;
      $('#app').innerHTML = `<div class="boot">${deNovo('abertura', err.caiu ? '' : 'Não consegui abrir o CorrerIA. ')}</div>`;
    }
  }
  async function acao(rota, corpo, msg) {
    try {
      const r = await api.post(rota, corpo);
      if (r && r.versao) mudou(r);
      if (rota === 'config') { S.agEm = 0; veio('agora'); }  // 1.53.0: o Agora lê de novo assim que se volta a ele (o servidor também limpa o dele)
      if (msg) toast(msg);
      render();
      return r;
    } catch (err) {
      toast(err.message);
      return null;
    }
  }

  /* ---------- toques */
  /* 1.68.0 (o dono: "essa opção de subir e descer é muito ruim, nossos apps tem o padrão de arrastar e soltar para que eu
     possa rapidamente trocar as ordens, substituir em todos os apps onde está assim"): arrastar e soltar pela alça, como os
     itens de uma lista do ResolvIA (o _dragStart). A alça (alca) é o .grip com o data-arrasta do grupo; a linha é o pai mais
     perto com o data-ordem (o índice dela na lista que se grava); as linhas do mesmo grupo e do mesmo pai abrem espaço e o
     soltar chama o soltou(grupo, de, para). Pelo ponteiro: o dedo e o mouse. */
  function alca(grupo, nome) {
    return `<button type="button" class="bt-icone grip" data-arrasta="${grupo}" tabindex="-1" aria-label="Arrastar ${esc(nome)}" title="Arrastar para mudar a ordem">${ic('grip-vertical')}</button>`;
  }
  function rolante(el) {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const o = getComputedStyle(p).overflowY;
      if ((o === 'auto' || o === 'scroll') && p.scrollHeight > p.clientHeight) return p;
    }
    return document.scrollingElement || document.documentElement;
  }
  function arrastar(ev, grip) {
    const linha = grip.closest('[data-ordem]');
    if (!linha || ev.button > 0) return;
    const g = grip.dataset.arrasta;
    const linhas = [...linha.parentElement.children].filter(x => x.hasAttribute('data-ordem') && x.querySelector(`.grip[data-arrasta="${g}"]`));
    const de = linhas.indexOf(linha);
    if (de < 0 || linhas.length < 2) return;
    ev.preventDefault();
    const sc = rolante(linha), doc = sc === (document.scrollingElement || document.documentElement), sc0 = sc.scrollTop;
    const rects = linhas.map(r => r.getBoundingClientRect()), meios = rects.map(r => r.top + r.height / 2 + sc0);
    // 1.167.0: os vizinhos abrem o espaço da linha levada (a altura dela e o vão), não o deles: com um nome de duas linhas, encostava
    const passo = rects[de].height + (de ? rects[de].top - rects[de - 1].bottom : rects[1].top - rects[0].bottom);
    const maximo = sc.scrollHeight - sc.clientHeight;  // medido antes: a linha que passa do fim faria a janela crescer
    const st = { y: ev.clientY, ly: ev.clientY, alvo: de, raf: 0 };
    try { grip.setPointerCapture(ev.pointerId); } catch (e) { /* sem captura */ }
    linha.classList.add('arrastando');
    linhas.forEach((r, i) => i !== de && r.classList.add('abrindo'));
    const pos = () => {
      const d = st.ly - st.y + (sc.scrollTop - sc0);
      linha.style.transform = `translateY(${d}px)`;
      let t = 0;
      for (let i = 0; i < linhas.length; i++) if (i !== de && meios[i] < meios[de] + d) t += 1;
      st.alvo = t;
      linhas.forEach((r, i) => {
        if (i === de) return;
        const vai = de < t && i > de && i <= t ? -1 : t < de && i >= t && i < de ? 1 : 0;
        r.style.transform = vai ? `translateY(${vai * passo}px)` : '';
      });
    };
    const rolar = () => {  // perto da borda de cima ou de baixo, a tela (ou a janela) rola sozinha
      const pe = !doc && sc.querySelector(':scope > .jn-pe');  // 1.166.0: o fim da janela é em cima dos botões presos
      const box = doc ? { top: 0, bottom: innerHeight } : { top: sc.getBoundingClientRect().top, bottom: (pe || sc).getBoundingClientRect()[pe ? 'top' : 'bottom'] }, borda = 70;
      // 1.167.0: só para o lado em que a linha foi: pegar a que já está na borda não rola nada
      const alto = Math.min(st.y, box.top + borda), baixo = Math.max(st.y, box.bottom - borda);
      const dy = st.ly < alto ? -Math.ceil((alto - st.ly) / 6) : st.ly > baixo ? Math.ceil((st.ly - baixo) / 6) : 0;
      const vai = Math.max(0, Math.min(maximo, sc.scrollTop + dy));
      if (dy && vai !== sc.scrollTop) { sc.scrollTop = vai; pos(); }
      st.raf = requestAnimationFrame(rolar);
    };
    st.raf = requestAnimationFrame(rolar);
    const mover = e => { st.ly = e.clientY; pos(); };
    const fim = () => {
      cancelAnimationFrame(st.raf);
      grip.removeEventListener('pointermove', mover); grip.removeEventListener('pointerup', fim); grip.removeEventListener('pointercancel', fim);
      linhas.forEach(r => { r.style.transform = ''; r.classList.remove('arrastando', 'abrindo'); });
      if (st.alvo !== de) soltou(g, Number(linha.dataset.ordem), Number(linhas[st.alvo].dataset.ordem));
    };
    grip.addEventListener('pointermove', mover); grip.addEventListener('pointerup', fim); grip.addEventListener('pointercancel', fim);
  }
  const moverEm = (arr, de, para) => { const [x] = arr.splice(de, 1); arr.splice(para, 0, x); };
  async function soltou(g, de, para) {
    if (g === 'qd') {  // os quadros: dentro do bloco (a lista toda guarda a ordem)
      const ls = S.e.quadro.listas;
      if (!ls[de] || !ls[para]) return;
      await mudarQuadro({ mover: ls[de].id, para: ls[para].id, depois: de < para }, 'Salvo');
    } else if (g === 'qds' && S.qd) { moverEm(S.qd.sensores, de, para); render(); }  // os sensores do quadro na janela
    else if (g === 'rd' && S.ed) { moverEm(S.ed.etapas, de, para); render(); }  // as etapas da ronda no editor
    else if (ORDEM[g]) {  // 1.140.0: a Ordem dos cartões dos Gráficos; 1.166.0: e a do Relatório
      const O = ORDEM[g], ids = O.rows(S.e).map(r => r.id);
      if (!ids[de] || !ids[para]) return;
      const ordem = ordemInteira(ids, O.de(S.e).ordem || []);
      moverEm(ordem, ordem.indexOf(ids[de]), ordem.indexOf(ids[para]));
      await acao('config', { [O.ordem]: ordem }, 'Salvo');
    }
  }
  document.addEventListener('pointerdown', ev => {
    const g = ev.target && ev.target.closest && ev.target.closest('.grip[data-arrasta]');
    if (g) arrastar(ev, g);
  });
  document.addEventListener('click', async ev => {
    const rot = ev.target.closest('.rot[data-dobra]');
    if (rot && !ev.target.closest('button, a, input')) return dobrar(rot);
    if (ev.target.id === 'janela') { fecharJanela(); return; }  // 1.54.0: o toque no fundo fecha a janela
    if (ev.target.id === 'nv-menu') { fecharMenu(); return; }  // 1.86.0: o toque fora do menu do Adicionar
    if (ev.target.id === 'nv-janela') { pedirFecharNovo(); return; }  // e fora da janela do app (o app decide)
    const campo = ev.target.closest('.dobra-campo[data-campo]');
    if (campo && !ev.target.closest('a')) { ev.preventDefault(); return dobrarCampo(campo); }
    const el = ev.target.closest('[data-a]');
    if (!el || el.disabled) return;
    // 1.109.0: o Adicionar das Rondas e dos Quadros faz a Nova ronda e o Novo quadro (o data-aqui, com o data-v vazio)
    const a = el.dataset.a === 'adicionar' && el.dataset.aqui ? el.dataset.aqui : el.dataset.a;
    if (a === 'conferir') {
      const r = await acao('conferir', {}, null);
      if (r && r.conta) toast('Conferido com a Meta');
    } else if (a === 'ligado') {
      await acao('config', { ligado: !S.e.config.ligado }, S.e.config.ligado ? 'Respostas pausadas' : 'Respondendo');
    } else if (a === 'whatsapp') {  // 0.17.0: liga e desliga o WhatsApp, como o conector MCP
      await acao('config', { whatsapp: !S.e.config.whatsapp }, S.e.config.whatsapp ? 'WhatsApp desligado' : 'WhatsApp ligado');
    } else if (a === 'tunel') {  // 1.13.0: o túnel da Cloudflare
      const on = !!(S.e.webhook && S.e.webhook.tunel && S.e.webhook.tunel.ligado);
      await acao('config', { tunel: !on }, on ? 'Túnel desligado' : 'Túnel ligado');
    } else if (a === 'mcp') {
      await acao('config', { mcp: !S.e.mcp.ligado }, S.e.mcp.ligado ? 'Conector desligado' : 'Conector ligado');
    } else if (a === 'ia-verificar') {  // a lista das IAs de novo e esquece o erro da última chamada
      if (await acao('ia/verificar', {})) toast((($('#ia .status b') || {}).textContent || 'Pronta para conversar').trim());  // 1.137.0: o resultado, não «Verificado»
    } else if (a === 'fala-verificar') {  // 1.38.0: os motores de fala para texto de novo
      if (await acao('fala/verificar', {})) toast((($('#falar .status b') || {}).textContent || 'Pronto para ouvir').trim());
    } else if (a === 'casa') {
      const on = !!(S.e.casa && S.e.casa.ligado);
      await acao('config', { casa: !on }, on ? 'Casa desligada' : 'Casa ligada');
    } else if (a === 'recolher' || a === 'apagar-dias' || a === 'google-cada' || a === 'gov-minutos' || a === 'tempo-salvar') {  // 1.159.0: com o Outro (TEMPOS)
      const k = el.dataset.k, T = TEMPOS[k], id = 'tempo-' + k, campo = $('#' + id);
      if (el.dataset.v === 'outro') {  // só abre o campo: nada muda até o Salvar
        S.outro[k] = true; render();
        const i = $('#' + id); if (i) i.focus({ preventScroll: true });
        return;
      }
      const v = Number(a === 'tempo-salvar' ? campo && campo.value : el.dataset.v), n = a === 'tempo-salvar' ? v * (T.vezes || 1) : v;
      if (a === 'tempo-salvar' && !(v >= 1 && v <= T.max)) { recusar(campo); toast(`De 1 a ${T.max} ${T.uns[1]}.`); return; }
      const dito = T.dito(T.vezes && a !== 'tempo-salvar' ? T.nomes[n] : v && `${v} ${T.uns[v === 1 ? 0 : 1]}`);
      if (!await (T.gravar ? T.gravar(n, dito) : acao('config', { [k]: n }, dito))) return;  // não gravou: o que se escreveu fica
      delete S.outro[k]; delete S.num[id];
      if (k === 'apagar_dias') S.ch.lista = undefined;
      render();
      if (teclado() && document.activeElement === document.body) { const c = $(`[data-k="${k}"][aria-checked="true"]`); if (c) c.focus({ preventScroll: true }); }  // o número era um dos prontos: o Outro fechou
    } else if (a === 'ia-ligar') {  // 1.50.0
      const liga = S.e.ia_on === false;
      if (!liga) { Object.assign(S.ch, { rondas: null, ronda: null, rapidas: false, editando: null, menu: false }); pararFala(); }
      await acao('config', { ia_on: liga }, liga ? 'IA ligada' : 'IA desligada');
    } else if (a === 'cheia-ligar') {  // 1.50.0: a Tela cheia liga e desliga (desligada de início)
      const liga = !S.e.cheia;
      if (!liga && S.cheia) cheia(false);
      await acao('config', { cheia: liga }, liga ? 'Tela cheia ligada' : 'Tela cheia desligada');
    } else if (a === 'rondas-ligar') {  // 1.50.0: as Rondas ligam e desligam (desligadas de início)
      const liga = !(S.e.rondas && S.e.rondas.escolha);
      if (!liga) { S.ch.rondas = null; S.ch.ronda = null; }
      await acao('config', { rondas_on: liga }, liga ? 'Rondas ligadas' : 'Rondas desligadas');
      S.rondas = null; S.rondasPedidas = false;
    } else if (a === 'qd-ligar') {  // 1.47.0: o Quadro da Tela cheia
      const liga = !S.e.quadro.ligado; S.qd = null;
      await mudarQuadro({ ligado: liga }, liga ? 'Quadro ligado' : 'Quadro desligado');
    } else if (a === 'qd-mapa') {  // 1.168.0
      irAoBloco(el.dataset.v);
    } else if (a === 'qd-tempo') {
      S.qdOutro = { ...(S.qdOutro || {}), [el.dataset.b]: false }; delete S.num['qd-outro-' + el.dataset.b];
      await mudarQuadro({ trocas: { [el.dataset.b]: Number(el.dataset.v) } }, 'Salvo');
    } else if (a === 'qd-tempo-outro') {  // 1.59.0: o Outro abre o campo dos segundos
      S.qdOutro = { ...(S.qdOutro || {}), [el.dataset.b]: true }; render();
      const i = $(`#qd-outro-${el.dataset.b}`); if (i) i.focus();
    } else if (a === 'qd-tempo-salvar') {
      const n = Number(($(`#qd-outro-${el.dataset.b}`) || {}).value);
      if (!Number.isInteger(n) || n < 5 || n > 3600) { toast('Escolha de 5 a 3600 segundos.'); return; }
      if (await mudarQuadro({ trocas: { [el.dataset.b]: n } }, `Troca a cada ${tempoTxt(n)}`)) delete S.num['qd-outro-' + el.dataset.b];
    } else if (a === 'qd-bloco') {
      if (S.qd) { S.qd.bloco = el.dataset.v; render(); }
    } else if (a === 'qd-estilo') {  // 1.73.0: Linhas ou Cartões; as colunas voltam às de início do estilo
      if (S.qd && S.qd.estilo !== el.dataset.v) { S.qd.estilo = el.dataset.v; S.qd.colunas = el.dataset.v === 'linhas' ? 1 : 2; render(); }
    } else if (a === 'qd-tamanho') {  // 1.76.0: o Placar compacto ou confortável
      if (S.qd) { S.qd.tamanho = el.dataset.v === 'compacto' ? 'compacto' : ''; render(); }
    } else if (a === 'qd-colunas') {
      if (S.qd) { S.qd.colunas = Number(el.dataset.v); render(); }
    } else if (a === 'qd-modo') {
      if (S.qd) {
        S.qd.modo = el.dataset.v;
        if (S.qd.modo === 'escolher' && !S.qd.sensores.length) S.qd.sensores = (S.qdAuto || []).map(s => ({ id: s.id, rotulo: s.nome, valor: s.valor, area: s.area }));
        render();
      }
    } else if (a === 'gr-ordem-abrir' || a === 'rel-ordem-abrir') {  // 1.140.0; 1.166.0: a do Relatório
      S.janela = a.replace('-abrir', ''); S.confirma = '';
      render();
    } else if (a === 'gr-mostrar' || a === 'rel-mostrar') {
      const id = el.dataset.v, O = ORDEM[a.split('-')[0]];
      if (id.startsWith('q:')) {  // o quadro: a mesma chave dos Quadros
        const l = S.e.quadro.listas.find(x => x.id === id.slice(2));
        if (l) await mudarQuadro({ ligada: { [l.id]: !l.ligada } }, l.ligada ? 'Escondido' : 'À vista');
      } else if (id === 'historico') {  // 1.166.0: a mesma chave do Filtros
        toast(relHist() ? 'Escondido' : 'À vista');
        trocarHist();
      } else {
        const oc = new Set(O.de(S.e).ocultos || []), vai = !oc.has(id);
        if (vai) oc.add(id); else oc.delete(id);
        await acao('config', { [O.ocultos]: [...oc] }, vai ? 'Escondido' : 'À vista');
      }
    } else if (a === 'gr-ordem-voltar' || a === 'rel-ordem-voltar') {
      await acao('config', { [ORDEM[a.split('-')[0]].ordem]: [] }, 'Ordem de sempre');
    } else if (a === 'qd-lista') {
      const l = S.e.quadro.listas.find(x => x.id === el.dataset.v);
      if (l) await mudarQuadro({ ligada: { [l.id]: !l.ligada } }, l.ligada ? 'Fora do quadro' : 'No quadro');
    } else if (a === 'qd-nova' || a === 'qd-editar') {
      const l = a === 'qd-editar' ? S.e.quadro.listas.find(x => x.id === el.dataset.v) : null;
      S.qd = l ? { id: l.id, nome: l.nome, pronta: l.pronta || '', bloco: blocoDe(l.bloco), modo: l.sensores.length ? 'escolher' : 'auto', ligada: l.ligada, sensores: l.sensores.map(s => ({ ...s })) }
        : { id: '', nome: '', pronta: '', bloco: 'esq_baixo', ligada: true, sensores: [], lista: true };
      [S.qd.estilo, S.qd.colunas] = estiloDe(l || {});  // 1.73.0
      S.qd.tamanho = l && l.tamanho === 'compacto' ? 'compacto' : '';  // 1.76.0
      S.qd.orig = sigQd(S.qd);  // 1.60.0
      S.qdBusca = ''; S.qdAchados = null; S.qdAuto = null; S.confirma = null; delete S.busca.modelos;
      render();
      if (S.qd.pronta !== 'placar' && S.qd.pronta !== 'tempo' && !FIXOS_CR.includes(S.qd.pronta)) buscarSensores('');
    } else if (a === 'qd-modelo' || (a === 'qd-ver' && el.dataset.v !== undefined && S.qd && el.dataset.v !== (S.qd.pronta || ''))) {  // 1.68.0: no Novo quadro, um quadro pronto ou Meus sensores
      const m = modeloDe(el.dataset.v);
      if (S.qd) {
        S.qd.pronta = m ? m.tipo : ''; S.qd.nome = m ? m.nome : ''; [S.qd.estilo, S.qd.colunas] = estiloDe({ pronta: S.qd.pronta });
        if (a === 'qd-ver') { S.qdVer = true; render(); }
        else {  // 1.158.0: escolhido, a lista fecha e a janela volta ao alto; no computador, o Tab segue pelo resto dela
          S.qd.lista = false; delete S.busca.modelos;
          render();
          const jn = document.querySelector('#janela .janela');
          if (jn) { jn.scrollTop = 0; if (teclado()) jn.focus({ preventScroll: true }); }
        }
      }
    } else if (a === 'qd-ver') {  // 1.137.1: a janelinha da Prévia
      if (S.qd) { S.qdVer = true; render(); }
    } else if (a === 'qd-ver-fechar' || (a === 'qd-ver-fora' && ev.target === el)) {
      S.qdVer = false; render();
    } else if (a === 'qd-cancelar') {
      S.qd = null; S.confirma = null; render();
    } else if (a === 'qd-por') {
      const s = (S.qdAchados || []).find(x => x.id === el.dataset.v);
      if (s && S.qd && S.qd.sensores.length < (S.qd.pronta ? S.e.quadro.max_pronta : S.e.quadro.max_sensores)) { S.qd.sensores.push({ id: s.id, rotulo: s.nome, valor: s.valor, area: s.area }); render(); }
    } else if (a === 'qd-tirar') {
      if (S.qd) { S.qd.sensores.splice(Number(el.dataset.v), 1); render(); }
    } else if (a === 'qd-salvar' || a === 'qd-outro' || a === 'qd-apagar') {
      const qd = S.qd;
      if (!qd) return;
      // 1.80.0 (o PADROES.md, «Campo obrigatório»): o nome que o servidor recusaria, recusado aqui, com o campo à vista
      if (a !== 'qd-apagar' && !qd.pronta && !String(qd.nome || '').trim()) { qd.falta = true; toast('Dê um nome ao quadro.'); render(); recusar($('#qd-nome')); return; }
      // 1.83.0: a mesma lista que a Prévia mostra (listaDoEditor), com o código e o bloco (a chave fica como está)
      const m = a === 'qd-apagar' ? { apagar: qd.id }
        : { lista: { id: qd.id || (modeloDe(qd.pronta) ? qd.pronta : 'q' + Math.random().toString(36).slice(2, 8)), ...listaDoEditor(qd), bloco: blocoDe(qd.bloco) } };
      // 1.118.0 (o dono, com o do GerencIA: "Esse adicionar e abrir outro é muito legal, faz para todos os apps"): o Adicionar e
      // abrir outro deixa a janela aberta, com um quadro novo, limpo, no mesmo bloco
      const outro = a === 'qd-outro' && !qd.id;
      const r = await mudarQuadro(m, a === 'qd-apagar' ? 'Quadro apagado' : outro ? 'Adicionado. Pode adicionar o próximo.' : 'Quadro salvo');
      if (r && outro) {
        S.qd = { id: '', nome: '', pronta: '', bloco: blocoDe(qd.bloco), ligada: true, sensores: [], lista: true };
        [S.qd.estilo, S.qd.colunas] = estiloDe({});
        S.qd.tamanho = '';
        S.qd.orig = sigQd(S.qd);
        S.qdBusca = ''; S.qdAchados = null; S.qdAuto = null; S.confirma = null; delete S.busca.modelos;
        render();
        const jn = document.querySelector('#janela .janela'); if (jn) jn.scrollTop = 0;
        buscarSensores('');
      } else if (r) { S.qd = null; S.confirma = null; render(); }
    } else if (a === 'ronda-aviso') {  // 1.20.0: a chave liga (com 30 dias, ou o prazo de antes) e desliga; 1.32.0: a de cada ronda
      const rid = el.dataset.r || 'casa', d = (S.e.rondas.prazos || {})[rid] || 0, on = d > 0;
      const chave = rid === 'casa' ? 'correria-ronda-dias' : 'correria-ronda-dias-' + rid;
      if (on) guardar(chave, String(d));
      S.rondaOutro = false;
      await acao('config', { ronda_prazo: { ronda: rid, dias: on ? 0 : (Number(guardada(chave)) || 30) } }, on ? 'Aviso de ronda desligado' : 'Aviso de ronda ligado');
    } else if (a === 'ronda-celular') {  // 1.57.1 (o dono: "a parte de avisos deve ser uma opção, igual os outros apps")
      const liga = !(S.e.rondas && S.e.rondas.celular), P = S.avisoPessoas, eu = P && P.pessoas ? P.pessoas.find(p => p.eu) : null;
      // como nos outros apps: ligar sem ninguém escolhido começa com você
      await acao('config', { ronda_aviso: liga, ...(liga && !(S.e.rondas.para || []).length && eu ? { ronda_para: [eu.id] } : {}) },
        liga ? 'Aviso no celular ligado' : 'Aviso no celular desligado');
    } else if (a === 'aviso-parado') {  // 1.167.0 (CO-R46)
      const liga = !(S.e.avisos || {}).parado;
      await acao('config', { avisa_parado: liga }, `Aviso de app parado ${liga ? 'ligado' : 'desligado'}`);
    } else if (a === 'aviso-modelo') {  // 1.167.0 (CO-R47): ligar sem ninguém escolhido começa com você
      const A = S.e.avisos || {}, liga = !A.modelo, P = S.avisoPessoas, eu = P && P.pessoas ? P.pessoas.find(p => p.eu) : null;
      await acao('config', { modelo_aviso: liga, ...(liga && !(A.para || []).length && eu ? { modelo_para: [eu.id] } : {}) }, `Aviso de modelo novo ${liga ? 'ligado' : 'desligado'}`);
    } else if (a === 'modelo-pessoa') {
      const para = new Set((S.e.avisos || {}).para || []);
      if (para.has(el.dataset.v)) para.delete(el.dataset.v); else para.add(el.dataset.v);
      await acao('config', { modelo_para: [...para] });
    } else if (a === 'ronda-pessoa') {  // 1.21.0: quem recebe o aviso no celular
      const para = new Set(S.e.rondas.para || []);
      if (para.has(el.dataset.v)) para.delete(el.dataset.v); else para.add(el.dataset.v);
      await acao('config', { ronda_para: [...para] });
    } else if (a === 'resumo-dia' || a === 'resumo-semana') {  // 1.42.0
      const k = a === 'resumo-dia' ? 'dia' : 'semana', on = !!(S.e.resumo || {})[k];
      await acao('config', { [k === 'dia' ? 'resumo' : 'resumo_semana']: !on }, (k === 'dia' ? 'Resumo do dia ' : 'Resumo da semana ') + (on ? 'desligado' : 'ligado'));
    } else if (a === 'resumo-pessoa') {
      const para = new Set((S.e.resumo || {}).para || []);
      if (para.has(el.dataset.v)) para.delete(el.dataset.v); else para.add(el.dataset.v);
      await acao('config', { resumo_para: [...para] });
    } else if (a === 'resumo-testar') {
      el.disabled = true;
      toast('Montando o resumo…');
      try { await api.post('resumo/testar', {}); toast('Resumo enviado para o seu celular'); carregarConversa(); } catch (err) { toast(err.message); }
      el.disabled = false;
    } else if (a === 'ronda-testar' || a === 'modelo-testar' || a === 'emails-testar') {
      try { await api.post(a.replace('-', '/'), {}); toast('Aviso enviado para o seu celular.'); } catch (err) { toast(err.message); }
    } else if (a === 'aprovar-ligar') {  // 1.168.0: o Aprovar no celular
      const on = !!(S.e.aprovar || {}).ligado;
      await acao('config', { aprovar: !on }, 'Aprovar no celular ' + (on ? 'desligado' : 'ligado'));
    } else if (a === 'aprovar-pessoa') {  // o primeiro botão, Quem conectou a IA, é a lista vazia
      const G = (S.avisoPessoas || {}).pessoas || [];  // quem saiu do Home Assistant sai também da lista
      const para = new Set(el.dataset.v ? ((S.e.aprovar || {}).para || []).filter(id => G.some(p => p.id === id)) : []);
      if (para.has(el.dataset.v)) para.delete(el.dataset.v); else if (el.dataset.v) para.add(el.dataset.v);
      await acao('config', { aprovar_para: [...para] });
    } else if (a === 'aprovar-testar') {
      el.disabled = true;
      try { await api.post('aprovar/testar', {}); toast('Aviso enviado para o seu celular.'); } catch (err) { toast(err.message); }
      el.disabled = false;
    } else if (a === 'ronda-dias') {  // 1.19.0
      const rid = el.dataset.r || 'casa';
      if (el.dataset.v === 'outro') { S.rondaOutro = rid; render(); const i = $('#ronda-outro-' + rid); if (i) i.focus({ preventScroll: true }); return; }
      S.rondaOutro = false; delete S.num['ronda-outro-' + rid];
      const n = Number(el.dataset.v);
      await acao('config', { ronda_prazo: { ronda: rid, dias: n } }, `Aviso depois de ${n} dias sem ronda`);
    } else if (a === 'ronda-outro') {
      const rid = el.dataset.r || 'casa', n = Math.round(Number(($('#ronda-outro-' + rid) || {}).value));
      if (!(n >= 1 && n <= 365)) { toast('Escreva de 1 a 365 dias.'); return; }
      S.rondaOutro = false;
      if (await acao('config', { ronda_prazo: { ronda: rid, dias: n } }, `Aviso depois de ${n} dias sem ronda`)) delete S.num['ronda-outro-' + rid];
    } else if (a === 'abrir-app') {  // 1.22.0: outro app, dentro do Home Assistant, sem recarregar (o Voltar volta para cá)
      if (irNoHA(el.getAttribute('href'))) ev.preventDefault();  // fora dele (outra origem em volta), o link abre sozinho
    } else if (a === 'adicionar') {  // 1.86.0: o menu dos apps; com o teclado, já no primeiro que pode criar
      if (S.add) fecharMenu();
      else {
        S.add = { app: null };
        mudouMenu();
        const p = !ev.detail && $('#nv-menu .nv-app:not([disabled])');
        if (p) p.focus();
      }
    } else if (a === 'nv-app') {  // o toque (no celular) num app mostra o que criar nele; com o teclado, entra nele
      // 1.97.2 (o dono: "Quando clico ele expande, quando clico de novo ele não retrai"): no celular (o que criar embaixo do app),
      // o toque no app que já estava aberto antes do toque fecha; o foco do toque abre antes do clique, por isso o «antes»
      const sub = document.getElementById(`nv-sub-${el.dataset.v}`);
      if (ev.detail && S.add && S.add.antes === el.dataset.v && sub && getComputedStyle(sub).position === 'static') {
        S.add.app = null; S.add.antes = null; mostrarSub(); return;
      }
      escolherApp(el.dataset.v);
      const p = !ev.detail && document.querySelector(`#nv-sub-${CSS.escape(el.dataset.v)} .nv-op`);
      if (p) p.focus();
    } else if (a === 'nv-correria') {  // 1.138.0: o Novo quadro e a Nova ronda, como o Adicionar dos Quadros e das Rondas
      // o menu fecha sem o Voltar dele: a tela que abre (Quadros, ou a Nova ronda) fica no lugar da entrada do menu
      S.add = null;
      const bt = $('#app [data-a="adicionar"]');
      if (bt) bt.setAttribute('aria-expanded', 'false');
      pintarAdd();
      if (el.dataset.v === 'qd-nova') abrirTela('quadros');
      const alvo = document.createElement('button');
      alvo.hidden = true; alvo.dataset.a = el.dataset.v; alvo.dataset.v = '';
      document.body.appendChild(alvo); alvo.click(); alvo.remove();
    } else if (a === 'ad-novo') {
      adNovo(el.dataset.v, !!el.dataset.solo);
    } else if (a === 'sensores') {
      const on = !!(S.e.sensores && S.e.sensores.ligado);
      await acao('config', { sensores: !on }, on ? 'Sensores desligados' : 'Sensores ligados');
    } else if (a === 'mcp-aprovar' || a === 'mcp-recusar') {
      await acao('mcp/decidir', { id: el.dataset.v, aprovar: a === 'mcp-aprovar', so_ver: !!(S.mcpVer || {})[el.dataset.v] }, a === 'mcp-aprovar' ? 'Aprovado: volte para a IA' : 'Recusado');
    } else if (a === 'mcp-pode') {  // 1.166.0: a escolha do pedido, que vai junto com o Aprovar
      S.mcpVer = { ...S.mcpVer, [el.dataset.v]: el.dataset.pode === 'ver' };
      render();
    } else if (a === 'mcp-escolher') {
      const c = S.e.mcp.conexoes.find(x => x.id === el.dataset.v), soVer = el.dataset.pode === 'ver';
      if (c && !!c.so_ver !== soVer) await acao('mcp/escolher', { id: c.id, so_ver: soVer }, `${c.nome} ${soVer ? 'agora só vê os apps' : 'agora vê e muda os apps'}`);
    } else if (a === 'mcp-desconectar-todas') {
      if (await acao('mcp/desconectar-todas', {}, 'IAs desconectadas')) { S.confirma = ''; render(); }
    } else if (a === 'mcp-desconectar') {
      await acao('mcp/desconectar', { id: el.dataset.v }, 'Desconectado');
    } else if (a === 'ir-quadro') {  // 1.52.0: do Agora vazio para o Quadro (ou para os apps, sem nenhum)
      if (S.e.apps.length && quadrosOn(S.e)) { abrirTela('quadros'); return; }  // 1.60.0: os quadros têm a tela deles
      const aba = S.e.apps.length && S.e.quadro && S.e.quadro.disponivel ? 'opcoes' : 'apps';
      S.aba = aba; guardar('correria-aba', aba);
      abrirTela('opcoes');
      const c = $(aba === 'opcoes' ? '#quadro' : '#apps'); if (c) c.scrollIntoView({ block: 'start' });
    } else if (a === 'ir-ia') {  // 1.50.0: da Conversa sem IA para a chave dela
      S.aba = 'apps'; guardar('correria-aba', 'apps');
      if (S.tela !== 'opcoes') abrirTela('opcoes'); else render();
      const c = $('#ia'); if (c) c.scrollIntoView({ block: 'start' });
    } else if (a === 'ir-modelos') {  // 1.167.0 (CO-R47): da linha (ou do aviso no celular) para a lista de modelos, já aberta
      const C = S.e.central || {}, prov = el.dataset.v || Object.keys(CH).find(p => (C[p] || {}).linhas) || Object.keys(CH).find(p => (C[p] || {}).chave);
      S.aba = 'apps'; guardar('correria-aba', 'apps');
      if (S.tela !== 'opcoes') abrirTela('opcoes'); else render();
      const fechado = $(`#ch-${prov} > .rot[aria-expanded="false"]`);
      if (fechado) fechado.click();
      const campo = $(`#f-ch-${prov}-modelo`);
      if (!campo) return;
      $('#ch-' + prov).scrollIntoView({ block: 'start' });
      window.__selectSheet.open(campo);
    } else if (a === 'ir-google') {  // 1.169.0: da linha do login que venceu
      S.aba = 'apps'; guardar('correria-aba', 'apps');
      if (S.tela !== 'opcoes') abrirTela('opcoes'); else render();
      const fechado = $('#google > .rot[aria-expanded="false"]');
      if (fechado) fechado.click();
      const c = $('#google'); if (c) c.scrollIntoView({ block: 'start' });
    } else if (a === 'ir-mcp') {
      S.aba = 'mcp'; guardar('correria-aba', 'mcp');
      if (S.tela !== 'opcoes') abrirTela('opcoes'); else render();
      const c = $('#mcp'); if (c) c.scrollIntoView({ block: 'start' });
    } else if (a === 'copiar') {
      const inp = document.getElementById(el.dataset.v);
      inp.select();
      try {
        if (!navigator.clipboard) throw new Error('sem área de transferência');
        await navigator.clipboard.writeText(inp.value);
        toast('Copiado');
      } catch (e) {
        toast('Toque e segure no texto para copiar');  // em http, o navegador não deixa copiar sozinho
      }
    } else if (a === 'cheia') {
      cheia(!S.cheia);
    } else if (a === 'conversa-abrir') {
      abrirConversa();
    } else if (a === 'conversa-recolher') {
      recolher();
    } else if (a === 'yt-abrir') {  // 1.120.0: o YouTube da Tela cheia
      ytAlternar();
    } else if (a === 'yt-fechar') {
      ytFechar();
    } else if (a === 'yt-fixar') {
      guardar('correria-youtube-fixo', ytFixo() ? '' : '1');
      ytDesenhar();
      contarAoPainel();
    } else if (a === 'yt-amplo') {
      ytAmplo(!YT.amplo);
    } else if (a === 'yt-modo') {
      YT.modo = el.dataset.v === 'chrome' ? 'chrome' : 'embutido';
      guardar('correria-youtube-modo', YT.modo);
      if (YT.modo === 'chrome') nvAbrir(); else YT.nv = null;
      ytMedir();
      ytDesenhar();
    } else if (a === 'yt-nv-tentar') {
      nvAbrir();
    } else if (a === 'yt-ir') {
      ytIr();
    } else if (a === 'yt-video') {
      // 1.157.0 (o dono: «ele tem como ir para a próxima musica»): os vídeos de baixo, na mesma lista, vão para a fila
      const lis = [...el.closest('.yt-lista').querySelectorAll('.yt-ir')], fila = lis.slice(lis.indexOf(el) + 1)
        .filter(b => !b.dataset.lista && /^[A-Za-z0-9_-]{11}$/.test(b.dataset.id)).map(b => b.dataset.id).slice(0, 25);
      ytTocar({ id: el.dataset.id, lista: el.dataset.lista, titulo: el.dataset.titulo, canal: el.dataset.canal }, fila);
    } else if (a === 'yt-proxima') {
      ytComando('nextVideo');
    } else if (a === 'yt-outro') {
      Object.assign(YT, { video: null, erro: 0, agora: '', pos: null });
      ytDesenhar();
      const i = $('#yt-q'); if (i) i.focus();
    } else if (a === 'yt-limpar') {
      Object.assign(YT, { q: '', res: null, msg: '' });
      ytDesenhar();
    } else if (a === 'yt-saiba') {
      YT.saiba = YT.saiba === el.dataset.v ? '' : el.dataset.v;
      ytDesenhar();
    } else if (a === 'yt-esquecer') {
      try { YT.dados.recentes = (await api.post('youtube/esquecer', { id: el.dataset.id, lista: el.dataset.lista })).recentes; } catch (err) { toast(err.message); }
      ytDesenhar();
    } else if (a === 'yt-ligar') {
      const on = !!(S.e.youtube && S.e.youtube.ligado);
      await acao('config', { youtube_on: !on }, on ? 'YouTube desligado' : 'YouTube ligado');
      if (S.cheia) { if (on) ytFechar(); ytVigiar(ytPode(S.e)); }
    } else if (a === 'chrome-ligar') {  // 1.122.0
      const on = !!(S.e.chrome && S.e.chrome.ligado);
      await acao('config', { chrome_on: !on }, on ? 'Chrome virtual desligado' : 'Chrome virtual ligado');
      if (on) { YT.nv = null; if (YT.aberto) ytDesenhar(); }
    } else if (a === 'yt-chave-salvar') {
      const v = ($('#f-yt-chave') || {}).value || '';
      if (!v.trim()) { toast('Cole a chave do YouTube.'); return; }
      el.disabled = true;
      const r = await acao('youtube/chave', { chave: v.trim() }, 'Chave do YouTube funcionando');
      if (!r) el.disabled = false;
    } else if (a === 'yt-chave-apagar') {
      await acao('youtube/chave', { chave: '' }, 'Chave do YouTube apagada');
    } else if (a === 'ch-salvar') {  // 1.131.0: a chave do Gemini ou do Claude
      const nome = CH[el.dataset.v].nome, v = ($('#f-ch-' + el.dataset.v) || {}).value || '';
      if (!v.trim()) { toast(`Cole a chave do ${nome}.`); return; }
      el.disabled = true;
      const r = await acao('central/chave', { provedor: el.dataset.v, chave: v.trim() }, `Chave do ${nome} funcionando`);
      if (!r) el.disabled = false;
    } else if (a === 'ch-apagar') {
      await acao('central/chave', { provedor: el.dataset.v, chave: '' }, `Chave do ${CH[el.dataset.v].nome} apagada`);
    } else if (a === 'ia-sentido') {  // 1.134.0
      const on = !!(((S.e.conversa_ia || {}).sentido || {}).ligado);
      await acao('config', { sentido: !on }, on ? 'Ajuda do Gemini desligada' : 'Ajuda do Gemini ligada');
    } else if (a === 'central-ligar') {
      const on = !!(S.e.central && S.e.central.apps !== false);
      await acao('config', { central_apps: !on }, on ? 'Os outros apps não usam mais as chaves daqui' : 'Os outros apps usam as chaves daqui');
    } else if (a === 'nb-ligar') {  // 1.123.0: o Gemini Notebook
      const on = !!(S.e.notebook && S.e.notebook.ligado);
      S.nbLista = null;
      await acao('config', { notebook_on: !on }, on ? 'Gemini Notebook desligado' : 'Gemini Notebook ligado');
    } else if (a === 'nb-cliente') {
      const id = (($('#f-nb-id') || {}).value || '').trim(), seg = (($('#f-nb-seg') || {}).value || '').trim();
      if (!id || !seg) { toast('Cole o ID e a chave secreta do cliente.'); return; }
      await acao('notebook/cliente', { client_id: id, client_secret: seg }, 'ID do cliente salvo');
    } else if (a === 'google-ligar') {  // 1.169.0: a Conta do Google
      const on = !!(S.e.google && S.e.google.ligado);
      await acao('config', { planilhas_on: !on }, on ? 'Listas em planilhas desligadas' : 'Listas em planilhas ligadas');
    } else if (a === 'google-cliente') {
      const id = $('#f-g-id'), seg = $('#f-g-seg'), falta = [id, seg].find(x => !x.value.trim());
      if (falta) { recusar(falta); toast('Cole o ID e a chave secreta do cliente.'); return; }
      if (await acao('google/cliente', { client_id: id.value, client_secret: seg.value }, 'ID do cliente salvo')) { delete S.form['g-id']; delete S.form['g-seg']; }
    } else if (a === 'google-outro') {  // com o data-v, um ID só daqui; sem ele, o do Gemini Notebook
      await acao('google/outro', { on: !!el.dataset.v });
    } else if (a === 'google-esquecer') {
      await acao('google/esquecer', {}, 'ID do cliente apagado');
    } else if (a === 'google-concluir') {
      const v = $('#f-g-end').value.trim();
      if (!v) { recusar($('#f-g-end')); toast('Cole o endereço que você copiou da barra.'); return; }
      el.disabled = true;
      if (await acao('google/concluir', { endereco: v }, 'Conta do Google conectada')) delete S.form['g-end']; else el.disabled = false;
    } else if (a === 'google-escolher') {  // uma lista, o Resumo do mês ou um bloco: o mesmo toque põe e tira
      await acao('google/escolher', { chave: el.dataset.v, on: !el.classList.contains('on'), nome: el.dataset.nome || '' });
    } else if (a === 'google-atualizar') {
      await acao('google/atualizar', {});
    } else if (a === 'google-sair') {
      await acao('google/sair', {}, `Você saiu da conta.${S.e.google.ligado ? ' As planilhas continuam no Drive.' : ''}`);
    } else if (a === 'emails-ligar') {  // 1.170.0 (CO-R51): os E-mails do governo
      const on = !!(S.e.emails || {}).on;
      await acao('emails/mudar', { on: !on }, on ? 'E-mails do governo desligados' : 'E-mails do governo ligados');
    } else if (a === 'emails-de') {  // o mesmo toque põe e tira; o endereço tirado some da tela, e o Desfazer o traz de volta
      const v = el.dataset.v, marca = !el.classList.contains('on');
      if (await acao('emails/mudar', { remetente: v, marca }) && !marca && v !== 'gov.br') toast(`Sem os e-mails de ${v}`, { rotulo: 'Desfazer', fazer: () => acao('emails/mudar', { remetente: v, marca: true }) });
    } else if (a === 'emails-outro') {
      S.outro.gov = !S.outro.gov; render();
      const i = $('#f-gov-de'); if (i) i.focus({ preventScroll: true });
    } else if (a === 'emails-de-salvar') {
      const i = $('#f-gov-de');
      if (!i.value.trim()) { recusar(i); toast('Escreva um endereço, ou só o que vem depois do @.'); return; }
      if (await acao('emails/mudar', { remetente: i.value, marca: true })) { delete S.outro.gov; delete S.form['gov-de']; render(); } else recusar(i);
    } else if (a === 'emails-pessoa') {
      const para = new Set(S.e.emails.recebe);
      if (para.has(el.dataset.v)) para.delete(el.dataset.v); else para.add(el.dataset.v);
      await acao('emails/mudar', { recebe: [...para] });
    } else if (a === 'emails-conferir') {
      await acao('emails/conferir', {});
    } else if (a === 'gov-pede') {  // os botões de um e-mail: primeiro, a pergunta
      const id = el.dataset.v, onde = el.dataset.onde;
      govNoLugar(id, () => { S.govPede = { id, onde, por: el.getAttribute('aria-pressed') !== 'true' }; render(); });
    } else if (a === 'gov-nao') {
      govNoLugar(el.dataset.v, () => { S.govPede = null; render(); });
    } else if (a === 'gov-sim') {
      const P = S.govPede;
      govNoLugar(P.id, () => { P.indo = true; render(); });
      const r = await govMandar('fazer', { id: P.id, onde: P.onde, por: P.por });
      if (r) toast(r.dito);
    } else if (a === 'gov-dispensar') {
      const id = el.dataset.v;
      if (await govMandar('dispensar', { id })) toast('E-mail dispensado', { rotulo: 'Desfazer', fazer: () => govMandar('dispensar', { id, on: false }) });
    } else if (a === 'nb-login' || a === 'google-login') {
      const w = window.open('', '_blank');  // já no toque (depois de esperar o servidor, o navegador barraria a aba)
      try {
        const r = await api.post(a === 'nb-login' ? 'notebook/login' : 'google/login');
        if (w) { w.opener = null; w.location.href = r.url; } else window.open(r.url, '_blank', 'noopener');
      } catch (err) { if (w) w.close(); toast(err.message); }
    } else if (a === 'nb-concluir') {
      const v = (($('#f-nb-end') || {}).value || '').trim();
      if (!v) { toast('Cole o endereço que você copiou da barra.'); return; }
      el.disabled = true;
      if (!(await acao('notebook/concluir', { endereco: v }, 'Gemini Notebook conectado'))) el.disabled = false;
    } else if (a === 'nb-esquecer') {
      await acao('notebook/esquecer', {}, 'Cliente apagado');
    } else if (a === 'nb-lista') {
      el.disabled = true;
      try { S.nbLista = (await pedir('notebook/notebooks')).notebooks; S.nbNegou = false; }
      catch (err) { S.nbNegou = /API do Gemini Notebook/.test(err.message); toast(err.message); }  // 1.169.0: os passos, com o link
      el.disabled = false;
      render();
    } else if (a === 'nb-escolher') {
      if (await acao('notebook/escolher', { id: el.dataset.v }, 'Notebook escolhido')) { S.nbLista = null; render(); }
    } else if (a === 'nb-criar') {
      el.disabled = true;
      if (await acao('notebook/criar', { nome: el.dataset.v || 'Casa' }, `Notebook «${el.dataset.v || 'Casa'}» criado`)) { S.nbLista = null; render(); } else el.disabled = false;
    } else if (a === 'nb-enviar') {
      const k = el.dataset.v, on = !!(S.e.notebook && S.e.notebook.enviar && S.e.notebook.enviar[k]);
      await acao('notebook/enviar', { item: k, on: !on });
    } else if (a === 'nb-desconectar') {
      S.nbLista = null;
      await acao('notebook/desconectar', {}, 'Gemini Notebook desconectado');
    } else if (a === 'conversa-fixar') {
      guardar('correria-conversa-fixa', fixa() ? '' : '1');
      armarRecolher();
      render();
    } else if (a === 'ronda-pular') {  // 1.138.0
      try {
        const r = await api.post('rondas/pular', { ronda: el.dataset.v, onde: JSON.parse(el.dataset.onde || '[""]') });
        S.ch.rondaPulos = r.pulos || {};
        toast(`Pulada: vence de novo em ${r.volta} dias`);
      } catch (err) { toast(err.message); }
      render();
    } else if (a === 'rd-editar') {  // 1.30.0: criar e mudar rondas
      if (!S.editor) await carregarEditor();
      if (S.editor) abrirEditor(el.dataset.v);
    } else if (a === 'rd-avancado') {
      try { S.editor = await api.post('rondas/editor', { acao: 'avancado', liga: !(S.editor && S.editor.avancado) }); toast(S.editor.avancado ? 'Modo avançado ligado' : 'Modo avançado desligado'); }
      catch (err) { toast(err.message); }
      render();
    } else if (a === 'rd-onde') {
      S.ed.onde = !S.ed.onde; render();
    } else if (a === 'rd-etapa') {  // 1.158.0: os campos de uma etapa
      const et = S.ed.etapas[Number(el.dataset.i)];
      if (et) { et.aberta = !et.aberta; render(); }
    } else if (a === 'rd-tira') {
      S.ed.etapas.splice(Number(el.dataset.i), 1); render();
    } else if (a === 'rd-abrir-add') {
      S.ed.add = true; render();
    } else if (a === 'rd-add' || a === 'rd-add-livre') {
      // 1.61.3 (o dono: "deve deixar eu selecionar várias etapas para adicionar sem ter que ficar colocando cada vez em
      // adicionar etapa"): o Adicionar etapa fica aberto; um toque põe a etapa pronta (com o ✓) e outro tira. O catálogo fica
      // no mesmo lugar da tela, embora a lista das etapas, em cima, cresça
      const ja = a === 'rd-add' ? S.ed.etapas.findIndex(x => x.de === el.dataset.v) : -1;
      if (ja < 0 && S.ed.etapas.length >= S.editor.max.etapas) return toast(`Uma ronda tem até ${S.editor.max.etapas} etapas.`);
      if (ja >= 0) S.ed.etapas.splice(ja, 1);
      else if (a === 'rd-add') {
        const c = S.editor.catalogo.find(x => x.de === el.dataset.v);
        if (c) S.ed.etapas.push({ de: c.de, app: c.nome_app, grupo: c.grupo, titulo: c.titulo, pergunta: c.pergunta, pedido: '', le: c.le, ligada: c.ligada });
      } else {
        const f = S.editor.leituras.find(x => x.id === ($('#rd-livre') || {}).value);
        if (f) S.ed.etapas.push({ ferramenta: f.id, app: f.nome_app, grupo: '', titulo: f.titulo, pergunta: '', pedido: '', le: true, ligada: true, aberta: true });
      }
      const cat = $('#rd-catalogo'), antes = cat ? cat.getBoundingClientRect().top : null;
      render();
      const depois = $('#rd-catalogo');
      if (antes != null && depois) {
        const d = depois.getBoundingClientRect().top - antes, jn = document.querySelector('#janela .janela');
        if (jn && jn.contains(depois)) jn.scrollTop += d; else window.scrollBy(0, d);
      }
      toast(ja >= 0 ? 'Etapa tirada' : 'Etapa adicionada');
    } else if (a === 'rd-salvar' || a === 'rd-outro' || a === 'rd-apagar') {
      const ed = S.ed, salvar = a !== 'rd-apagar';
      if (salvar && ed && !String(ed.nome || '').trim()) { ed.falta = true; toast('Dê um nome à ronda.'); render(); recusar($('#rd-nome')); return; }  // 1.80.0
      el.disabled = true;
      try {
        S.editor = await api.post('rondas/editor', salvar
          ? { acao: 'salvar', ronda: { id: ed.id, nome: ed.nome, resumo: ed.resumo || '', onde: ed.onde, etapas: ed.etapas.map(e => ({ id: e.id, de: e.de, ferramenta: e.ferramenta, titulo: e.titulo, pergunta: e.pergunta, pedido: e.pedido, quando: ed.onde ? e.quando : '' })) } }
          : { acao: ed.mudada ? 'restaurar' : 'apagar', id: ed.id });
        S.confirma = ''; S.rondas = null; S.ch.rondas = null; S.ch.ronda = null;
        // 1.118.0: o Adicionar e abrir outro: a janela fica, com uma ronda nova, limpa (com ou sem cômodo, como esta)
        if (a === 'rd-outro' && !ed.id) {
          S.ed = { id: '', nome: '', resumo: '', onde: ed.onde, minha: true, mudada: false, etapas: [], add: true };
          S.ed.orig = sigEd(S.ed);
          toast('Adicionado. Pode adicionar o próximo.');
          render();
          const jn = document.querySelector('#janela .janela'); if (jn) jn.scrollTop = 0;
          carregarRondas();
          return;
        }
        S.ed = null;
        toast(a === 'rd-salvar' ? 'Ronda salva' : ed.mudada ? 'Ronda como era' : 'Ronda apagada');
        voltar();
        carregarRondas();
      } catch (err) {  // 1.59.3 (o dono: "o salvar não faz nada"): o porquê também em cima do Salvar, na janela
        el.disabled = false; toast(err.message);
        if (S.ed === ed) {
          ed.erro = err.message;
          const ruins = salvar ? ed.etapas.filter(x => x.ligada !== false && erroEtapa(x, ed)) : [];
          ruins.forEach(x => { x.aberta = true; });
          render();
          if (ruins.length) recusar($(`#rd-${erroEtapa(ruins[0], ed)}-${ed.etapas.indexOf(ruins[0])}`));
        }
      }
    } else if (a === 'janela') {  // 1.54.0: Ver backups, Ver versões
      S.janela = el.dataset.v; S.confirma = '';
      if (S.dados) carregarDados(); else await carregarDados();  // 1.166.0: a lista de antes já aparece, e a de agora entra em seguida
      render();
    } else if (a === 'janela-fechar') {
      fecharJanela();
    } else if (a === 'sair-ficar') {  // 1.60.0: o toque fora da pergunta continua editando
      if (ev.target === el) { S.sair = false; render(); }
    } else if (a === 'sair-descartar') {
      descartarEditor();
    } else if (a === 'sair-salvar') {
      S.sair = false; render();
      const b = document.querySelector('#janela [data-a="rd-salvar"], #janela [data-a="qd-salvar"]');
      if (b) b.click();
    } else if (a === 'busca-limpar') {  // 1.61.0: o X limpa o campo e a lista volta inteira
      const k = el.dataset.v, tudo = k === 'config' && !!semAcento(buscaTxt(k));
      if (k === 'sensores') { S.qdBusca = ''; S.qdAchados = null; render(); buscarSensores(''); return; }  // o Adicionar sensor do quadro
      delete S.busca[k];
      if (k === 'conv') { S.convAchadas = null; pintarConversas(); }
      if (tudo) render(); else { const i = document.getElementById('busca-' + k); if (i) i.value = ''; aplicarBuscas(); }
    } else if (a === 'rd-app-dobra') {  // 1.60.0: cada app do Adicionar etapa fecha pelo nome
      const F = rdAppsFechados(), k = el.dataset.v;
      if (F.has(k)) F.delete(k); else F.add(k);
      guardar('correria-rd-apps', JSON.stringify([...F]));
      render();
    } else if (a === 'dados-entendi') {  // 1.158.0: o aviso sai, para a casa toda
      await acao('dados/entendi', {});
    } else if (a === 'dados-pedir') {  // 1.29.0: Configurações › Dados
      S.confirma = el.dataset.v; render();
    } else if (a === 'dados-cancelar') {
      S.confirma = ''; S.importar = null; render();
    } else if (a === 'backup-auto') {  // 1.166.0
      await acao('config', { backup_auto: !S.e.backup_auto }, S.e.backup_auto ? 'Criar backup sozinho desligado' : 'Criar backup sozinho ligado');
    } else if (a === 'dados-escolher') {
      escolherArquivo($('#dados-arquivo'));
    } else if (a === 'dados-backup' || a === 'dados-restaurar' || a === 'dados-importar' || a === 'dados-zerar') {
      const pedido = { 'dados-backup': ['dados/backup', {}, 'Backup criado'],
        'dados-restaurar': ['dados/restaurar', { origem: el.dataset.origem, nome: el.dataset.nome }, 'Restaurado'],
        'dados-importar': ['dados/importar', { zip: (S.importar || {}).b64 }, 'Importado'],
        'dados-zerar': ['dados/zerar', { confirmar: true }, 'Começou do zero'] }[a];
      el.disabled = true;
      try {
        S.dados = await api.post(pedido[0], pedido[1]); veio('dados');
        S.confirma = ''; S.importar = null;
        if (a === 'dados-restaurar') S.janela = null;
        if (a !== 'dados-backup') {  // os dados são outros: a tela busca tudo de novo
          Object.assign(S.ch, { lista: undefined, ronda: null, rondas: null });
          carregarConversa();
          S.lembrancas = null; S.lembPedidas = false; S.rondas = null; S.editor = null; S.ed = null; S.rondasPedidas = false; S.editorPedido = false;
          await carregar();
        }
        toast(pedido[2]);
      } catch (err) { toast(err.message); }
      render();
    } else if (a === 'lembrar-nova' || a === 'lembrar-apagar') {
      const campo = $('#lembrar-texto');
      try {
        const r = await api.post('lembrancas', a === 'lembrar-nova' ? { acao: 'nova', texto: campo ? campo.value : '' } : { acao: 'apagar', id: el.dataset.v });
        S.lembrancas = r.lembrancas || []; veio('memoria');
        toast(a === 'lembrar-nova' ? 'A IA vai lembrar' : 'Apagado da memória');
        render();
      } catch (err) { toast(err.message); }
    } else if (a === 'ch-desfazer') {  // 1.27.0: desfazer o que o último sim fez
      enviarConversa('Desfazer', null, true);
    } else if (a === 'tela-rondas') {
      abrirTela('rondas'); carregarRondas(); carregarEditor();
    } else if (a === 'tela-relatorio') {
      abrirTela('relatorio'); carregarRelatorio(true);
    } else if (a === 'tela-quadros') {  // 1.60.0
      abrirTela('quadros');
    } else if (a === 'quadros-ligar') {  // 1.60.0: os Quadros ligam e desligam
      const on = !!S.e.quadro.usar;
      await acao('config', { quadros_on: !on }, on ? 'Quadros desligados' : 'Quadros ligados');
      S.agEm = 0; veio('agora');
    } else if (a === 'tela-agora') {
      abrirTela('agora');
    } else if (a === 'nov-antes') {  // 1.166.0: as Versões anteriores do Novidades da versão
      S.novAntes = !S.novAntes; semPular('#nov-antes', render);
    } else if (a === 'opcoes' || a === 'sobre' || a === 'mais') {
      abrirTela(a);
    } else if (a === 'lado-dobrar') {
      dobrarLado();
    } else if (a === 'lado-ir') {  // 1.8.0: Conversa e Mais, na barra lateral
      abrirTela(el.dataset.v);
      if (el.dataset.v === 'relatorio') carregarRelatorio(true);
    } else if (a === 'tema') {
      S.tema = el.dataset.v; guardar('correria-tema', S.tema); aplicarTema(); render();
    } else if (a === 'cor') {  // escolher uma cor desliga a Cor do dia; vale para a casa toda
      const c = PALETA.find(x => x.id === el.dataset.v);
      S.e.aparencia = { cor: c.id, cor_dia: false }; render();
      await acao('config', { cor: c.id, cor_dia: false }, 'Cor do app: ' + c.nome);
    } else if (a === 'cor-dia') {
      const on = !((S.e.aparencia || {}).cor_dia !== false);
      S.e.aparencia = Object.assign({}, S.e.aparencia, { cor_dia: on }); render();
      await acao('config', { cor_dia: on }, on ? 'Cor do dia ligada' : 'Cor do dia desligada');
    } else if (a === 'aba') {
      S.aba = el.dataset.v; guardar('correria-aba', S.aba); S.outro = {}; S.num = {}; S.dadosPedidos = false; render();
    } else if (a === 'voltar') {
      voltar();
    } else if (a === 'ch-enviar') {
      enviarConversa();
    } else if (a === 'ch-falar') {
      falar();
    } else if (a === 'ch-falar-x') {
      pararFala(); render();
    } else if (a === 'ch-sug') {
      Object.assign(S.ch, { rapidas: false, editando: null });
      enviarConversa(el.dataset.v);
    } else if (a === 'ch-para') {  // 1.25.0: o arquivo era para outro app
      enviarConversa(`É para o ${el.dataset.nome}.`, el.dataset.app);
    } else if (a === 'ch-resp') {  // 1.10.0: o Sim ou o Não de uma mudança, num toque
      enviarConversa(el.dataset.v);
    } else if (a === 'rondas') {
      abrirRondas();
    } else if (a === 'de-novo') {  // 1.158.0: o Tentar de novo do que não carregou
      const k = el.dataset.v;
      veio(k);
      if (k === 'abertura') $('#app').innerHTML = '<p class="boot">Abrindo…</p>';
      if (k === 'escolha' && S.ch.rondas) S.ch.rondas.lista = null;
      render();
      LER[k]();
    } else if (a === 'rondas-de-novo') {
      if (S.ch.rondas) { S.ch.rondas.lista = null; render(); lerEscolhaRondas(); }
    } else if (a === 'ronda-ir') {
      const sem = !!el.dataset.sem, onde = sem ? '' : el.dataset.onde || (($('#ch-ronda-onde') || {}).value || '').trim();
      if (!onde && !sem) { toast('Escreva o cômodo.'); return; }
      paraConversa();
      rondaPasso({ acao: 'iniciar', ronda: el.dataset.v, onde, rotulo: sem ? 'Ronda' : onde });
    } else if (a === 'ronda-proxima' || a === 'ronda-voltar') {
      const r = S.ch.ronda;
      if (r) rondaPasso({ acao: a === 'ronda-proxima' ? 'proxima' : 'voltar', rotulo: r.onde || r.nome });
    } else if (a === 'ronda-sair') {
      rondaPasso({ acao: 'sair' });
    } else if (a === 'ch-rapidas') {
      Object.assign(S.ch, { rapidas: !(S.ch.rapidas || S.ch.editando), editando: null, menu: false }); render();
    } else if (a === 'ch-ed-abrir') {
      Object.assign(S.ch, { editando: { lista: perguntas(S.e).lista.slice(), rascunho: '' }, menu: false, edTopo: true }); render();
    } else if (a === 'ch-ed-dobra') {
      edDobrar(el.dataset.v); render();
    } else if (a === 'ch-ed-por') {
      if (!S.ch.editando.lista.includes(el.dataset.v)) S.ch.editando.lista.push(el.dataset.v);
      render();
    } else if (a === 'ch-ed-tirar') {
      S.ch.editando.lista.splice(Number(el.dataset.v), 1); render();
    } else if (a === 'ch-ed-add') {
      perguntaNova();
    } else if (a === 'ch-ed-padrao') {
      guardarPerguntas(null);
      S.ch.editando = { lista: perguntas(S.e).pad.slice(), rascunho: '' }; render();
    } else if (a === 'ch-ed-pronto') {
      // uma pergunta mudada vale como ficou; uma apagada até ficar vazia sai
      const ed = S.ch.editando, t = (ed.rascunho || '').trim(), lista = ed.lista.map(q => String(q || '').trim()).filter(Boolean).concat(t ? [t] : []);
      guardarPerguntas(lista.join('\n') === perguntas(S.e).pad.join('\n') ? null : lista);  // as dos apps: seguem os apps
      S.ch.editando = null; render();
    } else if (a === 'ch-menu') {
      S.ch.menu = !S.ch.menu; if (S.ch.menu) S.ch.rapidas = false; render();
    } else if (a === 'ch-galeria') {
      S.ch.menu = false; S.ch.fonte = 'galeria'; render();
      escolherArquivo($('#ch-galeria'));
    } else if (a === 'ch-anexar') {
      S.ch.menu = false; S.ch.fonte = 'arquivo'; render();
      escolherArquivo($('#ch-arquivo'));
    } else if (a === 'ch-mais') {  // 1.100.0: mais um do mesmo jeito (no app do Android, o seletor é de um em um)
      const fonte = S.ch.fonte || 'galeria';
      if (fonte === 'camera') abrirCamera();
      else escolherArquivo($(fonte === 'arquivo' ? '#ch-arquivo' : '#ch-galeria'));
    } else if (a === 'ch-anexo-rm') {
      S.ch.anexos.splice(+el.dataset.i || 0, 1); render();
    } else if (a === 'ch-limpar') {
      try { S.ch.msgs = (await api.post('conversa/limpar', {})).mensagens; trocou(); render(); toast('Conversa apagada'); } catch (err) { toast(err.message); }
    } else if (a === 'conversas') {
      S.ch.lista = undefined; abrirTela('conversas'); carregarLista();
    } else if (a === 'ch-nova' || a === 'conv-abrir') {
      pararFala();
      try {
        const r = a === 'ch-nova' ? await api.post('conversa/nova', {}) : await api.post('conversa/abrir', { id: el.dataset.v }); S.ch.ronda = null; S.ch.rondas = null;
        Object.assign(S.ch, { msgs: r.mensagens || [], conversa: r.conversa || null, lista: r.conversas, texto: a === 'ch-nova' ? '' : S.ch.texto, anexos: [], rapidas: false, menu: false });
        trocou();
        // 1.8.0: pela barra lateral, de outra tela, abre a Conversa
        // 1.170.0: e pelo aviso de um e-mail, no celular, de qualquer tela
        if (S.tela === 'conversas') voltar(); else if (S.tela) abrirTela(''); else render();
        // 1.57.3 (o dono: "quando clico em nova conversa não deixar focado já na pergunta para abrir o teclado"): só com teclado de verdade
        if (a === 'ch-nova' && !noCelular()) setTimeout(() => { const t = $('#ch-txt'); if (t) t.focus(); }, 60);
      } catch (err) { toast(err.message); if (a === 'conv-abrir') carregarLista(); }
    } else if (a === 'conv-apagar-todas') {  // 1.59.0 (o dono: "botão de apagar todos")
      try {
        const r = await api.post('conversa/apagar-todas', {}); S.ch.ronda = null; S.ch.rondas = null; S.confirma = ''; S.ladoTodas = false; S.ch.novas = {};
        Object.assign(S.ch, { msgs: r.mensagens || [], conversa: null, lista: r.conversas || [] });
        trocou();
        render(); toast('Conversas apagadas');
      } catch (err) { toast(err.message); }
    } else if (a === 'conv-todas-lado') {  // 1.62.0: no computador, a pergunta ali mesmo, na barra lateral
      S.ladoTodas = true; render();
    } else if (a === 'lado-todas-nao') {
      S.ladoTodas = false; render();
    } else if (a === 'rel-periodo') {  // 1.159.0: o Outro abre com as datas que estão na tela, e os números continuam os mesmos
      const v = el.dataset.v, p = (S.rel.dados || {}).periodo, h = new Date();
      if (v === S.rel.periodo) return;
      if (v === 'outro') { S.rel.de = p ? p.de : isoDia(new Date(h.getFullYear(), h.getMonth(), h.getDate() - 29)); S.rel.ate = p ? p.ate : isoDia(h); }
      S.rel.periodo = v; S.rel.cal = null;
      carregarRelatorio(true);
    } else if (a === 'rel-ronda') {  // 1.167.0: a Ronda em botões
      if (el.dataset.v === S.rel.ronda) return;
      S.rel.ronda = el.dataset.v;
      carregarRelatorio(true);
    } else if (a === 'rel-dia') {  // o De ou o Até: o mês abre embaixo dele, e outro toque fecha
      const v = el.dataset.v, c = S.rel.cal;
      S.rel.cal = c && c.lado === v ? null : { lado: v, mes: S.rel[v].slice(0, 7), meses: false };
      render();
      const t = $('.tcal'); if (t) t.scrollIntoView({ block: 'nearest' });
    } else if ((a === 'cal-mes' || a === 'cal-meses' || a === 'cal-ir') && S.rel.cal) {
      const c = S.rel.cal, v = el.dataset.v;
      S.rel.cal = a === 'cal-mes' ? { ...c, mes: mesMais(c.mes, Number(v)) } : a === 'cal-ir' ? { ...c, mes: v, meses: false } : { ...c, meses: !c.meses };
      render();
      const t = $('.tcal-t');  // o mês escolhido e a seta que parou saíram da tela: o foco do teclado fica no título
      if (t && teclado() && (a === 'cal-ir' || document.activeElement === document.body)) t.focus({ preventScroll: true });
    } else if (a === 'cal-dia' && S.rel.cal) {
      const R = S.rel, lado = R.cal.lado, dia = el.dataset.v;
      R[lado] = dia;
      if (R.de > R.ate) R[lado === 'de' ? 'ate' : 'de'] = dia;  // o outro lado acompanha
      R.cal = null;
      carregarRelatorio(true);
      const b = $('#rel-' + lado); if (b) b.focus({ preventScroll: true });
    } else if (a === 'rel-hist') {  // 1.110.0: o Mostrar histórico do Relatório de rondas
      trocarHist();
    } else if (a === 'rondas-lado') {  // 1.62.0: as Rondas da barra lateral, a escolha da ronda
      if (S.tela !== 'ronda-escolha') abrirRondas('lado');
    } else if (a === 'conv-apagar') {
      try {
        // 1.158.0: apagar outra só mexe na lista: a aberta (com a ronda dela, ou esperando a resposta) fica como está
        const id = el.dataset.v, achadas = S.convAchadas && S.convAchadas.lista, aberta = id === S.ch.conversa;
        const poe = (r, abre) => { S.ch.lista = r.conversas || []; if (abre) { Object.assign(S.ch, { msgs: r.mensagens || [], conversa: r.conversa || null }); trocou(); } };
        const r = await api.post('conversa/apagar', { id });
        delete S.ch.novas[id];
        if (aberta) { S.ch.ronda = null; S.ch.rondas = null; }
        poe(r, aberta);
        if (S.convAchadas) S.convAchadas.lista = S.convAchadas.lista.filter(x => x.id !== id);  // 1.61.0
        render();
        toast('Conversa apagada', { rotulo: 'Desfazer', fazer: async () => {
          try {
            const v = await api.post('conversa/desfazer-apagar', { id });
            poe(v, v.conversa === id && !S.ch.enviando);
            if (S.convAchadas && achadas) S.convAchadas.lista = achadas;
            render();
          } catch (err) { toast(err.message); }
        } });
      } catch (err) { toast(err.message); }
    } else if (a === 'ch-camera') {
      S.ch.menu = false; S.ch.fonte = 'camera'; render();
      abrirCamera();
    } else if (a === 'cam-fechar') {
      camPronto();
    } else if (a === 'cam-foto') {
      camFoto();
    } else if (a === 'cam-galeria') {
      fecharCamera();
      escolherArquivo($('#ch-foto'));
    } else if (a === 'uso-dia') {  // Uso da IA: o dia da barra tocada
      S.usoDia = el.dataset.v; render();
    } else if (a === 'uso-por') {  // 1.151.0: Uso da IA › Custo: o agrupamento, guardado neste aparelho
      // 1.152.0 (o dono: "quando clico no agrupar por ele fica mudando o scroll da tela e sobe pra cima"): no mesmo lugar
      S.usoPor = el.dataset.v; guardar('correria-uso-por', S.usoPor); semPular('#uso .uso-agrupar', render);
    } else if (a === 'rel-filtros') {
      guardar(REL_FECHADO, relFechado() ? '0' : '1'); semPular('.rel-tools', render);
    } else if (a === 'uso-por-dobra') {  // o Agrupar por fecha e abre; o aparelho lembra
      guardar('correria-uso-por-fechado', guardada('correria-uso-por-fechado') === '1' ? '0' : '1'); semPular('#uso .uso-agrupar', render);
    } else if (a === 'limpar') {
      await acao('registro/limpar', { canal: el.dataset.v }, el.dataset.v === 'mcp' ? 'Mudanças apagadas' : 'Mensagens apagadas');
    }
  });
  // Últimas chamadas aberta continua aberta quando a tela se redesenha (a cada poucos segundos). 1.158.0: vale o toque no
  // título; o toggle também vem de uma que já nasce aberta (os Últimos pedidos no computador), e passava por um toque da pessoa
  document.addEventListener('click', ev => {
    const s = ev.target.closest && ev.target.closest('details > summary'), d = s && s.parentElement;
    if (!d) return;
    const abre = !d.open, tem = c => d.classList.contains(c);  // o navegador abre ou fecha depois deste toque
    if (tem('mudancas')) S.mudAberto = abre;
    else if (tem('ronda-ult')) S.rondaUltAberta = abre;
    else if (tem('nb-ult')) S.nbAberto = abre;  // 1.123.0: os Últimos envios do Gemini Notebook
    else if (tem('yt-como')) S.ytComoAberto = abre;  // 1.130.0: o Como criar outra chave do YouTube
    else if (tem('ch-como')) (S.chComo = S.chComo || {})[d.dataset.v] = abre;  // 1.131.0
    else if (tem('ch-usado')) S.chUsado = abre;  // 1.137.1: o Quem usou, recolhido como o Como criar outra chave
    else if (tem('uso-onde')) S.usoOndeAberto = abre;  // 1.152.0
    else if (tem('uso-ult')) S.usoAberto = abre;
  }, true);
  document.addEventListener('input', ev => {
    const el = ev.target;
    // 1.153.0 (a skill padroes-tela, «Números sem as setas do navegador»): o campo de número é o de texto, e o que não é
    // número sai ao digitar
    if (el.hasAttribute && el.hasAttribute('data-digitos')) { const v = el.value.replace(/\D/g, ''); if (v !== el.value) el.value = v; S.num[el.id] = v; return; }
    if (el.dataset.busca) { buscaMudou(el); return; }  // 1.60.0
    if (el.id === 'yt-q') {  // 1.120.0: o link ou a busca do YouTube
      YT.q = el.value;
      const x = $('#yt .busca-x'), n = $('#yt-ir-n');
      if (x) x.hidden = !el.value;
      if (n) n.textContent = !(YT.dados && YT.dados.chave) || ytEhLink(el.value) ? 'Abrir' : 'Procurar';
      return;
    }
    if (el.dataset.f) S.form[el.dataset.f] = el.value;
    if (el.id === 'ch-ed-txt' && S.ch.editando) S.ch.editando.rascunho = el.value;
    if (S.qd && el.id === 'qd-nome') { S.qd.nome = el.value; S.qd.falta = false; }  // 1.47.0: a lista do Quadro que se edita
    if (S.qd && el.id === 'qd-nome' && S.qdVer) { agendarPrevia(); pintarPrevia(); }  // 1.83.0: e a Prévia (o nome é o título dela), se aberta
    if (S.qd && el.id === 'qd-busca') { S.qdBusca = el.value; buscarSensores(el.value); }
    if (S.ed) {  // 1.30.0: o editor das rondas guarda o que se escreve (a tela é refeita a cada toque)
      if (el.id === 'rd-nome') { S.ed.nome = el.value; S.ed.falta = false; }
      if (el.id === 'rd-objetivo') S.ed.resumo = el.value;
      if (el.dataset.rdP != null && S.ed.etapas[Number(el.dataset.rdP)]) S.ed.etapas[Number(el.dataset.rdP)].pergunta = el.value;
      if (el.dataset.rdL != null && S.ed.etapas[Number(el.dataset.rdL)]) S.ed.etapas[Number(el.dataset.rdL)].pedido = el.value;
      if (el.dataset.rdQ != null && S.ed.etapas[Number(el.dataset.rdQ)]) {  // 1.32.0: o que foi entendido aparece na hora, embaixo do campo
        S.ed.etapas[Number(el.dataset.rdQ)].quando = el.value;
        const diz = $(`[data-rd-diz="${el.dataset.rdQ}"]`);
        if (diz) diz.textContent = quandoDiz(el.value, (S.editor || {}).comodos);
      }
    }
    if (el.dataset.edI != null && S.ch.editando) S.ch.editando.lista[Number(el.dataset.edI)] = el.value;  // 1.12.0: mudar uma pergunta
    if (el.id === 'ch-txt') {
      S.ch.texto = el.value;
      if (!(window.CSS && CSS.supports && CSS.supports('field-sizing', 'content'))) { el.style.height = 'auto'; el.style.height = Math.min(el.scrollHeight, 140) + 'px'; }
      const b = $('#ch-pri'), novo = botaoPri(S.e);  // o microfone vira Enviar ao escrever (e volta com a caixa vazia)
      if (b && !novo.includes(`data-a="${b.dataset.a}"`)) b.outerHTML = novo;
      const f2 = $('.ch-falar2'), quer2 = botaoFalar2(S.e);
      if (f2 && !quer2) f2.remove();
      else if (!f2 && quer2 && $('#ch-pri')) $('#ch-pri').insertAdjacentHTML('beforebegin', quer2);
    }
  });
  /* 1.4.1: o Enter envia (o Shift+Enter quebra a linha, como no WhatsApp Web, no Telegram e no Slack) quando há um
     teclado de verdade: um computador (um mouse ou um touchpad), ou uma tecla de letra que não veio do teclado da tela
     (o do Android manda 229). No celular, o Enter do teclado da tela quebra a linha. */
  let teclaDeVerdade = false;
  document.addEventListener('keydown', ev => { if (ev.key && ev.key.length === 1 && ev.keyCode !== 229 && !ev.isComposing) teclaDeVerdade = true; }, true);
  // 1.17.3: o celular é o aparelho cujo jeito principal de usar é o dedo (antes, uma caneta ou um mouse que o aparelho
  // dissesse ter já fazia o Enter enviar); com uma tecla de verdade apertada, é teclado
  const noCelular = () => matchMedia('(hover: none) and (pointer: coarse)').matches;
  const comTeclado = () => teclaDeVerdade || !noCelular();
  document.addEventListener('keydown', ev => {
    // 1.4.0: Ctrl+Espaço abre a Conversa e, aberta, recolhe (na Tela cheia; fora dela, o cursor vai para a caixa)
    if (ev.ctrlKey && !ev.altKey && !ev.metaKey && (ev.code === 'Space' || ev.key === ' ')) {
      ev.preventDefault();
      if (S.cheia) return alternarConversa();
      const t = $('#ch-txt'); if (t) t.focus();
      return;
    }
    // 1.80.0 (o dono: "e nem no X em todos apps, já que o ESC vai esse papel"): o Esc fecha a janela (o X saiu do Tab);
    // com a pergunta de salvar aberta, fecha só a pergunta (continua editando)
    if (ev.key === 'Escape' && document.getElementById('janela') && !CAM && !(window.__selectSheet && window.__selectSheet.isOpen && window.__selectSheet.isOpen())) {
      ev.preventDefault();
      if (S.sair) { S.sair = false; render(); } else if (S.qdVer) { S.qdVer = false; render(); } else fecharJanela();  // 1.137.1: a Prévia primeiro
      return;
    }
    // Tela cheia: o Esc sai (a câmera e o menu do anexo fecham antes, pelo Esc deles)
    if (ev.key === 'Escape' && YT.amplo) { ytAmplo(false); return; }  // 1.120.0: o Esc volta do Ampliar
    if (ev.key === 'Enter' && !ev.isComposing && ev.target.id === 'yt-q') { ev.preventDefault(); ytIr(); return; }
    if (ev.key === 'Escape' && S.cheia && !CAM && !S.ch.menu) { cheia(false); return; }
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.matches && ev.target.matches('.rot[data-dobra]')) { ev.preventDefault(); return dobrar(ev.target); }
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.matches && ev.target.matches('.dobra-campo[data-campo]')) { ev.preventDefault(); return dobrarCampo(ev.target); }
    // com teclado, Enter envia (Shift+Enter quebra a linha); no celular, o botão Enviar
    if (ev.key === 'Enter' && !ev.shiftKey && !ev.isComposing && ev.target.id === 'ch-txt' && comTeclado()) { ev.preventDefault(); enviarConversa(); }
    if (ev.key === 'Enter' && !ev.isComposing && ev.target.id === 'ch-ed-txt') { ev.preventDefault(); perguntaNova(); }
    if (ev.key === 'Enter' && !ev.isComposing && ev.target.dataset && ev.target.dataset.edI != null) { ev.preventDefault(); ev.target.blur(); }
    // 1.169.0 (o padrão da família): num campo de uma linha de um cartão, o Enter faz o botão verde de baixo dele (Salvar, Concluir)
    if (ev.key === 'Enter' && !ev.isComposing && !ev.defaultPrevented && ev.target.matches && ev.target.matches('.card input.inp:not([readonly]):not([type="search"])') && !document.getElementById('janela')) {
      const verde = [...ev.target.closest('.ch-ed-nova, .sub-box, .card').querySelectorAll('.btn.pri')].find(b => !b.disabled && ev.target.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
      if (verde) { ev.preventDefault(); verde.click(); }
    }
  });
  async function anexarArquivos(fs) {
    for (const f of fs) {
      if (f.size > 15 * 1024 * 1024) { toast('O arquivo passa de 15 MB: mande um menor.'); continue; }
      const b64 = await new Promise((ok2, erro) => { const r = new FileReader(); r.onload = () => ok2(r.result); r.onerror = erro; r.readAsDataURL(f); });
      // 1.99.0: a foto da galeria vai como a da câmera, com até 1600 px (o app guarda e manda aos outros apps)
      if (!poeAnexo({ nome: f.name || 'Foto', b64: /^image\/(jpeg|png|webp)$/.test(f.type) ? await encolher(b64) : b64 })) break;
    }
    render();
  }
  // 1.103.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): com a caixa da Conversa à vista,
  // as fotos e os PDFs colados vão junto da próxima mensagem (como o clipe); o texto colado continua indo para a caixa
  document.addEventListener('paste', ev => {
    const t = $('#ch-txt');
    if (!t || t.disabled) return;
    const fs = Array.from((ev.clipboardData && ev.clipboardData.files) || []).filter(f => /^image\//.test(f.type) || f.type === 'application/pdf');
    if (!fs.length) return;
    ev.preventDefault();
    if (!S.ch.fonte) S.ch.fonte = 'arquivo';
    anexarArquivos(fs);
  });
  /* 1.158.0: com a janela de escolher o arquivo aberta, a tela se redesenha (lê o servidor a cada poucos segundos) e o campo
     sai da página: o arquivo escolhido se perdia. O campo tocado fica guardado e avisa também quando já saiu */
  function escolherArquivo(i) {
    if (!i) return;
    i.onchange = () => { if (!i.isConnected) arquivoEscolhido(i); };
    i.click();
  }
  async function arquivoEscolhido(el) {
    const fs = Array.from(el.files || []);
    el.value = '';
    if (el.id !== 'dados-arquivo') { await anexarArquivos(fs); return; }  // as fotos ou o PDF da conversa
    const f = fs[0];  // 1.29.0: o .zip do Importar; a troca só depois de confirmar
    if (!f) return;
    if (f.size > 30 * 1024 * 1024) { toast('O arquivo passa de 30 MB, o máximo para importar.'); return; }
    const b64 = await new Promise((ok2, erro) => { const r = new FileReader(); r.onload = () => ok2(r.result); r.onerror = erro; r.readAsDataURL(f); });
    S.importar = { nome: f.name || 'backup.zip', b64 };
    render();
  }
  document.addEventListener('change', async ev => {
    const el = ev.target;
    if (el.type === 'file') { await arquivoEscolhido(el); return; }
    if (el.matches('[data-resumo-hora]')) {  // 1.42.0
      acao('config', { resumo_hora: el.value }, `Resumo às ${el.value}`);
      return;
    }
    if (el.matches('[data-google-hora]')) {  // 1.169.0
      acao('google/quando', { hora: el.value }, `As planilhas atualizam às ${el.value}`);
      return;
    }
    if (el.matches('[data-ronda-hora]')) {  // 1.21.0: o horário do aviso das rondas
      acao('config', { ronda_hora: el.value }, `Aviso às ${el.value}`);
      return;
    }
    if (el.matches('[data-fala]')) {  // 1.38.0: a Fala para texto
      const x = (((S.e.fala_tela || {}).opcoes) || []).find(o => o.id === el.value);
      await acao('config', { fala: el.value }, 'Fala para texto: ' + (x ? x.nome : 'automático'));
      return;
    }
    if (el.matches('[data-ch-modelo]')) {  // 1.131.0: o modelo do Gemini ou do Claude; 1.159.0: depois de responder a um teste
      const prov = el.dataset.chModelo, C = (S.e.central || {})[prov] || {}, novo = el.value === NOVO, id = novo ? C.mais_novo : el.value, x = (C.modelos || []).find(o => o.id === id);
      S.chTesta[prov] = el.value;
      render();
      await acao('central/modelo', { provedor: prov, modelo: el.value }, `Modelo: ${x ? x.nome : id}${novo ? ', o mais novo' : ''}`);
      delete S.chTesta[prov];
      render();  // sem resposta, o campo volta para o de antes
      const campo = $(`#f-ch-${prov}-modelo`);
      if (campo && document.activeElement === document.body) campo.focus({ preventScroll: true });  // desligado, ele perdeu o foco do teclado
      return;
    }
    if (el.matches('[data-ch-limite]')) {  // os limites de cada app na central
      await acao('config', { central_limites: { [el.dataset.chLimite]: Number(el.value) } }, 'Limite salvo');
      return;
    }
    if (el.matches('[data-ia-conversa]')) {  // 0.16.0: a IA para conversar; 1.142.0: também o Claude API e o Gemini API
      const direta = el.value === 'claude' || el.value === 'gemini';
      await acao('config', direta ? { conversa_ia: el.value } : { conversa_ia: 'ha', ia_entidade: el.value }, 'IA para conversar: ' + (nomeIA(el.value) || 'a padrão do Home Assistant'));
      return;
    }
    if (el.matches('[data-ia-fotos]')) {  // 1.142.0: a IA para ler fotos e PDFs
      await acao('config', { ia_fotos: el.value }, 'IA para ler fotos e PDFs: ' + (nomeIA(el.value) || 'igual à de conversar'));
      return;
    }
    if (el.matches('[data-ia-pesq]')) {  // 1.6.0: a IA para pesquisar na internet
      await acao('config', { ia_pesquisa: el.value }, 'IA para pesquisar na internet: ' + (nomeIA(el.value) || 'igual à de conversar'));
      return;
    }
    if (['numero_id', 'token', 'segredo'].includes(el.dataset.f)) {  // 0.17.0: salva ao sair do campo (sem o botão Salvar)
      if (el.dataset.f !== 'numero_id' && !el.value.trim()) return;  // o token e a chave vazios: fica o que estava
      const r = await acao('config', { [el.dataset.f]: el.value }, 'Salvo');
      if (r) { S.form[el.dataset.f] = el.dataset.f === 'numero_id' ? null : ''; render(); if (r.pronto) await acao('conferir', {}, null).then(x => x && x.conta && toast('Conferido com a Meta')); }
      return;
    }
    if (el.dataset.f === 'endereco' || el.dataset.f === 'endereco_mcp') {  // 1.14.0: o do webhook e o do conector, cada um o seu
      const r = await acao('config', { [el.dataset.f]: el.value }, 'Endereço salvo');
      if (r) S.form[el.dataset.f] = null;
      render();
    } else if (el.dataset.pessoa) {
      await acao('pessoa', { id: el.dataset.pessoa, numero: el.value }, el.value.trim() ? 'Número salvo' : 'Número tirado');
    }
  });

  /* ---------- Arrastar para o lado na conversa: as outras conversas da lista, como os outros apps trocam de aba (dedo para a
     esquerda: a seguinte da lista, mais antiga; para a direita: a anterior, mais nova; a conversa nova, ainda vazia, vem antes
     de todas). Não vale começando na borda da tela (é o Voltar do celular), num campo, numa fileira que rola para o lado, com
     a câmera aberta, fora da conversa ou enquanto a IA responde. */
  let arraste = null;
  document.addEventListener('touchstart', ev => {
    arraste = null;
    if (S.tela || CAM || S.ch.fala || !ev.touches || ev.touches.length !== 1) return;
    const t = ev.touches[0];
    if (t.clientX < 24 || t.clientX > window.innerWidth - 24) return;
    for (let el = ev.target instanceof Element ? ev.target : ev.target.parentElement; el && el !== document.body; el = el.parentElement) {
      if (el.matches('input, textarea, select, [contenteditable], [data-noswipe]')) return;
      const st = getComputedStyle(el);
      if ((st.overflowX === 'auto' || st.overflowX === 'scroll') && el.scrollWidth > el.clientWidth + 2) return;
    }
    arraste = { x: t.clientX, y: t.clientY, at: Date.now() };
  }, { passive: true });
  document.addEventListener('touchend', ev => {
    const s = arraste;
    arraste = null;
    if (!s || S.tela || CAM || !ev.changedTouches || !ev.changedTouches.length) return;
    const t = ev.changedTouches[0], dx = t.clientX - s.x, dy = t.clientY - s.y;
    if (Math.abs(dx) < 70 || Math.abs(dx) < Math.abs(dy) * 2 || Date.now() - s.at > 800) return;
    trocarConversa(dx < 0 ? 1 : -1);
  }, { passive: true });
  document.addEventListener('touchcancel', () => { arraste = null; }, { passive: true });
  function deslizar(d, fim) {  // a conversa entra do lado para onde o dedo foi; no fim da lista, só um toque de leve
    const el = $('#ch-lista');
    if (!el || !el.animate || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    el.animate(fim ? [{ transform: 'none' }, { transform: `translateX(${d > 0 ? -14 : 14}px)` }, { transform: 'none' }]
      : [{ opacity: 0, transform: `translateX(${d > 0 ? 40 : -40}px)` }, { opacity: 1, transform: 'none' }],
    { duration: fim ? 220 : 280, easing: 'cubic-bezier(0.2, 0.8, 0.2, 1)' });
  }
  async function trocarConversa(d) {
    const c = S.ch;
    if (c.enviando || c.trocando || !c.msgs) return;
    c.trocando = true;
    try {
      if (c.lista === undefined) c.lista = (await api.conversas()).conversas || [];
      const L = c.lista, i = L.findIndex(x => x.id === c.conversa), j = i + d;  // i = -1: a conversa nova, antes de todas
      if (j < 0 || j >= L.length) { deslizar(d, true); return; }
      const r = await api.post('conversa/abrir', { id: L[j].id }); S.ch.ronda = null; S.ch.rondas = null;
      if (S.tela) return;
      Object.assign(c, { msgs: r.mensagens || [], conversa: r.conversa || null, lista: r.conversas || L });
      render();
      deslizar(d);
    } catch (err) {
      c.lista = undefined;
      toast(err.message);
    } finally {
      c.trocando = false;
    }
  }

  if (history.state && (history.state.tela || history.state.painel)) history.replaceState(null, '');  // recarregou: começa na conversa
  carregar().then(carregarConversa);
  window.addEventListener('online', () => carregar());  // 1.158.0: a rede do aparelho voltou: a tela também
  // as mensagens novas aparecem sozinhas (sem atrapalhar quem está digitando); com o conector ligado, a cada
  // 4 segundos, para o pedido de conexão aparecer logo
  let ultimaCarga = Date.now();
  setInterval(() => {
    if (document.hidden || S.tela === 'sobre') return;
    const a = document.activeElement;
    // 1.109.1: o Procurar vazio não segura (o clique numa aba põe o foco nele no computador, 1.108.0, e o pedido de conexão
    // não aparecia); o render devolve o foco a ele (voltarFoco, pelo id)
    if (a && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA') && !a.readOnly && !(a.matches('[data-busca]') && !a.value)) return;
    // 1.158.0: também a cada 4 segundos enquanto falta algo pela conexão (o app reiniciando, a rede que caiu)
    const logo = !S.e || (S.e.mcp && S.e.mcp.ligado) || Object.values(FALTOU).some(x => x.caiu) || (S.tela === 'opcoes' && (doGoogle(S.e.google).some(andandoG) || (S.e.emails || {}).lendo));
    if (!logo && Date.now() - ultimaCarga < 9500) return;
    ultimaCarga = Date.now();
    carregar();
  }, 4000);
  window.CORRERIA_TESTE = { S, render, carregar, get CAM() { return CAM; } };
  // 1.63.0 (o dono: "temos que melhorar para uso no computador"): o Tab preso na janela de cima e as setas nas escolhas
  // 1.64.0: o Abrir tudo e o Fechar tudo; 1.67.0, nas janelas sem a linha delas também (o dono: "faltou o abrir tudo e fechar
  // tudo dentro das telas de cadastro"; o modelo é a linha do Novo quadro)
  if (window.dobrarTudo) window.dobrarTudo.observar(document, { janelas: [{ janela: '#janela .janela', cabeca: '.jn-cab', cabecas: '.campo > .dobra-campo[aria-expanded], .card > .rot[aria-expanded], .rd-cab > [aria-expanded]' }] });
  document.addEventListener('dobrartudo-todas', (ev) => { S.cfgTodas = !!ev.detail.liga; render(); });
  /* 1.65.0: o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre a tela numa aba nova (o abanova.js,
     o mesmo em todos os apps), pelo painel do Home Assistant (/app/<slug>/<caminho>), que passa o resto do endereço por
     mensagem (home-assistant/properties); a tela abre pelo mesmo toque da barra lateral, depois de os dados chegarem */
  // 1.104.0 (o dono: "os textos nunca devem cortar nos botões, em todos os apps"): sem o ícone, a linha de baixo, a letra
  // menor (o semcorte.js, o mesmo em todos os apps). 1.159.0: o ícone também só sai por ele, que mede, e nunca pelo CSS (o
  // Tema e o Agrupar por ficavam sem ícone no celular mesmo com lugar)
  if (window.semCorte) window.semCorte.observar(document, { botoes: '.seg > button, .temas > button, .btn, .chip, .quem-p' });
  if (window.abaNova) window.abaNova.ligar(document);
  if (window.parent !== window) {
    let visto = null;
    const tocar = (a, v) => {
      const b = document.createElement('button');
      b.hidden = true; b.dataset.a = a;
      if (v != null) b.dataset.v = v;
      document.body.appendChild(b); b.click(); b.remove();
    };
    const abrirCaminho = (p, vez = 0) => {
      if (!S.e) { if (vez < 50) setTimeout(() => abrirCaminho(p, vez + 1), 300); return; }
      const m = /^\/conversa\/([^/]+)/.exec(p);  // 1.170.0: depois dela pode vir o id do e-mail, para cada aviso ter o seu endereço
      if (m) { let id = m[1]; try { id = decodeURIComponent(id); } catch (e) { /* como veio */ } tocar('conv-abrir', id); }
      else if (p === '/rondas') tocar('rondas-lado');
      else if (/^\/modelos(\/(gemini|claude))?$/.test(p)) tocar('ir-modelos', p.slice(9));  // 1.167.0: o aviso de um modelo novo
      else if (p === '/agora' || p === '/mais') tocar('lado-ir', p.slice(1));
    };
    window.addEventListener('message', e => {
      if (e.source !== window.parent || (e.origin && e.origin !== location.origin) || !e.data || e.data.type !== 'home-assistant/properties') return;
      const p = String((e.data.route && e.data.route.path) || '').replace(/\/+$/, '');
      if (p === visto) return;
      visto = p;
      if (p) abrirCaminho(p);
    });
    try { window.parent.postMessage({ type: 'home-assistant/subscribe-properties' }, '*'); } catch (e) { /* fora do Home Assistant */ }
  }
  if (window.tecladoComputador) window.tecladoComputador({ raiz: () => document, janelas: '#janela .janela, #sair .sair-caixa, #nv-menu .nv-caixa, #nv-janela .nv-quadro', grupos: '.chips-tempo, .chips, .seg, [role=radiogroup], [role=group]',
    // F2: o Adicionar da tela (1.109.0: a Nova ronda, o Novo quadro), a Nova <coisa> do fim ou, na Conversa, a Nova conversa.
    // 1.150.1 (o dono: "no correria o F2 deve abrir o Adicionar"): também o Adicionar dos apps (o menu da 1.86.0), que ficava de fora
    adicionar: () => { const v = (s) => [...document.querySelectorAll(s)].find((x) => x.getClientRects().length); const b = v('#app [data-a="adicionar"]') || v('#app .nova-fim .btn') || v('[data-a="ch-nova"]'); if (b) b.click(); },
    // 1.108.0 (o dono: "em todos os apps o F3 deve abrir a conversa"): aqui a Conversa é uma tela; na Tela cheia, a coluna.
    // 1.136.0 (o dono: "quando aperto f3 de novo ele não fecha a conversa, ajustar, para todos os apps"): aberta, o F3 fecha:
    // na Tela cheia, recolhe (noutra tela do painel, mostra o chat, como o Conversar); fora dela, volta para a tela de onde o
    // F3 veio (o Voltar, pela entrada que ele abriu)
    conversar: () => {
      if (!iaOn(S.e)) return;
      if (S.cheia) { if (S.aberta && !S.tela) return recolher(); if (!S.aberta) abrirConversa(); else abrirTela(''); }
      else if (!S.tela && history.state && history.state.f3) return history.back();
      else if (S.tela) { abrirTela(''); history.replaceState({ ...(history.state || {}), f3: 1 }, ''); }
      const t = $('#ch-txt'); if (t && !t.disabled) t.focus();
    } });
})();

// O teclado do celular: ao abrir uma janela, o campo recebe o foco enquanto ela ainda sobe, e o navegador rola as páginas
// em volta do app (a do Home Assistant) para "mostrar" o campo: a barra de cima some e a janela fica fora do lugar, até
// um toque. Aqui, quando um campo de texto recebe o foco (e quando o teclado muda a altura da tela), as páginas em volta
// voltam para o começo. A página do próprio app não é tocada. O mesmo código em todos os apps da família (teclado.js).
(function (win) {
  if (!win || win.__tecladoCalmo) return;
  win.__tecladoCalmo = true;
  // Nada abre o teclado sozinho (o dono: "tira de todos os apps essa merda de recurso de abrir automático o teclado"):
  // no celular, o foco num campo de texto só vem do toque da pessoa nele. O foco que o app põe (ao abrir uma janela, a
  // Conversa, um formulário) só vale se a pessoa já estava escrevendo: um campo com o foco agora ou há menos de 1 s.
  const fino = win.matchMedia && win.matchMedia("(hover: none) and (pointer: coarse)");
  const P = win.HTMLElement && win.HTMLElement.prototype;
  if (fino && fino.matches && P && P.focus) {
    let escrevendo = null, saiu = 0, toque = null, toqueEm = 0;
    const texto = (t) => {
      if (!t || !t.tagName || t.disabled || t.readOnly) return false;
      if (t.isContentEditable || t.tagName === "TEXTAREA") return true;
      return t.tagName === "INPUT" && /^(text|search|email|number|tel|url|password|)$/.test((t.getAttribute("type") || "").toLowerCase());
    };
    const alvo = (e) => (e.composedPath && e.composedPath()[0]) || e.target;
    const pode = () => !!escrevendo || Date.now() - saiu < 1000;
    // o toque foi no campo, no rótulo dele ou numa área de escrever (data-escrever: a folha do MemorIA, que põe o cursor ali)
    const tocou = (t) => {
      if (!toque || Date.now() - toqueEm > 1500) return false;
      if (toque === t || (t.contains && t.contains(toque))) return true;
      const r = toque.closest && toque.closest("label");
      return !!(r && (r.contains(t) || (r.htmlFor && r.htmlFor === t.id))) || !!(toque.closest && toque.closest("[data-escrever]"));
    };
    win.addEventListener("pointerdown", (e) => { toque = alvo(e); toqueEm = Date.now(); }, true);
    win.addEventListener("focusin", (e) => {
      const t = alvo(e);
      if (!texto(t)) { escrevendo = null; return; }
      // o foco que o navegador põe sozinho (a primeira caixa de uma janela que abre) também sai
      if (!pode() && !tocou(t)) { t.blur(); return; }
      escrevendo = t;
    }, true);
    // só a saída do campo em que a pessoa escrevia abre o prazo de 1 s: o foco que o navegador pôs e saiu (acima) não abre
    win.addEventListener("focusout", (e) => { const t = alvo(e); if (texto(t)) { if (t === escrevendo) saiu = Date.now(); escrevendo = null; } }, true);
    const focar = P.focus;
    P.focus = function () {
      if (texto(this) && !pode() && !tocou(this)) return;
      return focar.apply(this, arguments);
    };
  }
  const voltar = () => {
    for (const w of [win.parent, win.top]) {
      try {
        if (!w || w === win) continue;
        const el = w.document && w.document.scrollingElement;
        if (w.scrollY || (el && el.scrollTop)) w.scrollTo(0, 0);
      } catch (e) { /* outra origem: não dá para mexer */ }
    }
  };
  let ate = 0;
  const ciclo = () => { voltar(); if (Date.now() < ate) win.setTimeout(ciclo, 60); };
  win.addEventListener("focusin", (e) => {
    const t = (e.composedPath && e.composedPath()[0]) || e.target;
    if (!t || !/^(INPUT|TEXTAREA)$/.test(t.tagName || "")) return;
    const parado = Date.now() >= ate;
    ate = Date.now() + 900; // a janela sobe em 0,3 s e o teclado, logo depois
    if (parado) ciclo();
  }, true);
  if (win.visualViewport) win.visualViewport.addEventListener("resize", voltar);
})(window);
