import React, { useState } from 'react';
import { ExternalLink, BookOpen, Calendar, Users, ChevronDown, ChevronUp } from 'lucide-react';

export default function PaperCard({ article, onInspect }) {
  const [expanded, setExpanded] = useState(false);

  const scorePercent = article.cross_encoder_score !== undefined && article.cross_encoder_score !== null
    ? Math.round(article.cross_encoder_score * 100)
    : Math.round((article.bi_encoder_score || 0.5) * 100);

  let gradeBadge = 'badge-cyan';
  if (article.evidence_strength === 'High') gradeBadge = 'badge-emerald';
  else if (article.evidence_strength === 'Moderate') gradeBadge = 'badge-indigo';
  else if (article.evidence_strength === 'Preliminary') gradeBadge = 'badge-amber';

  return (
    <div className="academic-panel" style={{
      padding: '1.25rem',
      marginBottom: '1rem'
    }}>
      {/* Top Meta Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '1rem', marginBottom: '0.5rem' }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '0.4rem' }}>
            <span className="pmid-badge" onClick={() => onInspect(article.pmid)}>
              PMID: {article.pmid}
            </span>
            <span className={`badge ${gradeBadge}`}>
              {article.study_design}
            </span>
            {article.sample_size && (
              <span style={{
                fontSize: '0.75rem',
                color: 'var(--text-muted)',
                backgroundColor: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-subtle)',
                padding: '1px 6px',
                borderRadius: '4px',
                fontFamily: 'JetBrains Mono'
              }}>
                n={article.sample_size}
              </span>
            )}
          </div>

          <h4 style={{ fontSize: '1rem', fontWeight: 600, lineHeight: 1.4, color: 'var(--text-primary)', marginBottom: '0.35rem' }}>
            {article.title}
          </h4>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <BookOpen size={13} color="var(--accent-cyan)" />
              <span style={{ color: 'var(--text-secondary)' }}>{article.journal}</span>
            </div>
            {article.pub_year && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <Calendar size={13} />
                <span>{article.pub_year}</span>
              </div>
            )}
            {article.authors && article.authors.length > 0 && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <Users size={13} />
                <span>{article.authors[0]}{article.authors.length > 1 ? ' et al.' : ''}</span>
              </div>
            )}
          </div>
        </div>

        {/* MedCPT Relevance Badge */}
        <div style={{
          backgroundColor: 'var(--bg-surface-elevated)',
          border: '1px solid var(--border-medium)',
          borderRadius: 'var(--radius-md)',
          padding: '4px 10px',
          textAlign: 'center',
          flexShrink: 0
        }}>
          <span style={{ fontSize: '0.65rem', textTransform: 'uppercase', color: 'var(--text-faint)', display: 'block', fontWeight: 600 }}>
            Relevance
          </span>
          <span style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--accent-cyan)', fontFamily: 'JetBrains Mono' }}>
            {scorePercent}%
          </span>
        </div>
      </div>

      {/* Grounded Ranking Rationale */}
      {article.ranking_rationale && (
        <div style={{
          backgroundColor: 'var(--bg-surface-subtle)',
          border: '1px solid var(--border-subtle)',
          borderRadius: 'var(--radius-sm)',
          padding: '0.5rem 0.75rem',
          margin: '0.65rem 0',
          fontSize: '0.82rem',
          color: 'var(--text-secondary)'
        }}>
          <strong style={{ color: 'var(--accent-cyan)', fontSize: '0.75rem', textTransform: 'uppercase', display: 'inline-block', marginRight: '6px' }}>
            Ranking Rationale:
          </strong>
          <span>{article.ranking_rationale}</span>
        </div>
      )}

      {/* Abstract */}
      <div style={{ marginTop: '0.5rem', fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
        {expanded ? (
          <div>
            {article.abstract_structured && Object.keys(article.abstract_structured).length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {Object.entries(article.abstract_structured).map(([section, text]) => (
                  <div key={section}>
                    <strong style={{ color: 'var(--text-primary)', fontSize: '0.8rem', textTransform: 'uppercase' }}>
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
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden'
          }}>
            {article.abstract}
          </p>
        )}
      </div>

      {/* Footer / Actions */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginTop: '0.75rem',
        paddingTop: '0.5rem',
        borderTop: '1px solid var(--border-subtle)',
        fontSize: '0.8rem'
      }}>
        <button
          type="button"
          onClick={() => setExpanded(!expanded)}
          style={{
            background: 'none',
            border: 'none',
            color: 'var(--accent-cyan)',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '0.8rem'
          }}
        >
          <span>{expanded ? 'Hide Abstract' : 'Read Abstract'}</span>
          {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </button>

        <a
          href={article.url || `https://pubmed.ncbi.nlm.nih.gov/${article.pmid}/`}
          target="_blank"
          rel="noopener noreferrer"
          style={{
            color: 'var(--text-muted)',
            textDecoration: 'none',
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            fontSize: '0.78rem'
          }}
        >
          <span>PubMed</span>
          <ExternalLink size={12} />
        </a>
      </div>
    </div>
  );
}
