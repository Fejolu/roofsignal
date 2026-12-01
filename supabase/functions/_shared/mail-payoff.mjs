const payoffText = 'RoofSignal · Property Intelligence';
const payoffHtml = '<p data-roofsignal-payoff style="max-width:600px;margin:0 auto;padding:16px 24px 24px;font:12px/1.5 Arial,Helvetica,sans-serif;color:#68726d;text-align:center">RoofSignal · Property Intelligence</p>';

/** Add the same signature to each available mail format without changing delivery metadata. */
export function withMailPayoff(payload) {
  const result = {...payload};
  for (const key of ['textContent', 'text']) {
    const value = result[key];
    if (typeof value === 'string' && !value.endsWith(payoffText)) result[key] = value + '\n\n' + payoffText;
  }
  for (const key of ['htmlContent', 'html']) {
    const value = result[key];
    if (typeof value !== 'string' || value.includes('data-roofsignal-payoff')) continue;
    const end = /<\/body\s*>/i.exec(value);
    result[key] = end ? value.slice(0, end.index) + payoffHtml + value.slice(end.index) : value + payoffHtml;
  }
  return result;
}
