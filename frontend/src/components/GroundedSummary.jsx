import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Copy, Check, Download, ExternalLink, AlertTriangle, ShieldAlert } from 'lucide-react';

export default function GroundedSummary({
  markdown,
  query,
  citations = [],
  isBiomedicalScope = true,
  evidenceSufficiency = 'SUFFICIENT',
  onPmidClick
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    const referencesText = citations && citations.length > 0
      ? `\n\n---\n## Grounded References\n\n${citations.map(c => `- **[PMID: ${c.pmid}]** ${c.title} (${c.journal}, ${c.year || 'N/A'}). DOI: ${c.doi || 'N/A'}`).join('\n')}`
      : '';
    const blob = new Blob([`# MedScope AI Evidence Synthesis Report\n\nQuery: ${query}\nDate: ${new Date().toLocaleDateString()}\n\n---\n\n${markdown}${referencesText}`], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `MedScope_AI_Synthesis_${query.slice(0, 30).replace(/\s+/g, '_')}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Custom text renderer to convert [PMID:XXXX] into interactive clickable buttons
  const renderFormattedText = (text) => {
    if (typeof text !== 'string') return text;

    const parts = [];
    const regex = /\[PMID:\s*(\d+)\]/g;
    let lastIndex = 0;
    let match;

    while ((match = regex.exec(text)) !== null) {
      if (match.index > lastIndex) {
        parts.push(text.substring(lastIndex, match.index));
      }
      const pmid = match[1];
      parts.push(
        <button
          key={`${pmid}-${match.index}`}
          className="pmid-badge"
          onClick={(e) => {
            e.stopPropagation();
            onPmidClick(pmid);
          }}
          title={`View study details for PMID: ${pmid}`}
        >
          <span>PMID:{pmid}</span>
          <ExternalLink size={10} style={{ opacity: 0.8 }} />
        </button>
      );
      lastIndex = regex.lastIndex;
    }

    if (lastIndex < text.length) {
      parts.push(text.substring(lastIndex));
    }

    return parts.length > 0 ? parts : text;
  };

  const customComponents = {
    p: ({ children }) => (
      <p style={{ lineHeight: 1.7, margin: '0.6rem 0', fontSize: '0.95rem', color: 'var(--text-secondary)' }}>
        {React.Children.map(children, child => typeof child === 'string' ? renderFormattedText(child) : child)}
      </p>
    ),
    li: ({ children }) => (
      <li style={{ margin: '0.4rem 0', lineHeight: 1.6, fontSize: '0.93rem', color: 'var(--text-secondary)' }}>
        {React.Children.map(children, child => typeof child === 'string' ? renderFormattedText(child) : child)}
      </li>
    ),
    strong: ({ children }) => (
      <strong style={{ color: 'var(--text-primary)', fontWeight: 600 }}>
        {React.Children.map(children, child => typeof child === 'string' ? renderFormattedText(child) : child)}
      </strong>
    )
  };

  const isScopeRejected = isBiomedicalScope === false;
  const isInsufficient = evidenceSufficiency === 'INSUFFICIENT';

  return (
    <div className="academic-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
      {/* Header Toolbar */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid var(--border-subtle)',
        paddingBottom: '0.85rem',
        marginBottom: '1.25rem',
        flexWrap: 'wrap',
        gap: '0.75rem'
      }}>
        <div>
          <h2 style={{ fontSize: '1.15rem', fontWeight: 600, margin: 0, color: 'var(--text-primary)' }}>
            {isScopeRejected ? 'Biomedical Scope Alert' : isInsufficient ? 'Evidence Assessment' : 'Evidence Synthesis'}
          </h2>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
            {isScopeRejected
              ? 'Query outside biomedical research domain'
              : isInsufficient
              ? 'Limited peer-reviewed literature matching query'
              : `Grounded in ${citations.length} peer-reviewed source${citations.length === 1 ? '' : 's'}`}
          </span>
        </div>

        {!isScopeRejected && (
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              type="button"
              onClick={handleCopy}
              className="btn-secondary"
            >
              {copied ? <Check size={14} color="#34d399" /> : <Copy size={14} />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>

            <button
              type="button"
              onClick={handleDownload}
              className="btn-secondary"
            >
              <Download size={14} />
              <span>Export</span>
            </button>
          </div>
        )}
      </div>

      {/* Alerts if scope or insufficient */}
      {isScopeRejected && (
        <div style={{
          backgroundColor: 'var(--accent-red-subtle)',
          border: '1px solid rgba(239, 68, 68, 0.3)',
          borderRadius: 'var(--radius-md)',
          padding: '0.85rem 1rem',
          color: '#fca5a5',
          fontSize: '0.88rem',
          display: 'flex',
          alignItems: 'center',
          gap: '0.75rem',
          marginBottom: '1rem'
        }}>
          <ShieldAlert size={18} color="#ef4444" style={{ flexShrink: 0 }} />
          <span>Please provide a biomedical or clinical inquiry (e.g., pharmacology, pathology, treatments, or clinical trials).</span>
        </div>
      )}

      {isInsufficient && !isScopeRejected && (
        <div style={{
          backgroundColor: 'var(--accent-amber-subtle)',
          border: '1px solid rgba(245, 158, 11, 0.3)',
          borderRadius: 'var(--radius-md)',
          padding: '0.85rem 1rem',
          color: '#fcd34d',
          fontSize: '0.88rem',
          display: 'flex',
          alignItems: 'center',
          gap: '0.75rem',
          marginBottom: '1rem'
        }}>
          <AlertTriangle size={18} color="#f59e0b" style={{ flexShrink: 0 }} />
          <span>Direct evidence matches were limited. Synthesized findings may rely on partial literature alignment.</span>
        </div>
      )}

      {/* Synthesis Markdown */}
      <div className="markdown-body">
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={customComponents}>
          {markdown}
        </ReactMarkdown>
      </div>
    </div>
  );
}
