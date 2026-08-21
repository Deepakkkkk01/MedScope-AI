import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Copy, Check, Download, FileText, Sparkles, ExternalLink, ShieldCheck, AlertTriangle, ShieldAlert, CheckCircle2, HelpCircle } from 'lucide-react';

export default function GroundedSummary({ markdown, query, citations, isBiomedicalScope = true, evidenceSufficiency = 'SUFFICIENT', onPmidClick }) {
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
    const blob = new Blob([`# MedScope 2.0 Clinical Synthesis Report\n\nQuery: ${query}\nDate: ${new Date().toLocaleDateString()}\n\n---\n\n${markdown}${referencesText}`], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `MedScope_Synthesis_${query.slice(0, 30).replace(/\s+/g, '_')}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Custom text renderer to parse [PMID:XXXX] into interactive clickable badges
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
          title={`Click to inspect study details for PMID: ${pmid}`}
        >
          <span>PMID:{pmid}</span>
          <ExternalLink size={10} style={{ opacity: 0.7 }} />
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
      <p style={{ lineHeight: 1.7, margin: '0.6rem 0', fontSize: '0.96rem' }}>
        {React.Children.map(children, child => typeof child === 'string' ? renderFormattedText(child) : child)}
      </p>
    ),
    li: ({ children }) => (
      <li style={{ margin: '0.5rem 0', lineHeight: 1.6, fontSize: '0.93rem' }}>
        {React.Children.map(children, child => typeof child === 'string' ? renderFormattedText(child) : child)}
      </li>
    ),
    strong: ({ children }) => (
      <strong style={{ color: '#f8fafc', fontWeight: 600 }}>
        {React.Children.map(children, child => typeof child === 'string' ? renderFormattedText(child) : child)}
      </strong>
    )
  };

  const isScopeRejected = isBiomedicalScope === false;
  const isInsufficient = evidenceSufficiency === 'INSUFFICIENT';

  return (
    <div className="glass-panel" style={{ padding: '1.75rem', position: 'relative' }}>
      {/* Header Actions */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        borderBottom: '1px solid var(--border-subtle)',
        paddingBottom: '1rem',
        marginBottom: '1.25rem',
        flexWrap: 'wrap',
        gap: '0.75rem'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            background: isScopeRejected ? 'rgba(239, 68, 68, 0.15)' : isInsufficient ? 'rgba(245, 158, 11, 0.15)' : 'rgba(6, 182, 212, 0.15)',
            border: `1px solid ${isScopeRejected ? 'rgba(239, 68, 68, 0.3)' : isInsufficient ? 'rgba(245, 158, 11, 0.3)' : 'rgba(6, 182, 212, 0.3)'}`,
            borderRadius: '8px',
            padding: '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            {isScopeRejected ? (
              <ShieldAlert size={18} color="#ef4444" />
            ) : isInsufficient ? (
              <AlertTriangle size={18} color="#f59e0b" />
            ) : (
              <Sparkles size={18} color="var(--cyan-bright)" />
            )}
          </div>
          <div>
            <h2 style={{ fontSize: '1.2rem', fontWeight: 700, margin: 0 }}>
              {isScopeRejected ? 'Biomedical Scope Guard' : isInsufficient ? 'Evidence Sufficiency Assessment' : 'Executive Clinical Synthesis'}
            </h2>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              {isScopeRejected ? (
                <span style={{ color: '#fca5a5' }}>Query outside biomedical research domain</span>
              ) : isInsufficient ? (
                <span style={{ color: '#fcd34d' }}>Insufficient neural cross-encoder evidence match</span>
              ) : (
                <>
                  <ShieldCheck size={12} color="var(--emerald-bright)" />
                  <span>Direct Answer & Key Points grounded in {citations.length} primary PubMed records</span>
                </>
              )}
            </div>
          </div>
        </div>

        {!isScopeRejected && (
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              onClick={handleCopy}
              style={{
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--border-subtle)',
                color: 'var(--text-primary)',
                borderRadius: '8px',
                padding: '6px 12px',
                fontSize: '0.8rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                transition: 'all 0.2s ease'
              }}
            >
              {copied ? <Check size={14} color="#34d399" /> : <Copy size={14} />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>

            <button
              onClick={handleDownload}
              style={{
                background: 'rgba(6, 182, 212, 0.12)',
                border: '1px solid rgba(6, 182, 212, 0.3)',
                color: 'var(--cyan-bright)',
                borderRadius: '8px',
                padding: '6px 12px',
                fontSize: '0.8rem',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                transition: 'all 0.2s ease'
              }}
            >
              <Download size={14} />
              <span>Export Report</span>
            </button>
          </div>
        )}
      </div>

      {/* Markdown Content */}
      <div className="markdown-content">
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={customComponents}>
          {markdown}
        </ReactMarkdown>
      </div>
    </div>
  );
}

