const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];
const money = (n) => new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(Number(n || 0));
const palette = ['#2563eb', '#12b8a6', '#b554f4', '#f59e0b', '#ef4444', '#0ea5e9', '#64748b'];

const state = { overview: null, samples: [] };

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

function animateNumber(el, end, prefix = '', suffix = '') {
  const startTime = performance.now();
  const duration = 950;
  const target = Number(end || 0);
  function tick(now) {
    const p = Math.min(1, (now - startTime) / duration);
    const ease = 1 - Math.pow(1 - p, 3);
    el.textContent = `${prefix}${money(target * ease)}${suffix}`;
    if (p < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function renderMetrics(cards) {
  const metrics = [
    { label: 'Total revenue', value: cards.revenue, prefix: '₹', text: 'Paid order revenue generated from the seeded SQLite commerce dataset.' },
    { label: 'Paid orders', value: cards.paid_orders, text: 'Distinct successful orders available for analysis.' },
    { label: 'Customers', value: cards.customers, text: 'Synthetic customer profiles across segments and regions.' },
    { label: 'Support tickets', value: cards.total_tickets, text: `${cards.negative_tickets} negative tickets · ${cards.avg_resolution_hours}h avg resolution.` },
  ];
  $('#metricGrid').innerHTML = metrics.map((m, i) => `
    <article class="metric-card" style="animation-delay:${i * 70}ms">
      <span>${m.label}</span>
      <strong data-value="${m.value}" data-prefix="${m.prefix || ''}">0</strong>
      <p>${m.text}</p>
    </article>
  `).join('');
  $$('#metricGrid strong').forEach(el => animateNumber(el, el.dataset.value, el.dataset.prefix || ''));
}

function clearCanvas(canvas) {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = Math.max(1, rect.width * dpr);
  canvas.height = Math.max(1, rect.height * dpr);
  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);
  return { ctx, width: rect.width, height: rect.height };
}

function drawRevenueChart(rows) {
  const canvas = $('#revenueChart');
  const { ctx, width, height } = clearCanvas(canvas);
  const pad = { l: 52, r: 22, t: 22, b: 44 };
  const values = rows.map(r => Number(r.revenue || 0));
  const max = Math.max(...values) * 1.15;
  const min = 0;
  const x = (i) => pad.l + (i / Math.max(1, rows.length - 1)) * (width - pad.l - pad.r);
  const y = (v) => height - pad.b - ((v - min) / (max - min || 1)) * (height - pad.t - pad.b);

  ctx.clearRect(0, 0, width, height);
  ctx.strokeStyle = '#e5e7eb';
  ctx.lineWidth = 1;
  ctx.font = '12px Inter, system-ui';
  ctx.fillStyle = '#64748b';
  for (let i = 0; i <= 4; i++) {
    const yy = pad.t + i * (height - pad.t - pad.b) / 4;
    ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(width - pad.r, yy); ctx.stroke();
  }
  rows.forEach((r, i) => {
    if (i % Math.ceil(rows.length / 6) === 0) ctx.fillText(String(r.month).slice(2), x(i) - 12, height - 16);
  });

  const grad = ctx.createLinearGradient(0, pad.t, 0, height - pad.b);
  grad.addColorStop(0, 'rgba(37,99,235,.34)');
  grad.addColorStop(1, 'rgba(37,99,235,0)');
  ctx.beginPath();
  rows.forEach((r, i) => {
    const xx = x(i), yy = y(Number(r.revenue || 0));
    if (i === 0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
  });
  ctx.lineTo(x(rows.length - 1), height - pad.b);
  ctx.lineTo(x(0), height - pad.b);
  ctx.closePath(); ctx.fillStyle = grad; ctx.fill();

  ctx.beginPath();
  rows.forEach((r, i) => {
    const xx = x(i), yy = y(Number(r.revenue || 0));
    if (i === 0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
  });
  ctx.strokeStyle = '#2563eb'; ctx.lineWidth = 3; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
  rows.forEach((r, i) => {
    const xx = x(i), yy = y(Number(r.revenue || 0));
    if (i % 3 === 0 || i === rows.length - 1) {
      ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.arc(xx, yy, 5, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#2563eb'; ctx.lineWidth = 2; ctx.stroke();
    }
  });
}

function drawSegmentChart(rows) {
  const canvas = $('#segmentChart');
  const { ctx, width, height } = clearCanvas(canvas);
  const total = rows.reduce((s, r) => s + Number(r.revenue || 0), 0) || 1;
  const cx = width / 2, cy = height / 2, radius = Math.min(width, height) * 0.34;
  let start = -Math.PI / 2;
  ctx.clearRect(0, 0, width, height);
  rows.forEach((r, i) => {
    const angle = (Number(r.revenue || 0) / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, start, start + angle);
    ctx.closePath();
    ctx.fillStyle = palette[i % palette.length];
    ctx.fill();
    start += angle;
  });
  ctx.globalCompositeOperation = 'destination-out';
  ctx.beginPath(); ctx.arc(cx, cy, radius * .58, 0, Math.PI * 2); ctx.fill();
  ctx.globalCompositeOperation = 'source-over';
  ctx.fillStyle = '#0f172a'; ctx.font = '700 23px Inter, system-ui'; ctx.textAlign = 'center';
  ctx.fillText('Segments', cx, cy - 4);
  ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, system-ui';
  ctx.fillText('revenue mix', cx, cy + 18);

  $('#segmentLegend').innerHTML = rows.map((r, i) => `
    <span class="legend-item"><i class="legend-dot" style="background:${palette[i % palette.length]}"></i>${r.segment}</span>
  `).join('');
}

function renderTable(rows, table = $('#resultTable')) {
  if (!rows || !rows.length) {
    table.innerHTML = '<tbody><tr><td>No rows returned.</td></tr></tbody>';
    return;
  }
  const cols = Object.keys(rows[0]);
  table.innerHTML = `
    <thead><tr>${cols.map(c => `<th>${c}</th>`).join('')}</tr></thead>
    <tbody>${rows.map(row => `<tr>${cols.map(c => `<td>${row[c] ?? ''}</td>`).join('')}</tr>`).join('')}</tbody>
  `;
}

function renderAnswer(data) {
  const sqlBlock = data.sql && !String(data.sql).startsWith('Generated') ? `<code>${escapeHtml(data.sql.trim())}</code>` : '';
  const rows = data.rows || [];
  $('#aiAnswer').classList.remove('muted-answer');
  $('#aiAnswer').innerHTML = `
    <strong>${escapeHtml(data.title || 'AI analysis')}</strong>
    <p>${escapeHtml(data.answer || 'Analysis complete.')}</p>
    ${sqlBlock}
    ${rows.length ? `<div class="table-shell" style="margin-top:12px;max-height:240px"><table id="aiMiniTable"></table></div>` : ''}
  `;
  if (rows.length) renderTable(rows, $('#aiMiniTable'));
}

function escapeHtml(str) {
  return String(str).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

async function askQuestion(question) {
  $('#askInput').value = question || $('#askInput').value;
  const q = $('#askInput').value.trim();
  if (!q) return;
  $('#aiAnswer').classList.remove('muted-answer');
  $('#aiAnswer').innerHTML = '<strong>Thinking locally...</strong><p>Routing intent, choosing SQL, and scanning the SQLite dataset.</p>';
  const data = await api('/api/ask', { method: 'POST', body: JSON.stringify({ question: q }) });
  renderAnswer(data);
}

async function runSql() {
  const sql = $('#sqlEditor').value;
  const data = await api('/api/query', { method: 'POST', body: JSON.stringify({ sql, limit: 160 }) });
  if (!data.ok) {
    $('#resultTable').innerHTML = `<tbody><tr><td style="color:#b91c1c;font-weight:700">${escapeHtml(data.error)}</td></tr></tbody>`;
    return;
  }
  renderTable(data.rows);
}

async function doctorSql() {
  const data = await api('/api/doctor', { method: 'POST', body: JSON.stringify({ sql: $('#sqlEditor').value }) });
  $('#doctorBox').style.display = 'block';
  $('#doctorBox').innerHTML = `<strong>${escapeHtml(data.message)}</strong><br>${data.suggestions.map(s => `• ${escapeHtml(s)}`).join('<br>')}`;
}

function renderSignals(data) {
  const items = [];
  (data.daily_revenue_anomalies || []).slice(-5).reverse().forEach(a => {
    items.push({ icon: '↯', title: `${a.label} · ${a.day}`, text: `Revenue ₹${money(a.revenue)} · refund ${a.refund_rate}% · z ${a.z_score}` });
  });
  (data.churn_risk || []).slice(0, 3).forEach(c => {
    items.push({ icon: '!', title: `Customer risk · ${c.name}`, text: `${c.segment} · risk ${c.risk_score} · value ₹${money(c.lifetime_value)}` });
  });
  (data.inventory_pressure || []).slice(0, 3).forEach(p => {
    items.push({ icon: '□', title: `Inventory pressure · ${p.name}`, text: `${p.category} · estimated stock ${p.estimated_stock} · demand ${p.avg_monthly_units}/mo` });
  });
  $('#signalList').innerHTML = items.map(item => `
    <div class="signal-item">
      <span class="signal-icon">${item.icon}</span>
      <div><strong>${escapeHtml(item.title)}</strong><small>${escapeHtml(item.text)}</small></div>
    </div>
  `).join('') || '<p>No signals found.</p>';
}

async function renderSchema() {
  const data = await api('/api/schema');
  $('#schemaCards').innerHTML = data.tables.map(t => `
    <div class="schema-card"><strong>${t.table}<span>${t.rows}</span></strong><small>${t.columns.map(c => c.name).join(', ')}</small></div>
  `).join('');
}

async function loadSamples() {
  const data = await api('/api/samples');
  state.samples = data.samples;
  $('#sampleSelect').innerHTML = state.samples.map((s, i) => `<option value="${i}">${escapeHtml(s.title)}</option>`).join('');
  $('#sqlEditor').value = state.samples[0]?.sql || 'SELECT 1;';
}

async function boot() {
  const [overviewData, anomalyData] = await Promise.all([api('/api/overview'), api('/api/anomalies')]);
  state.overview = overviewData;
  renderMetrics(overviewData.cards);
  drawRevenueChart(overviewData.monthly_revenue);
  drawSegmentChart(overviewData.segment_revenue);
  renderSignals(anomalyData);
  await renderSchema();
  await loadSamples();
  await runSql();
}

window.addEventListener('resize', () => {
  if (state.overview) {
    drawRevenueChart(state.overview.monthly_revenue);
    drawSegmentChart(state.overview.segment_revenue);
  }
});

$('#askBtn').addEventListener('click', () => askQuestion());
$('#askInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') askQuestion(); });
$$('[data-question]').forEach(btn => btn.addEventListener('click', () => askQuestion(btn.dataset.question)));
$('#jumpAsk').addEventListener('click', () => { location.hash = 'assistant'; setTimeout(() => $('#askInput').focus(), 250); });
$('#loadDemo').addEventListener('click', () => askQuestion('show unusual anomalies and business problems'));
$('#refreshAnomalies').addEventListener('click', async () => renderSignals(await api('/api/anomalies')));
$('#runSql').addEventListener('click', runSql);
$('#doctorBtn').addEventListener('click', doctorSql);
$('#sampleSelect').addEventListener('change', () => {
  $('#sqlEditor').value = state.samples[Number($('#sampleSelect').value)]?.sql || '';
  $('#doctorBox').style.display = 'none';
});

boot().catch(err => {
  console.error(err);
  $('#metricGrid').innerHTML = `<article class="metric-card"><strong>Startup error</strong><p>${escapeHtml(err.message)}</p></article>`;
});
