import React from 'react';

export default function EvidenceMatrix({ articles, onPmidClick }) {
  if (!articles || articles.length === 0) return null;

  return (
    <div className="academic-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: '1rem',
        borderBottom: '1px solid var(--border-subtle)',
        paddingBottom: '0.75rem'
      }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 600, margin: 0, color: 'var(--text-primary)' }}>
          Comparative Evidence Matrix
        </h3>
        <span style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
          {articles.length} studies evaluated
        </span>
      </div>

      <div style={{ overflowX: 'auto' }}>
        <table style={{
          width: '100%',
          borderCollapse: 'collapse',
          fontSize: '0.85rem',
          textAlign: 'left'
        }}>
          <thead>
            <tr style={{
              borderBottom: '1px solid var(--border-medium)',
              color: 'var(--text-muted)',
              fontSize: '0.75rem',
              textTransform: 'uppercase',
              letterSpacing: '0.04em'
            }}>
              <th style={{ padding: '8px 10px' }}>PMID</th>
              <th style={{ padding: '8px 10px' }}>Design</th>
              <th style={{ padding: '8px 10px' }}>Cohort (n)</th>
              <th style={{ padding: '8px 10px' }}>Endpoints</th>
              <th style={{ padding: '8px 10px' }}>Key Findings</th>
              <th style={{ padding: '8px 10px' }}>MedCPT Relevance</th>
              <th style={{ padding: '8px 10px' }}>Grade</th>
            </tr>
          </thead>
          <tbody>
            {articles.map((art) => {
              const scorePercent = art.cross_encoder_score !== undefined && art.cross_encoder_score !== null
                ? Math.round(art.cross_encoder_score * 100)
                : Math.round((art.bi_encoder_score || 0.5) * 100);

              let gradeBadge = 'badge-cyan';
              if (art.evidence_strength === 'High') gradeBadge = 'badge-emerald';
              else if (art.evidence_strength === 'Moderate') gradeBadge = 'badge-indigo';
              else if (art.evidence_strength === 'Preliminary') gradeBadge = 'badge-amber';

              return (
                <tr
                  key={art.pmid}
                  onClick={() => onPmidClick(art.pmid)}
                  style={{
                    borderBottom: '1px solid var(--border-subtle)',
                    cursor: 'pointer',
                    transition: 'background-color 0.12s ease'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.backgroundColor = 'var(--bg-surface-subtle)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.backgroundColor = 'transparent';
                  }}
                >
                  <td style={{ padding: '10px 10px', whiteSpace: 'nowrap' }}>
                    <span className="pmid-badge">
                      {art.pmid}
                    </span>
                  </td>

                  <td style={{ padding: '10px 10px', color: 'var(--text-primary)', fontWeight: 500 }}>
                    {art.study_design}
                  </td>

                  <td style={{ padding: '10px 10px', color: 'var(--text-muted)', fontFamily: 'JetBrains Mono', fontSize: '0.8rem' }}>
                    {art.sample_size || 'N/A'}
                  </td>

                  <td style={{ padding: '10px 10px' }}>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                      {art.endpoints.slice(0, 2).map((ep, idx) => (
                        <span key={idx} style={{
                          backgroundColor: 'var(--bg-surface-elevated)',
                          border: '1px solid var(--border-subtle)',
                          borderRadius: '3px',
                          padding: '1px 6px',
                          fontSize: '0.72rem',
                          color: 'var(--text-secondary)'
                        }}>
                          {ep}
                        </span>
                      ))}
                    </div>
                  </td>

                  <td style={{ padding: '10px 10px', color: 'var(--text-secondary)', maxWidth: '300px', lineHeight: 1.4, fontSize: '0.82rem' }}>
                    <div style={{
                      display: '-webkit-box',
                      WebkitLineClamp: 2,
                      WebkitBoxOrient: 'vertical',
                      overflow: 'hidden'
                    }}>
                      {art.key_findings || art.abstract.slice(0, 130)}
                    </div>
                  </td>

                  <td style={{ padding: '10px 10px', whiteSpace: 'nowrap' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <div style={{
                        width: '45px',
                        height: '4px',
                        backgroundColor: 'var(--border-subtle)',
                        borderRadius: '2px',
                        overflow: 'hidden'
                      }}>
                        <div style={{
                          width: `${scorePercent}%`,
                          height: '100%',
                          backgroundColor: 'var(--accent-cyan)'
                        }} />
                      </div>
                      <span style={{ fontSize: '0.75rem', fontFamily: 'JetBrains Mono', color: 'var(--text-primary)' }}>
                        {scorePercent}%
                      </span>
                    </div>
                  </td>

                  <td style={{ padding: '10px 10px' }}>
                    <span className={`badge ${gradeBadge}`}>
                      {art.evidence_strength}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
