/**
 * Converts a conversation to a Markdown string and triggers a browser download.
 */

function shortModelName(model) {
  if (!model) return 'unknown';
  return model.split('/')[1] || model;
}

function formatStage1(stage1) {
  if (!stage1 || stage1.length === 0) return '';
  const blocks = stage1.map((r) => {
    return `#### ${shortModelName(r.model)}\n\n${r.response || ''}`;
  });
  return `### Stage 1 — Individual Responses\n\n${blocks.join('\n\n---\n\n')}\n\n`;
}

function formatStage2(stage2, metadata) {
  if (!stage2 || stage2.length === 0) return '';
  const labelToModel = metadata?.label_to_model || {};
  const aggregate = metadata?.aggregate_rankings || [];

  const evaluations = stage2.map((r) => {
    let text = r.ranking || '';
    Object.entries(labelToModel).forEach(([label, model]) => {
      const re = new RegExp(label, 'g');
      text = text.replace(re, `**${shortModelName(model)}**`);
    });
    return `#### ${shortModelName(r.model)}\n\n${text}`;
  });

  let agg = '';
  if (aggregate.length > 0) {
    agg = '\n#### Aggregate Rankings\n\n';
    aggregate.forEach((a, i) => {
      agg += `${i + 1}. **${shortModelName(a.model)}** — avg ${a.average_rank.toFixed(
        2
      )} (${a.rankings_count} votes)\n`;
    });
  }

  return `### Stage 2 — Peer Rankings\n\n${evaluations.join(
    '\n\n---\n\n'
  )}\n${agg}\n`;
}

function formatStage3(stage3) {
  if (!stage3) return '';
  return `### Stage 3 — Final Council Answer\n\n_Chairman: ${shortModelName(
    stage3.model
  )}_\n\n${stage3.response || ''}\n`;
}

export function conversationToMarkdown(conversation) {
  if (!conversation) return '';
  const title = conversation.title || 'Conversation';
  const date = conversation.created_at
    ? new Date(conversation.created_at).toLocaleString()
    : '';

  let md = `# ${title}\n\n_${date}_\n\n`;

  conversation.messages.forEach((msg) => {
    if (msg.role === 'user') {
      md += `\n## You\n\n${msg.content || ''}\n\n`;
    } else if (msg.role === 'assistant') {
      md += `\n## LLM Council\n\n`;
      md += formatStage1(msg.stage1);
      md += formatStage2(msg.stage2, msg.metadata);
      md += formatStage3(msg.stage3);
    }
  });

  return md;
}

export function downloadMarkdown(conversation) {
  const md = conversationToMarkdown(conversation);
  const safeTitle = (conversation?.title || 'conversation')
    .toLowerCase()
    .replace(/[^a-z0-9À-ſ]+/gi, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60) || 'conversation';

  const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${safeTitle}.md`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
