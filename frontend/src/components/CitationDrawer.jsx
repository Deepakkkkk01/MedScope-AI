import React, { useEffect } from 'react';
import { X, ExternalLink, BookOpen, Users, Calendar, Award, CheckCircle, ShieldCheck, Copy } from 'lucide-react';

export default function CitationDrawer({ pmid, article, onClose }) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!article) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(8px)',
      zIndex: 100,
      display: 'flex',
      justifyContent: 'flex-end',
      animation: 'fadeIn 0.2s ease-out'
    }}
    onClick={onClose}
    >
      <div
        style={{
          width: '100%',
          maxWidth: '650px',
          height: '100%',
          backgroundColor: 'var(--bg-surface)',
          borderLeft: '1px solid var(--border-medium)',
          boxShadow: 'var(--shadow-lg)',
          display: 'flex',
          flexDirection: 'column',
          overflowY: 'auto',
          padding: '2rem',
          position: 'relative'
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Close & Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span className="pmid-badge" style={{ fontSize: '0.9rem', padding: '4px 10px' }}>
              PMID: {article.pmid}
            </span>
            <span className="badge badge-cyan">
              {article.alignment_tier || 'Direct Evidence'}
            </span>
            <span className="badge badge-emerald">
              {article.study_design}
            </span>
          </div>

          <button
            onClick={onClose}
            style={{
              background: 'rgba(255, 255, 255, 0.08)',
              border: '1px solid var(--border-subtle)',
              borderRadius: '8px',
              padding: '6px',
              color: 'var(--text-primary)',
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
        <h3 style={{ fontSize: '1.25rem', fontWeight: 700, lineHeight: 1.4, marginBottom: '1rem', color: 'var(--text-primary)' }}>
          {article.title}
        </h3>

        {/* Ranking Rationale Box */}
        {article.ranking_rationale && (
          <div style={{
            background: 'rgba(6, 182, 212, 0.08)',
            border: '1px solid rgba(6, 182, 212, 0.25)',
            borderRadius: '10px',
            padding: '1rem',
            marginBottom: '1.25rem',
            fontSize: '0.85rem'
          }}>
            <strong style={{ color: 'var(--cyan-bright)', display: 'block', marginBottom: '4px', fontSize: '0.75rem', textTransform: 'uppercase' }}>
              Neural Ranking Rationale:
            </strong>
            <span style={{ color: '#e2e8f0', lineHeight: 1.5 }}>{article.ranking_rationale}</span>
          </div>
        )}

        {/* Metadata Details */}
        <div style={{
          background: 'rgba(0, 0, 0, 0.3)',
          border: '1px solid var(--border-subtle)',
          borderRadius: '12px',
          padding: '1rem',
          marginBottom: '1.5rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '8px',
          fontSize: '0.85rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--cyan-bright)' }}>
            <BookOpen size={15} />
            <span style={{ fontWeight: 600 }}>{article.journal}</span>
            {article.pub_year && <span style={{ color: 'var(--text-muted)' }}>({article.pub_year})</span>}
          </div>

          {article.authors && article.authors.length > 0 && (
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '8px', color: 'var(--text-secondary)' }}>
              <Users size={15} style={{ flexShrink: 0, marginTop: '2px' }} />
              <span>{article.authors.join(', ')}</span>
            </div>
          )}

          {article.doi && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-muted)' }}>
              <span style={{ fontFamily: 'JetBrains Mono', fontSize: '0.8rem' }}>DOI: {article.doi}</span>
            </div>
          )}
        </div>

        {/* Structured Evidence Summary */}
        <div style={{ marginBottom: '1.5rem' }}>
          <h4 style={{ fontSize: '0.9rem', textTransform: 'uppercase', color: 'var(--cyan-bright)', marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldCheck size={16} />
            <span>Extracted Evidence Profile</span>
          </h4>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
            gap: '0.75rem',
            marginBottom: '1rem'
          }}>
            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', display: 'block' }}>Sample Size</span>
              <span style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--text-primary)', fontFamily: 'JetBrains Mono' }}>{article.sample_size || 'Not explicitly stated'}</span>
            </div>

            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', display: 'block' }}>Evidence Strength</span>
              <span style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--emerald-bright)' }}>{article.evidence_strength}</span>
            </div>

            <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', display: 'block' }}>Neural Match</span>
              <span style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--cyan-bright)', fontFamily: 'JetBrains Mono' }}>
                {article.cross_encoder_score !== undefined && article.cross_encoder_score !== null ? `${Math.round(article.cross_encoder_score * 100)}%` : 'N/A'}
              </span>
            </div>

            {article.raw_cross_encoder_logit !== undefined && article.raw_cross_encoder_logit !== null && (
              <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
                <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', display: 'block' }}>Raw Logit</span>
                <span style={{ fontSize: '0.9rem', fontWeight: 600, color: '#a5b4fc', fontFamily: 'JetBrains Mono' }}>
                  {article.raw_cross_encoder_logit > 0 ? `+${article.raw_cross_encoder_logit.toFixed(2)}` : article.raw_cross_encoder_logit.toFixed(2)}
                </span>
              </div>
            )}
          </div>

          {article.key_findings && (
            <div style={{
              background: 'rgba(6, 182, 212, 0.06)',
              border: '1px solid rgba(6, 182, 212, 0.25)',
              borderRadius: '8px',
              padding: '0.85rem',
              fontSize: '0.88rem',
              color: '#e2e8f0',
              lineHeight: 1.5
            }}>
              <strong style={{ color: 'var(--cyan-bright)', display: 'block', marginBottom: '4px', fontSize: '0.75rem', textTransform: 'uppercase' }}>
                Key Findings:
              </strong>
              {article.key_findings}
            </div>
          )}
        </div>

        {/* Full Abstract */}
        <div style={{ flex: 1, marginBottom: '2rem' }}>
          <h4 style={{ fontSize: '0.9rem', textTransform: 'uppercase', color: 'var(--text-secondary)', marginBottom: '0.75rem' }}>
            Full Abstract Text
          </h4>
          <div style={{
            fontSize: '0.9rem',
            color: '#cbd5e1',
            lineHeight: 1.7,
            background: 'rgba(0, 0, 0, 0.2)',
            padding: '1.25rem',
            borderRadius: '10px',
            border: '1px solid var(--border-subtle)',
            maxHeight: '350px',
            overflowY: 'auto'
          }}>
            {article.abstract_structured && Object.keys(article.abstract_structured).length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {Object.entries(article.abstract_structured).map(([sec, txt]) => (
                  <div key={sec}>
                    <span style={{ color: 'var(--cyan-bright)', fontWeight: 700, fontSize: '0.8rem', textTransform: 'uppercase', display: 'block', marginBottom: '2px' }}>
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
        <div style={{ marginTop: 'auto', paddingTop: '1rem', borderTop: '1px solid var(--border-subtle)' }}>
          <a
            href={article.url || `https://pubmed.ncbi.nlm.nih.gov/${article.pmid}/`}
            target="_blank"
            rel="noopener noreferrer"
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              background: 'linear-gradient(135deg, #06b6d4, #3b82f6)',
              color: '#ffffff',
              padding: '12px',
              borderRadius: '10px',
              fontWeight: 600,
              textDecoration: 'none',
              boxShadow: '0 0 20px rgba(6, 182, 212, 0.35)'
            }}
          >
            <span>Open Complete Paper on PubMed (PMID: {article.pmid})</span>
            <ExternalLink size={16} />
          </a>
        </div>
      </div>
    </div>
  );
}
