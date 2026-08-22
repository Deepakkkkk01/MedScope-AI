import React, { useEffect } from 'react';
import { X, ExternalLink, BookOpen, Users, Calendar } from 'lucide-react';

export default function CitationDrawer({ pmid, article, onClose }) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!article) return null;

  const scorePercent = article.cross_encoder_score !== undefined && article.cross_encoder_score !== null
    ? Math.round(article.cross_encoder_score * 100)
    : Math.round((article.bi_encoder_score || 0.5) * 100);

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.7)',
        backdropFilter: 'blur(4px)',
        zIndex: 100,
        display: 'flex',
        justifyContent: 'flex-end'
      }}
      onClick={onClose}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '600px',
          height: '100%',
          backgroundColor: 'var(--bg-surface)',
          borderLeft: '1px solid var(--border-medium)',
          boxShadow: 'var(--shadow-lg)',
          display: 'flex',
          flexDirection: 'column',
          overflowY: 'auto',
          padding: '1.5rem',
          position: 'relative'
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span className="pmid-badge" style={{ fontSize: '0.85rem' }}>
              PMID: {article.pmid}
            </span>
            <span className="badge badge-emerald">
              {article.study_design}
            </span>
          </div>

          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: '1px solid var(--border-subtle)',
              borderRadius: 'var(--radius-sm)',
              padding: '4px',
              color: 'var(--text-muted)',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Paper Title */}
        <h3 style={{ fontSize: '1.15rem', fontWeight: 600, lineHeight: 1.4, marginBottom: '0.75rem', color: 'var(--text-primary)' }}>
          {article.title}
        </h3>

        {/* Metadata */}
        <div style={{
          backgroundColor: 'var(--bg-surface-subtle)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-md)',
          padding: '0.85rem',
          marginBottom: '1.25rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '6px',
          fontSize: '0.82rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--accent-cyan)' }}>
            <BookOpen size={14} />
            <span style={{ fontWeight: 600 }}>{article.journal}</span>
            {article.pub_year && <span style={{ color: 'var(--text-muted)' }}>({article.pub_year})</span>}
          </div>

          {article.authors && article.authors.length > 0 && (
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '6px', color: 'var(--text-secondary)' }}>
              <Users size={14} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{article.authors.join(', ')}</span>
            </div>
          )}

          {article.doi && (
            <div style={{ color: 'var(--text-muted)', fontSize: '0.78rem', fontFamily: 'JetBrains Mono' }}>
              DOI: {article.doi}
            </div>
          )}
        </div>

        {/* Evidence Metrics */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(3, 1fr)',
          gap: '0.5rem',
          marginBottom: '1.25rem'
        }}>
          <div style={{ backgroundColor: 'var(--bg-surface-elevated)', padding: '0.6rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '0.68rem', color: 'var(--text-faint)', textTransform: 'uppercase', display: 'block' }}>Sample Size</span>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)', fontFamily: 'JetBrains Mono' }}>{article.sample_size || 'N/A'}</span>
          </div>

          <div style={{ backgroundColor: 'var(--bg-surface-elevated)', padding: '0.6rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '0.68rem', color: 'var(--text-faint)', textTransform: 'uppercase', display: 'block' }}>Strength</span>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--accent-emerald)' }}>{article.evidence_strength}</span>
          </div>

          <div style={{ backgroundColor: 'var(--bg-surface-elevated)', padding: '0.6rem', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border-subtle)' }}>
            <span style={{ fontSize: '0.68rem', color: 'var(--text-faint)', textTransform: 'uppercase', display: 'block' }}>Relevance</span>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--accent-cyan)', fontFamily: 'JetBrains Mono' }}>{scorePercent}%</span>
          </div>
        </div>

        {/* Key Findings */}
        {article.key_findings && (
          <div style={{
            backgroundColor: 'var(--bg-surface-subtle)',
            border: '1px solid var(--border-subtle)',
            borderRadius: 'var(--radius-sm)',
            padding: '0.75rem',
            marginBottom: '1.25rem',
            fontSize: '0.85rem',
            color: 'var(--text-secondary)'
          }}>
            <strong style={{ color: 'var(--text-primary)', display: 'block', marginBottom: '2px', fontSize: '0.75rem', textTransform: 'uppercase' }}>
              Key Findings:
            </strong>
            {article.key_findings}
          </div>
        )}

        {/* Abstract */}
        <div style={{ flex: 1, marginBottom: '1.5rem' }}>
          <h4 style={{ fontSize: '0.82rem', textTransform: 'uppercase', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
            Abstract
          </h4>
          <div style={{
            fontSize: '0.88rem',
            color: 'var(--text-secondary)',
            lineHeight: 1.6,
            backgroundColor: 'var(--bg-surface-subtle)',
            padding: '1rem',
            borderRadius: 'var(--radius-sm)',
            border: '1px solid var(--border-subtle)',
            maxHeight: '300px',
            overflowY: 'auto'
          }}>
            {article.abstract_structured && Object.keys(article.abstract_structured).length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {Object.entries(article.abstract_structured).map(([sec, txt]) => (
                  <div key={sec}>
                    <span style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '0.78rem', textTransform: 'uppercase', display: 'block' }}>
                      {sec}
                    </span>
                    <p style={{ margin: 0 }}>{txt}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ margin: 0 }}>{article.abstract}</p>
            )}
          </div>
        </div>

        {/* Action Button */}
        <div style={{ marginTop: 'auto', paddingTop: '0.75rem', borderTop: '1px solid var(--border-subtle)' }}>
          <a
            href={article.url || `https://pubmed.ncbi.nlm.nih.gov/${article.pmid}/`}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-primary"
            style={{ width: '100%', textDecoration: 'none' }}
          >
            <span>View on PubMed (PMID: {article.pmid})</span>
            <ExternalLink size={15} />
          </a>
        </div>
      </div>
    </div>
  );
}
