import React, { useState } from 'react';
import { ExternalLink, BookOpen, Users, Calendar, Award, ChevronDown, ChevronUp, Layers, HelpCircle, CheckCircle2, ShieldCheck, Sparkles } from 'lucide-react';

export default function PaperCard({ article, onInspect }) {
  const [expanded, setExpanded] = useState(false);

  const scorePercent = article.cross_encoder_score !== undefined && article.cross_encoder_score !== null
    ? Math.round(article.cross_encoder_score * 100)
    : Math.round((article.bi_encoder_score || 0.5) * 100);

  let gradeBadgeClass = 'badge-cyan';
  if (article.evidence_strength === 'High') gradeBadgeClass = 'badge-emerald';
  else if (article.evidence_strength === 'Moderate') gradeBadgeClass = 'badge-indigo';
  else if (article.evidence_strength === 'Preliminary') gradeBadgeClass = 'badge-amber';

  let alignBadgeClass = 'badge-cyan';
  let alignLabel = 'Direct Evidence';
  if (article.alignment_tier === 'PARTIAL') {
    alignBadgeClass = 'badge-indigo';
    alignLabel = 'Partial Context';
  } else if (article.alignment_tier === 'WEAK') {
    alignBadgeClass = 'badge-amber';
    alignLabel = 'Weak Match';
  } else if (article.alignment_tier === 'MISMATCHED') {
    alignBadgeClass = 'badge-red';
    alignLabel = 'Mismatched';
  }

  const isTopRanked = article.ranking_rationale && article.ranking_rationale.includes('Ranked #1');

  return (
    <div className="glass-panel" style={{
      padding: '1.25rem',
      marginBottom: '1.25rem',
      transition: 'all 0.2s ease',
      borderLeft: isTopRanked ? '4px solid var(--emerald-bright)' : '3px solid var(--cyan-primary)'
    }}>
      {/* Header Info */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '1rem', marginBottom: '8px' }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '6px' }}>
            <span className="pmid-badge" onClick={() => onInspect(article.pmid)}>
              PMID: {article.pmid}
            </span>
            <span className={`badge ${alignBadgeClass}`}>
              {alignLabel}
            </span>
            <span className={`badge ${gradeBadgeClass}`}>
              {article.study_design}
            </span>
            {article.sample_size && (
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', background: 'rgba(255,255,255,0.05)', padding: '2px 8px', borderRadius: '4px', fontFamily: 'JetBrains Mono' }}>
                {article.sample_size}
              </span>
            )}
          </div>

          <h4 style={{ fontSize: '1.08rem', fontWeight: 600, lineHeight: 1.4, color: 'var(--text-primary)', marginBottom: '6px' }}>
            {article.title}
          </h4>

          <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <BookOpen size={13} color="var(--cyan-bright)" />
              <span style={{ fontWeight: 500 }}>{article.journal}</span>
            </div>
            {article.pub_year && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <Calendar size={13} />
                <span>{article.pub_year}</span>
              </div>
            )}
            {article.authors.length > 0 && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <Users size={13} />
                <span>{article.authors[0]}{article.authors.length > 1 ? ' et al.' : ''}</span>
              </div>
            )}
          </div>
        </div>

        {/* MedCPT Relevance Badge & Score */}
        <div
          title={`Calibrated Display Relevance: ${scorePercent}% | Raw Logit: ${article.raw_cross_encoder_logit !== undefined ? article.raw_cross_encoder_logit : 'N/A'} (Neural matching strength, NOT a probability)`}
          style={{
            background: isTopRanked ? 'rgba(16, 185, 129, 0.12)' : 'rgba(6, 182, 212, 0.1)',
            border: `1px solid ${isTopRanked ? 'rgba(16, 185, 129, 0.35)' : 'rgba(6, 182, 212, 0.25)'}`,
            borderRadius: '10px',
            padding: '6px 12px',
            textAlign: 'center',
            flexShrink: 0
          }}
        >
          <div style={{ fontSize: '0.65rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 600 }}>
            Relevance
          </div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: isTopRanked ? 'var(--emerald-bright)' : 'var(--cyan-bright)', fontFamily: 'JetBrains Mono' }}>
            {scorePercent}%
          </div>
          {article.raw_cross_encoder_logit !== undefined && article.raw_cross_encoder_logit !== null && (
            <div style={{ fontSize: '0.68rem', color: '#a5b4fc', fontFamily: 'JetBrains Mono' }}>
              z: {article.raw_cross_encoder_logit > 0 ? `+${article.raw_cross_encoder_logit.toFixed(2)}` : article.raw_cross_encoder_logit.toFixed(2)}
            </div>
          )}
        </div>
      </div>

      {/* Requirement 2: Explain Why This Paper Was Ranked (Factual Grounded Rationale) */}
      {article.ranking_rationale && (
        <div style={{
          background: isTopRanked ? 'rgba(16, 185, 129, 0.08)' : 'rgba(6, 182, 212, 0.05)',
          border: `1px solid ${isTopRanked ? 'rgba(16, 185, 129, 0.25)' : 'rgba(6, 182, 212, 0.18)'}`,
          borderRadius: '8px',
          padding: '8px 12px',
          margin: '0.75rem 0',
          fontSize: '0.82rem',
          display: 'flex',
          alignItems: 'flex-start',
          gap: '8px'
        }}>
          <Sparkles size={16} color={isTopRanked ? 'var(--emerald-bright)' : 'var(--cyan-bright)'} style={{ flexShrink: 0, marginTop: '2px' }} />
          <div>
            <strong style={{ color: isTopRanked ? 'var(--emerald-bright)' : 'var(--cyan-bright)', fontSize: '0.75rem', textTransform: 'uppercase', display: 'block', marginBottom: '2px' }}>
              {isTopRanked ? '★ Why This Paper is Ranked #1:' : 'Ranking Evidence Rationale:'}
            </strong>
            <span style={{ color: '#e2e8f0', lineHeight: 1.4 }}>{article.ranking_rationale}</span>
          </div>
        </div>
      )}

      {/* Abstract preview or full text */}
      <div style={{ marginTop: '0.75rem', fontSize: '0.88rem', color: '#cbd5e1', lineHeight: 1.6 }}>
        {expanded ? (
          <div>
            {Object.keys(article.abstract_structured).length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {Object.entries(article.abstract_structured).map(([section, text]) => (
                  <div key={section}>
                    <strong style={{ color: 'var(--cyan-bright)', fontSize: '0.8rem', textTransform: 'uppercase' }}>
                      {section}:{' '}
                    </strong>
                    <span>{text}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p>{article.abstract}</p>
            )}
          </div>
        ) : (
          <p style={{
            display: '-webkit-box',
            WebkitLineClamp: 3,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden'
          }}>
            {article.abstract}
          </p>
        )}
      </div>

      {/* MeSH Terms & Action Footer */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginTop: '1rem',
        paddingTop: '0.75rem',
        borderTop: '1px solid var(--border-subtle)',
        flexWrap: 'wrap',
        gap: '0.5rem'
      }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
          {article.mesh_terms.slice(0, 4).map((mesh, idx) => (
            <span key={idx} style={{
              background: 'rgba(255, 255, 255, 0.04)',
              border: '1px solid var(--border-subtle)',
              borderRadius: '4px',
              padding: '2px 8px',
              fontSize: '0.7rem',
              color: 'var(--text-secondary)'
            }}>
              {mesh}
            </span>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={() => setExpanded(!expanded)}
            style={{
              background: 'transparent',
              border: 'none',
              color: 'var(--cyan-bright)',
              fontSize: '0.8rem',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}
          >
            <span>{expanded ? 'Show Less' : 'Read Abstract'}</span>
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>

          <a
            href={article.url}
            target="_blank"
            rel="noopener noreferrer"
            style={{
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-primary)',
              borderRadius: '6px',
              padding: '4px 10px',
              fontSize: '0.78rem',
              textDecoration: 'none',
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}
          >
            <span>PubMed</span>
            <ExternalLink size={12} />
          </a>
        </div>
      </div>
    </div>
  );
}

