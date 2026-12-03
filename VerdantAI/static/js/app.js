/* Verdant AI. Native browser APIs, safe text rendering, no CDN dependencies. */
'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const icon = name => {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.classList.add('icon');
    svg.setAttribute('aria-hidden', 'true');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', '/static/icons/sprite.svg#' + name);
    svg.append(use); return svg;
  };
  const el = (tag, className = '', text = '') => {
    const node = document.createElement(tag); node.className = className;
    if (text) node.textContent = text; return node;
  };
  const button = (className, text, handler, glyph) => {
    const node = el('button', className); node.type = 'button';
    if (glyph) node.append(icon(glyph));
    if (text) node.append(document.createTextNode(text));
    node.addEventListener('click', handler); return node;
  };
  const uid = () => crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2);
  const percent = value => Math.round(value * 100) + '%';
  const colors = {hospital: 'sage', student: 'lavender', email: 'sand', resume: 'sky', college: 'rose'};
  const glyphs = {hospital: 'medical', student: 'graduation', email: 'mail', resume: 'briefcase', college: 'building', general: 'spark'};
  const names = {hospital: 'Hospital queries', student: 'Student support', email: 'Email priority', resume: 'Resume roles', college: 'College queries', auto: 'Auto classify'};
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const initialInsights = $('insightsContent').cloneNode(true);
  let preferences = {saveHistory: false, motion: !matchMedia('(prefers-reduced-motion: reduce)').matches, theme: 'forest', provider: null};
  try { Object.assign(preferences, JSON.parse(localStorage.getItem('verdant-prefs-v1') || '{}')); } catch (_) { /* Use defaults when storage is unavailable. */ }
  const state = {catalog: [], providers: null, conversations: [], active: null, mode: 'auto', provider: 'local', busy: false, abort: null, result: null, reviewTarget: null, screen: 'chat', attachment: null};
  let toastTimer, streamTextNode;

  function toast(message) {
    clearTimeout(toastTimer); $('toast').textContent = message; $('toast').hidden = false;
    toastTimer = setTimeout(() => { $('toast').hidden = true; }, 4800);
  }
  function savePreferences() {
    try { localStorage.setItem('verdant-prefs-v1', JSON.stringify(preferences)); }
    catch (_) { toast('This browser could not save preferences. Your current session still works.'); }
  }
  function saveConversations() {
    if (!preferences.saveHistory) return;
    try {
      const snapshot = state.conversations.slice(0, 20).map(chat => ({...chat, messages: chat.messages.slice(-60)}));
      localStorage.setItem('verdant-chats-v1', JSON.stringify(snapshot));
    } catch (_) { toast('Browser storage is full or unavailable. Export your chat to keep a copy.'); }
  }
  function currentChat() { return state.conversations.find(chat => chat.id === state.active); }
  function currentHistory() { return (currentChat()?.messages || []).filter(m => m.content).map(m => ({role: m.role, content: m.content})).slice(-10); }
  function applyPreferences() {
    document.documentElement.dataset.theme = preferences.theme === 'mist' ? 'mist' : 'forest';
    document.body.classList.toggle('reduce-motion', !preferences.motion);
    $('saveHistoryToggle').checked = !!preferences.saveHistory;
    $('motionToggle').checked = !!preferences.motion;
  }
  function download(name, text, mime = 'application/json') {
    const objectURL = URL.createObjectURL(new Blob([text], {type: mime}));
    const link = el('a'); link.href = objectURL; link.download = name; document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(objectURL), 1000);
  }
  async function copy(text) {
    try { await navigator.clipboard.writeText(text); toast('Copied to clipboard.'); }
    catch (_) { toast('Clipboard access was blocked. Use Export current chat instead.'); }
  }
  async function jsonRequest(path, body) {
    const response = await fetch(path, {method: body === undefined ? 'GET' : 'POST', headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf}, body: body === undefined ? undefined : JSON.stringify(body)});
    let data;
    try { data = await response.json(); } catch (_) { throw new Error('The server returned an unreadable response. Try refreshing the page.'); }
    if (!response.ok) throw new Error(data.error || 'The request could not be completed.'); return data;
  }
  function closeMobilePanels() {
    document.body.classList.remove('sidebar-open', 'insights-open'); $('mobileShade').hidden = true;
    $('menuButton').setAttribute('aria-expanded', 'false');
    if (innerWidth <= 1080) $('insightsToggle').setAttribute('aria-expanded', 'false');
  }
  function showDialog(id) { closeMobilePanels(); if (!$(id).open) $(id).showModal(); }
  function setScreen(screen) {
    if (state.busy) { toast('Stop the current reply before switching views.'); return; }
    state.screen = screen; $('chatScreen').hidden = screen !== 'chat'; $('labScreen').hidden = screen !== 'lab';
    $('chatView').classList.toggle('active', screen === 'chat'); $('labView').classList.toggle('active', screen === 'lab');
    $('chatView').toggleAttribute('aria-current', screen === 'chat'); $('labView').toggleAttribute('aria-current', screen === 'lab');
    $('viewCrumb').textContent = screen === 'chat' ? 'Workspace' : 'Lab';
    $('conversationTitle').textContent = screen === 'chat' ? (currentChat()?.title || 'New conversation') : 'Compare classifiers';
    closeMobilePanels();
  }
  function resetInsights() {
    $('insights').classList.remove('with-result'); $('insightsContent').replaceChildren(...[...initialInsights.childNodes].map(node => node.cloneNode(true)));
    state.result = null;
  }
  function newChat() {
    if (state.busy) { toast('Stop the current reply before starting a new conversation.'); return; }
    state.active = null; setScreen('chat'); $('messages').replaceChildren(); $('welcome').hidden = false;
    $('promptInput').value = ''; clearAttachment(); resizeInput(); resetInsights(); setMode('auto'); renderRecent(); $('promptInput').focus();
  }
  function setMode(mode) {
    if (state.busy) { toast('You can change the specialist after this reply.'); $('modeSelect').value = state.mode; return; }
    state.mode = Object.hasOwn(names, mode) ? mode : 'auto'; $('modeSelect').value = state.mode;
    document.querySelectorAll('.specialist').forEach(node => node.classList.toggle('active', node.dataset.mode === state.mode));
    $('resetMode').hidden = state.mode === 'auto';
    $('modeCaption').textContent = state.mode === 'auto' ? 'A question is all it takes.' : names[state.mode] + ' · A focused lens for your next message.';
    const placeholders = {hospital: 'Ask about appointments, bills, reports, or hospital services…', student: 'Ask about a topic, assignment, exam, attendance, or career…', email: 'Paste the email you would like to prioritize…', resume: 'Paste resume text, or attach a PDF, DOCX, or text file…', college: 'Ask about admissions, fees, courses, placements, or campus…', auto: 'Ask a question, paste an email, or share your resume…'};
    $('promptInput').placeholder = placeholders[state.mode];
  }
  function renderRecent() {
    const query = $('chatSearch').value.toLowerCase(); $('recentChats').replaceChildren();
    const chats = state.conversations.filter(chat => chat.title.toLowerCase().includes(query));
    if (!chats.length) { $('recentChats').append(el('p', 'recent-empty', query ? 'No matching conversations.' : 'A little space for your next idea.')); return; }
    chats.slice(0, 20).forEach(chat => {
      const node = button('recent-item' + (chat.id === state.active ? ' selected' : ''), '', () => loadChat(chat.id), 'chat');
      node.append(el('span', '', chat.title)); node.title = chat.title; $('recentChats').append(node);
    });
  }
  function loadChat(id) {
    if (state.busy) { toast('Stop the current reply before switching conversations.'); return; }
    state.active = id; setScreen('chat'); $('welcome').hidden = true; $('messages').replaceChildren(); clearAttachment(); $('promptInput').value = ''; resizeInput();
    const chat = currentChat(); if (!chat) return;
    chat.messages.forEach(message => renderMessage(message));
    const last = [...chat.messages].reverse().find(message => message.analysis);
    last ? renderInsights(last.analysis, last) : resetInsights(); renderRecent(); scrollChat(true);
  }
  function scrollChat(force = false) {
    const pane = $('chatScroll');
    if (force || pane.scrollHeight - pane.scrollTop - pane.clientHeight < 160) pane.scrollTop = pane.scrollHeight;
  }
  function inline(parent, text) {
    // All text is inserted as text nodes. Model output is never interpreted as HTML.
    const chunks = text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g);
    chunks.forEach(chunk => {
      if (chunk.startsWith('**') && chunk.endsWith('**')) parent.append(el('strong', '', chunk.slice(2, -2)));
      else if (chunk.startsWith('`') && chunk.endsWith('`')) parent.append(el('code', '', chunk.slice(1, -1)));
      else parent.append(document.createTextNode(chunk));
    });
  }
  function markdown(parent, text) {
    parent.replaceChildren();
    const segments = text.split(/```([^\n]*)\n([\s\S]*?)```/g);
    for (let i = 0; i < segments.length; i += 3) {
      const lines = segments[i].split('\n'); let paragraph = null, list = null;
      lines.forEach(line => {
        if (!line.trim()) { paragraph = null; list = null; return; }
        const heading = line.match(/^#{1,4}\s+(.+)$/);
        const item = line.match(/^\s*(?:[-*]|\d+\.)\s+(.+)$/);
        if (heading) { const h = el('h3'); inline(h, heading[1]); parent.append(h); paragraph = null; list = null; }
        else if (item) { if (!list) { list = el(/^\s*\d/.test(line) ? 'ol' : 'ul'); parent.append(list); } const li = el('li'); inline(li, item[1]); list.append(li); paragraph = null; }
        else { list = null; if (!paragraph) { paragraph = el('p'); parent.append(paragraph); } else paragraph.append(el('br')); inline(paragraph, line); }
      });
      if (i + 2 < segments.length) {
        const block = el('div', 'code-block'), top = el('div', 'code-top');
        top.append(el('span', '', segments[i + 1].trim() || 'code'), button('message-action', 'Copy', () => copy(segments[i + 2]), 'copy'));
        block.append(top, el('pre', '', segments[i + 2])); parent.append(block);
      }
    }
  }
  function renderMessage(message) {
    const article = el('article', 'message ' + (message.role === 'user' ? 'user-message' : 'assistant-message'));
    article.dataset.messageId = message.id;
    if (message.role === 'user') {
      article.append(el('div', 'user-bubble', message.display || message.content), el('span', 'message-time', new Date(message.time).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'})));
    } else {
      const head = el('div', 'assistant-head'), logo = el('img'); logo.src = '/static/icons/logo.svg'; logo.alt = '';
      head.append(logo, el('strong', '', 'Verdant'), el('span', 'response-engine', engineName(message.engine || state.provider)));
      const text = el('div', 'assistant-text');
      if (message.content) markdown(text, message.content);
      else { const typing = el('div', 'typing'); typing.append(el('span', '', 'Understanding your message'), el('i'), el('i'), el('i')); text.append(typing); }
      article.append(head, text);
      if (message.notice) article.append(el('div', 'message-warning', message.notice));
      if (message.analysis && message.content) appendActions(article, message);
    }
    $('messages').append(article); return article;
  }
  function appendActions(article, message) {
    article.querySelector('.message-actions')?.remove();
    const actions = el('div', 'message-actions');
    const chip = button('classification-chip', message.analysis.label, () => {renderInsights(message.analysis, message); openInsightsForMobile();}, glyphs[message.analysis.domain] || 'spark');
    chip.title = 'Inspect this result';
    const copyButton = button('message-action', 'Copy', () => copy(message.content), 'copy');
    const reviewButton = button('message-action', message.analysis.verified_by_user ? 'Reviewed by you' : 'Review', () => openReview(message.analysis, message), message.analysis.verified_by_user ? 'check' : 'edit');
    actions.append(chip, copyButton, reviewButton); article.append(actions);
  }
  function domainHeading(domain, fullName) {
    const heading = el('div', 'result-domain'), mark = el('span', 'specialist-icon ' + (colors[domain] || 'sage'));
    mark.append(icon(glyphs[domain] || 'spark')); const text = el('div'); text.append(el('strong', '', fullName), el('span', '', domain === 'general' ? 'Add details or select a specialist' : 'Suggested classification'));
    heading.append(mark, text); return heading;
  }
  function tags(values, rule = false) {
    const container = el('div', 'signal-tags');
    if (!values.length) container.append(el('span', 'model-note', 'No strong signals found.'));
    values.forEach(value => container.append(el('span', 'signal-tag' + (rule ? ' rule-tag' : ''), value))); return container;
  }
  function section(title) { const node = el('section', 'insight-section'); node.append(el('div', 'insight-label', title)); return node; }
  function renderInsights(result, target) {
    state.result = result; $('insights').classList.add('with-result'); $('insightsContent').replaceChildren();
    const category = section('SUGGESTED CATEGORY'); category.append(domainHeading(result.domain, result.domain_name));
    const box = el('div', 'result-box'); box.append(el('h3', '', result.label), el('p', '', result.action));
    if (result.score !== null && result.score !== undefined) {
      const line = el('div', 'score-line'); line.append(el('span', '', 'Model score'), el('strong', '', percent(result.score)));
      const track = el('div', 'score-track'), fill = el('span'); fill.style.width = percent(result.score); track.append(fill);
      box.append(line, track, el('div', 'model-note', 'An uncalibrated estimate, not verified accuracy.'));
    } else box.append(el('div', 'model-note', result.method === 'human' ? 'Human-reviewed category · no model probability assigned.' : result.method === 'rule' ? 'Wording rule matched · no probability assigned.' : 'The classifier did not accept a category.'));
    category.append(box); $('insightsContent').append(category);
    if (result.scores?.length) {
      const alternatives = section('MODEL ALTERNATIVES');
      result.scores.slice(0, 3).forEach(score => {
        const row = el('div', 'alternative-row'), bar = el('span', 'alternative-bar'), fill = el('span'); fill.style.width = percent(score.score); bar.append(fill);
        row.append(el('span', '', score.name), bar, el('strong', '', percent(score.score))); alternatives.append(row);
      });
      if (result.method === 'rule') alternatives.append(el('div', 'model-note', 'Raw model scores are shown separately from the wording rule.'));
      $('insightsContent').append(alternatives);
    }
    if (result.rule_signals?.length) { const rules = section('WORDING RULE'); rules.append(tags(result.rule_signals, true)); $('insightsContent').append(rules); }
    const evidence = section('TEXT EVIDENCE'); evidence.append(tags((result.evidence || []).map(row => row.term)));
    evidence.append(el('div', 'model-note', 'Positive feature contributions for the suggested label. They explain the prediction, not the truth of the message.')); $('insightsContent').append(evidence);
    const statsSection = section('TEXT SIGNALS'), stats = el('div', 'nlp-stats');
    [['Words', result.nlp.word_count], ['Characters', result.nlp.character_count], ['Tone', result.nlp.sentiment]].forEach(([label, value]) => { const stat = el('div'); stat.append(el('strong', '', String(value)), el('span', '', label)); stats.append(stat); });
    statsSection.append(stats, el('div', 'model-note', 'Tone uses a small word list. It may miss context.'));
    if (result.nlp.skills.length) { statsSection.append(el('div', 'insight-label', 'SKILLS MENTIONED'), tags(result.nlp.skills)); }
    if (result.nlp.time_signals.length) { statsSection.append(el('div', 'insight-label', 'TIME SIGNALS'), tags(result.nlp.time_signals)); }
    $('insightsContent').append(statsSection);
    const review = section('YOUR REVIEW'), status = el('div', 'review-status' + (result.verified_by_user ? ' reviewed' : ''));
    status.append(icon(result.verified_by_user ? 'check' : 'info'), document.createTextNode(result.verification));
    review.append(status, el('p', 'verification-note', 'No external facts checked. A label review does not verify identity, eligibility, or document authenticity.'));
    if (result.limitations?.length > 2) review.append(el('p', 'verification-note', result.limitations[result.limitations.length - 1]));
    review.append(button('review-button', result.verified_by_user ? 'Change my review' : 'Review or correct category', () => openReview(result, target), 'edit'));
    $('insightsContent').append(review, el('div', 'model-version', result.model_version));
  }
  function openInsightsForMobile() {
    if (innerWidth <= 1080) { document.body.classList.add('insights-open'); $('mobileShade').hidden = false; }
    else document.body.classList.remove('no-insights');
    $('insightsToggle').setAttribute('aria-expanded', 'true');
  }
  function resizeInput() {
    const input = $('promptInput'); input.style.height = 'auto'; input.style.height = Math.min(180, Math.max(69, input.scrollHeight)) + 'px';
    $('inputCount').textContent = input.value.length > 15000 ? input.value.length.toLocaleString() + ' / 20,000' : 'Enter to send ↵';
  }
  function clearAttachment() { state.attachment = null; $('attachmentChip').hidden = true; $('fileInput').value = ''; }
  function engineName(provider) { return {local: 'Local guidance', ollama: 'Ollama AI', openai: 'Cloud AI'}[provider] || 'Local guidance'; }
  function setProvider(provider) {
    if (!state.providers) return;
    state.provider = state.providers[provider]?.configured ? provider : 'local'; preferences.provider = state.provider; savePreferences();
    $('engineLabel').textContent = {local: 'Local mode', ollama: 'Ollama AI', openai: 'Cloud AI'}[state.provider];
    $('cloudConsentRow').hidden = state.provider !== 'openai'; $('cloudConsent').checked = false;
    $('privacyCaption').textContent = state.provider === 'openai' ? 'Cloud AI sends text only when you allow it below the composer.' : 'Local by default. Suggested labels are yours to review.';
    document.querySelectorAll('input[name="provider"]').forEach(input => { input.checked = input.value === state.provider; });
  }
  function renderProviders() {
    $('providerOptions').replaceChildren();
    ['local', 'ollama', 'openai'].forEach(key => {
      const provider = state.providers[key], choice = el('label', 'provider-choice'), input = el('input'); input.type = 'radio'; input.name = 'provider'; input.value = key; input.checked = key === state.provider; input.disabled = !provider.configured;
      input.addEventListener('change', () => {setProvider(key); toast(engineName(key) + ' selected.');});
      const info = el('div'), title = el('strong', '', provider.name); title.append(el('span', 'provider-tag', key === 'local' ? 'Ready' : provider.configured ? 'Configured' : 'Set up first'));
      info.append(title, el('p', '', provider.description)); if (provider.model) info.append(el('p', 'model-note', 'Model: ' + provider.model));
      choice.append(input, info); $('providerOptions').append(choice);
    });
  }
  function setBusy(busy) {
    state.busy = busy; $('modeSelect').disabled = busy; $('attachButton').disabled = busy; $('promptInput').readOnly = busy;
    $('sendButton').classList.toggle('streaming', busy); $('sendButton').setAttribute('aria-label', busy ? 'Stop reply' : 'Send message');
    $('sendButton').replaceChildren(icon(busy ? 'stop' : 'arrow-up'));
  }
  async function sendMessage(event) {
    event.preventDefault(); if (state.busy) { state.abort?.abort(); return; }
    let text = $('promptInput').value.trim(); if (!text) return;
    if (text.length > 20000) { toast('Keep the message under 20,000 characters.'); return; }
    const allowCloud = $('cloudConsent').checked;
    if (state.provider === 'openai' && !allowCloud) { toast('Allow cloud AI for this message, or choose Local mode in preferences.'); $('cloudConsent').focus(); return; }
    const history = currentHistory(); let chat = currentChat();
    if (!chat) { chat = {id: uid(), title: text.replace(/\s+/g, ' ').slice(0, 58), time: Date.now(), messages: []}; state.conversations.unshift(chat); state.active = chat.id; }
    $('conversationTitle').textContent = chat.title;
    const user = {id: uid(), role:'user', content:text, time:Date.now()};
    if (state.attachment) user.display = 'Document: ' + state.attachment.filename + '\n\n' + text;
    const assistant = {id: uid(), role:'assistant', content:'', input:text, engine:state.provider, time:Date.now()};
    chat.messages.push(user, assistant); $('welcome').hidden = true; renderMessage(user); const article = renderMessage(assistant), content = article.querySelector('.assistant-text');
    $('promptInput').value = ''; clearAttachment(); resizeInput(); $('cloudConsent').checked = false; renderRecent(); scrollChat(true); setBusy(true);
    state.abort = new AbortController(); streamTextNode = null; let completed = false;
    const processEvent = (type, payload) => {
      if (type === 'analysis') { assistant.analysis = payload; renderInsights(payload, assistant); }
      if (type === 'token') {
        if (!streamTextNode) { content.replaceChildren(); streamTextNode = document.createTextNode(''); content.append(streamTextNode); content.style.whiteSpace = 'pre-wrap'; }
        assistant.content += payload.text; streamTextNode.data = assistant.content; scrollChat();
      }
      if (type === 'notice') { assistant.notice = payload.message + (payload.partial ? ' The response stopped early.' : ' Using local guidance for this reply.'); }
      if (type === 'done') { completed = true; assistant.engine = payload.provider; assistant.interrupted = payload.interrupted; }
    };
    try {
      const response = await fetch('/api/chat', {method:'POST', signal:state.abort.signal, headers:{'Content-Type':'application/json','X-CSRF-Token':csrf}, body:JSON.stringify({message:text, mode:state.mode, provider:state.provider, history, allow_cloud:allowCloud})});
      if (!response.ok) { const error = await response.json(); throw new Error(error.error || 'Could not send the message.'); }
      if (!response.body) throw new Error('This browser does not support streamed replies. Try a current browser.');
      const reader = response.body.getReader(), decoder = new TextDecoder(); let buffer = '';
      const drain = () => {
        let index;
        while ((index = buffer.indexOf('\n\n')) !== -1) {
          const frame = buffer.slice(0, index); buffer = buffer.slice(index + 2);
          const type = frame.split('\n').find(line => line.startsWith('event:'))?.slice(6).trim();
          const payload = frame.split('\n').filter(line => line.startsWith('data:')).map(line => line.slice(5).trim()).join('\n');
          if (type && payload) processEvent(type, JSON.parse(payload));
        }
      };
      while (true) { const {value, done} = await reader.read(); if (done) { buffer += decoder.decode(); drain(); break; } buffer += decoder.decode(value, {stream:true}).replace(/\r\n/g, '\n'); drain(); }
      if (!completed) assistant.notice = 'The connection ended before the reply completed. You can try again.';
    } catch (error) {
      assistant.notice = error.name === 'AbortError' ? 'Reply stopped by you.' : error.message || 'The server could not be reached. Make sure Flask is running.';
      assistant.interrupted = true;
      if (error.name !== 'AbortError') toast(assistant.notice);
    } finally {
      if (!assistant.content) assistant.content = 'No reply was completed. You can send the message again when you are ready.';
      content.style.whiteSpace = ''; markdown(content, assistant.content); article.querySelector('.response-engine').textContent = engineName(assistant.engine);
      if (assistant.notice) article.append(el('div', 'message-warning', assistant.notice));
      if (assistant.analysis) appendActions(article, assistant);
      state.abort = null; streamTextNode = null; setBusy(false); saveConversations(); scrollChat(); $('promptInput').focus();
    }
  }
  function fillReviewLabels(selected) {
    const domain = state.catalog.find(row => row.id === $('reviewDomain').value); $('reviewLabel').replaceChildren();
    (domain?.labels || []).forEach(label => { const option = el('option', '', label.name); option.value = label.id; $('reviewLabel').append(option); });
    if (selected && [...$('reviewLabel').options].some(option => option.value === selected)) $('reviewLabel').value = selected;
  }
  function openReview(result, target) {
    if (!state.catalog.length) { toast('The classifier catalog is still loading. Try again shortly.'); return; }
    state.reviewTarget = {result, target}; $('reviewDomain').replaceChildren();
    state.catalog.forEach(domain => {const option = el('option', '', domain.name); option.value = domain.id; $('reviewDomain').append(option);});
    $('reviewDomain').value = result.domain === 'general' ? (result.suggested_domain || state.catalog[0].id) : result.domain;
    fillReviewLabels(result.label_id); $('trainingConsent').checked = false; $('reviewError').hidden = true; showDialog('reviewDialog');
  }
  async function submitReview(event) {
    event.preventDefault(); if (!state.reviewTarget) return; const {result, target} = state.reviewTarget;
    $('saveReview').disabled = true; $('reviewError').hidden = true;
    try {
      const domain = $('reviewDomain').value, label = $('reviewLabel').value;
      const saved = await jsonRequest('/api/review', {domain, label, text:target?.input || '', use_for_training:$('trainingConsent').checked});
      result.original_label = result.original_label || result.label; result.label = saved.label; result.label_id = saved.label_id; result.domain = domain; result.domain_name = names[domain]; result.verified_by_user = true; result.verification = saved.verification; result.needs_review = false;
      // A human correction has no model probability or contribution evidence of its own.
      result.score = null; result.method = 'human'; result.scores = []; result.evidence = []; result.rule_signals = []; result.action = 'Category reviewed by you. Original prediction: ' + result.original_label + '.';
      if (target?.id) { const article = document.querySelector('[data-message-id="' + target.id + '"]'); if (article) appendActions(article, target); }
      if (state.screen === 'lab') renderLabCards(state.labResults); renderInsights(result, target); saveConversations(); $('reviewDialog').close(); toast(saved.notice);
    } catch (error) { $('reviewError').textContent = error.message; $('reviewError').hidden = false; }
    finally { $('saveReview').disabled = false; }
  }
  function renderLabCards(results) {
    $('labResults').replaceChildren();
    results.forEach(item => {
      const result = item.analysis, card = el('article', 'lab-result-card'); card.append(domainHeading(item.domain, names[item.domain]), el('h3', '', result.label));
      const method = result.verified_by_user ? 'Reviewed by you' : result.score === null ? (result.method === 'rule' ? 'Wording rule matched' : 'More context needed') : 'Model score ' + percent(result.score);
      card.append(el('span', 'model-note', method), el('p', '', result.action), tags(result.rule_signals?.length ? result.rule_signals : (result.evidence || []).slice(0,4).map(term => term.term)));
      card.append(button('review-button', 'Inspect & review', () => {renderInsights(result, item); openInsightsForMobile();}, 'panel'));
      $('labResults').append(card);
    });
  }
  async function runLab(event) {
    event.preventDefault(); const text = $('labInput').value.trim(); if (!text) return;
    $('runLab').disabled = true; $('runLab').textContent = 'Comparing…'; $('labResults').setAttribute('aria-busy', 'true');
    try {
      const results = await Promise.all(state.catalog.map(async domain => ({domain:domain.id, input:text, analysis:await jsonRequest('/api/classify', {message:text,mode:domain.id})})));
      state.labResults = results; renderLabCards(results); toast('Five perspectives are ready for review.');
    } catch (error) { toast(error.message); }
    finally { $('runLab').disabled = false; $('runLab').replaceChildren(icon('spark'), document.createTextNode(' Compare all five')); $('labResults').removeAttribute('aria-busy'); }
  }
  async function showEvaluation() {
    showDialog('evaluationDialog'); $('evaluationContent').replaceChildren(el('p', '', 'Loading actual evaluation results…'));
    try {
      const metrics = await jsonRequest('/api/evaluation'), parent = $('evaluationContent'); parent.replaceChildren();
      const summary = el('div', 'eval-summary');
      [['Training examples', metrics.training_samples], ['Separate test examples', metrics.evaluation_samples], ['Router accuracy', percent(metrics.router_accuracy)]].forEach(([name,value]) => {const stat = el('div','eval-stat'); stat.append(el('strong','',String(value)),el('span','',name)); summary.append(stat);});
      parent.append(summary);
      const table = el('table', 'eval-table'), head = el('thead'), tr = el('tr'); ['SPECIALIST','ACCURACY','MACRO F1','TEST N'].forEach(name => tr.append(el('th','',name))); head.append(tr); table.append(head); const body = el('tbody');
      metrics.domains.forEach(domain => {const row=el('tr'); [domain.name,percent(domain.accuracy),domain.macro_f1.toFixed(3),String(domain.evaluation_samples)].forEach(value=>row.append(el('td','',value))); body.append(row);});
      table.append(body); parent.append(table,el('div','eval-scope',metrics.scope + ' ' + metrics.caveat),el('div','model-version','Model: ' + metrics.model_version + ' · Test set: ' + metrics.evaluation_digest),button('secondary-button eval-export','Export evaluation',()=>download('VerdantAI-Evaluation.json',JSON.stringify(metrics,null,2)),'download'));
    } catch (error) { $('evaluationContent').replaceChildren(el('p','',error.message)); }
  }
  async function uploadFile(file) {
    if (!file || state.busy) return;
    if (file.size > 5 * 1024 * 1024) { toast('Choose a file under 5 MB.'); $('fileInput').value = ''; return; }
    if ($('promptInput').value.trim()) { toast('Send or clear your current draft before attaching a document.'); $('fileInput').value = ''; return; }
    $('attachButton').disabled = true;
    try {
      const form = new FormData(); form.append('file', file);
      const response = await fetch('/api/upload', {method:'POST',headers:{'X-CSRF-Token':csrf},body:form}); const extracted = await response.json(); if (!response.ok) throw new Error(extracted.error || 'The file could not be read.');
      state.attachment = extracted; $('promptInput').value = extracted.text; $('attachmentName').textContent = extracted.filename; $('attachmentChip').hidden = false; resizeInput(); toast(extracted.notice); $('promptInput').focus();
    } catch (error) { toast(error.message); $('fileInput').value = ''; }
    finally { $('attachButton').disabled = false; }
  }

  $('chatForm').addEventListener('submit', sendMessage);
  $('sendButton').addEventListener('click', event => {if (state.busy) {event.preventDefault(); state.abort?.abort();}});
  $('promptInput').addEventListener('input', resizeInput);
  $('promptInput').addEventListener('keydown', event => {if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {event.preventDefault(); if (!state.busy) $('chatForm').requestSubmit();}});
  $('newChat').addEventListener('click', newChat); $('chatView').addEventListener('click', () => setScreen('chat')); $('labView').addEventListener('click', () => setScreen('lab'));
  $('modeSelect').addEventListener('change', () => setMode($('modeSelect').value)); $('resetMode').addEventListener('click', () => setMode('auto'));
  document.querySelectorAll('[data-mode]').forEach(node => node.addEventListener('click', () => {if (state.busy) {toast('Stop the reply before switching specialists.');return;} setScreen('chat'); setMode(node.dataset.mode); $('promptInput').focus();}));
  document.querySelectorAll('[data-example]').forEach(node => node.addEventListener('click', () => {const domain=state.catalog.find(row=>row.id===node.dataset.example); if (!domain) {toast('The app is connecting to Flask. Try again shortly.'); return;} setMode(domain.id); $('promptInput').value=domain.examples[0]; resizeInput(); $('promptInput').focus();}));
  ['openSettings','engineStatus','privacySettings'].forEach(id => $(id).addEventListener('click', () => showDialog('settingsDialog')));
  ['helpButton','shortcutButton'].forEach(id=>$(id).addEventListener('click',()=>showDialog('helpDialog')));
  $('evaluationView').addEventListener('click', showEvaluation); $('labForm').addEventListener('submit', runLab); $('reviewForm').addEventListener('submit', submitReview); $('reviewDomain').addEventListener('change',()=>fillReviewLabels());
  document.querySelectorAll('.modal-close').forEach(node=>node.addEventListener('click',()=>node.closest('dialog').close()));
  document.querySelectorAll('dialog').forEach(dialog=>dialog.addEventListener('click',event=>{if(event.target===dialog){const r=dialog.getBoundingClientRect(); if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)dialog.close();}}));
  $('saveHistoryToggle').addEventListener('change',()=>{preferences.saveHistory=$('saveHistoryToggle').checked; savePreferences(); if(preferences.saveHistory)saveConversations(); else try{localStorage.removeItem('verdant-chats-v1');}catch(_){} toast(preferences.saveHistory?'Browser history enabled on this device.':'Saved browser history removed. Current conversations remain until reload.');});
  $('motionToggle').addEventListener('change',()=>{preferences.motion=$('motionToggle').checked; applyPreferences(); savePreferences();});
  $('themeButton').addEventListener('click',()=>{preferences.theme=preferences.theme==='mist'?'forest':'mist'; applyPreferences(); savePreferences();});
  $('exportChat').addEventListener('click',()=>{const chat=currentChat(); if(!chat){toast('Start a conversation before exporting.');return;} download('VerdantAI-Conversation.json',JSON.stringify({project:'Verdant AI',exported_at:new Date().toISOString(),conversation:chat},null,2));});
  $('clearHistory').addEventListener('click',()=>{if(state.busy){toast('Stop the reply before clearing conversations.');return;} showDialog('confirmDialog');}); $('cancelClear').addEventListener('click',()=>$('confirmDialog').close());
  $('confirmClear').addEventListener('click',()=>{state.conversations=[]; try{localStorage.removeItem('verdant-chats-v1');}catch(_){} $('confirmDialog').close(); $('settingsDialog').close(); newChat(); toast('Conversations cleared.');});
  $('searchChats').addEventListener('click',()=>{$('chatSearch').hidden=!$('chatSearch').hidden;if(!$('chatSearch').hidden)$('chatSearch').focus();else{$('chatSearch').value='';renderRecent();}}); $('chatSearch').addEventListener('input',renderRecent);
  $('attachButton').addEventListener('click',()=>$('fileInput').click()); $('fileInput').addEventListener('change',()=>uploadFile($('fileInput').files[0]));
  $('removeAttachment').addEventListener('click',()=>{if(state.attachment&&$('promptInput').value===state.attachment.text){$('promptInput').value='';resizeInput();} clearAttachment();});
  $('menuButton').addEventListener('click',()=>{const opened=document.body.classList.toggle('sidebar-open');document.body.classList.remove('insights-open');$('mobileShade').hidden=!opened;$('menuButton').setAttribute('aria-expanded',String(opened));});
  $('mobileShade').addEventListener('click',closeMobilePanels); $('closeInsights').addEventListener('click',closeMobilePanels);
  $('insightsToggle').addEventListener('click',()=>{if(innerWidth<=1080){const open=document.body.classList.toggle('insights-open');document.body.classList.remove('sidebar-open');$('mobileShade').hidden=!open;$('insightsToggle').setAttribute('aria-expanded',String(open));}else{const hidden=document.body.classList.toggle('no-insights');$('insightsToggle').setAttribute('aria-expanded',String(!hidden));}});
  addEventListener('resize',()=>{closeMobilePanels();if(innerWidth>1080)$('insightsToggle').setAttribute('aria-expanded',String(!document.body.classList.contains('no-insights')));});
  document.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();document.querySelectorAll('dialog[open]').forEach(dialog=>dialog.close());newChat();}if(event.key==='Escape')closeMobilePanels();});

  async function initialize() {
    applyPreferences();
    if(preferences.saveHistory)try{const saved=JSON.parse(localStorage.getItem('verdant-chats-v1')||'[]');if(Array.isArray(saved))state.conversations=saved.filter(chat=>chat&&typeof chat.title==='string'&&Array.isArray(chat.messages)&&typeof chat.id==='string').slice(0,20);}catch(_){toast('Saved history could not be loaded. You can start a new conversation.');}
    renderRecent(); if(innerWidth<=1080)$('insightsToggle').setAttribute('aria-expanded','false');
    $('newChat').querySelector('kbd').textContent=navigator.platform.includes('Mac')?'⌘ K':'Ctrl K';
    try{const status=await jsonRequest('/api/status'); state.catalog=status.classifiers;state.providers=status.providers;setProvider(preferences.provider||status.providers.default);renderProviders();}
    catch(error){$('engineLabel').textContent='Server unavailable';toast('Could not connect to Flask. Keep python app.py running, then refresh this page.');}
  }
  initialize();
})();
